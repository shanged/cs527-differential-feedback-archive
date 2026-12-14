"""Regression for real nested quotes excluded by the v7/v8 evidence contract."""

import json
import unittest

from differential_feedback.alignment_review import (ALIGNMENT_INSTRUCTIONS_V9,
    build_alignment_evidence, evidence_bytes, prepare_alignment_request, validate_alignment_verdict)
from differential_feedback.models import Outcome, TestExecution
from differential_feedback.run_records import accepted_run_to_issue_result
from differential_feedback.study_inputs import build_v4_input_bundle
import test_v5_repair as fixtures
import test_v7_review as v7


class V9EvidenceTests(unittest.TestCase):
    def test_real_nested_quote_is_bound_even_if_outer_repr_abbreviates_it(self):
        execution = TestExecution("target", Outcome.FAILED, 1, stderr="AssertionError: py...kipping.py:239",
            nested_pytest_runs=({"returncode": 0, "output_tail": "SKIPPED [1] src/_pytest/skipping.py:239: unconditional skip"},))
        old = build_alignment_evidence(fixtures.ISSUE, fixtures.PAIR["target_test"], execution, review_profile="v8")
        new = build_alignment_evidence(fixtures.ISSUE, fixtures.PAIR["target_test"], execution, review_profile="v9")
        review = {"verdict": "aligned", "issue_quote": fixtures.ISSUE.problem_statement,
            "test_quote": "assert value == 1", "failure_quote": "skipping.py:239: unconditional skip",
            "reasoning": "Specific scripted evidence-contract regression.", "repair_guidance": "Preserve the intended operation and trigger."}
        self.assertIn("failure_quote_not_bound_to_evidence", validate_alignment_verdict(review, old))
        self.assertEqual(validate_alignment_verdict(review, new), [])
        review["failure_quote"] = "skipping.py:999: fabricated diagnostic"
        self.assertIn("failure_quote_not_bound_to_evidence", validate_alignment_verdict(review, new))

    def test_legacy_evidence_remains_identical_and_v9_has_bounded_direct_output(self):
        execution = TestExecution("target", Outcome.FAILED, 1, stdout="x" * 8000, stderr="y" * 8000,
            runner_output_tail="z" * 8000, nested_pytest_runs=tuple(
                {"returncode": 1, "output_tail": "q" * 1000} for _ in range(8)))
        old = build_alignment_evidence(fixtures.ISSUE, fixtures.PAIR["target_test"], execution)
        v8 = build_alignment_evidence(fixtures.ISSUE, fixtures.PAIR["target_test"], execution, review_profile="v8")
        new = build_alignment_evidence(fixtures.ISSUE, fixtures.PAIR["target_test"], execution, review_profile="v9")
        self.assertEqual(evidence_bytes(old), evidence_bytes(v8))
        self.assertEqual(len(old["buggy_execution"]["failure_text"]), 5002)
        self.assertLessEqual(len(new["buggy_execution"]["failure_text"]), 6500)
        self.assertEqual(new["buggy_execution"]["failure_text"].count("q"), 1280)
        request, _ = prepare_alignment_request(fixtures.ISSUE, new, fixtures.CONFIG, review_profile="v9")
        self.assertEqual(request["instructions"], ALIGNMENT_INSTRUCTIONS_V9)
        with self.assertRaises(ValueError):
            prepare_alignment_request(fixtures.ISSUE, new, fixtures.CONFIG, review_profile="v8")

    def test_both_v9_arms_are_auditable_and_review_payload_is_still_target_only(self):
        for arm in ("baseline", "differential"):
            run, record, calls, _ = v7.run_case(arm, profile="v9")
            self.assertEqual(run.validation_profile, "v9")
            accepted_run_to_issue_result(record)
            self.assertEqual(calls[1]["instructions"], ALIGNMENT_INSTRUCTIONS_V9)
            self.assertNotIn("control_test", calls[1]["input"])

    def test_v9_cli_both_arms(self):
        fixtures.V5RepairTests.test_v5_cli_both_arms_recover_and_save_auditable_artifacts(self, profile="v9")

    def test_v9_input_archive_binds_correct_contract(self):
        fixtures.V5RepairTests.test_v5_input_archive_binds_prompts_implementation_and_profile(self, profile="v9")
        bundle = build_v4_input_bundle(fixtures.ROOT, {"study_id": "v9_mock", "validation_profile": "v9",
                                                       "instance_ids": ["pytest-dev__pytest-7432"]})
        self.assertEqual(bundle["request_files"]["prompts/issue_alignment_review_v9.txt"].replace("\r\n", "\n"),
                         ALIGNMENT_INSTRUCTIONS_V9)

    def test_v9_study_collector_calibration_and_fixed_binding(self):
        v7.V7ReviewTests.test_complete_study_collection_accounts_for_reviews_and_preserves_blinding(self, profile="v9")


if __name__ == "__main__":
    unittest.main()
