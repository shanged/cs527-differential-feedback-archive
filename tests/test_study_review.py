from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from differential_feedback.study_review import build_study_review_materials


ROOT = Path(__file__).resolve().parents[1]


class StudyReviewTests(unittest.TestCase):
    def test_fourteen_issues_produce_two_letter_labels_and_control_rows(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder) / "project"
            generation = root / "runs/generation"
            generation.mkdir(parents=True)
            issues = []
            for number in range(14):
                issue_id = f"pytest-dev__pytest-{1000 + number}"
                entry = {"instance_id": issue_id}
                for arm in ("baseline", "differential"):
                    path = generation / f"{number}-{arm}.json"
                    path.write_text(json.dumps({"status": "accepted_on_buggy_revision",
                                                "instance_id": issue_id,
                                                "configuration": arm}), encoding="utf-8")
                    entry[arm] = {"run_artifact": f"runs/generation/{path.name}",
                                  "source_run_sha256": sha256(path.read_bytes()).hexdigest()}
                issues.append(entry)
            manifest = {"study_id": "large_study", "validation_profile": "v2",
                        "issues": issues}
            def packets(run, issue, digest):
                result = {"target": f"target {digest}"}
                if run["configuration"] == "differential":
                    result["control"] = f"control {digest}"
                return result
            with patch("differential_feedback.study_review.load_public_issue_context",
                       side_effect=lambda _path, issue_id: SimpleNamespace(instance_id=issue_id)), \
                 patch("differential_feedback.study_review.build_review_packets",
                       side_effect=packets):
                files, worksheet = build_study_review_materials(root, manifest, "a" * 64)
            self.assertEqual(len(files), 42)
            self.assertIn("| AA | [Target AA]", worksheet)
            self.assertIn("| AB | [Target AB]", worksheet)
            self.assertEqual(worksheet.count("[Control "), 14)
            manifest["validation_profile"] = "v3"
            with patch("differential_feedback.study_review.load_public_issue_context",
                       side_effect=lambda _path, issue_id: SimpleNamespace(instance_id=issue_id)), \
                 patch("differential_feedback.study_review.build_review_packets",
                       side_effect=packets):
                v3_files, v3_worksheet = build_study_review_materials(
                    root, manifest, "a" * 64)
            self.assertEqual(v3_files, files)
            self.assertEqual(v3_worksheet, worksheet)
            manifest["validation_profile"] = "v4"
            manifest["input_bundle_sha256"] = "b" * 64
            frozen = {"public_issues": {
                item["instance_id"]: {
                    "instance_id": item["instance_id"], "repo": "pytest-dev/pytest",
                    "base_commit": "c" * 40, "problem_statement": "A reported bug",
                } for item in issues}}
            with patch("differential_feedback.study_review.validate_v4_input_bundle",
                       return_value=frozen), \
                 patch("differential_feedback.study_review.build_review_packets",
                       side_effect=packets):
                v4_files, v4_worksheet = build_study_review_materials(
                    root, manifest, "a" * 64)
            self.assertEqual(len(v4_files), 56)
            self.assertIn("## Stage 3: Issue-level control viability", v4_worksheet)
            self.assertEqual(v4_worksheet.count("[Issue report]"), 14)


if __name__ == "__main__":
    unittest.main()
