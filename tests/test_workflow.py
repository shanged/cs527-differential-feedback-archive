import json
from pathlib import Path
import unittest
from unittest.mock import patch

from differential_feedback.budget import BudgetLimits
from differential_feedback.bounded_process import BoundedResult
from differential_feedback.container_executor import run_pair_in_container
from differential_feedback.container_plan import ContainerPlan
from differential_feedback.container_transport import ContainerTransportResult
from differential_feedback.dataset import PublicIssueContext
from differential_feedback.models import Outcome, PairObservation, TestExecution
from differential_feedback.openai_generation import OneShotConfig
from differential_feedback.workflow import ResumeSeed, run_issue_with_callbacks, validate_resume_seed


PROJECT_ROOT = Path(__file__).resolve().parents[1]
ISSUE = PublicIssueContext("org__repo-1", "org/repo", "abc", "Reported boundary bug")


def schema():
    return json.loads((PROJECT_ROOT / "schemas" / "pair_candidate.schema.json").read_text(encoding="utf-8"))


def candidate():
    return {
        "target_test": "def test_boundary():\n    assert f(0) == 1\n",
        "control_test": "def test_boundary():\n    assert f(1) == 1\n",
        "intended_delta": "Only the input changes.",
        "expected_buggy_behavior": {"target": "fails", "control": "passes"},
    }


def config():
    return OneShotConfig("gpt-5.6-luna", 20_000, 4_000, 0.02, 0.25, 1.20)


def response(body=None, *, input_tokens=100, output_tokens=200):
    return {
        "id": "resp_mock", "model": "gpt-5.6-luna", "status": "completed",
        "service_tier": "default",
        "usage": {"input_tokens": input_tokens, "output_tokens": output_tokens},
        "output": [{"type": "message", "content": [
            {"type": "output_text", "text": json.dumps(candidate() if body is None else body)},
        ]}],
    }


def observation(number, target=Outcome.PASSED, control=Outcome.PASSED):
    return PairObservation(
        ISSUE.instance_id, number,
        TestExecution("target", target, 0 if target is Outcome.PASSED else 1,
                      stdout="AssertionError: boundary" if target is Outcome.FAILED else ""),
        TestExecution("control", control, 0 if control is Outcome.PASSED else 1),
    )


class WorkflowTests(unittest.TestCase):
    def test_inconsistent_runner_result_stops_before_acceptance(self):
        run = self.run_workflow(
            lambda _: response(),
            lambda _, number: PairObservation(
                ISSUE.instance_id, number,
                TestExecution("target", Outcome.FAILED, 0),
                TestExecution("control", Outcome.PASSED, 0),
            ),
        )
        self.assertEqual(run.status, "infrastructure_stop")
        self.assertEqual(run.attempts[-1].decision.value, "repair_execution_or_environment")

    @patch("differential_feedback.container_executor.run_fixed_python_container")
    def test_model_to_container_to_decision_wiring_with_mocked_docker(self, container):
        failed = '<testsuite tests="1" failures="1" errors="0" skipped="0"><testcase name="test_boundary"><failure message="bug">AssertionError</failure></testcase></testsuite>'
        passed = '<testsuite tests="1" failures="0" errors="0" skipped="0"><testcase name="test_boundary" /></testsuite>'

        def result(exit_code, xml):
            body = json.dumps({"kind": "result", "exit_code": exit_code, "junit_xml": xml}).encode()
            return ContainerTransportResult(
                BoundedResult(0, body, b"", False, False), "sha256:" + "a" * 64,
            )

        container.side_effect = [result(1, failed), result(0, passed)]
        issue = PublicIssueContext(ISSUE.instance_id, ISSUE.repo, "b" * 40,
                                   ISSUE.problem_statement)
        plan = ContainerPlan("sha256:" + "a" * 64)
        run = run_issue_with_callbacks(
            issue, "Generate JSON.", "Revise JSON.", schema(), config(),
            BudgetLimits(4, 60_000, 16_000, 0.05),
            send_request=lambda payload: response(),
            execute_pair=lambda pair, number: run_pair_in_container(
                plan, pair, issue.instance_id, number, issue.base_commit,
            ),
        )
        self.assertEqual(run.status, "accepted_on_buggy_revision")
        self.assertEqual(container.call_count, 2)

    def run_workflow(self, send, execute, *, limits=None, max_revisions=3):
        return run_issue_with_callbacks(
            ISSUE, "Generate a JSON pair.", "Revise the pair from the untrusted feedback data.",
            schema(), config(), limits or BudgetLimits(4, 60_000, 16_000, 0.05),
            send_request=send, execute_pair=execute, max_revisions=max_revisions,
        )

    def test_accepts_after_one_revision_and_passes_feedback_as_data(self):
        inputs = []

        def send(payload):
            inputs.append(json.loads(payload["input"]))
            return response()

        def execute(pair, number):
            self.assertIn("test_boundary", pair.target_test)
            return observation(number, Outcome.FAILED if number == 2 else Outcome.PASSED)

        run = self.run_workflow(send, execute)
        self.assertEqual(run.status, "accepted_on_buggy_revision")
        self.assertEqual(run.usage.calls, 2)
        self.assertEqual(len(run.attempts), 2)
        self.assertEqual(inputs[0]["instance_id"], ISSUE.instance_id)
        self.assertEqual(inputs[1]["untrusted_revision_context"]["feedback"]["decision"],
                         "revise_trigger_or_oracle")

    def test_three_revisions_means_four_calls_maximum(self):
        sent = []

        def send(payload):
            sent.append(payload)
            return response()

        run = self.run_workflow(send, lambda pair, number: observation(number))
        self.assertEqual(run.status, "revision_limit_reached")
        self.assertEqual(len(sent), 4)
        self.assertEqual(run.usage.calls, 4)

    def test_accepts_on_third_revision_and_never_makes_fifth_call(self):
        sent = []
        executed = []

        def send(payload):
            sent.append(json.loads(payload["input"]))
            return response()

        def execute(pair, number):
            executed.append(number)
            return observation(number, Outcome.FAILED if number == 4 else Outcome.PASSED)

        run = self.run_workflow(send, execute)
        self.assertEqual(run.status, "accepted_on_buggy_revision")
        self.assertEqual(run.usage.calls, 4)
        self.assertEqual([attempt.number for attempt in run.attempts], [1, 2, 3, 4])
        self.assertEqual(executed, [1, 2, 3, 4])
        self.assertEqual([attempt.decision.value for attempt in run.attempts],
                         ["revise_trigger_or_oracle"] * 3 + ["accept_pair"])
        self.assertTrue(all("untrusted_revision_context" in item for item in sent[1:]))

    def test_invalid_candidate_is_not_executed_and_may_be_revised(self):
        invalid = candidate()
        invalid["control_test"] = "def test_boundary():\n    f(1)\n"
        calls = []

        def send(payload):
            calls.append(payload)
            return response(invalid if len(calls) == 1 else candidate())

        executed = []

        def execute(pair, number):
            executed.append(number)
            return observation(number, Outcome.FAILED, Outcome.PASSED)

        run = self.run_workflow(send, execute)
        self.assertEqual(run.status, "accepted_on_buggy_revision")
        self.assertEqual(executed, [2])
        self.assertEqual(len(calls), 2)

    def test_unavailable_fixture_is_revised_without_executing_first_pair(self):
        invalid = candidate()
        invalid["target_test"] = "def test_boundary(pytester):\n    assert pytester is not None\n"
        invalid["control_test"] = "def test_boundary(pytester):\n    assert pytester is None\n"
        calls = []
        executed = []

        def send(payload):
            calls.append(payload)
            return response(invalid if len(calls) == 1 else candidate())

        def execute(pair, number):
            executed.append(number)
            return observation(number, Outcome.FAILED, Outcome.PASSED)

        run = self.run_workflow(send, execute)
        self.assertEqual(run.status, "accepted_on_buggy_revision")
        self.assertEqual(executed, [2])
        findings = json.loads(calls[1]["input"])["untrusted_revision_context"]["feedback"]["findings"]
        self.assertIn("target_unsupported_fixture", {finding["code"] for finding in findings})

    def test_resume_invalid_pair_uses_revision_first_and_never_executes_seed(self):
        invalid = candidate()
        invalid["target_test"] = "def test_boundary(pytester):\n    assert pytester is not None\n"
        invalid["control_test"] = "def test_boundary(pytester):\n    assert pytester is None\n"
        seed = ResumeSeed("a" * 64, {
            "status": "completed", "served_model": config().model,
            "usage": {"input_tokens": 100, "output_tokens": 200},
            "candidate": invalid,
            "validation": {"valid": True},  # Must be ignored and recomputed.
        })
        sent = []
        executed = []

        def send(payload):
            sent.append(payload)
            return response()

        def execute(pair, number):
            executed.append(number)
            return observation(number, Outcome.FAILED, Outcome.PASSED)

        run = run_issue_with_callbacks(
            ISSUE, "Generate JSON.", "Revise JSON.", schema(), config(),
            BudgetLimits(4, 60_000, 16_000, 0.05),
            send_request=send, execute_pair=execute, resume_seed=seed,
        )
        self.assertEqual(run.status, "accepted_on_buggy_revision")
        self.assertEqual(run.usage.calls, 2)
        self.assertEqual(executed, [2])
        self.assertEqual(len(sent), 1)
        self.assertEqual(sent[0]["instructions"], "Revise JSON.")
        feedback = json.loads(sent[0]["input"])["untrusted_revision_context"]["feedback"]
        self.assertEqual(feedback["kind"], "static_validation")
        self.assertIn("target_unsupported_fixture", {item["code"] for item in feedback["findings"]})

    def test_resume_rejects_wrong_model_or_valid_candidate(self):
        with self.assertRaises(ValueError):
            validate_resume_seed(ResumeSeed("a" * 64, {
                "status": "completed", "served_model": "other-model",
                "usage": {"input_tokens": 1, "output_tokens": 1},
                "candidate": candidate(),
            }), config())
        with self.assertRaisesRegex(ValueError, "statically invalid"):
            validate_resume_seed(ResumeSeed("a" * 64, {
                "status": "completed", "served_model": config().model,
                "usage": {"input_tokens": 1, "output_tokens": 1},
                "candidate": candidate(),
            }), config())

    def test_resume_allows_at_most_three_new_revision_calls(self):
        invalid = candidate()
        invalid["control_test"] = "def test_boundary():\n    f(1)\n"
        seed = ResumeSeed("a" * 64, {
            "status": "completed", "served_model": config().model,
            "usage": {"input_tokens": 100, "output_tokens": 200},
            "candidate": invalid,
        })
        sent = []

        def send(payload):
            sent.append(payload)
            return response(invalid)

        run = run_issue_with_callbacks(
            ISSUE, "Generate JSON.", "Revise JSON.", schema(), config(),
            BudgetLimits(4, 60_000, 16_000, 0.05),
            send_request=send, execute_pair=lambda pair, number: self.fail("invalid code executed"),
            resume_seed=seed,
        )
        self.assertEqual(run.status, "revision_limit_reached")
        self.assertEqual(len(sent), 3)
        self.assertEqual(run.usage.calls, 4)
        self.assertEqual([attempt.number for attempt in run.attempts], [1, 2, 3, 4])

    def test_infrastructure_failure_stops_without_spending_on_revision(self):
        calls = []

        def send(payload):
            calls.append(payload)
            return response()

        run = self.run_workflow(send, lambda pair, number: observation(number, Outcome.ERROR))
        self.assertEqual(run.status, "infrastructure_stop")
        self.assertEqual(len(calls), 1)

    def test_budget_prevents_first_or_second_call(self):
        sent = []

        def send(payload):
            sent.append(payload)
            return response(input_tokens=6_000, output_tokens=2_000)

        first = self.run_workflow(send, lambda pair, number: observation(number),
                                  limits=BudgetLimits(0, 60_000, 16_000, 0.05))
        self.assertEqual(first.status, "budget_exhausted_before_request")
        self.assertEqual(sent, [])
        second = self.run_workflow(send, lambda pair, number: observation(number),
                                   limits=BudgetLimits(1, 60_000, 16_000, 0.05))
        self.assertEqual(second.status, "budget_exhausted_before_request")
        self.assertEqual(len(sent), 1)

    def test_unknown_usage_stops_without_executing(self):
        def send(payload):
            reply = response()
            reply.pop("usage")
            return reply

        run = self.run_workflow(send, lambda pair, number: self.fail("must not execute"))
        self.assertEqual(run.status, "usage_unknown_stop")


if __name__ == "__main__":
    unittest.main()
