from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from differential_feedback.retrieval_audit import (
    audit_retrieval, parse_python_fix_hunks, render_retrieval_audit,
)


ROOT = Path(__file__).resolve().parents[1]
ISSUE = "pytest-dev__pytest-9001"
PATCH = ("diff --git a/src/_pytest/example.py b/src/_pytest/example.py\n"
         "--- a/src/_pytest/example.py\n+++ b/src/_pytest/example.py\n"
         "@@ -10,5 +10,6 @@ def example():\n"
         " context\n"
         "diff --git a/src/_pytest/missed.py b/src/_pytest/missed.py\n"
         "@@ -30,0 +31,2 @@\n")


class RetrievalAuditTests(unittest.TestCase):
    def test_patch_parser_bounds_and_zero_line_anchor(self):
        self.assertEqual(parse_python_fix_hunks(PATCH), {
            "src/_pytest/example.py": [(10, 14)],
            "src/_pytest/missed.py": [(30, 30)],
        })
        with self.assertRaisesRegex(ValueError, "unsafe diff path"):
            parse_python_fix_hunks("diff --git a/../escape.py b/../escape.py\n@@ -1 +1 @@\n")
        with self.assertRaisesRegex(ValueError, "malformed hunk"):
            parse_python_fix_hunks("diff --git a/a.py b/a.py\n@@ impossible @@\n")

    def test_audits_selected_files_and_snippet_hunks_by_hash(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder) / "project"
            (root / "runs/generation").mkdir(parents=True)
            context = {"base_commit": "a" * 40, "files": [
                {"path": "src/_pytest/example.py", "blob_sha256": "b" * 64,
                 "snippet": "10: beginning\n11: changed line\n12: ending"},
            ]}
            issue = {"instance_id": ISSUE}
            for arm in ("baseline", "differential"):
                path = root / "runs/generation" / f"{arm}.json"
                path.write_text(json.dumps({"instance_id": ISSUE,
                                            "buggy_source_context": context}), encoding="utf-8")
                issue[arm] = {"run_artifact": f"runs/generation/{arm}.json",
                              "source_run_sha256": sha256(path.read_bytes()).hexdigest()}
            manifest = {"study_id": "test_study", "validation_profile": "v4",
                        "issues": [issue]}
            with patch("differential_feedback.retrieval_audit.load_approved_issue",
                       return_value=object()), \
                 patch("differential_feedback.retrieval_audit.load_fixed_patch",
                       return_value=PATCH):
                result = audit_retrieval(root, manifest, "c" * 64)
            self.assertEqual(result["totals"]["fix_path_hits"], 1)
            self.assertEqual(result["totals"]["snippet_hunk_overlaps"], 1)
            self.assertEqual(result["issues"][0]["fix_path_misses"],
                             ["src/_pytest/missed.py"])
            self.assertIn("**1/2**", render_retrieval_audit(result))
            path.write_text("tampered", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "differs from manifest"):
                audit_retrieval(root, manifest, "c" * 64)


if __name__ == "__main__":
    unittest.main()
