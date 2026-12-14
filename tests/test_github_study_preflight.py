from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from differential_feedback.github_study_preflight import smoke_github_source_cohort


ID = "pytest-dev__pytest-9001"
URL = "https://github.com/pytest-dev/pytest/issues/8900"


class GithubStudyPreflightTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.declaration = {"sources": [{"instance_id": ID, "issue_url": URL}]}
        self.approved = SimpleNamespace(repo="pytest-dev/pytest",
                                        base_commit="a" * 40,
                                        image_id="sha256:" + "b" * 64,
                                        fixed_patch_sha256="c" * 64)
        self.checked = {"repo": self.approved.repo,
                        "base_commit": self.approved.base_commit,
                        "image_id": self.approved.image_id,
                        "fixed_patch_sha256": self.approved.fixed_patch_sha256,
                        "image_ready": True, "image_failure_reason": None,
                        "source_ready": True, "fixed_patch_ready": True,
                        "ready_to_register": True}

    def test_ready_cohort_runs_both_docker_smokes(self):
        with patch("differential_feedback.github_study_preflight.load_approved_issue",
                   return_value=self.approved), \
             patch("differential_feedback.github_study_preflight.prepare_swt_instance_onboarding",
                   return_value=self.checked) as prepare:
            report = smoke_github_source_cohort(self.root, self.declaration)
        self.assertTrue(report[0]["ready"])
        prepare.assert_called_once_with(self.root, ID, self.approved.image_id, URL)

    def test_missing_fixed_smoke_or_binding_mismatch_stops_batch(self):
        with patch("differential_feedback.github_study_preflight.load_approved_issue",
                   return_value=self.approved), \
             patch("differential_feedback.github_study_preflight.prepare_swt_instance_onboarding",
                   return_value=self.checked | {"fixed_patch_ready": False,
                                                "ready_to_register": False}):
            with self.assertRaisesRegex(ValueError, "Docker buggy/fixed smoke failed"):
                smoke_github_source_cohort(self.root, self.declaration)
        with patch("differential_feedback.github_study_preflight.load_approved_issue",
                   return_value=self.approved), \
             patch("differential_feedback.github_study_preflight.prepare_swt_instance_onboarding",
                   return_value=self.checked | {"base_commit": "d" * 40}):
            with self.assertRaisesRegex(ValueError, "binding differs"):
                smoke_github_source_cohort(self.root, self.declaration)


if __name__ == "__main__":
    unittest.main()
