import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from differential_feedback.approved_issues import load_approved_issue
from differential_feedback.models import Outcome, PairObservation, TestExecution
from differential_feedback.openai_generation import FIRST_RUN_MODEL


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SECOND_ID = "pytest-dev__pytest-9001"
SECOND_COMMIT = "b" * 40
SECOND_IMAGE = "sha256:" + "c" * 64


def binding(instance_id=SECOND_ID, base_commit=SECOND_COMMIT, image_id=SECOND_IMAGE):
    return {
        "instance_id": instance_id, "repo": "pytest-dev/pytest",
        "base_commit": base_commit, "image_id": image_id,
        "runner": "pytest_standalone_v1",
    }


class ApprovedIssueTests(unittest.TestCase):
    def test_registry_accepts_another_exact_pytest_issue_and_rejects_unsafe_entries(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            path = Path(folder) / "approved.json"
            for rows, error in (
                ([binding(image_id="pytest:latest")], "invalid issue binding"),
                ([binding(), binding()], "duplicate issue ID"),
                ([binding() | {"repo": "other/repo"}], "invalid issue binding"),
                ([binding() | {"runner": "shell"}], "invalid issue binding"),
            ):
                path.write_text(json.dumps({"version": 1, "issues": rows}), encoding="utf-8")
                with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                    load_approved_issue(path, SECOND_ID)
            path.write_text(json.dumps({"version": 1, "issues": [binding()]}), encoding="utf-8")
            self.assertEqual(load_approved_issue(path, SECOND_ID).image_id, SECOND_IMAGE)
            with self.assertRaisesRegex(ValueError, "not approved"):
                load_approved_issue(path, "pytest-dev__pytest-9002")

    def test_second_issue_preview_and_smoke_failure_never_send(self):
        import differential_feedback.cli as cli

        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            workspace = Path(folder)
            project = workspace / "differential-feedback"
            (project / "config").mkdir(parents=True)
            (project / "config" / "approved_issues.json").write_text(
                json.dumps({"version": 1, "issues": [binding()]}), encoding="utf-8")
            (project / "prompts").mkdir()
            (project / "schemas").mkdir()
            for name in ("pair_generation_issue_only_v1.txt", "pair_revision_issue_only_v1.txt"):
                (project / "prompts" / name).write_text("Return one JSON pair.", encoding="utf-8")
            (project / "schemas" / "pair_candidate.schema.json").write_bytes(
                (PROJECT_ROOT / "schemas" / "pair_candidate.schema.json").read_bytes())
            metadata = workspace / "research" / "issue2test" / "issue_to_test_generation" / "results" / "swt_lite_instances.json"
            metadata.parent.mkdir(parents=True)
            metadata.write_text(json.dumps([{
                "instance_id": SECOND_ID, "repo": "pytest-dev/pytest",
                "base_commit": SECOND_COMMIT, "problem_statement": "A public issue",
                "patch": "SECRET_GOLD",
            }]), encoding="utf-8")
            argv = ["diff-feedback", "run-one", SECOND_ID]
            with patch.object(cli, "__file__", str(project / "src" / "differential_feedback" / "cli.py")), \
                 patch.object(sys, "argv", argv), \
                 patch.object(cli, "post_once") as send, \
                 patch.object(cli, "inspect_local_image") as inspect, \
                 io.StringIO() as output, redirect_stdout(output):
                cli.main()
                preview = json.loads(output.getvalue())
            self.assertEqual(preview["image_id"], SECOND_IMAGE)
            self.assertEqual(preview["runner"], "pytest_standalone_v1")
            send.assert_not_called()
            inspect.assert_not_called()

            with patch.object(cli, "__file__", str(project / "src" / "differential_feedback" / "cli.py")), \
                 patch.object(sys, "argv", ["diff-feedback", "verify-issue", SECOND_ID]), \
                 patch.object(cli, "inspect_local_image",
                              return_value={"ok": True, "size_bytes": 1234}) as inspect, \
                 patch.object(cli, "run_member_in_container",
                              return_value=TestExecution("target", Outcome.PASSED, 0)) as smoke, \
                 patch.object(cli, "post_once") as send, \
                 io.StringIO() as output, redirect_stdout(output):
                cli.main()
                verification = json.loads(output.getvalue())
            self.assertTrue(verification["ready_for_live_buggy_run"])
            self.assertEqual(verification["image_size_bytes"], 1234)
            self.assertEqual(verification["api_requests_sent"], 0)
            inspect.assert_called_once_with(SECOND_IMAGE)
            self.assertEqual(smoke.call_args.args[2], SECOND_COMMIT)
            send.assert_not_called()

            live = argv + ["--send", "--execute-generated", "--confirm-provider-limit"]
            with patch.object(cli, "__file__", str(project / "src" / "differential_feedback" / "cli.py")), \
                 patch.object(sys, "argv", live), \
                 patch.dict(os.environ, {"OPENAI_API_KEY": "test-only-key"}), \
                 patch.object(cli, "inspect_local_image", return_value={"ok": True}) as inspect, \
                 patch.object(cli, "run_member_in_container",
                              return_value=TestExecution("target", Outcome.ERROR, -1)) as smoke, \
                 patch.object(cli, "post_once") as send, \
                 io.StringIO() as errors, redirect_stderr(errors):
                with self.assertRaises(SystemExit):
                    cli.main()
                self.assertIn("smoke check failed", errors.getvalue())
            inspect.assert_called_once_with(SECOND_IMAGE)
            self.assertEqual(smoke.call_args.args[2], SECOND_COMMIT)
            send.assert_not_called()

            candidate = json.loads((PROJECT_ROOT / "examples" / "pytest_7432_initial_pair.json").read_text(encoding="utf-8"))
            fake_response = {
                "id": "resp_second_issue", "model": FIRST_RUN_MODEL, "status": "completed",
                "service_tier": "default",
                "usage": {"input_tokens": 100, "output_tokens": 200},
                "output": [{"type": "message", "content": [
                    {"type": "output_text", "text": json.dumps(candidate)},
                ]}],
            }
            observation = PairObservation(
                SECOND_ID, 1,
                TestExecution("target", Outcome.FAILED, 1),
                TestExecution("control", Outcome.PASSED, 0),
            )
            with patch.object(cli, "__file__", str(project / "src" / "differential_feedback" / "cli.py")), \
                 patch.object(sys, "argv", live), \
                 patch.dict(os.environ, {"OPENAI_API_KEY": "test-only-key"}), \
                 patch.object(cli, "inspect_local_image", return_value={"ok": True}), \
                 patch.object(cli, "run_member_in_container",
                              return_value=TestExecution("target", Outcome.PASSED, 0)), \
                 patch.object(cli, "run_pair_in_container", return_value=observation) as execute, \
                 patch.object(cli, "post_once", return_value=fake_response) as send, \
                 io.StringIO() as output, redirect_stdout(output):
                cli.main()
                completed = json.loads(output.getvalue())
            self.assertEqual(completed["status"], "accepted_on_buggy_revision")
            self.assertEqual(send.call_count, 1)
            self.assertEqual(execute.call_args.args[0].image_id, SECOND_IMAGE)
            self.assertEqual(execute.call_args.args[-1], SECOND_COMMIT)
            self.assertNotIn("SECRET_GOLD", json.dumps(send.call_args.args[0]))

            metadata.write_text(json.dumps([{
                "instance_id": SECOND_ID, "repo": "pytest-dev/pytest",
                "base_commit": "d" * 40, "problem_statement": "A public issue",
            }]), encoding="utf-8")
            with patch.object(cli, "__file__", str(project / "src" / "differential_feedback" / "cli.py")), \
                 patch.object(sys, "argv", live), \
                 patch.object(cli, "post_once") as send, \
                 io.StringIO() as errors, redirect_stderr(errors):
                with self.assertRaises(SystemExit):
                    cli.main()
                self.assertIn("metadata differs", errors.getvalue())
            send.assert_not_called()


if __name__ == "__main__":
    unittest.main()
