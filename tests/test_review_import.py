import json
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from differential_feedback.review_import import import_review_worksheet, write_review_outputs
from differential_feedback.dataset import PublicIssueContext
from differential_feedback.study_review import build_viability_packet


ISSUE = "pytest-dev__pytest-7432"
ROOT = Path(__file__).resolve().parents[1]


class ReviewImportTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(dir=ROOT / "tests")
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name) / "project"
        (self.root / "runs/generation").mkdir(parents=True)
        (self.root / "runs/review_packets").mkdir()
        self.selections = {}
        import hashlib
        for arm in ("baseline", "differential"):
            path = self.root / "runs/generation" / f"{arm}.json"
            path.write_text(json.dumps({"status": "accepted_on_buggy_revision", "arm": arm}),
                            encoding="utf-8")
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            self.selections[arm] = {"run_artifact": f"runs/generation/{arm}.json",
                                    "source_run_sha256": digest}
            prefix = f"{ISSUE}-{digest[:16]}"
            (self.root / "runs/review_packets" / f"{prefix}-target.md").write_text(
                "target packet", encoding="utf-8")
            if arm == "differential":
                (self.root / "runs/review_packets" / f"{prefix}-control.md").write_text(
                    "control packet", encoding="utf-8")
        self.manifest = {"issues": [{"instance_id": ISSUE, **self.selections}]}
        baseline = self.selections["baseline"]["source_run_sha256"][:16]
        differential = self.selections["differential"]["source_run_sha256"][:16]
        self.worksheet = f"""Reviewer: Student reviewer

## Stage 1: Target issue alignment

| Label | Target packet | Aligned? | Specific reason |
|---|---|---|---|
| A | [Target A](../runs/review_packets/{ISSUE}-{baseline}-target.md) | No | The observed failure is unrelated. |
| B | [Target B](../runs/review_packets/{ISSUE}-{differential}-target.md) | Yes | The observed failure matches the issue. |

## Stage 2: Control applicability

| Target label | Control packet | Applicable? | Specific reason |
|---|---|---|---|
| B | [Control B](../runs/review_packets/{ISSUE}-{differential}-control.md) | No | This changes the expected behavior. |
"""
        self.patches = [
            patch("differential_feedback.review_import.load_public_issue_context",
                  return_value=object()),
            patch("differential_feedback.review_import.build_review_packets",
                  return_value={"target": "target packet", "control": "control packet"}),
        ]
        for item in self.patches:
            item.start()
            self.addCleanup(item.stop)

    def test_complete_review_binds_selected_runs(self):
        rows = [json.loads(line) for line in import_review_worksheet(
            self.root, self.manifest, self.worksheet).splitlines()]
        self.assertEqual(len(rows), 2)
        by_arm = {row["configuration"]: row for row in rows}
        self.assertFalse(by_arm["baseline"]["target_issue_aligned"])
        self.assertIsNone(by_arm["baseline"]["control_applicable"])
        self.assertTrue(by_arm["differential"]["target_issue_aligned"])
        self.assertFalse(by_arm["differential"]["control_applicable"])
        self.assertEqual(by_arm["differential"]["source_run_sha256"],
                         self.selections["differential"]["source_run_sha256"])

    def test_missing_judgment_and_mismatched_control_rejected(self):
        with self.assertRaisesRegex(ValueError, "target A needs Yes/No"):
            import_review_worksheet(self.root, self.manifest,
                                    self.worksheet.replace("| No | The observed", "|  | The observed"))
        with self.assertRaisesRegex(ValueError, "mismatched packet link"):
            import_review_worksheet(self.root, self.manifest,
                                    self.worksheet.replace("[Control B]", "[Control A]"))

    def test_tampered_packet_rejected(self):
        digest = self.selections["baseline"]["source_run_sha256"][:16]
        path = self.root / "runs/review_packets" / f"{ISSUE}-{digest}-target.md"
        path.write_text("changed packet", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "packet differs from frozen run"):
            import_review_worksheet(self.root, self.manifest, self.worksheet)

    def test_rejected_arm_gets_null_judgments_without_packet(self):
        path = self.root / "runs/generation/baseline.json"
        path.write_text(json.dumps({"status": "budget_exhausted"}), encoding="utf-8")
        import hashlib
        self.selections["baseline"]["source_run_sha256"] = hashlib.sha256(
            path.read_bytes()).hexdigest()
        worksheet = "\n".join(line for line in self.worksheet.splitlines()
                              if not line.startswith("| A |")) + "\n"
        rows = [json.loads(line) for line in import_review_worksheet(
            self.root, self.manifest, worksheet).splitlines()]
        baseline = next(row for row in rows if row["configuration"] == "baseline")
        self.assertIsNone(baseline["target_issue_aligned"])
        self.assertIsNone(baseline["control_applicable"])

    def test_two_letter_packet_labels_are_valid(self):
        worksheet = self.worksheet.replace("| A | [Target A]", "| AA | [Target AA]")
        rows = [json.loads(line) for line in import_review_worksheet(
            self.root, self.manifest, worksheet).splitlines()]
        self.assertEqual(len(rows), 2)

    def test_v4_requires_viability_even_when_baseline_was_rejected(self):
        manifest_hash = "a" * 64
        public = PublicIssueContext(ISSUE, "pytest-dev/pytest", "b" * 40,
                                    "The reported issue has a distinct triggering input.")
        self.manifest.update({"study_id": "v4_study", "validation_profile": "v4",
                              "input_bundle_sha256": "c" * 64})
        packet_name = f"{ISSUE}-{manifest_hash[:16]}-viability.md"
        (self.root / "runs/review_packets" / packet_name).write_text(
            build_viability_packet(public, manifest_hash), encoding="utf-8")
        worksheet = self.worksheet + (
            "\n## Stage 3: Issue-level control viability\n\n"
            f"| {ISSUE} | [Issue report](../runs/review_packets/{packet_name}) "
            "| Unclear | The report does not establish a safe non-triggering case. |\n")
        frozen = {"public_issues": {ISSUE: public.to_dict()}}
        with patch("differential_feedback.review_import.validate_v4_input_bundle",
                   return_value=frozen):
            rows = [json.loads(line) for line in import_review_worksheet(
                self.root, self.manifest, worksheet,
                manifest_sha256=manifest_hash).splitlines()]
            self.assertEqual({row["issue_control_viability"] for row in rows},
                             {"unclear"})
            self.assertEqual({row["issue_control_viability_reason"] for row in rows},
                             {"The report does not establish a safe non-triggering case."})
            baseline_path = self.root / "runs/generation/baseline.json"
            baseline_path.write_text(json.dumps({"status": "revision_limit_reached"}),
                                     encoding="utf-8")
            self.manifest["issues"][0]["baseline"]["source_run_sha256"] = \
                sha256(baseline_path.read_bytes()).hexdigest()
            rejected_worksheet = "\n".join(
                line for line in worksheet.splitlines() if not line.startswith("| A |")) + "\n"
            rejected_rows = [json.loads(line) for line in import_review_worksheet(
                self.root, self.manifest, rejected_worksheet,
                manifest_sha256=manifest_hash).splitlines()]
            baseline = next(row for row in rejected_rows
                            if row["configuration"] == "baseline")
            self.assertIsNone(baseline["target_issue_aligned"])
            self.assertEqual(baseline["issue_control_viability"], "unclear")
            with self.assertRaisesRegex(ValueError, "viability section"):
                import_review_worksheet(self.root, self.manifest, rejected_worksheet.split(
                    "## Stage 3:", 1)[0],
                                        manifest_sha256=manifest_hash)
            with self.assertRaisesRegex(ValueError, "packet differs"):
                (self.root / "runs/review_packets" / packet_name).write_text(
                    "tampered", encoding="utf-8")
                import_review_worksheet(self.root, self.manifest, rejected_worksheet,
                                        manifest_sha256=manifest_hash)

    def test_reviewer_placeholder_cannot_be_imported(self):
        with self.assertRaisesRegex(ValueError, "placeholder"):
            import_review_worksheet(
                self.root, self.manifest,
                self.worksheet.replace("Student reviewer", "REPLACE WITH REVIEWER NAME"))

    def test_written_review_hash_matches_exact_bytes(self):
        path = self.root / "review.jsonl"
        content = '{"reviewer":"test"}\n'
        write_review_outputs(((path, content),), write=True)
        import hashlib
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),
                         hashlib.sha256(content.encode("utf-8")).hexdigest())
        write_review_outputs(((path, content),), write=True)
        with self.assertRaisesRegex(ValueError, "existing output differs"):
            write_review_outputs(((path, content + "changed"),), write=True)


if __name__ == "__main__":
    unittest.main()
