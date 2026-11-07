import json
import io
from pathlib import Path
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from differential_feedback.comparison import compare_declared_sample


def result(issue, arm, *, accepted=True, fixed="passed"):
    return {"instance_id": issue, "configuration": arm,
            "generation_accepted": accepted,
            "buggy_outcome": "failed" if accepted else "passed",
            "fixed_outcome": fixed if accepted else None,
            "attempts": 1, "runtime_seconds": 0.5,
            "input_tokens": 100, "output_tokens": 20,
            "estimated_cost_usd": 0.0001, "control_applicable": None}


class ComparisonTests(unittest.TestCase):
    def test_cli_compares_saved_files_without_model_or_container(self):
        import differential_feedback.cli as cli

        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            root = Path(folder)
            ids = root / "issues.json"
            ids.write_text('["issue-a"]', encoding="utf-8")
            baseline = root / "baseline.jsonl"
            differential = root / "differential.jsonl"
            baseline.write_text(json.dumps(result("issue-a", "baseline")) + "\n", encoding="utf-8")
            differential.write_text(json.dumps(result("issue-a", "differential")) + "\n", encoding="utf-8")
            with patch.object(sys, "argv", ["diff-feedback", "compare-results", str(ids),
                                            str(baseline), str(differential)]), \
                 patch.object(cli, "post_once") as send, \
                 patch.object(cli, "run_pair_in_container") as execute, \
                 io.StringIO() as output, redirect_stdout(output):
                cli.main()
                reported = json.loads(output.getvalue())
            self.assertTrue(reported["comparison_complete"])
            self.assertEqual(reported["paired_success_table"]["both_succeed"], 1)
            send.assert_not_called()
            execute.assert_not_called()

    def test_matched_results_include_failures_and_pending_fixed_checks(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            root = Path(folder)
            ids = root / "issues.json"
            ids.write_text(json.dumps(["issue-a", "issue-b"]), encoding="utf-8")
            baseline = root / "baseline.jsonl"
            differential = root / "differential.jsonl"
            baseline.write_text("\n".join(json.dumps(row) for row in (
                result("issue-a", "baseline"),
                result("issue-b", "baseline", accepted=False),
            )) + "\n", encoding="utf-8")
            differential.write_text("\n".join(json.dumps(row) for row in (
                result("issue-a", "differential", fixed=None),
                result("issue-b", "differential", accepted=False),
            )) + "\n", encoding="utf-8")
            summary = compare_declared_sample(ids, baseline, differential)
            self.assertFalse(summary["comparison_complete"])
            self.assertEqual(summary["baseline"]["issues"], 2)
            self.assertEqual(summary["differential"]["issues"], 2)
            self.assertIsNone(summary["differential"]["fail_pass_rate"])
            self.assertEqual(summary["paired_success_table"]["paired_evaluated_issues"], 1)
            self.assertEqual(summary["paired_success_table"]["unverified_instance_ids"], ["issue-a"])
            rows = summary["issue_outcomes"]
            self.assertEqual(rows[1]["baseline"]["generation_accepted"], False)
            differential.write_text("\n".join(json.dumps(row) for row in (
                result("issue-a", "differential", fixed="failed"),
                result("issue-b", "differential", accepted=False),
            )) + "\n", encoding="utf-8")
            complete = compare_declared_sample(ids, baseline, differential)
            self.assertTrue(complete["comparison_complete"])
            self.assertEqual(complete["paired_success_table"]["baseline_only"], 1)

    def test_mismatched_or_duplicate_coverage_is_rejected(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            root = Path(folder)
            ids = root / "issues.json"
            ids.write_text(json.dumps(["issue-a", "issue-b"]), encoding="utf-8")
            baseline = root / "baseline.jsonl"
            differential = root / "differential.jsonl"
            baseline.write_text(json.dumps(result("issue-a", "baseline")) + "\n", encoding="utf-8")
            differential.write_text("\n".join(json.dumps(result(issue, "differential"))
                                             for issue in ("issue-a", "issue-b")) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "missing"):
                compare_declared_sample(ids, baseline, differential)
            baseline.write_text("\n".join(json.dumps(result("issue-a", "baseline"))
                                          for _ in range(2)) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate"):
                compare_declared_sample(ids, baseline, differential)
            ids.write_text(json.dumps(["issue-a", "issue-a"]), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unique"):
                compare_declared_sample(ids, baseline, differential)


if __name__ == "__main__":
    unittest.main()
