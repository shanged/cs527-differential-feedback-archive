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
from differential_feedback.quality_policy import validate_pair_v3, validate_pair_v4
from differential_feedback.run_records import accepted_run_to_issue_result
from differential_feedback.workflow import run_issue_with_callbacks


ROOT = Path(__file__).resolve().parents[1]
ISSUE = PublicIssueContext("org__repo-1", "org/repo", "a" * 40, "Bug report")
CONFIG = OneShotConfig("gpt-5.6-luna", 20_000, 4_000, 0.025, 0.25, 1.20)
LIMITS = BudgetLimits(4, 60_000, 16_000, 0.05)


def changed_expectation():
    source = ("def test_scope():\n"
              "    scope = '{scope}'\n"
              "    output = invoke(scope)\n"
              "    expected = '{expected}'\n"
              "    assert expected in output\n")
    return {"target_test": source.format(scope="session", expected="fixture [session scope]"),
            "control_test": source.format(scope="function", expected="fixture"),
            "intended_delta": "The fixture scope changes.",
            "expected_buggy_behavior": {"target": "fails", "control": "passes"}}


def valid_pair():
    source = ("def test_scope():\n"
              "    scope = '{scope}'\n"
              "    output = invoke(scope)\n"
              "    assert 'scope displayed' in output\n")
    return {"target_test": source.format(scope="session"),
            "control_test": source.format(scope="function"),
            "intended_delta": "Only the fixture scope changes.",
            "expected_buggy_behavior": {"target": "fails", "control": "passes"}}


def response(candidate):
    return {"id": "mock", "model": CONFIG.model, "status": "completed",
            "service_tier": "default", "usage": {"input_tokens": 100, "output_tokens": 200},
            "output": [{"type": "message", "content": [{"type": "output_text",
                        "text": json.dumps(candidate)}]}]}


class V4PolicyTests(unittest.TestCase):
    def test_v4_cli_live_path_with_mocked_provider_and_executor(self):
        import differential_feedback.cli as cli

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
                name = f"{kind}_issue_only_v4.txt"
                shutil.copyfile(ROOT / "prompts" / name, project / "prompts" / name)
            shutil.copyfile(ROOT / "schemas/pair_candidate.schema.json",
                            project / "schemas/pair_candidate.schema.json")
            metadata = (workspace / "research/issue2test/issue_to_test_generation/results"
                        / "swt_lite_instances.json")
            metadata.parent.mkdir(parents=True)
            approved = json.loads((project / "config/approved_issues.json").read_text())
            binding = next(row for row in approved["issues"] if row["instance_id"] == issue_id)
            metadata.write_text(json.dumps([{"instance_id": issue_id,
                                             "repo": binding["repo"],
                                             "base_commit": binding["base_commit"],
                                             "problem_statement": "A public issue"}]), encoding="utf-8")
            observed = PairObservation(issue_id, 1,
                                       TestExecution("target", Outcome.FAILED, 1),
                                       TestExecution("control", Outcome.PASSED, 0))
            context = {"base_commit": binding["base_commit"], "files": []}
            argv = ["diff-feedback", "run-one-v4", issue_id, "--send",
                    "--execute-generated", "--confirm-provider-limit"]
            with patch.object(cli, "__file__", str(project / "src/differential_feedback/cli.py")), \
                 patch.object(sys, "argv", argv), \
                 patch.dict(os.environ, {"OPENAI_API_KEY": "test-only-key"}), \
                 patch.object(cli, "retrieve_buggy_source_context", return_value=context), \
                 patch.object(cli, "inspect_local_image", return_value={"ok": True}), \
                 patch.object(cli, "run_member_in_container",
                              return_value=TestExecution("target", Outcome.PASSED, 0)), \
                 patch.object(cli, "run_pair_in_container", return_value=observed) as execute, \
                 patch.object(cli, "post_once", return_value=response(valid_pair())) as send, \
                 io.StringIO() as output, redirect_stdout(output):
                cli.main()
                result = json.loads(output.getvalue())
            saved = Path(result["artifact"])
            self.assertIn("-run-v4-", saved.name)
            self.assertEqual(send.call_count, 1)
            self.assertEqual(execute.call_args.kwargs["evidence_profile"], "v2")
            self.assertTrue(accepted_run_to_issue_result(
                json.loads(saved.read_text())).generation_accepted)

    def test_v4_rejects_v3_oracle_evasion(self):
        candidate = parse_candidate_object(changed_expectation())
        self.assertTrue(validate_pair_v3(candidate).valid)
        checked = validate_pair_v4(candidate)
        self.assertFalse(checked.valid)
        self.assertIn("oracle_expected_literal_changed",
                      {finding.code for finding in checked.findings})

    def test_v4_revises_before_execution_and_saved_audit_rechecks_history(self):
        schema = json.loads((ROOT / "schemas/pair_candidate.schema.json").read_text())
        sends = []
        executed = []

        def send(_):
            sends.append(1)
            return response(changed_expectation() if len(sends) == 1 else valid_pair())

        def execute(_, number):
            executed.append(number)
            return PairObservation(ISSUE.instance_id, number,
                                   TestExecution("target", Outcome.FAILED, 1),
                                   TestExecution("control", Outcome.PASSED, 0))

        run = run_issue_with_callbacks(
            ISSUE, "Generate.", "Revise.", schema, CONFIG, LIMITS,
            send_request=send, execute_pair=execute, validation_profile="v4")
        self.assertEqual(run.status, "accepted_on_buggy_revision")
        self.assertEqual(executed, [2])
        record = json.loads(json.dumps(run.to_dict(), default=lambda value: value.value))
        record["validation_profile"] = "v4"
        self.assertTrue(accepted_run_to_issue_result(record).generation_accepted)
        record["attempts"][0]["analysis"]["error"] = None
        with self.assertRaisesRegex(ValueError, "v4 structural rejection"):
            accepted_run_to_issue_result(record)

    def test_saved_v3_acceptance_cannot_be_relabelled_v4(self):
        schema = json.loads((ROOT / "schemas/pair_candidate.schema.json").read_text())
        run = run_issue_with_callbacks(
            ISSUE, "Generate.", "Revise.", schema, CONFIG, LIMITS,
            send_request=lambda _: response(changed_expectation()),
            execute_pair=lambda _, number: PairObservation(
                ISSUE.instance_id, number, TestExecution("target", Outcome.FAILED, 1),
                TestExecution("control", Outcome.PASSED, 0)),
            validation_profile="v3")
        self.assertEqual(run.status, "accepted_on_buggy_revision")
        record = json.loads(json.dumps(run.to_dict(), default=lambda value: value.value))
        self.assertTrue(accepted_run_to_issue_result(
            record | {"validation_profile": "v3"}).generation_accepted)
        with self.assertRaisesRegex(ValueError, "v4 structural rejection"):
            accepted_run_to_issue_result(record | {"validation_profile": "v4"})


if __name__ == "__main__":
    unittest.main()
