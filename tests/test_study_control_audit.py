from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from differential_feedback.study_control_audit import audit_study_controls


ROOT = Path(__file__).resolve().parents[1]


class StudyControlAuditTests(unittest.TestCase):
    def test_flags_source_dependent_oracle_and_binds_selected_run(self):
        base = ("def test_scope(tmp_path):\n"
                "    file = tmp_path / 'test_inner.py'\n"
                "    file.write_text('{scope}')\n"
                "    source = file.read_text()\n"
                "    assert ('session' in source) == ('session' in output)\n")
        run = {"instance_id": "issue-1", "status": "accepted_on_buggy_revision",
               "attempts": [{"analysis": {"candidate": {
                   "target_test": base.format(scope="session"),
                   "control_test": base.format(scope="function")}}}]}
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            directory = root / "runs/generation"
            directory.mkdir(parents=True)
            path = directory / "issue-1-run-v2-20261112T000000Z-12345678.json"
            path.write_text(json.dumps(run), encoding="utf-8")
            digest = sha256(path.read_bytes()).hexdigest()
            manifest = {"study_id": "prospective", "issues": [{
                "instance_id": "issue-1", "differential": {
                    "run_artifact": "runs/generation/" + path.name,
                    "source_run_sha256": digest}}]}
            report = audit_study_controls(root, manifest, "a" * 64)
            self.assertEqual(report["oracle_change_flags"], 1)
            self.assertEqual(report["flagged_pairs"], 1)
            self.assertEqual(report["issues"][0]["source_run_sha256"], digest)
            path.write_text(json.dumps(run) + " ", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "differs from audited manifest"):
                audit_study_controls(root, manifest, "a" * 64)


if __name__ == "__main__":
    unittest.main()
