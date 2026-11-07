import json
from pathlib import Path
import tempfile
import unittest

from differential_feedback.comparison import compare_declared_sample


def result(arm):
    return {"instance_id": "issue-a", "configuration": arm,
            "generation_accepted": True, "buggy_outcome": "failed",
            "fixed_outcome": "passed", "attempts": 1, "runtime_seconds": 0.5}


class QualityReviewTests(unittest.TestCase):
    def test_reviews_are_bound_to_exact_runs_and_report_alignment_separately(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            root = Path(folder)
            ids = root / "issues.json"
            ids.write_text('["issue-a"]', encoding="utf-8")
            baseline = root / "baseline.jsonl"
            differential = root / "differential.jsonl"
            baseline.write_text(json.dumps(result("baseline") |
                                           {"source_run_sha256": "a" * 64}) + "\n", encoding="utf-8")
            differential.write_text(json.dumps(result("differential") |
                                               {"source_run_sha256": "b" * 64}) + "\n", encoding="utf-8")
            reviews = root / "reviews.jsonl"
            rows = [
                {"instance_id": "issue-a", "configuration": "baseline", "source_run_sha256": "a" * 64,
                 "reviewer": "researcher", "target_issue_aligned": True,
                 "control_applicable": None, "rationale": "Target checks the documented buggy behavior."},
                {"instance_id": "issue-a", "configuration": "differential", "source_run_sha256": "b" * 64,
                 "reviewer": "researcher", "target_issue_aligned": False,
                 "control_applicable": False, "rationale": "Failure is unrelated; control changes the setup."},
            ]
            reviews.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
            summary = compare_declared_sample(ids, baseline, differential, reviews)
            self.assertEqual(summary["baseline"]["fail_pass_successes"], 1)
            self.assertEqual(summary["differential"]["fail_pass_successes"], 1)
            self.assertEqual(summary["quality_review"]["baseline"]["aligned_fail_pass_successes"], 1)
            self.assertEqual(summary["quality_review"]["differential"]["aligned_fail_pass_successes"], 0)
            self.assertEqual(summary["quality_review"]["differential"]["valid_pair_fail_pass_successes"], 0)
            self.assertEqual(summary["quality_review"]["differential"]["inapplicable_controls"], ["issue-a"])
            bad = [rows[0], rows[1] | {"source_run_sha256": "c" * 64}]
            reviews.write_text("\n".join(json.dumps(row) for row in bad) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "source run"):
                compare_declared_sample(ids, baseline, differential, reviews)
            reviews.write_text(json.dumps(rows[0]) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "cover every"):
                compare_declared_sample(ids, baseline, differential, reviews)


if __name__ == "__main__":
    unittest.main()
