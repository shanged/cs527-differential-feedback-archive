from copy import deepcopy
import unittest

from differential_feedback.study_report import render_study_report


def collected():
    baseline = {"issues": 1, "fail_pass_successes": 0,
                "outcome_resolved_issues": 1, "accepted_during_generation": 1,
                "false_acceptances": 1, "attempts": 2, "executable_tests": 1,
                "runtime_seconds": 2.5, "input_tokens": 100,
                "output_tokens": 50, "estimated_cost_usd": 0.001}
    differential = {**baseline, "fail_pass_successes": 1,
                    "false_acceptances": 0, "attempts": 3,
                    "estimated_cost_usd": 0.002}
    return {
        "manifest_sha256": "a" * 64,
        "summary": {
            "study_id": "sample", "validation_profile": "v2",
            "declared_instance_ids": ["issue-1"],
            "baseline": baseline, "differential": differential,
            "paired_success_table": {"both_succeed": 0, "baseline_only": 0,
                                     "differential_only": 1, "neither_succeeds": 0,
                                     "unverified_instance_ids": []},
            "issue_outcomes": [{"instance_id": "issue-1",
                                "baseline": {"generation_accepted": True,
                                             "buggy_outcome": "failed",
                                             "fixed_outcome": "failed",
                                             "fail_pass_success": False},
                                "differential": {"generation_accepted": True,
                                                 "buggy_outcome": "failed",
                                                 "fixed_outcome": "passed",
                                                 "fail_pass_success": True}}],
            "quality_review": "not_provided",
        },
        "attempt_analysis": {
            "baseline": {"attempt_categories": {"buggy_target_passed": 1},
                         "run_stop_reasons": {"accepted_on_buggy_revision": 1},
                         "control_outcomes": None},
            "differential": {"attempt_categories": {"static_validation_rejected": 1},
                             "run_stop_reasons": {"accepted_on_buggy_revision": 1},
                             "control_outcomes": {"passed": 1}},
        },
    }


class StudyReportTests(unittest.TestCase):
    def test_mechanical_report_keeps_review_pending(self):
        report = render_study_report(collected())
        self.assertIn("Baseline | 0/1 (0%)", report)
        self.assertIn("Differential | 1/1 (100%)", report)
        self.assertIn("No review supplied", report)
        self.assertIn("differential only 1", report)
        self.assertNotIn("Applicable-control fail-pass", report)

    def test_review_report_does_not_claim_human_independence(self):
        data = collected()
        data["summary"]["quality_review"] = {
            "baseline": {"accepted_targets_reviewed": 1,
                         "aligned_fail_pass_successes": 0,
                         "valid_pair_fail_pass_successes": None,
                         "misaligned_accepted_targets": ["issue-1"]},
            "differential": {"accepted_targets_reviewed": 1,
                             "aligned_fail_pass_successes": 1,
                             "valid_pair_fail_pass_successes": 0,
                             "misaligned_accepted_targets": [],
                             "inapplicable_controls": ["issue-1"]},
        }
        report = render_study_report(data, review_sha256="b" * 64)
        self.assertIn("Differential | 1 | 1 | 0", report)
        self.assertIn("issue-1 | No | Yes | No", report)
        self.assertIn("Quality-adjusted paired outcomes: both 0; baseline only 0; differential only 0; neither 1", report)
        self.assertIn("do not establish a human review", report)
        self.assertIn("Quality-review JSONL SHA-256", report)

    def test_inconclusive_fixed_check_has_no_rate(self):
        data = deepcopy(collected())
        data["summary"]["baseline"]["outcome_resolved_issues"] = 0
        data["summary"]["issue_outcomes"][0]["baseline"]["fixed_outcome"] = None
        report = render_study_report(data)
        self.assertIn("0/1 confirmed; outcome pending", report)
        self.assertIn("failed / pending", report)

    def test_v4_review_reports_issue_level_viability(self):
        data = collected()
        data["summary"]["validation_profile"] = "v4"
        data["summary"]["quality_review"] = {
            "baseline": {"accepted_targets_reviewed": 1,
                         "aligned_fail_pass_successes": 0,
                         "valid_pair_fail_pass_successes": None,
                         "misaligned_accepted_targets": []},
            "differential": {"accepted_targets_reviewed": 1,
                             "aligned_fail_pass_successes": 1,
                             "valid_pair_fail_pass_successes": 1,
                             "misaligned_accepted_targets": [],
                             "inapplicable_controls": []},
            "issue_control_viability": {"yes": [], "no": [],
                                        "unclear": ["issue-1"]},
            "issue_control_viability_reasons": {
                "issue-1": "The report does not show an unaffected input."},
        }
        report = render_study_report(data, review_sha256="b" * 64)
        self.assertIn("Issue-level meaningful-control viability: yes 0; no 0; unclear 1", report)
        self.assertIn("issue-1 | unclear", report)
        self.assertIn("The report does not show an unaffected input.", report)

    def test_review_provenance_is_declared_not_proven_independent(self):
        data = collected()
        data["summary"]["quality_review"] = {
            "baseline": {"accepted_targets_reviewed": 1,
                         "aligned_fail_pass_successes": 0,
                         "valid_pair_fail_pass_successes": None,
                         "misaligned_accepted_targets": ["issue-1"]},
            "differential": {"accepted_targets_reviewed": 1,
                             "aligned_fail_pass_successes": 1,
                             "valid_pair_fail_pass_successes": 0,
                             "misaligned_accepted_targets": [],
                             "inapplicable_controls": ["issue-1"]},
        }
        provenance = {"review_kind_declared": "human", "reviewer": "Student",
                      "worksheet_sha256": "c" * 64}
        report = render_study_report(data, review_sha256="b" * 64,
                                     review_provenance=provenance)
        self.assertIn("Declared reviewer type: human; reviewer: Student", report)
        self.assertIn("does not verify review order or independence", report)
        self.assertIn("Worksheet SHA-256", report)


if __name__ == "__main__":
    unittest.main()
