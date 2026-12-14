from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from differential_feedback.target_export import build_target_exports


ROOT = Path(__file__).resolve().parents[1]
ISSUE = "pytest-dev__pytest-7432"
PAIR = json.loads((ROOT / "examples/pytest_7432_initial_pair.json").read_text(encoding="utf-8"))


class TargetExportTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(dir=ROOT / "tests")
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        (self.root / "runs/generation").mkdir(parents=True)
        (self.root / "runs/results").mkdir()
        self.run_path = self.root / "runs/generation/run.json"
        self.run_path.write_text(json.dumps({"status": "accepted_on_buggy_revision",
                                             "attempts": [{"analysis": {"candidate": PAIR}}]}),
                                 encoding="utf-8")
        self.digest = sha256(self.run_path.read_bytes()).hexdigest()
        self.target_hash = sha256(PAIR["target_test"].encode("utf-8")).hexdigest()
        self.result_path = self.root / "runs/results/result.jsonl"
        self.result_path.write_text(json.dumps({"fixed_outcome": "passed",
                                                "source_run_sha256": self.digest,
                                                "frozen_target_sha256": self.target_hash,
                                                "fixed_patch_sha256": "f" * 64}) + "\n",
                                    encoding="utf-8")
        self.manifest = {"issues": [{"instance_id": ISSUE, "differential": {
            "run_artifact": "runs/generation/run.json",
            "result_artifact": "runs/results/result.jsonl",
            "source_run_sha256": self.digest}}]}
        self.collected = {"study_id": "sample", "summary": {"issue_outcomes": [
            {"instance_id": ISSUE, "differential": {"fail_pass_success": True}}
        ]}}
        self.review = [{"instance_id": ISSUE, "configuration": arm,
                        "source_run_sha256": self.digest,
                        "target_issue_aligned": True,
                        "control_applicable": True}
                       for arm in ("baseline", "differential")]

    def test_exports_only_exact_frozen_target(self):
        files, decisions = build_target_exports(self.root, self.manifest,
                                                self.collected)
        name = f"test_{ISSUE.replace('-', '_')}.py"
        self.assertEqual(files[name], PAIR["target_test"])
        self.assertNotIn(PAIR["control_test"], files[name])
        metadata = json.loads(files[name + ".json"])
        self.assertEqual(metadata["target_sha256"], self.target_hash)
        self.assertEqual(metadata["quality_status"], "mechanical_only_review_pending")
        self.assertIn("Mechanical candidates only", files["README.md"])
        self.assertEqual(decisions[0]["status"], "exported")

    def test_review_filters_inapplicable_control(self):
        self.review[1]["control_applicable"] = False
        files, decisions = build_target_exports(self.root, self.manifest,
                                                self.collected,
                                                review_rows=self.review,
                                                review_sha256="a" * 64,
                                                review_kind="ai")
        self.assertEqual(files, {})
        self.assertEqual(decisions[0]["status"], "not_quality_approved")

    def test_reviewed_export_labels_ai_provenance(self):
        files, decisions = build_target_exports(self.root, self.manifest,
                                                self.collected,
                                                review_rows=self.review,
                                                review_sha256="a" * 64,
                                                review_kind="ai")
        name = f"test_{ISSUE.replace('-', '_')}.py"
        self.assertEqual(json.loads(files[name + ".json"])["quality_review_kind"], "ai")
        self.assertEqual(decisions[0]["status"], "exported")
        files, _ = build_target_exports(
            self.root, self.manifest, self.collected,
            review_rows=self.review, review_sha256="a" * 64,
            review_kind="ai", review_provenance_sha256="b" * 64)
        self.assertEqual(json.loads(files[name + ".json"])[
            "quality_review_provenance_sha256"], "b" * 64)
        with self.assertRaisesRegex(ValueError, "must be supplied together"):
            build_target_exports(self.root, self.manifest, self.collected,
                                 review_rows=self.review, review_sha256="a" * 64)

    def test_viability_no_cannot_export_reviewed_pair(self):
        self.review[1]["issue_control_viability"] = "no"
        files, decisions = build_target_exports(
            self.root, self.manifest, self.collected,
            review_rows=self.review, review_sha256="a" * 64,
            review_kind="ai")
        self.assertEqual(files, {})
        self.assertEqual(decisions[0]["status"], "not_quality_approved")

    def test_v4_reviewed_export_requires_provenance_and_viability(self):
        self.manifest["validation_profile"] = "v4"
        with self.assertRaisesRegex(ValueError, "requires provenance and issue viability"):
            build_target_exports(self.root, self.manifest, self.collected,
                                 review_rows=self.review, review_sha256="a" * 64,
                                 review_kind="human")
        for row in self.review:
            row["issue_control_viability"] = "yes"
        files, decisions = build_target_exports(
            self.root, self.manifest, self.collected,
            review_rows=self.review, review_sha256="a" * 64,
            review_kind="human", review_provenance_sha256="b" * 64)
        self.assertEqual(decisions[0]["status"], "exported")
        self.assertIn("quality_review_provenance_sha256", next(
            content for name, content in files.items() if name.endswith(".py.json")))

    def test_rejects_changed_frozen_target_hash(self):
        result = json.loads(self.result_path.read_text(encoding="utf-8"))
        result["frozen_target_sha256"] = "0" * 64
        self.result_path.write_text(json.dumps(result) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "differs from frozen"):
            build_target_exports(self.root, self.manifest, self.collected)


if __name__ == "__main__":
    unittest.main()
