import io
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch

from differential_feedback.metrics import summarize_experiment
from differential_feedback.models import Outcome, TestExecution
from differential_feedback.run_records import accepted_run_to_issue_result, rejected_run_to_issue_result
from differential_feedback.spend_ledger import SpendLedger
from differential_feedback.approved_issues import ApprovedIssue
from differential_feedback.fixed_verification import freeze_accepted_target, load_fixed_patch


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PAIR = json.loads((PROJECT_ROOT / "examples" / "pytest_7432_initial_pair.json").read_text(encoding="utf-8"))


def accepted_run():
    return {
        "instance_id": "pytest-dev__pytest-7432",
        "status": "accepted_on_buggy_revision",
        "attempts": [{
            "number": 1,
            "request_sha256": "a" * 64,
            "analysis": {
                "response_id": "resp_test", "served_model": "gpt-5.6-luna",
                "status": "completed", "candidate": PAIR,
                "usage": {"input_tokens": 100, "output_tokens": 200},
            },
            "observation": {
                "instance_id": "pytest-dev__pytest-7432", "iteration": 1,
                "target": {"name": "target", "outcome": "failed", "exit_code": 1,
                           "duration_seconds": 2.0},
                "control": {"name": "control", "outcome": "passed", "exit_code": 0,
                            "duration_seconds": 1.0},
            },
            "decision": "accept_pair",
        }],
        "usage": {"calls": 1, "input_tokens": 100, "output_tokens": 200,
                  "cost_usd": 0.000265},
    }


def accepted_baseline_run():
    return {
        "instance_id": "pytest-dev__pytest-7432", "configuration": "baseline",
        "status": "accepted_on_buggy_revision",
        "base_commit": "e6e300e729dd33956e5448d8be9a0b1540b4e53a",
        "image_id": "sha256:8c3e3a3b9bc22d51c79424211e1e4e659d753b2f5eb6e434abf1a334dd7ef252",
        "attempts": [{
            "number": 1, "request_sha256": "b" * 64,
            "analysis": {"response_id": "resp_baseline", "served_model": "gpt-5.6-luna",
                         "status": "completed", "error": None,
                         "candidate": {"target_test": "def test_case():\n    assert False\n",
                                       "expected_buggy_behavior": "fails"},
                         "usage": {"input_tokens": 100, "output_tokens": 200}},
            "execution": {"name": "target", "outcome": "failed", "exit_code": 1,
                          "duration_seconds": 2.0},
        }],
        "usage": {"calls": 1, "input_tokens": 100, "output_tokens": 200, "cost_usd": 0.000265},
    }


class RunRecordTests(unittest.TestCase):
    def test_nested_trace_audit_accepts_bounded_events_only(self):
        from differential_feedback.run_records import _audited_execution

        execution = {"name": "target", "outcome": "failed", "exit_code": 1,
                     "duration_seconds": 0.2,
                     "nested_pytest_runs": [{"returncode": 5,
                                              "output_tail": "no tests ran"}]}
        self.assertEqual(_audited_execution(execution, "target")
                         .nested_pytest_runs[0]["returncode"], 5)
        counted = dict(execution, nested_pytest_runs=[{"returncode": 5,
                                                       "output_tail": "no tests ran",
                                                       "reported_collected_count": 0}])
        self.assertEqual(_audited_execution(counted, "target")
                         .nested_pytest_runs[0]["reported_collected_count"], 0)
        for invalid_count in (True, -1, 1_000_000, "0"):
            bad = dict(execution, nested_pytest_runs=[{"returncode": 5,
                                                       "output_tail": "no tests ran",
                                                       "reported_collected_count": invalid_count}])
            with self.assertRaises(ValueError):
                _audited_execution(bad, "target")
        for invalid in ("5", True, None):
            bad = dict(execution, nested_pytest_runs=[{"returncode": invalid,
                                                       "output_tail": "no tests ran"}])
            with self.assertRaises(ValueError):
                _audited_execution(bad, "target")

    def test_finalize_one_routes_accepted_and_rejected_without_api(self):
        import differential_feedback.cli as cli

        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            project = Path(folder) / "differential-feedback"
            generation = project / "runs" / "generation"
            generation.mkdir(parents=True)
            artifact = generation / "run.json"
            artifact.write_text(json.dumps(accepted_run()), encoding="utf-8")
            with patch.object(cli, "__file__", str(project / "src/differential_feedback/cli.py")), \
                 patch.object(cli, "_fixed_one_impl", return_value={"will_execute": False,
                                                                      "api_requests_sent": 0}) as fixed, \
                 patch.object(cli, "_record_run_impl", return_value={"generation_accepted": False,
                                                                       "api_requests_sent": 0}) as record, \
                 patch.object(cli, "post_once") as send:
                with patch.object(sys, "argv", ["diff-feedback", "finalize-one", str(artifact)]), \
                     io.StringIO() as output, redirect_stdout(output):
                    cli.main()
                    preview = json.loads(output.getvalue())
                self.assertEqual(preview["finalization_route"], "fixed_check")
                self.assertFalse(fixed.call_args.args[2])
                record.assert_not_called()
                with patch.object(sys, "argv", ["diff-feedback", "finalize-one", str(artifact),
                                               "--execute-generated"]), \
                     io.StringIO() as output, redirect_stdout(output):
                    cli.main()
                self.assertTrue(fixed.call_args.args[2])
                rejected = accepted_run()
                rejected["status"] = "revision_limit_reached"
                artifact.write_text(json.dumps(rejected), encoding="utf-8")
                with patch.object(sys, "argv", ["diff-feedback", "finalize-one", str(artifact)]), \
                     io.StringIO() as output, redirect_stdout(output):
                    cli.main()
                    result = json.loads(output.getvalue())
                self.assertEqual(result["finalization_route"], "rejected_record")
                self.assertEqual(record.call_count, 1)
                self.assertEqual(fixed.call_count, 2)
                send.assert_not_called()

    def test_fixed_result_inconclusive_is_not_success(self):
        import differential_feedback.cli as cli
        import differential_feedback.fixed_verification as fixed

        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            project = Path(folder) / "differential-feedback"
            generation = project / "runs" / "generation"
            generation.mkdir(parents=True)
            artifact = generation / "accepted.json"
            artifact.write_text(json.dumps(accepted_run()), encoding="utf-8")
            ledger = SpendLedger(generation / "ledger.jsonl")
            request_id = ledger.reserve("pytest-dev__pytest-7432", "a" * 64, 0.005)
            ledger.settle(request_id, 0.000265, "resp_test")
            with patch.object(fixed, "PILOT_RUN_SHA256_ALLOWLIST",
                              frozenset({hashlib.sha256(artifact.read_bytes()).hexdigest()})), \
                 patch.object(cli, "__file__", str(project / "src/differential_feedback/cli.py")), \
                 patch.object(cli, "load_approved_issue", return_value=ApprovedIssue(
                     cli.PILOT_INSTANCE_ID, "pytest-dev/pytest", cli.PILOT_BASE_COMMIT,
                     cli.PILOT_IMAGE_ID, "pytest_standalone_v1")), \
                 patch.object(cli, "load_fixed_patch", return_value="trusted gold patch"), \
                 patch.object(cli, "inspect_local_image", return_value={"ok": True}), \
                 patch.object(cli, "run_fixed_target_in_container",
                              return_value=TestExecution("target", Outcome.TIMEOUT, -1)), \
                 patch.object(sys, "argv", ["diff-feedback", "finalize-one", str(artifact),
                                            "--execute-generated"]), \
                 io.StringIO() as output, redirect_stdout(output):
                cli.main()
                result = json.loads(output.getvalue())
            self.assertEqual(result["fixed_verification_status"], "inconclusive")
            self.assertFalse(result["fail_pass_success"])
            recorded = json.loads(Path(result["result_artifact"]).read_text(encoding="utf-8"))
            self.assertEqual(recorded["fixed_outcome"], "timeout")

    def test_rejected_baseline_remains_in_issue_denominator(self):
        import copy

        run = accepted_baseline_run()
        run["status"] = "revision_limit_reached"
        run["attempts"] = []
        for number in range(1, 5):
            attempt = copy.deepcopy(accepted_baseline_run()["attempts"][0])
            attempt["number"] = number
            attempt["request_sha256"] = str(number) * 64
            attempt["analysis"]["response_id"] = f"resp_{number}"
            attempt["execution"].update(outcome="passed", exit_code=0)
            run["attempts"].append(attempt)
        run["usage"] = {"calls": 4, "input_tokens": 400,
                        "output_tokens": 800, "cost_usd": 0.00106}
        result = rejected_run_to_issue_result(run)
        self.assertFalse(result.generation_accepted)
        self.assertEqual(result.buggy_outcome, Outcome.PASSED)
        self.assertEqual(summarize_experiment([result])["baseline"]["fail_pass_rate"], 0)
        for mutation in (
            lambda data: data["attempts"][-1]["execution"].update(outcome="failed", exit_code=1),
            lambda data: data["attempts"][-1]["analysis"].update(error="candidate failed local static validation"),
            lambda data: data["usage"].update(calls=3),
            lambda data: data["attempts"][1].update(number=7),
        ):
            bad = copy.deepcopy(run)
            mutation(bad)
            with self.assertRaises(ValueError):
                rejected_run_to_issue_result(bad)

    def test_rejected_run_cli_records_settled_failure_without_api(self):
        import differential_feedback.cli as cli

        run = accepted_baseline_run()
        run["status"] = "revision_limit_reached"
        run["attempts"] = [run["attempts"][0].copy() for _ in range(4)]
        for number, attempt in enumerate(run["attempts"], 1):
            attempt["number"] = number
            attempt["request_sha256"] = str(number) * 64
            attempt["analysis"] = dict(attempt["analysis"], response_id=f"resp_{number}")
            attempt["execution"] = dict(attempt["execution"], outcome="passed", exit_code=0)
        run["usage"] = {"calls": 4, "input_tokens": 400,
                        "output_tokens": 800, "cost_usd": 0.00106}
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            project = Path(folder) / "differential-feedback"
            generation = project / "runs" / "generation"
            generation.mkdir(parents=True)
            artifact = generation / "rejected.json"
            artifact.write_text(json.dumps(run), encoding="utf-8")
            ledger = SpendLedger(generation / "ledger.jsonl")
            for attempt in run["attempts"]:
                request_id = ledger.reserve(run["instance_id"], attempt["request_sha256"], 0.005)
                ledger.settle(request_id, 0.000265, attempt["analysis"]["response_id"])
            with patch.object(cli, "__file__", str(project / "src" / "differential_feedback" / "cli.py")), \
                 patch.object(sys, "argv", ["diff-feedback", "record-run", str(artifact)]), \
                 patch.object(cli, "post_once") as send, \
                 patch.object(cli, "run_pair_in_container") as execute, \
                 io.StringIO() as output, redirect_stdout(output):
                cli.main()
                reported = json.loads(output.getvalue())
            send.assert_not_called()
            execute.assert_not_called()
            self.assertFalse(reported["generation_accepted"])
            recorded = json.loads(Path(reported["record_artifact"]).read_text(encoding="utf-8"))
            self.assertEqual(recorded["run_status"], "revision_limit_reached")
            self.assertEqual(recorded["estimated_cost_usd"], 0.00106)

    def test_rejected_pair_decision_is_recomputed_from_both_executions(self):
        import copy

        run = accepted_run()
        run["status"] = "infrastructure_stop"
        run["attempts"][0]["observation"]["control"].update(outcome="error", exit_code=2)
        run["attempts"][0]["decision"] = "repair_execution_or_environment"
        result = rejected_run_to_issue_result(run)
        self.assertEqual(result.configuration, "differential")
        self.assertFalse(result.generation_accepted)
        self.assertEqual(result.buggy_outcome, Outcome.FAILED)
        for mutation in (
            lambda data: data["attempts"][0].update(decision="accept_pair"),
            lambda data: data["attempts"][0]["observation"]["control"].update(outcome="passed", exit_code=0),
            lambda data: data.update(status="revision_limit_reached"),
        ):
            bad = copy.deepcopy(run)
            mutation(bad)
            with self.assertRaises(ValueError):
                rejected_run_to_issue_result(bad)

    def test_baseline_record_requires_conclusive_buggy_failure_and_valid_usage(self):
        run = accepted_baseline_run()
        result = accepted_run_to_issue_result(run)
        self.assertEqual(result.configuration, "baseline")
        self.assertIsNone(result.fixed_outcome)
        self.assertFalse(result.fail_pass_success)
        for mutation in (
            lambda data: data["attempts"][0]["execution"].update(exit_code=0),
            lambda data: data["attempts"][0]["execution"].update(outcome="passed"),
            lambda data: data["usage"].update(cost_usd=0.01),
            lambda data: data["attempts"][0]["analysis"].update(candidate={"target_test": "def test_case():\n    pass\n", "expected_buggy_behavior": "fails"}),
        ):
            import copy
            bad = copy.deepcopy(run)
            mutation(bad)
            with self.assertRaises(ValueError):
                accepted_run_to_issue_result(bad)

    def test_baseline_fixed_cli_audits_then_runs_only_frozen_target(self):
        import differential_feedback.cli as cli
        import differential_feedback.fixed_verification as fixed

        run = accepted_baseline_run()
        patch_text = "diff --git a/src/_pytest/skipping.py b/src/_pytest/skipping.py\n"
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            workspace = Path(folder)
            project = workspace / "differential-feedback"
            generation = project / "runs" / "generation"
            generation.mkdir(parents=True)
            (project / "config").mkdir()
            (project / "config" / "approved_issues.json").write_text(json.dumps({
                "version": 1, "issues": [{"instance_id": run["instance_id"], "repo": "pytest-dev/pytest",
                                           "base_commit": run["base_commit"], "image_id": run["image_id"],
                                           "runner": "pytest_standalone_v1"}],
            }), encoding="utf-8")
            metadata = workspace / "research" / "issue2test" / "issue_to_test_generation" / "results" / "swt_lite_instances.json"
            metadata.parent.mkdir(parents=True)
            metadata.write_text(json.dumps([{"instance_id": run["instance_id"], "repo": "pytest-dev/pytest",
                                             "base_commit": run["base_commit"], "patch": patch_text,
                                             "test_patch": "SECRET_GOLD_TEST"}]), encoding="utf-8")
            artifact = generation / "baseline.json"
            artifact.write_text(json.dumps(run), encoding="utf-8")
            ledger = SpendLedger(generation / "ledger.jsonl")
            request_id = ledger.reserve(run["instance_id"], "b" * 64, 0.005)
            ledger.settle(request_id, 0.000265, "resp_baseline")
            argv = ["diff-feedback", "fixed-one", str(artifact), "--execute-generated"]
            with patch.object(cli, "__file__", str(project / "src" / "differential_feedback" / "cli.py")), \
                 patch.dict(fixed.FIXED_PATCH_SHA256, {run["instance_id"]: hashlib.sha256(patch_text.encode()).hexdigest()}), \
                 patch.object(cli, "inspect_local_image", return_value={"ok": True}), \
                 patch.object(cli, "run_fixed_target_in_container",
                              return_value=TestExecution("target", Outcome.PASSED, 0)) as execute, \
                 patch.object(cli, "post_once") as send, patch.object(sys, "argv", argv):
                with io.StringIO() as errors, redirect_stderr(errors), self.assertRaises(SystemExit):
                    cli.main()
                execute.assert_not_called()
                artifact.with_suffix(".sha256").write_text("0" * 64 + "\n", encoding="ascii")
                with io.StringIO() as errors, redirect_stderr(errors), self.assertRaises(SystemExit):
                    cli.main()
                execute.assert_not_called()
                artifact.with_suffix(".sha256").write_text(hashlib.sha256(artifact.read_bytes()).hexdigest() + "\n", encoding="ascii")
                with io.StringIO() as output, redirect_stdout(output):
                    cli.main()
                    result = json.loads(output.getvalue())
                self.assertTrue(result["fail_pass_success"])
                self.assertEqual(execute.call_args.args[1], run["attempts"][0]["analysis"]["candidate"]["target_test"])
                self.assertEqual(execute.call_args.args[3], patch_text)
                self.assertEqual(json.loads(Path(result["result_artifact"]).read_text())["configuration"], "baseline")
                send.assert_not_called()

    def test_second_issue_fixed_cli_requires_frozen_digest_and_uses_its_patch(self):
        import differential_feedback.cli as cli
        import differential_feedback.fixed_verification as fixed

        second_id = "pytest-dev__pytest-7373"
        second_commit = "7b77fc086aab8b3a8ebc890200371884555eea1e"
        second_image = "sha256:0e5b13193f2da19007126d1828b7da0de608aea304caaee24c5014276451a8e0"
        gold_patch = "diff --git a/src/_pytest/skipping.py b/src/_pytest/skipping.py\n"
        run = accepted_run()
        run["instance_id"] = second_id
        run["base_commit"] = second_commit
        run["image_id"] = second_image
        run["attempts"][0]["observation"]["instance_id"] = second_id
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            workspace = Path(folder)
            project = workspace / "differential-feedback"
            generation = project / "runs" / "generation"
            generation.mkdir(parents=True)
            config_dir = project / "config"
            config_dir.mkdir()
            (config_dir / "approved_issues.json").write_text(json.dumps({
                "version": 1, "issues": [{
                    "instance_id": second_id, "repo": "pytest-dev/pytest",
                    "base_commit": second_commit, "image_id": second_image,
                    "runner": "pytest_standalone_v1",
                }],
            }), encoding="utf-8")
            metadata = workspace / "research" / "issue2test" / "issue_to_test_generation" / "results" / "swt_lite_instances.json"
            metadata.parent.mkdir(parents=True)
            metadata.write_text(json.dumps([{
                "instance_id": second_id, "repo": "pytest-dev/pytest",
                "base_commit": second_commit, "patch": gold_patch,
                "test_patch": "NEVER_SEND_GOLD_TEST",
            }]), encoding="utf-8")
            run_path = generation / "accepted.json"
            run_path.write_text(json.dumps(run), encoding="utf-8")
            ledger = SpendLedger(generation / "ledger.jsonl")
            request_id = ledger.reserve(second_id, "a" * 64, 0.005)
            ledger.settle(request_id, 0.000265, "resp_test")
            argv = ["diff-feedback", "fixed-one", str(run_path), "--execute-generated"]
            with patch.object(cli, "__file__", str(project / "src" / "differential_feedback" / "cli.py")), \
                 patch.dict(fixed.FIXED_PATCH_SHA256, {second_id: hashlib.sha256(gold_patch.encode()).hexdigest()}), \
                 patch.object(cli, "post_once") as send, \
                 patch.object(cli, "inspect_local_image", return_value={"ok": True}), \
                 patch.object(cli, "run_fixed_target_in_container",
                              return_value=TestExecution("target", Outcome.PASSED, 0)) as execute, \
                 patch.object(sys, "argv", argv):
                with io.StringIO() as errors, redirect_stderr(errors), self.assertRaises(SystemExit):
                    cli.main()
                self.assertFalse(execute.called)
                run_path.with_suffix(".sha256").write_text("0" * 64 + "\n", encoding="ascii")
                with io.StringIO() as errors, redirect_stderr(errors), self.assertRaises(SystemExit):
                    cli.main()
                self.assertFalse(execute.called)
                run_path.with_suffix(".sha256").write_text(
                    hashlib.sha256(run_path.read_bytes()).hexdigest() + "\n", encoding="ascii")
                with io.StringIO() as output, redirect_stdout(output):
                    cli.main()
                    result = json.loads(output.getvalue())
                send.assert_not_called()
                self.assertEqual(result["fixed_outcome"], "passed")
                self.assertEqual(execute.call_count, 1)
                self.assertEqual(execute.call_args.args[0].image_id, second_image)
                self.assertEqual(execute.call_args.args[2], second_commit)
                self.assertEqual(execute.call_args.args[3], gold_patch)
                self.assertEqual(execute.call_args.args[4], hashlib.sha256(gold_patch.encode()).hexdigest())
                self.assertNotIn("NEVER_SEND_GOLD_TEST", json.dumps(result))
                run["image_id"] = "sha256:" + "c" * 64
                run_path.write_text(json.dumps(run), encoding="utf-8")
                run_path.with_suffix(".sha256").write_text(
                    hashlib.sha256(run_path.read_bytes()).hexdigest() + "\n", encoding="ascii")
                with io.StringIO() as errors, redirect_stderr(errors), self.assertRaises(SystemExit):
                    cli.main()
                self.assertEqual(execute.call_count, 1)

    def test_fixed_patch_loader_pins_issue_base_and_patch_without_gold_test(self):
        import differential_feedback.fixed_verification as fixed

        gold_patch = "diff --git a/a.py b/a.py\n"
        row = {
            "instance_id": fixed.PILOT_INSTANCE_ID, "repo": "pytest-dev/pytest",
            "base_commit": fixed.PILOT_BASE_COMMIT, "patch": gold_patch,
            "test_patch": "SECRET_GOLD_TEST",
        }
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            path = Path(folder) / "metadata.json"
            approved = ApprovedIssue(fixed.PILOT_INSTANCE_ID, "pytest-dev/pytest",
                                     fixed.PILOT_BASE_COMMIT,
                                     "sha256:8c3e3a3b9bc22d51c79424211e1e4e659d753b2f5eb6e434abf1a334dd7ef252",
                                     "pytest_standalone_v1")
            with patch.dict(fixed.FIXED_PATCH_SHA256, {
                fixed.PILOT_INSTANCE_ID: hashlib.sha256(gold_patch.encode()).hexdigest(),
            }):
                path.write_text(json.dumps([row]), encoding="utf-8")
                self.assertEqual(load_fixed_patch(path, approved), gold_patch)
                path.write_text(json.dumps([row | {"patch": gold_patch + "tampered"}]), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "differs"):
                    load_fixed_patch(path, approved)

    def test_frozen_target_requires_settled_run(self):
        import differential_feedback.fixed_verification as fixed

        source = json.dumps(accepted_run()).encode()
        second = accepted_run()
        second["attempts"][0]["request_sha256"] = "b" * 64
        second["attempts"][0]["analysis"]["response_id"] = "resp_second"
        second_source = json.dumps(second).encode()
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            ledger = SpendLedger(Path(folder) / "ledger.jsonl")
            with patch.object(fixed, "PILOT_RUN_SHA256_ALLOWLIST", frozenset({
                hashlib.sha256(source).hexdigest(), hashlib.sha256(second_source).hexdigest(),
            })):
                with self.assertRaisesRegex(ValueError, "settled"):
                    freeze_accepted_target(source, ledger)
                request_id = ledger.reserve("pytest-dev__pytest-7432", "a" * 64, 0.005)
                ledger.settle(request_id, 0.000265, "resp_test")
                frozen = freeze_accepted_target(source, ledger)
                self.assertEqual(frozen.source_run_sha256, hashlib.sha256(source).hexdigest())
                self.assertIn("def test_", frozen.target_source)

                tampered = accepted_run()
                tampered["attempts"][0]["analysis"]["candidate"] = {
                    **PAIR, "target_test": "def test_fake(): assert True",
                }
                with self.assertRaisesRegex(ValueError, "frozen accepted"):
                    freeze_accepted_target(json.dumps(tampered).encode(), ledger)

                with self.assertRaisesRegex(ValueError, "settled"):
                    freeze_accepted_target(second_source, ledger)
                request_id = ledger.reserve("pytest-dev__pytest-7432", "b" * 64, 0.005)
                ledger.settle(request_id, 0.000265, "resp_second")
                second_frozen = freeze_accepted_target(second_source, ledger)
                self.assertNotEqual(second_frozen.source_run_sha256, frozen.source_run_sha256)

    def test_fixed_cli_runs_only_frozen_target_and_records_result(self):
        import differential_feedback.cli as cli
        import differential_feedback.fixed_verification as fixed

        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            project = Path(folder) / "differential-feedback"
            generation = project / "runs" / "generation"
            generation.mkdir(parents=True)
            run_path = generation / "accepted.json"
            run_path.write_text(json.dumps(accepted_run()), encoding="utf-8")
            ledger = SpendLedger(generation / "ledger.jsonl")
            request_id = ledger.reserve("pytest-dev__pytest-7432", "a" * 64, 0.005)
            ledger.settle(request_id, 0.000265, "resp_test")
            argv = ["diff-feedback", "fixed-one", str(run_path), "--execute-generated"]
            with patch("differential_feedback.fixed_verification.PILOT_RUN_SHA256_ALLOWLIST",
                       frozenset({hashlib.sha256(run_path.read_bytes()).hexdigest()})), \
                 patch.object(cli, "__file__", str(project / "src" / "differential_feedback" / "cli.py")), \
                 patch.object(cli, "load_approved_issue", return_value=ApprovedIssue(
                     cli.PILOT_INSTANCE_ID, "pytest-dev/pytest", cli.PILOT_BASE_COMMIT,
                     cli.PILOT_IMAGE_ID, "pytest_standalone_v1")), \
                 patch.object(cli, "load_fixed_patch", return_value="trusted gold patch"), \
                 patch.object(cli, "inspect_local_image", return_value={"ok": True}), \
                 patch.object(cli, "run_fixed_target_in_container",
                              return_value=TestExecution("target", Outcome.PASSED, 0,
                                                         duration_seconds=1.0)) as execute, \
                 patch.object(cli, "post_once") as send, \
                 patch.object(sys, "argv", argv), io.StringIO() as output, redirect_stdout(output):
                cli.main()
                reported = json.loads(output.getvalue())
            send.assert_not_called()
            self.assertEqual(execute.call_count, 1)
            self.assertEqual(execute.call_args.args[1], PAIR["target_test"])
            self.assertTrue(reported["fail_pass_success"])
            record = json.loads(Path(reported["result_artifact"]).read_text(encoding="utf-8"))
            self.assertEqual(record["fixed_outcome"], "passed")
            self.assertEqual(record["fixed_verification_status"], "conclusive")
            self.assertEqual(record["fixed_patch_sha256"], fixed.PILOT_PATCH_SHA256)
            self.assertNotIn("trusted gold patch", json.dumps(record))

    def test_accepted_buggy_run_remains_fixed_pending_in_metrics(self):
        result = accepted_run_to_issue_result(accepted_run())
        self.assertEqual(result.buggy_outcome, Outcome.FAILED)
        self.assertIsNone(result.fixed_outcome)
        self.assertIsNone(result.control_applicable)
        self.assertFalse(result.fail_pass_success)
        self.assertEqual(result.runtime_seconds, 3.0)
        summary = summarize_experiment([result])["differential"]
        self.assertEqual(summary["accepted_awaiting_fixed_evaluation"], 1)
        self.assertEqual(summary["fail_pass_successes"], 0)
        self.assertIsNone(summary["fail_pass_rate"])
        self.assertEqual(summary["false_acceptances"], 0)

    def test_inconsistent_or_incomplete_run_is_rejected(self):
        for mutation in (
            lambda data: data.update(status="revision_limit_reached"),
            lambda data: data["attempts"][-1].update(decision="revise_trigger_or_oracle"),
            lambda data: data["attempts"][-1]["observation"]["control"].update(outcome="failed"),
            lambda data: data["attempts"][-1]["analysis"].update(candidate=None),
            lambda data: data["usage"].update(cost_usd=0.01),
            lambda data: data["attempts"][-1]["observation"].update(iteration=99),
        ):
            data = accepted_run()
            mutation(data)
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                accepted_run_to_issue_result(data)

    def test_cli_records_once_without_api_or_docker_and_does_not_overwrite(self):
        import differential_feedback.cli as cli

        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            project = Path(folder) / "differential-feedback"
            generation = project / "runs" / "generation"
            generation.mkdir(parents=True)
            run_path = generation / "accepted.json"
            run_path.write_text(json.dumps(accepted_run()), encoding="utf-8")
            ledger = SpendLedger(generation / "ledger.jsonl")
            request_id = ledger.reserve("pytest-dev__pytest-7432", "a" * 64, 0.005)
            ledger.settle(request_id, 0.000265, "resp_test")
            argv = ["diff-feedback", "record-run", str(run_path)]
            with patch.object(cli, "__file__", str(project / "src" / "differential_feedback" / "cli.py")), \
                 patch.object(sys, "argv", argv), \
                 patch.object(cli, "post_once") as send, \
                 patch.object(cli, "run_pair_in_container") as execute:
                with io.StringIO() as output, redirect_stdout(output):
                    cli.main()
                    first = json.loads(output.getvalue())
                with io.StringIO() as output, redirect_stdout(output):
                    cli.main()
                    second = json.loads(output.getvalue())
                send.assert_not_called()
                execute.assert_not_called()
            self.assertEqual(first, second)
            self.assertIsNone(first["fixed_outcome"])
            record_path = Path(first["record_artifact"])
            self.assertEqual(len(record_path.read_text(encoding="utf-8").splitlines()), 1)
            self.assertEqual(json.loads(record_path.read_text(encoding="utf-8"))["fixed_verification_status"], "not_run")
            with patch.object(cli, "__file__", str(project / "src" / "differential_feedback" / "cli.py")), \
                 patch.object(sys, "argv", ["diff-feedback", "record-run", str(project / "forged.json")]), \
                 patch.object(cli, "post_once") as send:
                (project / "forged.json").write_text(json.dumps(accepted_run()), encoding="utf-8")
                with io.StringIO() as errors, redirect_stderr(errors):
                    with self.assertRaises(SystemExit):
                        cli.main()
                send.assert_not_called()


if __name__ == "__main__":
    unittest.main()
