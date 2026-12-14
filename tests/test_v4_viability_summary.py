"""Issue-level control viability is preserved across the source-bound summary."""

import json
from pathlib import Path
import tempfile
import unittest

from differential_feedback.metrics import IssueResult
from differential_feedback.models import Outcome
from differential_feedback.quality_review import summarize_quality_reviews


ROOT = Path(__file__).resolve().parents[1]


class V4ViabilitySummaryTests(unittest.TestCase):
    def test_applicable_control_requires_issue_viability_yes(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            results = []
            rows = []
            for arm in ("baseline", "differential"):
                (root / f"{arm}.jsonl").write_text(json.dumps({
                    "instance_id": "issue-1", "configuration": arm,
                    "source_run_sha256": "a" * 64}) + "\n", encoding="utf-8")
                rows.append({
                    "instance_id": "issue-1", "configuration": arm,
                    "source_run_sha256": "a" * 64, "reviewer": "Reviewer",
                    "target_issue_aligned": True,
                    "control_applicable": True if arm == "differential" else None,
                    "rationale": "This is a specific review reason for the accepted test.",
                    "issue_control_viability": "no",
                    "issue_control_viability_reason": "No meaningful negative control exists here.",
                })
                results.append(IssueResult("issue-1", arm, True, Outcome.FAILED,
                                           Outcome.PASSED, 1, 0.1))
            path = root / "review.jsonl"
            path.write_text("".join(json.dumps(row) + "\n" for row in rows),
                            encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "requires issue viability yes"):
                summarize_quality_reviews(path, root / "baseline.jsonl",
                                          root / "differential.jsonl", results)

    def test_rejected_pair_still_contributes_issue_viability(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            source = {}
            review = []
            results = []
            for arm in ("baseline", "differential"):
                source[arm] = root / f"{arm}.jsonl"
                source[arm].write_text(json.dumps({
                    "instance_id": "issue-1", "configuration": arm,
                    "source_run_sha256": "a" * 64,
                }) + "\n", encoding="utf-8")
                review.append({
                    "instance_id": "issue-1", "configuration": arm,
                    "source_run_sha256": "a" * 64, "reviewer": "Independent reviewer",
                    "target_issue_aligned": None, "control_applicable": None,
                    "rationale": "Generation ended without an accepted test to review.",
                    "issue_control_viability": "unclear",
                    "issue_control_viability_reason": "The report gives no reliable non-triggering example.",
                })
                results.append(IssueResult("issue-1", arm, False, Outcome.FAILED,
                                           None, 1, 0.1))
            path = root / "review.jsonl"
            path.write_text("".join(json.dumps(row) + "\n" for row in review),
                            encoding="utf-8")
            summary = summarize_quality_reviews(path, source["baseline"],
                                                source["differential"], results)
            self.assertEqual(summary["issue_control_viability"]["unclear"],
                             ["issue-1"])
            self.assertIn("no reliable non-triggering",
                          summary["issue_control_viability_reasons"]["issue-1"])
            review[1]["issue_control_viability_reason"] = "A different reason in the second arm."
            path.write_text("".join(json.dumps(row) + "\n" for row in review),
                            encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "differs between matched arms"):
                summarize_quality_reviews(path, source["baseline"],
                                          source["differential"], results)


if __name__ == "__main__":
    unittest.main()
