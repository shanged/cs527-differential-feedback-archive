import json
import io
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from differential_feedback.budget import BudgetLimits
from differential_feedback.candidate import parse_candidate_object
from differential_feedback.dataset import PublicIssueContext
from differential_feedback.models import Outcome, PairObservation, TestExecution
from differential_feedback.openai_generation import OneShotConfig
from differential_feedback.quality_policy import validate_pair_v2, validate_pair_v3
from differential_feedback.run_records import accepted_run_to_issue_result
from differential_feedback.workflow import run_issue_with_callbacks


ROOT = Path(__file__).resolve().parents[1]
ISSUE = PublicIssueContext("org__repo-1", "org/repo", "a" * 40, "A reported bug")
CONFIG = OneShotConfig("gpt-5.6-luna", 20_000, 4_000, 0.025, 0.25, 1.20)
LIMITS = BudgetLimits(4, 60_000, 16_000, 0.05)


def candidate(scope):
    source = ("def test_scope(tmp_path):\n"
              "    file = tmp_path / 'test_inner.py'\n"
              "    file.write_text('{scope}')\n"
              "    source = file.read_text()\n"
              "    assert ('session' in source) == ('session' in output)\n")
    return {"target_test": source.format(scope="session"),
            "control_test": source.format(scope=scope),
            "intended_delta": "The fixture scope changes.",
            "expected_buggy_behavior": {"target": "fails", "control": "passes"}}


def response(value):
    return {"id": "resp_mock", "model": CONFIG.model, "status": "completed",
            "service_tier": "default", "usage": {"input_tokens": 100, "output_tokens": 200},
            "output": [{"type": "message", "content": [{"type": "output_text",
                        "text": json.dumps(value)}]}]}


class V3PolicyTests(unittest.TestCase):
    def test_v3_cli_live_path_with_mocked_provider_and_executor(self):
        import differential_feedback.cli as cli

        pair = json.loads((ROOT / "examples/pytest_7432_initial_pair.json").read_text(encoding="utf-8"))
        self.assertTrue(validate_pair_v3(parse_candidate_object(pair)).valid)
        issue_id = "pytest-dev__pytest-7432"
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            workspace = Path(folder)
            project = workspace / "differential-feedback"
            (project / "config").mkdir(parents=True)
            (project / "prompts").mkdir()
            (project / "schemas").mkdir()
            shutil.copyfile(ROOT / "config/approved_issues.json",
                            project / "config/approved_issues.json")
            for kind in ("pair_generation", "pair_revision"):
                name = f"{kind}_issue_only_v3.txt"
                shutil.copyfile(ROOT / "prompts" / name, project / "prompts" / name)
            shutil.copyfile(ROOT / "schemas/pair_candidate.schema.json",
                            project / "schemas/pair_candidate.schema.json")
            metadata = (workspace / "research/issue2test/issue_to_test_generation/results"
                        / "swt_lite_instances.json")
            metadata.parent.mkdir(parents=True)
            approved = json.loads((project / "config/approved_issues.json").read_text())
            binding = next(item for item in approved["issues"] if item["instance_id"] == issue_id)
            metadata.write_text(json.dumps([{"instance_id": issue_id,
                                             "repo": binding["repo"],
                                             "base_commit": binding["base_commit"],
                                             "problem_statement": "A public issue"}]), encoding="utf-8")
            observed = PairObservation(issue_id, 1,
                                       TestExecution("target", Outcome.FAILED, 1),
                                       TestExecution("control", Outcome.PASSED, 0))
            context = {"base_commit": binding["base_commit"], "files": []}
            argv = ["diff-feedback", "run-one-v3",
                    "https://github.com/pytest-dev/pytest/issues/7432", "--send",
                    "--execute-generated", "--confirm-provider-limit"]
            with patch.object(cli, "__file__", str(project / "src/differential_feedback/cli.py")), \
                 patch.object(sys, "argv", argv), \
                 patch.dict(os.environ, {"OPENAI_API_KEY": "test-only-key"}), \
                 patch.object(cli, "retrieve_buggy_source_context", return_value=context), \
                 patch.object(cli, "inspect_local_image", return_value={"ok": True}), \
                 patch.object(cli, "run_member_in_container",
                              return_value=TestExecution("target", Outcome.PASSED, 0)), \
                 patch.object(cli, "run_pair_in_container", return_value=observed) as execute, \
                 patch.object(cli, "post_once", return_value=response(pair)) as send, \
                 io.StringIO() as output, redirect_stdout(output):
                cli.main()
                result = json.loads(output.getvalue())
            saved = Path(result["artifact"])
            self.assertIn("-run-v3-", saved.name)
            self.assertFalse((saved.parent / "batch.lock").exists())
            self.assertEqual(send.call_count, 1)
            self.assertEqual(execute.call_args.kwargs["evidence_profile"], "v2")
            self.assertTrue(accepted_run_to_issue_result(json.loads(saved.read_text())).generation_accepted)

    def test_v3_rejects_source_dependent_oracle_while_v2_remains_frozen(self):
        parsed = parse_candidate_object(candidate("function"))
        self.assertTrue(validate_pair_v2(parsed).valid)
        self.assertFalse(validate_pair_v3(parsed).valid)
        self.assertIn("source_dependent_oracle_changed",
                      {item.code for item in validate_pair_v3(parsed).findings})

    def test_v3_requests_revision_before_executing_invalid_pair(self):
        schema = json.loads((ROOT / "schemas/pair_candidate.schema.json").read_text(encoding="utf-8"))
        sent = []
        executed = []
        safe = candidate("function")
        safe["target_test"] = "def test_scope():\n    input_value = 1\n    assert operation(input_value) == 0\n"
        safe["control_test"] = "def test_scope():\n    input_value = 2\n    assert operation(input_value) == 0\n"
        def send(_):
            sent.append(1)
            return response(candidate("function") if len(sent) == 1 else safe)
        def execute(_, number):
            executed.append(number)
            return PairObservation(ISSUE.instance_id, number,
                                   TestExecution("target", Outcome.FAILED, 1),
                                   TestExecution("control", Outcome.PASSED, 0))
        run = run_issue_with_callbacks(
            ISSUE, "Generate.", "Revise.", schema, CONFIG, LIMITS,
            send_request=send, execute_pair=execute, validation_profile="v3")
        self.assertEqual(run.status, "accepted_on_buggy_revision")
        self.assertEqual(executed, [2])
        self.assertIn("source_dependent_oracle_changed",
                      {item["code"] for item in run.attempts[0].analysis["validation"]["findings"]})
        record = json.loads(json.dumps(run.to_dict(), default=lambda value: value.value))
        self.assertTrue(accepted_run_to_issue_result(record | {"validation_profile": "v3"}).generation_accepted)
        record["attempts"][0]["analysis"]["error"] = None
        with self.assertRaisesRegex(ValueError, "v3 structural rejection"):
            accepted_run_to_issue_result(record | {"validation_profile": "v3"})

    def test_v3_audits_revisable_execution_before_final_acceptance(self):
        schema = json.loads((ROOT / "schemas/pair_candidate.schema.json").read_text(encoding="utf-8"))
        safe = {"target_test": "def test_case():\n    x = 1\n    assert f(x) == 0\n",
                "control_test": "def test_case():\n    x = 2\n    assert f(x) == 0\n",
                "intended_delta": "Only the input changes.",
                "expected_buggy_behavior": {"target": "fails", "control": "passes"}}
        def execute(_, number):
            return PairObservation(ISSUE.instance_id, number,
                                   TestExecution("target", Outcome.PASSED if number == 1
                                                 else Outcome.FAILED, 0 if number == 1 else 1),
                                   TestExecution("control", Outcome.PASSED, 0))
        run = run_issue_with_callbacks(
            ISSUE, "Generate.", "Revise.", schema, CONFIG, LIMITS,
            send_request=lambda _: response(safe), execute_pair=execute,
            validation_profile="v3")
        self.assertEqual(run.status, "accepted_on_buggy_revision")
        record = json.loads(json.dumps(run.to_dict(), default=lambda value: value.value))
        self.assertTrue(accepted_run_to_issue_result(record | {"validation_profile": "v3"}).generation_accepted)
        record["attempts"][0]["decision"] = "accept_pair"
        with self.assertRaisesRegex(ValueError, "v3 attempt decision"):
            accepted_run_to_issue_result(record | {"validation_profile": "v3"})

    def test_saved_v2_acceptance_cannot_be_relabelled_as_v3(self):
        schema = json.loads((ROOT / "schemas/pair_candidate.schema.json").read_text(encoding="utf-8"))
        run = run_issue_with_callbacks(
            ISSUE, "Generate.", "Revise.", schema, CONFIG, LIMITS,
            send_request=lambda _: response(candidate("function")),
            execute_pair=lambda _, number: PairObservation(
                ISSUE.instance_id, number, TestExecution("target", Outcome.FAILED, 1),
                TestExecution("control", Outcome.PASSED, 0)),
            validation_profile="v2")
        self.assertEqual(run.status, "accepted_on_buggy_revision")
        record = json.loads(json.dumps(run.to_dict(), default=lambda value: value.value))
        self.assertTrue(accepted_run_to_issue_result(record | {"validation_profile": "v2"}).generation_accepted)
        with self.assertRaisesRegex(ValueError, "v3 structural rejection"):
            accepted_run_to_issue_result(record | {"validation_profile": "v3"})


if __name__ == "__main__":
    unittest.main()
