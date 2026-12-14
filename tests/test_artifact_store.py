from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from differential_feedback.artifact_store import save_generation_run


ROOT = Path(__file__).resolve().parents[1]


class ArtifactStoreTests(unittest.TestCase):
    def test_accepted_artifact_is_complete_and_digest_bound(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            directory = Path(folder)
            path = save_generation_run(directory, "issue-run-v2-20261112T000000Z-12345678.json",
                                       {"status": "accepted_on_buggy_revision", "attempts": [1]})
            self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["attempts"], [1])
            self.assertEqual(path.with_suffix(".sha256").read_text(encoding="ascii").strip(),
                             sha256(path.read_bytes()).hexdigest())
            self.assertEqual(list(directory.glob("*.pending")), [])

    def test_failed_publish_leaves_no_first_run_or_digest(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            directory = Path(folder)
            original_replace = os.replace
            calls = 0
            def fail_second_replace(source, target):
                nonlocal calls
                calls += 1
                if calls == 2:
                    raise OSError("simulated interrupted publication")
                return original_replace(source, target)
            with patch("differential_feedback.artifact_store.os.replace",
                       side_effect=fail_second_replace):
                with self.assertRaisesRegex(OSError, "interrupted"):
                    save_generation_run(directory, "issue-run-v2-20261112T000000Z-12345678.json",
                                        {"status": "accepted_on_buggy_revision"})
            self.assertEqual(list(directory.iterdir()), [])

    def test_rejected_artifact_has_no_digest_and_destination_is_not_overwritten(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            directory = Path(folder)
            name = "issue-run-v2-20261112T000000Z-12345678.json"
            path = save_generation_run(directory, name, {"status": "revision_limit_reached"})
            self.assertFalse(path.with_suffix(".sha256").exists())
            original = path.read_bytes()
            with self.assertRaises(FileExistsError):
                save_generation_run(directory, name, {"status": "accepted_on_buggy_revision"})
            self.assertEqual(path.read_bytes(), original)
