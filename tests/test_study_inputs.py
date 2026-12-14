from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from differential_feedback.study_inputs import (
    bundle_bytes, validate_v4_input_bundle,
)

ROOT = Path(__file__).resolve().parents[1]


class StudyInputLockTests(unittest.TestCase):
    def test_frozen_bundle_detects_archive_and_current_input_drift(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            directory = root / "config" / "studies"
            directory.mkdir(parents=True)
            bundle = {"version": 1, "study_id": "holdout", "validation_profile": "v4",
                      "instance_ids": ["pytest-dev__pytest-1"],
                      "request_files": {"prompts/pair_generation_issue_only_v4.txt": "original"}}
            encoded = bundle_bytes(bundle)
            path = directory / "holdout.inputs.json"
            path.write_bytes(encoded)
            plan = {"study_id": "holdout", "validation_profile": "v4",
                    "instance_ids": bundle["instance_ids"],
                    "input_bundle_sha256": sha256(encoded).hexdigest()}
            self.assertEqual(validate_v4_input_bundle(root, plan, check_current=False),
                             bundle)
            with patch("differential_feedback.study_inputs.build_v4_input_bundle",
                       return_value={**bundle, "request_files": {"prompt": "changed"}}):
                with self.assertRaisesRegex(ValueError, "current generation inputs differ"):
                    validate_v4_input_bundle(root, plan, check_current=True)
            path.write_text(json.dumps({**bundle, "study_id": "other"}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "differs from plan"):
                validate_v4_input_bundle(root, plan, check_current=False)

    def test_v4_plan_requires_lock(self):
        with self.assertRaisesRegex(ValueError, "no frozen input bundle hash"):
            validate_v4_input_bundle(Path("."), {"study_id": "holdout"},
                                     check_current=False)


if __name__ == "__main__":
    unittest.main()
