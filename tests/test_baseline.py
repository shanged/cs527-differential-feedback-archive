from __future__ import annotations

import json
import io
from pathlib import Path
import sys
import os
import tempfile
import hashlib
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch

from differential_feedback.baseline import run_baseline_with_callbacks
from differential_feedback.budget import BudgetLimits
from differential_feedback.candidate import parse_target_candidate_object, validate_target_candidate
from differential_feedback.dataset import PublicIssueContext
from differential_feedback.models import Outcome, TestExecution
from differential_feedback.openai_generation import OneShotConfig, prepare_request


ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "schemas" / "target_candidate.schema.json").read_text(encoding="utf-8"))
INITIAL = (ROOT / "prompts" / "target_generation_issue_only_v1.txt").read_text(encoding="utf-8")
REVISION = (ROOT / "prompts" / "target_revision_issue_only_v1.txt").read_text(encoding="utf-8")
ISSUE = PublicIssueContext("pytest-dev__pytest-7432", "pytest-dev/pytest", "a" * 40,
                           "Report of an incorrect skip location")
CONFIG = OneShotConfig("test-model", 60_000, 4_000, 0.025, 0.25, 1.20)
LIMITS = BudgetLimits(4, 60_000, 16_000, 0.05)


def response(source: str, number: int) -> dict:
    candidate = {"target_test": source, "expected_buggy_behavior": "Fails for the reported issue"}
    return {
        "id": f"resp_{number}", "model": CONFIG.model, "status": "completed",
        "usage": {"input_tokens": 100, "output_tokens": 200},
        "output": [{"type": "message", "content": [{"type": "output_text", "text": json.dumps(candidate)}]}],
    }


class BaselineTests(unittest.TestCase):
    def test_request_uses_single_target_schema_and_public_fields(self):
        payload, preview = prepare_request(ISSUE, INITIAL, SCHEMA, CONFIG, format_name="target_candidate")
        self.assertEqual(payload["text"]["format"]["name"], "target_candidate")
        self.assertNotIn("control_test", json.dumps(payload))
        self.assertEqual(preview["model"], CONFIG.model)

    def test_target_validation_rejects_missing_oracle_and_unsupported_fixture(self):
        valid = parse_target_candidate_object({
            "target_test": "def test_case(tmp_path):\n    assert tmp_path.exists()\n",
            "expected_buggy_behavior": "fails",
        })
        self.assertTrue(validate_target_candidate(valid).valid)
        invalid = parse_target_candidate_object({
            "target_test": "def test_case(pytester):\n    pass\n",
            "expected_buggy_behavior": "fails",
        })
        codes = {finding.code for finding in validate_target_candidate(invalid).findings}
        self.assertEqual(codes, {"target_unsupported_fixture", "target_missing_oracle"})

    def test_revises_using_target_result_only_then_accepts(self):
        requests = []
        executions = []

        def send(payload):
            requests.append(payload)
            return response("def test_case():\n    assert False\n", len(requests))

        def execute(source, number):
            executions.append(number)
            outcome = Outcome.PASSED if number == 1 else Outcome.FAILED
            return TestExecution("target", outcome, 0 if outcome is Outcome.PASSED else 1)

        run = run_baseline_with_callbacks(ISSUE, INITIAL, REVISION, SCHEMA, CONFIG, LIMITS,
                                          send_request=send, execute_target=execute)
        self.assertEqual(run.status, "accepted_on_buggy_revision")
        self.assertEqual(run.configuration, "baseline")
        self.assertEqual((run.usage.calls, executions), (2, [1, 2]))
        self.assertEqual(requests[1]["text"]["format"]["name"], "target_candidate")
        self.assertNotIn("control", requests[1]["input"])
        self.assertNotIn("fixed", requests[1]["input"])

    def test_static_failure_revises_without_execution_and_cap_stops(self):
        calls = []
        def send(payload):
            calls.append(payload)
            return response("def test_case():\n    pass\n", len(calls))
        run = run_baseline_with_callbacks(ISSUE, INITIAL, REVISION, SCHEMA, CONFIG, LIMITS,
                                          send_request=send,
                                          execute_target=lambda *_: self.fail("invalid test was executed"))
        self.assertEqual(run.status, "revision_limit_reached")
        self.assertEqual((run.usage.calls, len(calls)), (4, 4))

    def test_infrastructure_error_stops_without_retry(self):
        calls = []
        def send(payload):
            calls.append(payload)
            return response("def test_case():\n    assert False\n", len(calls))
        run = run_baseline_with_callbacks(ISSUE, INITIAL, REVISION, SCHEMA, CONFIG, LIMITS,
                                          send_request=send,
                                          execute_target=lambda *_: TestExecution("target", Outcome.ERROR, -1))
        self.assertEqual(run.status, "infrastructure_stop")
        self.assertEqual(len(calls), 1)

    def test_inconsistent_failure_result_cannot_be_accepted(self):
        run = run_baseline_with_callbacks(
            ISSUE, INITIAL, REVISION, SCHEMA, CONFIG, LIMITS,
            send_request=lambda _: response("def test_case():\n    assert False\n", 1),
            execute_target=lambda *_: TestExecution("target", Outcome.FAILED, 0),
        )
        self.assertEqual(run.status, "infrastructure_stop")

    def test_budget_blocks_request_before_send(self):
        run = run_baseline_with_callbacks(ISSUE, INITIAL, REVISION, SCHEMA, CONFIG,
                                          BudgetLimits(0, 60_000, 16_000, 0.05),
                                          send_request=lambda _: self.fail("budget was ignored"),
                                          execute_target=lambda *_: self.fail("budget was ignored"))
        self.assertEqual(run.status, "budget_exhausted_before_request")

    def test_cli_preview_is_single_target_and_sends_nothing(self):
        from differential_feedback.cli import main
        argv = ["diff-feedback", "baseline-one", ISSUE.instance_id]
        with patch.object(sys, "argv", argv), \
             patch("differential_feedback.cli.post_once") as send, \
             patch("differential_feedback.cli.inspect_local_image") as inspect:
            with io.StringIO() as output, redirect_stdout(output):
                main()
                preview = json.loads(output.getvalue())
            self.assertEqual(preview["configuration"], "baseline")
            self.assertFalse(preview["will_send"])
            self.assertEqual(preview["first_request"]["max_output_tokens"], 4000)
            send.assert_not_called()
            inspect.assert_not_called()
        with patch.object(sys, "argv", argv + ["--send"]), \
             patch("differential_feedback.cli.post_once") as send:
            with io.StringIO() as errors, redirect_stderr(errors):
                with self.assertRaises(SystemExit):
                    main()
            send.assert_not_called()

    def test_cli_live_wiring_is_gated_and_freezes_mocked_result(self):
        import differential_feedback.cli as cli
        candidate = {"target_test": "def test_case():\n    assert False\n",
                     "expected_buggy_behavior": "fails"}
        fake = {"id": "resp_baseline", "model": cli.FIRST_RUN_MODEL, "status": "completed",
                "service_tier": "default", "usage": {"input_tokens": 100, "output_tokens": 200},
                "output": [{"type": "message", "content": [
                    {"type": "output_text", "text": json.dumps(candidate)}]}]}
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as temp_dir:
            workspace = Path(temp_dir)
            project = workspace / "differential-feedback"
            for folder in ("prompts", "schemas", "config"):
                (project / folder).mkdir(parents=True)
            for name in ("target_generation_issue_only_v1.txt", "target_revision_issue_only_v1.txt"):
                (project / "prompts" / name).write_text("Generate a standalone target.", encoding="utf-8")
            (project / "schemas" / "target_candidate.schema.json").write_text(json.dumps(SCHEMA), encoding="utf-8")
            (project / "config" / "approved_issues.json").write_text(json.dumps({
                "version": 1, "issues": [{"instance_id": cli.PILOT_INSTANCE_ID,
                                           "repo": "pytest-dev/pytest", "base_commit": cli.PILOT_BASE_COMMIT,
                                           "image_id": cli.PILOT_IMAGE_ID, "runner": "pytest_standalone_v1"}],
            }), encoding="utf-8")
            metadata = workspace / "research" / "issue2test" / "issue_to_test_generation" / "results" / "swt_lite_instances.json"
            metadata.parent.mkdir(parents=True)
            metadata.write_text(json.dumps([{"instance_id": cli.PILOT_INSTANCE_ID,
                                             "repo": "pytest-dev/pytest", "base_commit": cli.PILOT_BASE_COMMIT,
                                             "problem_statement": "Public bug", "patch": "SECRET_GOLD"}]), encoding="utf-8")
            argv = ["diff-feedback", "baseline-one", cli.PILOT_INSTANCE_ID,
                    "--send", "--execute-generated", "--confirm-provider-limit"]
            with patch.object(cli, "__file__", str(project / "src" / "differential_feedback" / "cli.py")), \
                 patch.object(sys, "argv", argv), patch.dict(os.environ, {"OPENAI_API_KEY": "test-only-key"}), \
                 patch.object(cli, "inspect_local_image", return_value={"ok": True}), \
                 patch.object(cli, "run_member_in_container", side_effect=[
                     TestExecution("target", Outcome.PASSED, 0), TestExecution("target", Outcome.FAILED, 1),
                 ]) as execute, \
                 patch.object(cli, "post_once", return_value=fake) as send:
                with io.StringIO() as output, redirect_stdout(output):
                    cli.main()
                    result = json.loads(output.getvalue())
            self.assertEqual(result["status"], "accepted_on_buggy_revision")
            self.assertEqual((send.call_count, execute.call_count), (1, 2))
            self.assertNotIn("SECRET_GOLD", json.dumps(send.call_args.args[0]))
            artifact = Path(result["artifact"])
            self.assertEqual(json.loads(artifact.read_text(encoding="utf-8"))["configuration"], "baseline")
            self.assertEqual(artifact.with_suffix(".sha256").read_text().strip(),
                             hashlib.sha256(artifact.read_bytes()).hexdigest())


if __name__ == "__main__":
    unittest.main()
