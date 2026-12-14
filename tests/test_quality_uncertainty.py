"""Synthetic reference labels test handling, not real research judgments."""

from copy import deepcopy
import io
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from differential_feedback.comparison import compare_declared_sample
from differential_feedback.review_import import import_review_worksheet
from differential_feedback.study_report import render_study_report
import test_review_import as imports
import test_study_report as reports
import test_target_export as exports


ROOT = Path(__file__).resolve().parents[1]


def summary_fixture(root, target=True, control="unclear", *, baseline_target=True, fixed="passed"):
    ids = root / "ids.json"
    ids.write_text('["issue-1"]')
    results = {}
    reviews = []
    for arm, digest in (("baseline", "a" * 64), ("differential", "b" * 64)):
        path = root / (arm + ".jsonl")
        path.write_text(json.dumps({"instance_id": "issue-1", "configuration": arm,
            "generation_accepted": True, "buggy_outcome": "failed", "fixed_outcome": fixed,
            "attempts": 1, "runtime_seconds": 1, "source_run_sha256": digest}) + "\n")
        results[arm] = path
        reviews.append({"instance_id": "issue-1", "configuration": arm, "source_run_sha256": digest,
            "reviewer": "Fixture reviewer", "target_issue_aligned": baseline_target if arm == "baseline" else target,
            "control_applicable": None if arm == "baseline" else control,
            "rationale": "Synthetic judgment to test explicit uncertainty handling."})
    review = root / "review.jsonl"
    review.write_text("".join(json.dumps(row) + "\n" for row in reviews))
    summary = compare_declared_sample(ids, results["baseline"], results["differential"], review)
    collected = reports.collected()
    collected["summary"] = summary | {"study_id": "sample", "validation_profile": "v2"}
    return collected, review, reviews, results, ids


class QualityUncertaintyTests(unittest.TestCase):
    def test_unclear_control_is_neither_positive_nor_negative_and_pair_is_unresolved(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            data, *_ = summary_fixture(Path(folder))
            quality = data["summary"]["quality_review"]
            self.assertEqual(quality["differential"]["valid_pair_fail_pass_successes"], 0)
            self.assertEqual(quality["differential"]["inapplicable_controls"], [])
            self.assertEqual(quality["differential"]["unclear_controls"], ["issue-1"])
            self.assertEqual(data["summary"]["differential"]["fail_pass_successes"], 1)
            report = render_study_report(data, review_sha256="c" * 64)
            self.assertIn("| issue-1 | Yes | Yes | Unclear |", report)
            self.assertIn("Confirmed applicable-control fail-pass", report)
            self.assertIn("Unresolved quality-adjusted pairs: 1", report)
            self.assertIn("Confirmed successes within those unresolved pairs: baseline 1; differential 0", report)
            self.assertIn("neither 0", report)

    def test_unclear_targets_and_mixed_reviewer_uncertainty_do_not_count_as_misaligned(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            data, *_ = summary_fixture(Path(folder), target="unclear", control=True, baseline_target="unclear")
            quality = data["summary"]["quality_review"]
            for arm in ("baseline", "differential"):
                self.assertEqual(quality[arm]["aligned_fail_pass_successes"], 0)
                self.assertEqual(quality[arm]["misaligned_accepted_targets"], [])
                self.assertEqual(quality[arm]["unclear_accepted_targets"], ["issue-1"])
            self.assertIn("| issue-1 | Unclear | Unclear | Yes |", render_study_report(data, review_sha256="c" * 64))

    def test_known_negative_resolves_pair_even_if_other_judgment_is_unclear(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            data, *_ = summary_fixture(Path(folder), target=False, control="unclear", baseline_target=False)
            report = render_study_report(data, review_sha256="c" * 64)
            self.assertIn("neither 1", report)
            self.assertIn("Unresolved quality-adjusted pairs: 0", report)

    def test_binary_summary_shape_and_report_stay_legacy_compatible(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            data, *_ = summary_fixture(Path(folder), target=True, control=True)
            quality = data["summary"]["quality_review"]
            self.assertNotIn("quality_judgments_conclusive", quality)
            self.assertNotIn("unclear_controls", quality["differential"])
            report = render_study_report(data, review_sha256="c" * 64)
            self.assertNotIn("Unresolved quality-adjusted pairs", report)
            self.assertIn("both 1", report)

    def test_invalid_or_missing_values_are_not_automatically_abstentions(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            _, path, rows, results, ids = summary_fixture(root)
            for field, value in (("control_applicable", None), ("control_applicable", "Yes"),
                                 ("target_issue_aligned", 1), ("target_issue_aligned", "")):
                changed = deepcopy(rows)
                changed[1][field] = value
                path.write_text("".join(json.dumps(row) + "\n" for row in changed))
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    compare_declared_sample(ids, results["baseline"], results["differential"], path)

    def test_unclear_control_retains_viability_uncertainty_but_cannot_override_negative_viability(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            data, path, rows, results, ids = summary_fixture(root, baseline_target=False)
            for row in rows:
                row["issue_control_viability"] = "unclear"
                row["issue_control_viability_reason"] = "Synthetic issue viability assessment for this test."
            path.write_text("".join(json.dumps(row) + "\n" for row in rows))
            quality = compare_declared_sample(ids, results["baseline"], results["differential"], path)["quality_review"]
            self.assertEqual(quality["issue_control_viability"]["unclear"], ["issue-1"])
            rows[1]["control_applicable"] = True
            path.write_text("".join(json.dumps(row) + "\n" for row in rows))
            with self.assertRaisesRegex(ValueError, "viability yes"):
                compare_declared_sample(ids, results["baseline"], results["differential"], path)
            rows[1]["control_applicable"] = "unclear"
            for row in rows:
                row["issue_control_viability"] = "no"
            path.write_text("".join(json.dumps(row) + "\n" for row in rows))
            data["summary"]["quality_review"] = compare_declared_sample(
                ids, results["baseline"], results["differential"], path)["quality_review"]
            report = render_study_report(data, review_sha256="c" * 64)
            self.assertIn("neither 1", report)
            self.assertIn("Unresolved quality-adjusted pairs: 0", report)

    def test_uncertainty_import_cli_preserves_provenance_through_real_collection(self):
        specification = importlib.util.spec_from_file_location("unclear_import_cli", ROOT / "scripts/import_study_review.py")
        cli = importlib.util.module_from_spec(specification)
        specification.loader.exec_module(cli)
        from differential_feedback.dataset import PublicIssueContext
        from differential_feedback.study_collection import collect_study
        from differential_feedback.study_review import build_study_review_materials
        import test_study_collection as collection
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            path, manifest = collection.fixture(root)
            collection.promote_fixture_to_v2(root, path, manifest)
            (root / "runs/review_packets").mkdir()
            issue = PublicIssueContext(collection.ISSUE_ID, "pytest-dev/pytest", collection.COMMIT, "Public fixture issue")
            base = collect_study(root, path)
            directory = root / "runs/comparison/mock_study"
            directory.mkdir()
            (directory / "summary.json").write_text(base["summary_json"], encoding="utf-8")
            with patch("differential_feedback.study_review.load_public_issue_context", return_value=issue):
                packets, worksheet = build_study_review_materials(root, manifest, base["manifest_sha256"], allow_unclear=True)
            for name, content in packets.items():
                (root / "runs/review_packets" / name).write_text(content, encoding="utf-8")
            worksheet = worksheet.replace("REPLACE WITH REVIEWER NAME", "Synthetic fixture reviewer")
            worksheet = worksheet.replace(" |  |  |", " | Unclear | Insufficient evidence in this scripted import fixture. |")
            worksheet_path = root / "worksheet.md"
            worksheet_path.write_bytes(worksheet.encode("utf-8"))
            with patch.object(cli, "ROOT", root), patch.object(cli, "_offline_command") as offline, \
                 patch("differential_feedback.review_import.load_public_issue_context", return_value=issue), \
                 patch.object(sys, "argv", ["import_study_review.py", str(path), str(worksheet_path), "--review-kind", "human"]), \
                 io.StringIO() as output, patch("sys.stdout", output):
                self.assertEqual(cli.main(), 0)
                payload = json.loads(output.getvalue())
            self.assertEqual(offline.call_count, 2)
            review_path = Path(payload["review_file"])
            rows = [json.loads(line) for line in review_path.read_text().splitlines()]
            self.assertTrue(all(row["target_issue_aligned"] == "unclear" for row in rows))
            self.assertEqual((directory / "summary.json").read_text(encoding="utf-8"), base["summary_json"])
            reviewed = collect_study(root, path, review_path)
            self.assertFalse(reviewed["summary"]["quality_review"]["quality_judgments_conclusive"])
            self.assertIn("Unclear", render_study_report(reviewed, review_sha256="c" * 64))

    def test_unclear_alignment_and_control_import_as_explicit_strings(self):
        fixture = imports.ReviewImportTests()
        fixture.setUp()
        try:
            worksheet = fixture.worksheet.replace("| No | The observed", "| Unclear | The observed").replace(
                "| No | This changes", "| Unclear | This changes")
            rows = [json.loads(line) for line in import_review_worksheet(fixture.root, fixture.manifest, worksheet).splitlines()]
            by_arm = {row["configuration"]: row for row in rows}
            self.assertEqual(by_arm["baseline"]["target_issue_aligned"], "unclear")
            self.assertIsNone(by_arm["baseline"]["control_applicable"])
            self.assertEqual(by_arm["differential"]["control_applicable"], "unclear")
        finally:
            fixture.doCleanups()

    def test_uncertain_alignment_or_control_or_viability_cannot_export(self):
        fixture = exports.TargetExportTests()
        fixture.setUp()
        try:
            for field in ("target_issue_aligned", "control_applicable", "issue_control_viability"):
                rows = deepcopy(fixture.review)
                rows[1][field] = "unclear"
                files, decisions = exports.build_target_exports(fixture.root, fixture.manifest, fixture.collected,
                    review_rows=rows, review_sha256="c" * 64, review_kind="human")
                self.assertFalse(files)
                self.assertEqual(decisions[0]["status"], "quality_review_unclear")
            rows = deepcopy(fixture.review)
            rows[1]["target_issue_aligned"] = False
            rows[1]["control_applicable"] = "unclear"
            _, decisions = exports.build_target_exports(fixture.root, fixture.manifest, fixture.collected,
                review_rows=rows, review_sha256="c" * 64, review_kind="human")
            self.assertEqual(decisions[0]["status"], "not_quality_approved")
        finally:
            fixture.doCleanups()

    def test_prepare_cli_writes_separate_uncertainty_template_without_changing_packets(self):
        specification = importlib.util.spec_from_file_location("prepare_unclear_review", ROOT / "scripts/prepare_study_review.py")
        cli = importlib.util.module_from_spec(specification)
        specification.loader.exec_module(cli)
        import test_study_collection as collection
        from differential_feedback.study_review import build_study_review_materials
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            path, manifest = collection.fixture(root)
            collection.promote_fixture_to_v2(root, path, manifest)
            (root / "runs/review_packets").mkdir()
            (root / "docs").mkdir()
            with patch("differential_feedback.study_review.load_public_issue_context", return_value=object()):
                # Real packet generation needs the issue fields, supplied by a
                # dedicated public fixture; source results/ledger remain real.
                from differential_feedback.dataset import PublicIssueContext
                issue = PublicIssueContext(collection.ISSUE_ID, "pytest-dev/pytest", collection.COMMIT, "Public fixture issue")
                with patch("differential_feedback.study_review.load_public_issue_context", return_value=issue):
                    packets, legacy = build_study_review_materials(root, manifest, "a" * 64)
                    uncertainty_packets, worksheet = build_study_review_materials(root, manifest, "a" * 64, allow_unclear=True)
            self.assertEqual(packets, uncertainty_packets)
            self.assertIn("Mark Yes or No", legacy)
            self.assertIn("Mark Yes, No, or Unclear", worksheet)
            self.assertIn("supersede legacy yes/no", worksheet)
            with patch.object(cli, "ROOT", root), patch.object(cli, "collect_study", return_value={"study_id": "mock_study", "manifest_sha256": "a" * 64}), \
                 patch.object(cli, "build_study_review_materials", return_value=(packets, worksheet)) as builder, \
                 patch.object(sys, "argv", ["prepare_study_review.py", str(path), "--allow-unclear", "--write"]), \
                 io.StringIO() as output, patch("sys.stdout", output):
                self.assertEqual(cli.main(), 0)
                self.assertTrue(builder.call_args.kwargs["allow_unclear"])
            self.assertTrue((root / "docs/mock_study_review_uncertainty_template.md").exists())
            self.assertFalse((root / "docs/mock_study_review_template.md").exists())


if __name__ == "__main__":
    unittest.main()
