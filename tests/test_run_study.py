import io
from hashlib import sha256
import json
import subprocess
from pathlib import Path
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
from types import SimpleNamespace


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import run_study  # noqa: E402
from differential_feedback.spend_ledger import SpendLedger  # noqa: E402


class RunStudyTests(unittest.TestCase):
    def test_v5_batch_checks_inputs_then_generates_and_finalizes_once(self, profile="v5"):
        issue_id = "pytest-dev__pytest-7432"
        selected = (issue_id, "differential")
        state = {selected: "generation"}
        prepared = {"plan_sha256": "a" * 64}
        plan = {"study_id": "repair", "validation_profile": profile, "instance_ids": [issue_id]}

        def stages(*_):
            return prepared, dict(state)

        def command(argv, *, key=None):
            if argv[2] == f"run-one-{profile}":
                self.assertEqual(key, "test-only-key")
                state[selected] = "finalize-one"
            elif argv[2] == "finalize-one":
                self.assertIsNone(key)
                state.clear()

        with tempfile.TemporaryDirectory(dir=run_study.ROOT / "tests") as folder:
            root = Path(folder)
            (root / "runs/generation").mkdir(parents=True)
            with patch.object(run_study, "ROOT", root), \
                 patch.object(run_study, "_stages", side_effect=stages), \
                 patch.object(run_study, "validate_v4_input_bundle") as inputs, \
                 patch.object(run_study, "_bind_live_plan", return_value=0), \
                 patch.object(run_study, "_check_unattributed_requests"), \
                 patch.object(run_study, "_first_run", return_value=Path("saved-v5.json")), \
                 patch.object(run_study, "_private_key", return_value="test-only-key"), \
                 patch.object(run_study, "_command", side_effect=command) as sent, \
                 io.StringIO() as output, redirect_stdout(output):
                run_study._run_live(Path("repair.plan.json"), plan, [selected], prepared, dict(state))
            inputs.assert_called_once_with(root, plan, check_current=True)
            self.assertEqual([call.args[0][2] for call in sent.call_args_list],
                             [f"run-one-{profile}", "finalize-one"])
            self.assertFalse(state)

    def test_completed_four_issue_batch_collects_only_offline_outputs(self):
        plan = run_study.ROOT / "config/studies/v2_four_issue.plan.json"
        with patch.object(sys, "argv", ["run_study.py", str(plan), "--collect"]), \
             patch.object(run_study, "_command") as command, \
             patch.object(run_study, "_private_key") as private_key, \
             io.StringIO() as output, redirect_stdout(output):
            self.assertEqual(run_study.main(), 0)
            preview = json.JSONDecoder().raw_decode(output.getvalue())[0]
        self.assertEqual(len(preview["arms"]), 8)
        self.assertTrue(all(row["stage"] == "complete" for row in preview["arms"]))
        self.assertEqual(command.call_count, 4)
        self.assertTrue(all(call.args[0][0] != "-m" or
                            call.args[0][2] not in {"run-one-v2", "baseline-one-v2"}
                            for call in command.call_args_list))
        private_key.assert_not_called()

    def test_preview_never_loads_key_or_runs_commands(self):
        plan = run_study.ROOT / "config/studies/v2_four_issue.plan.json"
        with patch.object(sys, "argv", ["run_study.py", str(plan)]), \
             patch.object(run_study, "_command") as command, \
             patch.object(run_study, "_private_key") as private_key, \
             io.StringIO() as output, redirect_stdout(output):
            self.assertEqual(run_study.main(), 0)
            self.assertEqual(json.loads(output.getvalue())["api_requests_sent"], 0)
        command.assert_not_called()
        private_key.assert_not_called()

    def test_missing_arm_generates_once_then_finalizes_before_collecting(self):
        source_plan = run_study.ROOT / "config/studies/v2_four_issue.plan.json"
        temporary = tempfile.TemporaryDirectory(dir=run_study.ROOT / "tests")
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        (root / "runs").mkdir()
        plan = root / "config/studies/v2_four_issue.plan.json"
        plan.parent.mkdir(parents=True)
        plan.write_bytes(source_plan.read_bytes())
        selected = ("pytest-dev__pytest-7432", "baseline")
        state = {selected: "generation"}
        digest = sha256(plan.read_bytes()).hexdigest()
        def stages(_plan, _expected_hash=None):
            return {"ready": not state, "plan_sha256": digest}, dict(state)
        def command(argv, *, key=None):
            if argv[2] == "baseline-one-v2":
                self.assertEqual(key, "test-private-key")
                state[selected] = "finalize-one"
            elif argv[2] == "finalize-one":
                self.assertIsNone(key)
                state.clear()
        with patch.object(run_study, "ROOT", root), \
             patch.object(sys, "argv", ["run_study.py", str(plan), "--live",
                                        "--provider-limit-confirmed"]), \
             patch.object(run_study, "_stages", side_effect=stages), \
             patch.object(run_study, "_command", side_effect=command) as sent, \
             patch.object(run_study, "_first_run", return_value=Path("saved.json")), \
             patch.object(run_study, "_bind_live_plan", return_value=27), \
             patch.object(run_study, "_check_unattributed_requests"), \
             patch.object(run_study, "_private_key", return_value="test-private-key") as key, \
             io.StringIO() as output, redirect_stdout(output):
            self.assertEqual(run_study.main(), 0)
        key.assert_called_once()
        self.assertEqual(sent.call_count, 6)
        self.assertEqual(sent.call_args_list[0].args[0][2], "baseline-one-v2")
        self.assertEqual(sent.call_args_list[1].args[0][2], "finalize-one")

    def test_first_run_selection_is_deterministic(self):
        with tempfile.TemporaryDirectory(dir=run_study.ROOT / "tests") as folder:
            root = Path(folder)
            directory = root / "runs/generation"
            directory.mkdir(parents=True)
            first = directory / "pytest-dev__pytest-7432-run-v2-20260101T000000Z-11111111.json"
            later = directory / "pytest-dev__pytest-7432-run-v2-20260102T000000Z-22222222.json"
            first.write_text("{}", encoding="utf-8")
            later.write_text("{}", encoding="utf-8")
            with patch.object(run_study, "ROOT", root):
                self.assertEqual(run_study._first_run("pytest-dev__pytest-7432",
                                                      "differential"), first)

    def test_saved_pending_result_still_needs_fixed_check(self):
        with tempfile.TemporaryDirectory(dir=run_study.ROOT / "tests") as folder:
            root = Path(folder)
            result = root / "runs/results/pending.jsonl"
            result.parent.mkdir(parents=True)
            result.write_text(json.dumps({"generation_accepted": True,
                                          "fixed_verification_status": "not_run"}) + "\n",
                              encoding="utf-8")
            prepared = {"ready": True, "missing": [], "plan_sha256": "abc",
                        "selections": [{"instance_id": "pytest-dev__pytest-7432",
                                        "baseline": {"result_artifact":
                                                     "runs/results/pending.jsonl"}}]}
            with patch.object(run_study, "ROOT", root), \
                 patch.object(run_study, "prepare_study_manifest", return_value=prepared):
                status, missing = run_study._stages(root / "plan.json")
            self.assertFalse(status["ready"])
            self.assertEqual(missing[("pytest-dev__pytest-7432", "baseline")],
                             "finalize-one")

    def test_live_batch_binding_rejects_unbound_partial_study(self):
        with tempfile.TemporaryDirectory(dir=run_study.ROOT / "tests") as folder:
            root = Path(folder)
            generation = root / "runs/generation"
            generation.mkdir(parents=True)
            ledger = SpendLedger(generation / "ledger.jsonl")
            plan = {"study_id": "new_study"}
            pairs = [("pytest-dev__pytest-9000", "baseline"),
                     ("pytest-dev__pytest-9000", "differential")]
            with patch.object(run_study, "ROOT", root):
                with self.assertRaisesRegex(ValueError, "unbound partial"):
                    run_study._bind_live_plan(plan, "a" * 64, pairs,
                                              {pairs[0]: "complete", pairs[1]: "generation"},
                                              ledger)
                self.assertEqual(run_study._bind_live_plan(
                    plan, "a" * 64, pairs, dict.fromkeys(pairs, "generation"), ledger), 0)
                self.assertEqual(run_study._bind_live_plan(
                    plan, "a" * 64, pairs, {pairs[1]: "generation"}, ledger), 0)
                with self.assertRaisesRegex(ValueError, "binding differs"):
                    run_study._bind_live_plan(plan, "b" * 64, pairs,
                                              {pairs[1]: "generation"}, ledger)

    def test_unattributed_paid_request_blocks_automatic_retry(self):
        with tempfile.TemporaryDirectory(dir=run_study.ROOT / "tests") as folder:
            root = Path(folder)
            generation = root / "runs/generation"
            generation.mkdir(parents=True)
            ledger = SpendLedger(generation / "ledger.jsonl")
            issue = "pytest-dev__pytest-9000"
            request_hash = "a" * 64
            request_id = ledger.reserve(issue, request_hash, 0.001)
            ledger.settle(request_id, 0.001, "resp-test")
            with patch.object(run_study, "ROOT", root):
                with self.assertRaisesRegex(RuntimeError, "lacks a saved generation"):
                    run_study._check_unattributed_requests([issue], 0)
                path = generation / f"{issue}-baseline-v2-20260101T000000Z-11111111.json"
                path.write_text(json.dumps({"instance_id": issue,
                                            "validation_profile": "v2",
                                            "attempts": [{"request_sha256": request_hash,
                                                          "analysis": {"response_id": "resp-test"}}]}),
                                encoding="utf-8")
                run_study._check_unattributed_requests([issue], 0)

    def test_second_batch_cannot_take_live_lock(self):
        with tempfile.TemporaryDirectory(dir=run_study.ROOT / "tests") as folder:
            root = Path(folder)
            (root / "runs/generation").mkdir(parents=True)
            with patch.object(run_study, "ROOT", root):
                with run_study._batch_lock():
                    with self.assertRaisesRegex(RuntimeError, "another batch lock"):
                        with run_study._batch_lock():
                            pass
                self.assertFalse((root / "runs/generation/batch.lock").exists())

    def test_preflight_checks_each_issue_and_worst_case_budget_offline(self):
        plan = {"study_id": "prospective", "validation_profile": "v2", "instance_ids": [
            "pytest-dev__pytest-7432", "pytest-dev__pytest-7373"]}
        missing = {(issue, arm): "generation" for issue in plan["instance_ids"]
                   for arm in ("baseline", "differential")}
        def checked(argv):
            if argv[0] == "verify-issue":
                return {"ready_for_live_buggy_run": True, "api_requests_sent": 0}
            return {"will_send": False, "validation_profile": "v2",
                    "instance_id": argv[1], "api_requests_sent": 0}
        with tempfile.TemporaryDirectory(dir=run_study.ROOT / "tests") as folder:
            root = Path(folder)
            (root / "runs/generation").mkdir(parents=True)
            with patch.object(run_study, "ROOT", root), \
                 patch.object(run_study, "_offline_json_command", side_effect=checked) as command:
                report = run_study._preflight(plan, missing)
        self.assertEqual(command.call_count, 4)
        self.assertEqual(report["missing_generation_arms"], 4)
        self.assertEqual(report["local_budget"]["worst_case_calls"], 16)
        self.assertTrue(report["local_budget"]["can_cover_worst_case"])
        self.assertTrue(report["ready_for_live"])
        self.assertEqual(report["api_requests_sent"], 0)

    def test_v3_preflight_uses_v3_preview_command(self):
        plan = {"study_id": "future", "validation_profile": "v3",
                "instance_ids": ["pytest-dev__pytest-7432"]}
        def checked(argv):
            if argv[0] == "verify-issue":
                return {"ready_for_live_buggy_run": True, "api_requests_sent": 0}
            return {"will_send": False, "validation_profile": "v3",
                    "instance_id": argv[1], "api_requests_sent": 0}
        with tempfile.TemporaryDirectory(dir=run_study.ROOT / "tests") as folder:
            root = Path(folder)
            (root / "runs/generation").mkdir(parents=True)
            with patch.object(run_study, "ROOT", root), \
                 patch.object(run_study, "_offline_json_command", side_effect=checked) as command:
                report = run_study._preflight(plan, {(plan["instance_ids"][0], "baseline"):
                                                      "generation"})
        self.assertEqual(command.call_args_list[1].args[0][0], "run-one-v3")
        self.assertTrue(report["ready_for_live"])

    def test_preflight_child_cannot_receive_existing_api_key(self):
        with patch.dict(run_study.os.environ, {"OPENAI_API_KEY": "fake-secret"}), \
             patch.object(run_study.subprocess, "run",
                          return_value=subprocess.CompletedProcess([], 0,
                                                                    '{"api_requests_sent": 0}', "")) as run:
            run_study._offline_json_command(["verify-issue", "pytest-dev__pytest-7432"])
        self.assertNotIn("OPENAI_API_KEY", run.call_args.kwargs["env"])
        with patch.object(run_study.subprocess, "run",
                          return_value=subprocess.CompletedProcess([], 0,
                                                                    '{"will_send": false}', "")):
            self.assertFalse(run_study._offline_json_command(
                ["run-one-v2", "pytest-dev__pytest-7432"])["will_send"])

    def test_paid_batch_child_receives_owner_marker_in_environment_only(self):
        with patch.object(run_study.subprocess, "run",
                          return_value=subprocess.CompletedProcess([], 0)) as run:
            run_study._command(["-m", "differential_feedback.cli", "run-one-v2",
                                "pytest-dev__pytest-7432"], key="fake-secret")
        self.assertEqual(run.call_args.kwargs["env"]["DIFF_FEEDBACK_BATCH_PID"],
                         str(run_study.os.getpid()))
        self.assertNotIn("fake-secret", " ".join(run.call_args.args[0]))

    def test_live_batch_stops_before_paid_call_without_worst_case_budget(self):
        issue = "pytest-dev__pytest-9000"
        ledger = SimpleNamespace(max_calls=40, max_cost_usd=1.0,
                                 state=lambda: SimpleNamespace(calls=39,
                                                               cost_usd=0.1,
                                                               pending_id=None))
        with patch.object(run_study, "SpendLedger", return_value=ledger), \
             patch.object(run_study, "_command") as command:
            with self.assertRaisesRegex(ValueError, "worst-case"):
                run_study._run_live(Path("unused"),
                                    {"study_id": "prospective", "instance_ids": [issue]},
                                    [(issue, "baseline")], {"plan_sha256": "a" * 64},
                                    {(issue, "baseline"): "generation"})
        command.assert_not_called()

    def test_unready_preflight_has_nonzero_exit_status(self):
        plan = run_study.ROOT / "config/studies/v2_four_issue.plan.json"
        with patch.object(sys, "argv", ["run_study.py", str(plan), "--preflight"]), \
             patch.object(run_study, "_preflight",
                          return_value={"ready_for_live": False,
                                        "api_requests_sent": 0}), \
             io.StringIO() as output, redirect_stdout(output):
            self.assertEqual(run_study.main(), 1)


if __name__ == "__main__":
    unittest.main()
