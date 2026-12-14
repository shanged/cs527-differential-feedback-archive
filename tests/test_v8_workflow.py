"""V8 regressions from first-run v7 smoke observations; no paid calls."""

from copy import deepcopy
from pathlib import Path
import json
import unittest

from differential_feedback.control_contrast import audit_control_contrast
from differential_feedback.quality_policy import validate_pair_v7, validate_pair_v8
from differential_feedback.alignment_review import (ALIGNMENT_INSTRUCTIONS,
    ALIGNMENT_INSTRUCTIONS_V8, build_alignment_evidence, prepare_alignment_request,
    validate_alignment_verdict)
from differential_feedback.models import TestExecution, Outcome
from differential_feedback.run_records import accepted_run_to_issue_result
from differential_feedback.study_inputs import build_v4_input_bundle
import test_v5_repair as fixtures
import test_v7_review as v7
from test_v7_review import run_case


class V8WorkflowTests(unittest.TestCase):
    def test_one_literal_list_insertion_or_deletion_preserves_other_elements(self):
        examples = (("args=['-rs','--runxfail']", "args=['-rs']"),
                    ("args=['-rs']", "args=['-rs','--runxfail']"),
                    ("args=['--runxfail','-rs']", "args=['-rs']"),
                    ("args=[]", "args=['--runxfail']"),
                    ("args=('-rs','--runxfail')", "args=('-rs',)"))
        for left, right in examples:
            with self.subTest(left=left):
                self.assertEqual(audit_control_contrast(left, right, allow_literal_list_edit=True), ())
                self.assertTrue(audit_control_contrast(left, right))

    def test_list_edit_cannot_hide_extra_input_change_reordering_or_operation(self):
        examples = (("args=['-rs','--runxfail']; x=f(0)", "args=['-rs']; x=f(1)"),
                    ("args=['-rs','--runxfail']", "args=['-q']"),
                    ("args=['-rs', f(0)]", "args=['-rs']"),
                    ("args=['-rs','--runxfail']; f(0)", "args=['-rs']; g(0)"),
                    ("args=['first','middle','last']", "args=['last','first']"))
        for left, right in examples:
            with self.subTest(left=left):
                self.assertTrue(audit_control_contrast(left, right, allow_literal_list_edit=True))

    def test_optional_list_element_inside_generated_program_is_supported(self):
        left = "def test_inner():\n    args=['-rs','--runxfail']\n    f(args)\n"
        right = left.replace(",'--runxfail'", "")
        self.assertEqual(audit_control_contrast(f"path.write_text({left!r})", f"path.write_text({right!r})",
                                              allow_literal_list_edit=True), ())

    def test_v8_pair_policy_handles_natural_optional_cli_trigger(self):
        from differential_feedback.candidate import parse_candidate_object
        left = "def test_boundary():\n    args=['-rs','--runxfail']\n    value=f(args)\n    assert value==1\n"
        candidate = parse_candidate_object(dict(fixtures.PAIR, target_test=left,
            control_test=left.replace(",'--runxfail'", "")))
        self.assertFalse(validate_pair_v7(candidate).valid)
        self.assertTrue(validate_pair_v8(candidate).valid)

    def test_v8_has_distinct_short_quote_request_without_relaxing_evidence_binding(self):
        evidence = build_alignment_evidence(fixtures.ISSUE, fixtures.PAIR["target_test"],
            TestExecution("target", Outcome.FAILED, 1, stderr="boundary mismatch"))
        old, _ = prepare_alignment_request(fixtures.ISSUE, evidence, fixtures.CONFIG)
        new, _ = prepare_alignment_request(fixtures.ISSUE, evidence, fixtures.CONFIG, review_profile="v8")
        self.assertEqual(old["instructions"], ALIGNMENT_INSTRUCTIONS)
        self.assertEqual(new["instructions"], ALIGNMENT_INSTRUCTIONS_V8)
        self.assertIn("SHORT contiguous substring", new["instructions"])
        self.assertEqual(old["input"], new["input"])
        self.assertEqual(old["text"], new["text"])
        review = {"verdict": "aligned", "issue_quote": "not in issue", "test_quote": "assert value == 1",
                  "failure_quote": "boundary mismatch", "reasoning": "Specific fixture reasoning.",
                  "repair_guidance": "Preserve the intended operation."}
        self.assertIn("issue_quote_not_bound_to_evidence", validate_alignment_verdict(review, evidence))

    def test_both_arms_use_v8_requests_and_preserve_feedback_in_revision(self):
        for arm in ("baseline", "differential"):
            run, record, calls, _ = run_case(arm, profile="v8", verdicts=("misaligned", "aligned"))
            self.assertEqual(run.validation_profile, "v8")
            self.assertEqual(run.usage.calls, 4)
            self.assertEqual(calls[1]["instructions"], ALIGNMENT_INSTRUCTIONS_V8)
            feedback = json.loads(calls[2]["input"])["untrusted_revision_context"]["feedback"]
            self.assertIn("target", feedback)
            self.assertEqual("control" in feedback, arm == "differential")
            accepted_run_to_issue_result(record)
            altered = deepcopy(record)
            altered["validation_profile"] = "v7"
            with self.assertRaises(ValueError):
                accepted_run_to_issue_result(altered)

    def test_v8_cli_both_arms(self):
        fixtures.V5RepairTests.test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self, profile="v8")

    def test_v8_input_archive_freezes_correct_review_contract_and_control_guard(self):
        fixtures.V5RepairTests.test_v5_input_archive_binds_prompts_implementation_and_profile(self, profile="v8")
        bundle = build_v4_input_bundle(fixtures.ROOT, {"study_id": "v8_mock", "validation_profile": "v8",
                                                       "instance_ids": ["pytest-dev__pytest-7432"]})
        self.assertEqual(bundle["request_files"]["prompts/issue_alignment_review_v8.txt"].replace("\r\n", "\n"), ALIGNMENT_INSTRUCTIONS_V8)
        self.assertIn("src/differential_feedback/control_contrast.py", bundle["implementation_sha256"])

    def test_v8_full_study_collection_review_calibration_and_fixed_binding(self):
        v7.V7ReviewTests.test_complete_study_collection_accounts_for_reviews_and_preserves_blinding(self, profile="v8")

    def test_v8_batch_and_github_source_gate(self):
        import test_run_study as batch
        import test_github_source_cohort as sources
        batch.RunStudyTests.test_v5_batch_checks_inputs_then_generates_and_finalizes_once(self, profile="v8")
        source_test = sources.GithubSourceCohortTests()
        source_test.setUp()
        try:
            source_test.test_v5_source_gate_binds_profile_and_rejects_prior_v5_run(profile="v8")
        finally:
            source_test.doCleanups()


if __name__ == "__main__":
    unittest.main()
