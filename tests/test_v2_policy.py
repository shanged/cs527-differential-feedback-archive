import json
from pathlib import Path
import unittest

from differential_feedback.baseline import run_baseline_with_callbacks
from differential_feedback.budget import BudgetLimits
from differential_feedback.dataset import PublicIssueContext
from differential_feedback.models import Outcome, PairObservation, TestExecution
from differential_feedback.openai_generation import OneShotConfig
from differential_feedback.run_records import accepted_run_to_issue_result, rejected_run_to_issue_result
from differential_feedback.runtime_diagnosis import diagnosis
from differential_feedback.workflow import run_issue_with_callbacks


ROOT = Path(__file__).resolve().parents[1]
ISSUE = PublicIssueContext("org__repo-1", "org/repo", "a" * 40, "A reported bug")
CONFIG = OneShotConfig("gpt-5.6-luna", 20_000, 4_000, 0.025, 0.25, 1.20)
LIMITS = BudgetLimits(4, 60_000, 16_000, 0.05)


def artifact(run):
    # The CLI serializes tuples and enums before run_records reads the file.
    return json.loads(json.dumps(run.to_dict(), default=lambda value: value.value)) \
        | {"validation_profile": "v2"}


def reply(candidate):
    return {"id": "resp_mock", "model": CONFIG.model, "status": "completed",
            "service_tier": "default", "usage": {"input_tokens": 100, "output_tokens": 200},
            "output": [{"type": "message", "content": [{"type": "output_text",
                        "text": json.dumps(candidate)}]}]}


def pair(control_assertion):
    return {"target_test": "def test_case():\n    x = 1\n    assert x == 1\n",
            "control_test": f"def test_case():\n    x = 2\n    {control_assertion}\n",
            "intended_delta": "Only the triggering input changes.",
            "expected_buggy_behavior": {"target": "fails", "control": "passes"}}


def target(inner_name):
    return {"target_test": (
        "import subprocess\n"
        "def test_outer(tmp_path):\n"
        "    path = tmp_path / 'test_inner.py'\n"
        f"    path.write_text(\"def {inner_name}():\\n    pass\\n\")\n"
        "    result = subprocess.run(['python', '-m', 'pytest', str(path)])\n"
        "    assert result.returncode == 1\n"
    ), "expected_buggy_behavior": "fails for the issue"}


class V2PolicyTests(unittest.TestCase):
    def test_v2_rejects_trivial_always_failing_target_before_execution(self):
        from differential_feedback.candidate import TargetCandidate
        from differential_feedback.quality_policy import validate_target_v2

        candidate = TargetCandidate("def test_case():\n    assert False\n", "fails")
        self.assertIn("unconditional_failure_oracle",
                      {finding.code for finding in validate_target_v2(candidate).findings})

    def test_v2_revises_trivial_failure_before_running_target(self):
        schema = json.loads((ROOT / "schemas/target_candidate.schema.json").read_text(encoding="utf-8"))
        sent = []
        executed = []
        def send(_):
            sent.append(1)
            return reply({"target_test": "def test_case():\n    assert False\n",
                          "expected_buggy_behavior": "fails"} if len(sent) == 1
                         else target("test_case"))
        def execute(_, number):
            executed.append(number)
            return TestExecution("target", Outcome.FAILED, 1)
        run = run_baseline_with_callbacks(
            ISSUE, "Generate.", "Revise.", schema, CONFIG, LIMITS,
            send_request=send, execute_target=execute,
            validation_profile="v2",
        )
        self.assertEqual(run.status, "accepted_on_buggy_revision")
        self.assertEqual(executed, [2])
        self.assertIn("unconditional_failure_oracle",
                      {finding["code"] for finding in run.attempts[0].analysis["validation"]["findings"]})

    def test_runtime_diagnosis_distinguishes_zero_collection_from_internal_error(self):
        direct = TestExecution("target", Outcome.FAILED, 1,
                               stderr="assert 5 == 0; CompletedProcess(returncode=5)",
                               nested_pytest_runs=({"returncode": 5,
                                                    "output_tail": ""},))
        self.assertEqual(diagnosis(direct)["category"], "nested_no_tests_collected")
        self.assertIn("Observed", diagnosis(direct)["evidence"])
        unrelated = TestExecution("target", Outcome.FAILED, 1,
                                  stderr="AssertionError: unrelated failure",
                                  nested_pytest_runs=({"returncode": 5,
                                                       "output_tail": "no tests ran"},))
        self.assertEqual(diagnosis(unrelated)["category"],
                         "assertion_or_runtime_failure")
        concise = TestExecution("target", Outcome.FAILED, 1,
                                stderr="AssertionError: assert 5 == 0",
                                nested_pytest_runs=({"returncode": 5,
                                                     "output_tail": "no tests ran in 0.00s"},))
        self.assertEqual(diagnosis(concise)["category"], "nested_no_tests_collected")
        zero = TestExecution("target", Outcome.FAILED, 1,
                             stderr="AssertionError: assert (5 == 1)\n"
                                    "CompletedProcess(returncode=5, stdout='no tests ran')")
        internal = TestExecution("target", Outcome.FAILED, 1,
                                 stderr="INTERNALERROR\nno tests ran\n"
                                        "CompletedProcess(returncode=3, stdout='no tests ran')")
        self.assertEqual(diagnosis(zero)["category"], "nested_no_tests_collected")
        self.assertEqual(diagnosis(internal)["category"], "nested_pytest_internal_error")
        log_only = TestExecution("target", Outcome.FAILED, 1,
                                 runner_output_tail="CompletedProcess(returncode=5, stdout='no tests ran')")
        self.assertEqual(diagnosis(log_only)["category"], "nested_no_tests_collected")
        saved_repr = TestExecution(
            "target", Outcome.FAILED, 1,
            stderr="CompletedProcess(returncode=5, stdout='\\nno tests ran in 0.00s\\n', stderr='')")
        self.assertEqual(diagnosis(saved_repr)["category"], "nested_no_tests_collected")

    def test_v2_revises_incidental_pair_failure_and_audits_result(self):
        sent = []
        schema = json.loads((ROOT / "schemas/pair_candidate.schema.json").read_text(encoding="utf-8"))
        def send(payload):
            sent.append(json.loads(payload["input"]))
            return reply(pair("assert x == 1"))
        def execute(_, number):
            stderr = ("AssertionError: assert (5 == 1)\n"
                      "CompletedProcess(returncode=5, stdout='no tests ran')") if number == 1 \
                     else "AssertionError: reported behavior"
            return PairObservation(ISSUE.instance_id, number,
                                   TestExecution("target", Outcome.FAILED, 1, stderr=stderr),
                                   TestExecution("control", Outcome.PASSED, 0))
        run = run_issue_with_callbacks(ISSUE, "Generate.", "Revise.", schema, CONFIG, LIMITS,
                                       send_request=send, execute_pair=execute,
                                       validation_profile="v2")
        self.assertEqual(run.status, "accepted_on_buggy_revision")
        self.assertEqual(run.usage.calls, 2)
        self.assertEqual(run.attempts[0].decision.value, "revise_trigger_or_oracle")
        feedback = sent[1]["untrusted_revision_context"]["feedback"]
        self.assertEqual(feedback["target"]["diagnosis"]["category"], "nested_no_tests_collected")
        self.assertNotIn("fixed", json.dumps(feedback))
        self.assertTrue(accepted_run_to_issue_result(artifact(run)).generation_accepted)

    def test_v2_revises_incidental_baseline_failure_and_audits_result(self):
        sent = []
        schema = json.loads((ROOT / "schemas/target_candidate.schema.json").read_text(encoding="utf-8"))
        def send(payload):
            sent.append(json.loads(payload["input"]))
            return reply(target("test_case"))
        def execute(_, number):
            stderr = ("AssertionError: assert (5 == 1)\n"
                      "CompletedProcess(returncode=5, stdout='no tests ran')") if number == 1 \
                     else "AssertionError: reported behavior"
            return TestExecution("target", Outcome.FAILED, 1, stderr=stderr)
        run = run_baseline_with_callbacks(ISSUE, "Generate.", "Revise.", schema,
                                          CONFIG, LIMITS, send_request=send,
                                          execute_target=execute, validation_profile="v2")
        self.assertEqual(run.status, "accepted_on_buggy_revision")
        self.assertEqual(run.usage.calls, 2)
        self.assertEqual(sent[1]["untrusted_revision_context"]["feedback"]["target"]
                         ["diagnosis"]["category"], "nested_no_tests_collected")
        self.assertTrue(accepted_run_to_issue_result(artifact(run)).generation_accepted)

    def test_v2_zero_collection_exhaustion_is_auditable(self):
        schema = json.loads((ROOT / "schemas/target_candidate.schema.json").read_text(encoding="utf-8"))
        run = run_baseline_with_callbacks(
            ISSUE, "Generate.", "Revise.", schema, CONFIG, LIMITS,
            send_request=lambda _: reply(target("test_case")),
            execute_target=lambda *_: TestExecution(
                "target", Outcome.FAILED, 1,
                stderr="CompletedProcess(returncode=5, stdout='no tests ran')"),
            validation_profile="v2")
        self.assertEqual(run.status, "revision_limit_reached")
        self.assertEqual(run.usage.calls, 4)
        self.assertFalse(rejected_run_to_issue_result(artifact(run)).generation_accepted)

        pair_schema = json.loads((ROOT / "schemas/pair_candidate.schema.json").read_text(encoding="utf-8"))
        pair_run = run_issue_with_callbacks(
            ISSUE, "Generate.", "Revise.", pair_schema, CONFIG, LIMITS,
            send_request=lambda _: reply(pair("assert x == 1")),
            execute_pair=lambda _, number: PairObservation(
                ISSUE.instance_id, number,
                TestExecution("target", Outcome.FAILED, 1,
                              stderr="CompletedProcess(returncode=5, stdout='no tests ran')"),
                TestExecution("control", Outcome.PASSED, 0)),
            validation_profile="v2")
        self.assertEqual(pair_run.status, "revision_limit_reached")
        self.assertEqual(pair_run.usage.calls, 4)
        self.assertFalse(rejected_run_to_issue_result(artifact(pair_run)).generation_accepted)

    def test_v1_still_accepts_zero_collection_signature(self):
        schema = json.loads((ROOT / "schemas/target_candidate.schema.json").read_text(encoding="utf-8"))
        run = run_baseline_with_callbacks(
            ISSUE, "Generate.", "Revise.", schema, CONFIG, LIMITS,
            send_request=lambda _: reply(target("test_case")),
            execute_target=lambda *_: TestExecution(
                "target", Outcome.FAILED, 1,
                stderr="CompletedProcess(returncode=5, stdout='no tests ran')"))
        self.assertEqual(run.status, "accepted_on_buggy_revision")
        self.assertEqual(run.usage.calls, 1)

    def test_v2_audit_rejects_incidental_failure_labeled_accepted(self):
        schema = json.loads((ROOT / "schemas/target_candidate.schema.json").read_text(encoding="utf-8"))
        run = run_baseline_with_callbacks(
            ISSUE, "Generate.", "Revise.", schema, CONFIG, LIMITS,
            send_request=lambda _: reply(target("test_case")),
            execute_target=lambda *_: TestExecution("target", Outcome.FAILED, 1),
            validation_profile="v2")
        corrupted = artifact(run)
        corrupted["attempts"][-1]["execution"]["runner_output_tail"] = (
            "CompletedProcess(returncode=5, stdout='\\nno tests ran in 0.00s\\n')")
        with self.assertRaisesRegex(ValueError, "conflict with acceptance"):
            accepted_run_to_issue_result(corrupted)

    def test_frozen_v1_default_remains_unchanged(self):
        pair_schema = json.loads((ROOT / "schemas/pair_candidate.schema.json").read_text(encoding="utf-8"))
        pair_run = run_issue_with_callbacks(
            ISSUE, "Generate.", "Revise.", pair_schema, CONFIG, LIMITS,
            send_request=lambda _: reply(pair("assert x == 2")),
            execute_pair=lambda _, number: PairObservation(
                ISSUE.instance_id, number,
                TestExecution("target", Outcome.FAILED, 1),
                TestExecution("control", Outcome.PASSED, 0)),
        )
        self.assertEqual(pair_run.status, "accepted_on_buggy_revision")
        self.assertEqual(pair_run.usage.calls, 1)

        target_schema = json.loads((ROOT / "schemas/target_candidate.schema.json").read_text(encoding="utf-8"))
        target_run = run_baseline_with_callbacks(
            ISSUE, "Generate.", "Revise.", target_schema, CONFIG, LIMITS,
            send_request=lambda _: reply(target("case")),
            execute_target=lambda _, number: TestExecution("target", Outcome.FAILED, 1),
        )
        self.assertEqual(target_run.status, "accepted_on_buggy_revision")
        self.assertEqual(target_run.usage.calls, 1)

    def test_pair_v2_revises_oracle_difference_before_execution(self):
        sent = []
        executed = []

        def send(payload):
            sent.append(json.loads(payload["input"]))
            return reply(pair("assert x == 2" if len(sent) == 1 else "assert x == 1"))

        def execute(candidate, number):
            executed.append(number)
            return PairObservation(ISSUE.instance_id, number,
                                   TestExecution("target", Outcome.FAILED, 1),
                                   TestExecution("control", Outcome.PASSED, 0))

        schema = json.loads((ROOT / "schemas/pair_candidate.schema.json").read_text(encoding="utf-8"))
        source_context = {"base_commit": ISSUE.base_commit, "files": []}
        run = run_issue_with_callbacks(ISSUE, "Generate.", "Revise.", schema,
                                       CONFIG, LIMITS, send_request=send,
                                       execute_pair=execute, validation_profile="v2",
                                       source_context=source_context)
        self.assertEqual(run.status, "accepted_on_buggy_revision")
        self.assertEqual(executed, [2])
        findings = sent[1]["untrusted_revision_context"]["feedback"]["findings"]
        self.assertIn("oracle_structure_differs", {item["code"] for item in findings})
        self.assertTrue(all(item["buggy_source_context"] == source_context for item in sent))
        record = accepted_run_to_issue_result(artifact(run))
        self.assertTrue(record.generation_accepted)

    def test_target_v2_revises_zero_collection_before_execution(self):
        sent = []
        executed = []

        def send(payload):
            sent.append(json.loads(payload["input"]))
            return reply(target("case" if len(sent) == 1 else "test_case"))

        def execute(source, number):
            executed.append(number)
            return TestExecution("target", Outcome.FAILED, 1)

        schema = json.loads((ROOT / "schemas/target_candidate.schema.json").read_text(encoding="utf-8"))
        source_context = {"base_commit": ISSUE.base_commit, "files": []}
        run = run_baseline_with_callbacks(ISSUE, "Generate.", "Revise.", schema,
                                          CONFIG, LIMITS, send_request=send,
                                          execute_target=execute, validation_profile="v2",
                                          source_context=source_context)
        self.assertEqual(run.status, "accepted_on_buggy_revision")
        self.assertEqual(executed, [2])
        findings = sent[1]["untrusted_revision_context"]["feedback"]["findings"]
        self.assertIn("inner_pytest_no_test_function", {item["code"] for item in findings})
        self.assertTrue(all(item["buggy_source_context"] == source_context for item in sent))
        record = accepted_run_to_issue_result(artifact(run))
        self.assertTrue(record.generation_accepted)

    def test_v2_rejection_after_four_structural_failures_is_auditable(self):
        schema = json.loads((ROOT / "schemas/target_candidate.schema.json").read_text(encoding="utf-8"))
        run = run_baseline_with_callbacks(ISSUE, "Generate.", "Revise.", schema,
                                          CONFIG, LIMITS, send_request=lambda _: reply(target("case")),
                                          execute_target=lambda *_: self.fail("must not execute"),
                                          validation_profile="v2")
        self.assertEqual(run.status, "revision_limit_reached")
        record = rejected_run_to_issue_result(artifact(run))
        self.assertFalse(record.generation_accepted)

    def test_unknown_profile_is_rejected(self):
        schema = json.loads((ROOT / "schemas/target_candidate.schema.json").read_text(encoding="utf-8"))
        with self.assertRaisesRegex(ValueError, "unknown validation profile"):
            run_baseline_with_callbacks(ISSUE, "Generate.", "Revise.", schema,
                                        CONFIG, LIMITS, send_request=lambda _: self.fail("must not send"),
                                        execute_target=lambda *_: self.fail("must not execute"),
                                        validation_profile="other")


if __name__ == "__main__":
    unittest.main()
