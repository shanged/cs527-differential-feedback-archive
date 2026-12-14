"""Keep a prompt-only intervention separate from gate or budget changes."""
from pathlib import Path
import json
import unittest

from differential_feedback.reviewed_workflow import _quality
from differential_feedback.run_records import accepted_run_to_issue_result
from differential_feedback.study_inputs import build_v4_input_bundle
import test_v5_repair as fixtures
import test_v7_review as v7


class V18ControlPlanningTests(unittest.TestCase):
    def test_only_pair_prompts_change_and_are_bounded(self):
        for phase in ("generation", "revision"):
            before = fixtures.ROOT / f"prompts/target_{phase}_issue_only_v17.txt"
            after = fixtures.ROOT / f"prompts/target_{phase}_issue_only_v18.txt"
            self.assertEqual(before.read_bytes(), after.read_bytes())
            text = (fixtures.ROOT / f"prompts/pair_{phase}_issue_only_v18.txt").read_text()
            self.assertLess(len(text), 20_000)
            self.assertIn("coincides with a filename", text)
            self.assertIn("do not mechanically replace", text)
            self.assertNotIn("pytest-dev__pytest", text)
        self.assertEqual((fixtures.ROOT / "prompts/issue_alignment_review_v17.txt").read_bytes(),
                         (fixtures.ROOT / "prompts/issue_alignment_review_v18.txt").read_bytes())

    def test_archived_logging_rejections_are_retained_not_exempted(self):
        manifest = json.loads((fixtures.ROOT / "config/studies/v17_pair_construction.json").read_text())
        row = next(r for r in manifest["issues"] if r["instance_id"] == "pytest-dev__pytest-5227")
        run = json.loads((fixtures.ROOT / row["differential"]["run_artifact"]).read_text())
        rejected = 0
        for event in run["attempts"]:
            if event["kind"] != "generation": continue
            analysis = event["analysis"]
            old = _quality(analysis["candidate"], "differential", "v17", analysis["pair_edit_proposal"])
            new = _quality(analysis["candidate"], "differential", "v18", analysis["pair_edit_proposal"])
            self.assertEqual(old, new)
            rejected += not new.valid
        self.assertEqual(rejected, 2)

    def test_both_arms_keep_review_contract_and_budgets(self):
        for arm in ("baseline", "differential"):
            run, record, calls, executed = v7.run_case(arm, profile="v18")
            self.assertEqual(run.usage.calls, 2)
            self.assertEqual(executed, [1])
            self.assertTrue(accepted_run_to_issue_result(record).generation_accepted)
            self.assertNotIn("control_edit", calls[1]["input"])
            self.assertIn("review_quote_catalog", calls[1]["input"])
            properties = calls[0]["text"]["format"]["schema"]["properties"]
            self.assertEqual("control_edit" in properties, arm == "differential")

    def test_archive_binds_same_code_and_wire_schema(self):
        common = {"study_id": "control_plan", "instance_ids": ["pytest-dev__pytest-5227"]}
        a = build_v4_input_bundle(fixtures.ROOT, common | {"validation_profile": "v17"})
        b = build_v4_input_bundle(fixtures.ROOT, common | {"validation_profile": "v18"})
        self.assertEqual(a["implementation_sha256"], b["implementation_sha256"])
        self.assertEqual(a["model_settings"], b["model_settings"])
        self.assertEqual(a["request_files"]["schemas/pair_edit_candidate.schema.json"],
                         b["request_files"]["schemas/pair_edit_candidate.schema.json"])

    def test_full_cli_collection_calibration_batch_and_source_gate(self):
        fixtures.V5RepairTests.test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self, profile="v18")
        v7.V7ReviewTests.test_complete_study_collection_accounts_for_reviews_and_preserves_blinding(self, profile="v18", repair_first_review=True)
        import test_run_study as batch
        batch.RunStudyTests.test_v5_batch_checks_inputs_then_generates_and_finalizes_once(self, profile="v18")
        import test_github_source_cohort as sources
        check = sources.GithubSourceCohortTests(); check.setUp()
        try:
            check.test_v5_source_gate_binds_profile_and_rejects_prior_v5_run(profile="v18")
        finally:
            check.doCleanups()


if __name__ == "__main__": unittest.main()
