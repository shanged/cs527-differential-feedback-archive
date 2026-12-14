"""V6 end-to-end policy wiring and immutable saved-history checks."""

import json
from unittest.mock import Mock
import unittest

import test_v5_repair as recovery
from test_semantic_checks import diagnostic, pair
from differential_feedback.baseline import run_baseline_with_callbacks
from differential_feedback.candidate_audit import audit_completed_run
from differential_feedback.dataset import PublicIssueContext
from differential_feedback.models import Outcome, PairObservation, TestExecution
from differential_feedback.review_packets import build_review_packets
from differential_feedback.run_records import accepted_run_to_issue_result, rejected_run_to_issue_result
from differential_feedback.workflow import run_issue_with_callbacks


def conditional_pair():
    source = ("def test_scope():\n    scope = {scope!r}\n"
              "    expected = 'fixture [session scope]' if scope == 'session' else 'fixture'\n"
              "    output = invoke(scope)\n    assert expected in output\n")
    return pair(source.format(scope="session"), source.format(scope="function"))


def reply(candidate):
    return {**recovery.response("differential"), "output": [{"type": "message", "content": [
        {"type": "output_text", "text": json.dumps(candidate)}]}]}


def paired_run(candidates, *, profile="v6", execute=None):
    sender = Mock(side_effect=[reply(candidate) for candidate in candidates])
    executor = execute or Mock(side_effect=lambda _, n: PairObservation(
        recovery.ISSUE.instance_id, n, TestExecution("target", Outcome.FAILED, 1),
        TestExecution("control", Outcome.PASSED, 0)))
    run = run_issue_with_callbacks(
        recovery.ISSUE, "Generate.", "Revise.",
        json.loads((recovery.ROOT / "schemas/pair_candidate.schema.json").read_text()),
        recovery.CONFIG, recovery.LIMITS, send_request=sender, execute_pair=executor,
        validation_profile=profile)
    record = json.loads(json.dumps(run.to_dict(), default=lambda value: value.value))
    record["validation_profile"] = profile
    return run, record, sender, executor


class V6PolicyTests(unittest.TestCase):
    def test_retrospective_screen_is_source_bound_and_does_not_replace_outcomes(self):
        from differential_feedback.semantic_study_audit import audit_study_oracles

        root = recovery.ROOT
        path = root / "config/studies/v4_holdout.json"
        original = (root / "runs/comparison/v4_holdout/summary.json").read_bytes()
        report = audit_study_oracles(root, path)
        self.assertEqual(report, audit_study_oracles(root, path))
        self.assertEqual(len(report["issues"]), 6)
        self.assertEqual(report["api_requests_sent"], 0)
        self.assertEqual(report["docker_executions"], 0)
        self.assertEqual(original, (root / "runs/comparison/v4_holdout/summary.json").read_bytes())
        rows = {(row["instance_id"], row["configuration"]): row for row in report["issues"]}
        logger = rows[("pytest-dev__pytest-5227", "differential")]["screen"]
        self.assertIn("control_expectation_input_collision", {f["code"] for f in logger["findings"]})
        self.assertIsNone(rows[("pytest-dev__pytest-5692", "differential")]["screen"])

    def test_v6_batch_and_github_source_gate(self):
        import test_run_study as batch
        import test_github_source_cohort as sources

        batch.RunStudyTests.test_v5_batch_checks_inputs_then_generates_and_finalizes_once(self, profile="v6")
        source_test = sources.GithubSourceCohortTests()
        source_test.setUp()
        try:
            source_test.test_v5_source_gate_binds_profile_and_rejects_prior_v5_run(profile="v6")
        finally:
            source_test.doCleanups()
    def test_semantic_rejection_revises_before_execution_and_audits_history(self):
        run, record, sender, execute = paired_run([conditional_pair(), recovery.PAIR])
        self.assertEqual(run.status, "accepted_on_buggy_revision")
        self.assertEqual(execute.call_count, 1)
        self.assertEqual(execute.call_args.args[1], 2)
        self.assertIn("oracle_resolved_expectation_changed", json.dumps(sender.call_args.args[0]))
        accepted_run_to_issue_result(record)
        record["attempts"][0]["analysis"]["validation"]["findings"] = []
        with self.assertRaisesRegex(ValueError, "v6 structural rejection"):
            accepted_run_to_issue_result(record)

    def test_semantic_rejections_exhaust_budget_without_executing(self):
        run, record, sender, execute = paired_run([conditional_pair()] * 4)
        self.assertEqual(run.status, "revision_limit_reached")
        self.assertEqual(sender.call_count, 4)
        execute.assert_not_called()
        rejected_run_to_issue_result(record)
        tampered = json.loads(json.dumps(record))
        tampered["attempts"][0]["decision"] = "accept_pair"
        with self.assertRaisesRegex(ValueError, "v6 static findings"):
            rejected_run_to_issue_result(tampered)
        record["attempts"][0]["analysis"]["validation"]["findings"] = []
        with self.assertRaisesRegex(ValueError, "v6 static findings"):
            rejected_run_to_issue_result(record)

    def test_v5_result_is_not_retroactively_reinterpreted_or_relabelled(self):
        run, record, _, _ = paired_run([conditional_pair()], profile="v5")
        self.assertEqual(run.status, "accepted_on_buggy_revision")
        accepted_run_to_issue_result(record)
        with self.assertRaises(ValueError):
            accepted_run_to_issue_result(record | {"validation_profile": "v6"})

    def test_baseline_precondition_repair_is_matched_and_audited(self):
        bad = {"target_test": diagnostic(), "expected_buggy_behavior": "fails"}
        good = {"target_test": diagnostic(precondition="    assert result.returncode == 1\n"),
                "expected_buggy_behavior": "fails"}
        sender = Mock(side_effect=[reply(bad), reply(good)])
        execute = Mock(return_value=TestExecution("target", Outcome.FAILED, 1))
        run = run_baseline_with_callbacks(
            recovery.ISSUE, "Generate.", "Revise.",
            json.loads((recovery.ROOT / "schemas/target_candidate.schema.json").read_text()),
            recovery.CONFIG, recovery.LIMITS, send_request=sender, execute_target=execute,
            validation_profile="v6")
        self.assertEqual(run.status, "accepted_on_buggy_revision")
        execute.assert_called_once()
        record = json.loads(json.dumps(run.to_dict(), default=lambda value: value.value)) | {"validation_profile": "v6"}
        accepted_run_to_issue_result(record)
        record["attempts"][0]["analysis"]["validation"]["findings"] = []
        with self.assertRaisesRegex(ValueError, "v6 baseline static findings"):
            accepted_run_to_issue_result(record)

    def test_v5_recovery_is_inherited_by_both_v6_arms(self):
        for arm in ("baseline", "differential"):
            run, record, sender = recovery.run(arm, profile="v6")
            self.assertEqual(run.status, "accepted_on_buggy_revision")
            self.assertEqual(sender.call_count, 2)
            accepted_run_to_issue_result(record)

    def test_v6_cli_routes_both_arms_to_existing_phase_executor(self):
        recovery.V5RepairTests.test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self, profile="v6")

    def test_v6_input_archive_and_study_review_pipeline(self):
        recovery.V5RepairTests.test_v5_input_archive_binds_prompts_implementation_and_profile(self, profile="v6")
        recovery.V5RepairTests.test_v5_collection_report_and_review_keep_frozen_input_requirements(self, profile="v6")

    def test_review_packets_expose_nested_evidence_without_fixed_results(self):
        _, record, _, _ = paired_run([recovery.PAIR])
        issue = PublicIssueContext(recovery.ISSUE.instance_id, recovery.ISSUE.repo,
                                   recovery.ISSUE.base_commit, recovery.ISSUE.problem_statement)
        packets = build_review_packets(record, issue, "a" * 64)
        self.assertIn("Observed nested pytest executions", packets["target"])
        self.assertIn("V6 review checklist", packets["control"])
        self.assertNotIn("V6 review checklist", packets["target"])
        self.assertEqual(audit_completed_run(record)["oracle_semantics"]["semantic_validity"], "not_established")


if __name__ == "__main__":
    unittest.main()
