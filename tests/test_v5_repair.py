"""Offline v5 recovery, transport evidence, and historical-protocol regressions."""

from copy import deepcopy
from contextlib import redirect_stdout
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from differential_feedback.baseline import run_baseline_with_callbacks
from differential_feedback.bounded_process import BoundedResult
from differential_feedback.budget import BudgetLimits
from differential_feedback.container_executor import _BOOTSTRAP, _REPAIR_PLUGIN, run_member_in_container
from differential_feedback.container_plan import ContainerPlan
from differential_feedback.container_transport import ContainerTransportResult
from differential_feedback.dataset import PublicIssueContext
from differential_feedback.models import Decision, Outcome, PairObservation, TestExecution
from differential_feedback.openai_generation import OneShotConfig
from differential_feedback.run_records import accepted_run_to_issue_result, rejected_run_to_issue_result
from differential_feedback.runtime_diagnosis import candidate_error_diagnosis, evaluate_pair_v5
from differential_feedback.workflow import run_issue_with_callbacks


ROOT = Path(__file__).resolve().parents[1]
ISSUE = PublicIssueContext("org__repo-1", "org/repo", "a" * 40, "Boundary input is mishandled")
CONFIG = OneShotConfig("gpt-5.6-luna", 20_000, 4_000, .025, .25, 1.20)
LIMITS = BudgetLimits(4, 60_000, 16_000, .05)
IMAGE = "sha256:" + "a" * 64
SOURCE = "def test_boundary():\n    value = f({})\n    assert value == 1\n"
PAIR = {"target_test": SOURCE.format(0), "control_test": SOURCE.format(1),
        "intended_delta": "Only the input changes.",
        "expected_buggy_behavior": {"target": "fails", "control": "passes"}}
ERROR_XML = ('<testsuite tests="1" failures="0" errors="1" skipped="0">'
             '<testcase name="test_boundary"><error message="fixture missing">'
             'fixture missing</error></testcase></testsuite>')


def execution(name="target", outcome=Outcome.ERROR, code=1, phase="setup"):
    return TestExecution(name, outcome, code, stderr="fixture missing",
                         duration_seconds=.1, error_phase=phase)


def response(arm, *, profile=None):
    candidate = PAIR if arm == "differential" else {
        "target_test": PAIR["target_test"], "expected_buggy_behavior": "fails"}
    if profile in {"v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} and arm == "differential":
        candidate = {key: value for key, value in candidate.items() if key != "control_test"}
        candidate["control_edit"] = {"before": "f(0)", "after": "f(1)"}
    if profile in {"v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} and arm == "differential":
        candidate["target_test"] = candidate["target_test"].replace("    value = f(0)", "    trigger = 0\n    value = f(trigger)")
        candidate["control_edit"] = {"binding": "trigger", "literal_type": "int", "value": "1"}
    return {"id": "mock", "model": CONFIG.model, "status": "completed",
            "service_tier": "default", "usage": {"input_tokens": 100, "output_tokens": 200},
            "output": [{"type": "message", "content": [{"type": "output_text",
                       "text": json.dumps(candidate)}]}]}


def run(arm, *, recover=True, profile="v5", limits=LIMITS, bad=None):
    sender = Mock(return_value=response(arm))

    def target(number):
        if recover and number > 1:
            return execution(outcome=Outcome.FAILED, phase="unknown")
        return bad or execution()

    if arm == "baseline":
        result = run_baseline_with_callbacks(
            ISSUE, "Generate.", "Revise.",
            json.loads((ROOT / "schemas/target_candidate.schema.json").read_text()),
            CONFIG, limits, send_request=sender, execute_target=lambda _, n: target(n),
            validation_profile=profile)
    else:
        result = run_issue_with_callbacks(
            ISSUE, "Generate.", "Revise.",
            json.loads((ROOT / "schemas/pair_candidate.schema.json").read_text()),
            CONFIG, limits, send_request=sender,
            execute_pair=lambda _, n: PairObservation(
                ISSUE.instance_id, n, target(n),
                execution("control", Outcome.PASSED, 0, "unknown")),
            validation_profile=profile)
    record = json.loads(json.dumps(result.to_dict(), default=lambda v: v.value))
    record["validation_profile"] = profile
    return result, record, sender


class V5RepairTests(unittest.TestCase):
    def test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self, profile="v5"):
        import differential_feedback.cli as cli

        for arm in ("baseline", "differential"):
            with self.subTest(arm=arm), tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
                workspace = Path(folder)
                project = workspace / "differential-feedback"
                for directory in ("config", "prompts", "schemas"):
                    (project / directory).mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / "config/approved_issues.json", project / "config/approved_issues.json")
                prefix = "target" if arm == "baseline" else "pair"
                for phase in ("generation", "revision"):
                    name = f"{prefix}_{phase}_issue_only_{profile}.txt"
                    shutil.copyfile(ROOT / "prompts" / name, project / "prompts" / name)
                schema_name = f"{'pair_joint' if profile == 'v37' and arm == 'differential' else 'pair_binding_ini' if profile in {'v28', 'v29', 'v30', 'v31', 'v32', 'v33', 'v34', 'v35', 'v36', "v37"} and arm == 'differential' else 'pair_binding' if profile in {'v24', 'v25', 'v26', 'v27', 'v28', 'v29', 'v30', 'v31', 'v32', 'v33', 'v34', 'v35', 'v36', "v37"} and arm == 'differential' else 'pair_edit' if profile in {'v17', 'v18', 'v19', 'v20', 'v21', 'v22', 'v23', 'v24', 'v25', 'v26', 'v27', 'v28', 'v29', 'v30', 'v31', 'v32', 'v33', 'v34', 'v35', 'v36', "v37"} and arm == 'differential' else prefix}_candidate.schema.json"
                shutil.copyfile(ROOT / "schemas" / schema_name, project / "schemas" / schema_name)
                issue_id = "pytest-dev__pytest-7432"
                binding = next(row for row in json.loads((project / "config/approved_issues.json").read_text())["issues"]
                               if row["instance_id"] == issue_id)
                metadata = workspace / "research/issue2test/issue_to_test_generation/results/swt_lite_instances.json"
                metadata.parent.mkdir(parents=True)
                metadata.write_text(json.dumps([{"instance_id": issue_id, "repo": binding["repo"],
                                                 "base_commit": binding["base_commit"],
                                                 "problem_statement": "Boundary bug"}]))
                passed = execution(outcome=Outcome.PASSED, code=0, phase="unknown")
                failed = execution(outcome=Outcome.FAILED, phase="unknown")
                if profile in {"v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
                    failed = TestExecution("target", Outcome.FAILED, 1,
                                           stderr="AssertionError: boundary mismatch", duration_seconds=.1)
                def provider(payload, _key):
                    if profile in {"v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} and payload["text"]["format"]["name"] == "issue_alignment_review":
                        supplied = json.loads(payload["input"])
                        reply = response(arm)
                        reply["id"] = "mock_review"
                        reply["output"][0]["content"][0]["text"] = json.dumps({
                            "verdict": "aligned", "issue_quote": supplied["public_issue"]["problem_statement"],
                            "test_quote": "assert value == 1", "failure_quote": "boundary mismatch",
                            "reasoning": "Scripted review for CLI accounting and evidence-binding tests.",
                            "repair_guidance": "Retain the intended issue-specific operation and expected value."})
                        if profile == 'v15':
                            content = reply['output'][0]['content'][0]
                            reviewed = json.loads(content['text'])
                            for field in ('issue_quote', 'test_quote', 'failure_quote'):
                                options = payload['text']['format']['schema']['properties'][field]['enum']
                                if reviewed[field] not in options:
                                    reviewed[field] = next((item for item in options if item.strip()), '')
                            content['text'] = json.dumps(reviewed)
                        if profile in {'v16', 'v17', 'v18', 'v19', 'v20', 'v21', 'v22', 'v23', 'v24', 'v25', 'v26', 'v27', 'v28', 'v29', 'v30', 'v31', 'v32', 'v33', 'v34', 'v35', 'v36', "v37"}:
                            content = reply['output'][0]['content'][0]
                            reviewed = json.loads(content['text'])
                            if profile in {'v27','v28', 'v29', 'v30', 'v31', 'v32', 'v33', 'v34', 'v35', 'v36', "v37"}:
                                paired=supplied['untrusted_revision_context']['alignment_evidence'].get('paired_contrast')
                                reviewed.update(control_verdict='valid' if paired else 'not_assessed',control_quote='',
                                    control_reasoning='Scripted control validity for integration testing.')
                            for field, values in supplied['untrusted_revision_context']['review_quote_catalog'].items():
                                reviewed[field] = next((key for key, value in values.items() if value == reviewed[field] and (value or field!='control_quote' or not paired)),
                                                       next((key for key, value in values.items() if value), 'none'))
                            content['text'] = json.dumps(reviewed)
                        return reply
                    return response(arm, profile=profile)
                observations = [PairObservation(issue_id, n, member,
                                                execution("control", Outcome.PASSED, 0, "unknown"))
                                for n, member in [(1, execution()), (2, failed)]]
                command = f"baseline-one-{profile}" if arm == "baseline" else f"run-one-{profile}"
                with patch.object(cli, "__file__", str(project / "src/differential_feedback/cli.py")), \
                     patch.object(sys, "argv", ["diff-feedback", command, issue_id, "--send",
                                                 "--execute-generated", "--confirm-provider-limit"]), \
                     patch.dict(os.environ, {"OPENAI_API_KEY": "test-only-key"}), \
                     patch.object(cli, "retrieve_buggy_source_context", return_value={"base_commit": binding["base_commit"], "files": []}) as retriever, \
                     patch.object(cli, "inspect_local_image", return_value={"ok": True}), \
                     patch.object(cli, "run_member_in_container", side_effect=[passed, execution(), failed]) as member_runner, \
                     patch.object(cli, "run_pair_in_container", side_effect=observations) as pair_runner, \
                     patch.object(cli, "post_once", side_effect=provider) as sender, \
                     io.StringIO() as output, redirect_stdout(output):
                    cli.main()
                    payload = json.loads(output.getvalue())
                artifact = Path(payload["artifact"])
                self.assertIn(f"-{profile}-", artifact.name)
                saved = json.loads(artifact.read_text())
                self.assertNotIn("test-only-key", artifact.read_text())
                self.assertTrue(accepted_run_to_issue_result(saved).generation_accepted)
                self.assertEqual(sender.call_count, 3 if profile in {"v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} else 2)
                self.assertEqual(retriever.call_args.kwargs,
                                 {"validation_profile": profile} if profile in {"v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} else {})
                runner = member_runner if arm == "baseline" else pair_runner
                self.assertEqual(runner.call_args.kwargs["evidence_profile"], "v13" if profile in {"v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} else "v5")

    def test_v5_input_archive_binds_prompts_implementation_and_profile(self, profile="v5"):
        from differential_feedback.study_inputs import build_v4_input_bundle, bundle_bytes, validate_v4_input_bundle

        plan = {"study_id": "repair_probe", "validation_profile": profile,
                "instance_ids": ["pytest-dev__pytest-7432"]}
        bundle = build_v4_input_bundle(ROOT, plan)
        self.assertIn(f"prompts/pair_revision_issue_only_{profile}.txt", bundle["request_files"])
        self.assertIn("src/differential_feedback/models.py", bundle["implementation_sha256"])
        self.assertIn("src/differential_feedback/run_records.py", bundle["implementation_sha256"])
        if profile == "v6":
            self.assertIn("src/differential_feedback/semantic_checks.py", bundle["implementation_sha256"])
        encoded = bundle_bytes(bundle)
        plan["input_bundle_sha256"] = sha256(encoded).hexdigest()
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            directory = root / "config/studies"
            directory.mkdir(parents=True)
            (directory / "repair_probe.inputs.json").write_bytes(encoded)
            self.assertEqual(validate_v4_input_bundle(root, plan, check_current=False), bundle)
            with self.assertRaisesRegex(ValueError, "conflicts with plan"):
                validate_v4_input_bundle(root, plan | {"validation_profile": "v4"}, check_current=False)

    def test_v5_collection_report_and_review_keep_frozen_input_requirements(self, profile="v5"):
        from test_study_collection import fixture, promote_fixture_to_v2, ISSUE_ID, COMMIT
        from differential_feedback.study_collection import collect_study
        from differential_feedback.study_inputs import bundle_bytes
        from differential_feedback.study_report import render_study_report
        from differential_feedback.study_review import build_study_review_materials

        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            path, manifest = fixture(root)
            promote_fixture_to_v2(root, path, manifest, profile=profile)
            bundle = {"version": 1, "study_id": "mock_study", "validation_profile": profile,
                      "instance_ids": [ISSUE_ID], "public_issues": {ISSUE_ID: {
                          "instance_id": ISSUE_ID, "repo": "pytest-dev/pytest", "base_commit": COMMIT,
                          "problem_statement": "Public report"}}}
            encoded = bundle_bytes(bundle)
            (root / "config/studies/mock_study.inputs.json").write_bytes(encoded)
            manifest["input_bundle_sha256"] = sha256(encoded).hexdigest()
            path.write_text(json.dumps(manifest))
            collected = collect_study(root, path)
            self.assertIn("setup/collection errors", render_study_report(collected))
            _, worksheet = build_study_review_materials(root, manifest, collected["manifest_sha256"])
            self.assertIn("Issue-level control viability", worksheet)
            del manifest["input_bundle_sha256"]
            path.write_text(json.dumps(manifest))
            with self.assertRaises(ValueError):
                collect_study(root, path)

    def test_both_arms_repair_setup_then_accept_and_audit(self):
        for arm in ("baseline", "differential"):
            with self.subTest(arm=arm):
                result, record, sender = run(arm)
                self.assertEqual(result.status, "accepted_on_buggy_revision")
                self.assertEqual(sender.call_count, 2)
                self.assertTrue(accepted_run_to_issue_result(record).generation_accepted)
                payload = json.dumps(sender.call_args.args[0])
                self.assertIn("candidate_setup_error", payload)
                self.assertIn("fixture missing", payload)

    def test_both_arms_repair_collection_then_accept(self):
        for arm in ("baseline", "differential"):
            _, record, sender = run(arm, bad=execution(code=2, phase="collection"))
            self.assertTrue(accepted_run_to_issue_result(record).generation_accepted)
            self.assertIn("candidate_collection_error", json.dumps(sender.call_args.args[0]))

    def test_repeated_candidate_error_exhausts_four_calls_and_audits(self):
        for arm in ("baseline", "differential"):
            result, record, sender = run(arm, recover=False)
            self.assertEqual(result.status, "revision_limit_reached")
            self.assertEqual(sender.call_count, 4)
            self.assertFalse(rejected_run_to_issue_result(record).generation_accepted)

    def test_repair_respects_remaining_budget(self):
        for arm in ("baseline", "differential"):
            result, record, sender = run(arm, limits=BudgetLimits(1, 60_000, 16_000, .05))
            self.assertEqual(result.status, "budget_exhausted_before_request")
            self.assertEqual(sender.call_count, 1)
            self.assertFalse(rejected_run_to_issue_result(record).generation_accepted)

    def test_unknown_timeout_teardown_and_inconsistent_evidence_stay_terminal(self):
        cases = [execution(phase="unknown"), execution(code=3, phase="unknown"),
                 execution(phase="teardown"),
                 execution(outcome=Outcome.TIMEOUT, code=-1, phase="unknown")]
        for arm in ("baseline", "differential"):
            for bad in cases:
                with self.subTest(arm=arm, bad=bad):
                    result, record, sender = run(arm, bad=bad)
                    self.assertEqual(result.status, "infrastructure_stop")
                    self.assertEqual(sender.call_count, 1)
                    rejected_run_to_issue_result(record)
        for bad in [execution(code=2), execution(code=1, phase="collection"), execution(code=True)]:
            self.assertIsNone(candidate_error_diagnosis(bad))

    def test_mixed_infrastructure_wins_over_candidate_repair(self):
        for target, control in [
            (execution(), execution("control", phase="unknown")),
            (execution(outcome=Outcome.TIMEOUT, code=-1, phase="unknown"), execution("control")),
        ]:
            decision = evaluate_pair_v5(PairObservation(ISSUE.instance_id, 1, target, control))
            self.assertIs(decision.decision, Decision.RETRY_INFRASTRUCTURE)

    def test_shared_and_control_only_repair_routing(self):
        both = PairObservation(ISSUE.instance_id, 1, execution(), execution("control"))
        self.assertIs(evaluate_pair_v5(both).decision, Decision.REVISE_SHARED)
        control_only = PairObservation(ISSUE.instance_id, 1,
                                      execution(outcome=Outcome.FAILED, phase="unknown"),
                                      execution("control"))
        self.assertIs(evaluate_pair_v5(control_only).decision, Decision.RECONSIDER_CONTROL)

    def test_v1_to_v4_keep_terminal_error_behavior(self):
        for profile in ("v1", "v2", "v3", "v4"):
            for arm in ("baseline", "differential"):
                result, _, sender = run(arm, profile=profile)
                self.assertEqual(result.status, "infrastructure_stop")
                self.assertEqual(sender.call_count, 1)

    def test_accepted_history_cannot_continue_after_unknown_error_or_relabel_to_v4(self):
        for arm in ("baseline", "differential"):
            _, record, _ = run(arm)
            tampered = deepcopy(record)
            entry = (tampered["attempts"][0]["execution"] if arm == "baseline" else
                     tampered["attempts"][0]["observation"]["target"])
            entry["error_phase"] = "unknown"
            with self.assertRaises(ValueError):
                accepted_run_to_issue_result(tampered)
            with self.assertRaises(ValueError):
                accepted_run_to_issue_result(record | {"validation_profile": "v4"})

    def test_rejected_history_rechecks_phase_and_decision(self):
        _, record, _ = run("differential", recover=False)
        record["attempts"][0]["decision"] = "accept_pair"
        with self.assertRaises(ValueError):
            rejected_run_to_issue_result(record)
        _, record, _ = run("baseline", recover=False)
        record["attempts"][0]["execution"]["error_phase"] = ["setup"]
        with self.assertRaisesRegex(ValueError, "phase"):
            rejected_run_to_issue_result(record)

    def test_v5_hook_plugin_records_outer_error_phases(self):
        compile(_BOOTSTRAP, "bootstrap", "exec")
        namespace = {"__name__": "repair_plugin_test"}
        exec(compile(_REPAIR_PLUGIN, "repair_plugin", "exec"), namespace)
        namespace["pytest_collectreport"](SimpleNamespace(failed=True))
        namespace["pytest_runtest_logreport"](SimpleNamespace(failed=True, when="setup"))
        namespace["pytest_runtest_logreport"](SimpleNamespace(failed=True, when="call"))
        self.assertEqual(namespace["_error_phases"], ["collection", "setup"])

    @patch("differential_feedback.container_executor.run_fixed_python_container")
    def test_adapter_requires_consistent_junit_phase_and_exit_code(self, transport):
        for phase, code, expected in [(["setup"], 1, "setup"),
                                      (["collection"], 2, "collection"),
                                      (["teardown"], 1, "teardown"),
                                      (["setup"], 2, "unknown"),
                                      (["collection"], 3, "unknown"),
                                      ([], 1, "unknown"),
                                      (["setup", "setup"], 1, "unknown"),
                                      (None, 1, "unknown")]:
            message = {"kind": "result", "exit_code": code, "junit_xml": ERROR_XML,
                       "pytest_error_phases": phase}
            transport.return_value = ContainerTransportResult(
                BoundedResult(0, json.dumps(message).encode(), b"", False, False), IMAGE)
            result = run_member_in_container(ContainerPlan(IMAGE), PAIR["target_test"],
                                             ISSUE.base_commit, "target", evidence_profile="v5")
            self.assertIs(result.outcome, Outcome.ERROR)
            self.assertEqual(result.error_phase, expected)
            self.assertEqual(candidate_error_diagnosis(result) is not None,
                             expected in {"setup", "collection"})
            payload = json.loads(transport.call_args.args[2])
            self.assertEqual(payload["evidence_profile"], "v5")
            self.assertIn("pytest_collectreport", payload["trace_plugin"])


if __name__ == "__main__":
    unittest.main()
