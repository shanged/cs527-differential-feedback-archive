import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from differential_feedback.approved_issues import ApprovedIssue, load_approved_issue
from differential_feedback.fixed_verification import load_fixed_patch, verify_fixed_binding
from differential_feedback.models import Outcome, TestExecution
from differential_feedback.swt_onboarding import prepare_swt_onboarding, register_swt_issue


ROOT = Path(__file__).resolve().parents[1]
URL = "https://github.com/pytest-dev/pytest/issues/9001"
ISSUE_ID = "pytest-dev__pytest-9001"
COMMIT = "a" * 40
IMAGE = "sha256:" + "b" * 64
PATCH = "diff --git a/src/_pytest/example.py b/src/_pytest/example.py\n"


class SwtOnboardingTests(unittest.TestCase):
    def _workspace(self, folder):
        project = Path(folder) / "differential-feedback"
        (project / "config").mkdir(parents=True)
        shutil.copyfile(ROOT / "config/approved_issues.json",
                        project / "config/approved_issues.json")
        metadata = (Path(folder) / "research/issue2test/issue_to_test_generation/results"
                    / "swt_lite_instances.json")
        metadata.parent.mkdir(parents=True)
        metadata.write_text(json.dumps([{"instance_id": ISSUE_ID,
                                         "repo": "pytest-dev/pytest",
                                         "base_commit": COMMIT,
                                         "problem_statement": "A public pytest issue",
                                         "patch": PATCH}]), encoding="utf-8")
        return project, metadata

    def test_new_pinned_issue_can_be_registered_and_fixed_patch_checked(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            project, metadata = self._workspace(folder)
            with patch("differential_feedback.swt_onboarding.inspect_local_image",
                       return_value={"ok": True}), \
                 patch("differential_feedback.swt_onboarding.run_member_in_container",
                       return_value=TestExecution("target", Outcome.PASSED, 0)) as smoke, \
                 patch("differential_feedback.swt_onboarding.run_fixed_target_in_container",
                       return_value=TestExecution("target", Outcome.PASSED, 0)) as fixed_smoke:
                prepared = prepare_swt_onboarding(project, URL, IMAGE)
            self.assertTrue(prepared["ready_to_register"])
            self.assertTrue(prepared["fixed_patch_ready"])
            self.assertEqual(smoke.call_count, 1)
            self.assertEqual(fixed_smoke.call_count, 1)
            registry = register_swt_issue(project, prepared)
            approved = load_approved_issue(registry, ISSUE_ID)
            self.assertEqual(approved.base_commit, COMMIT)
            self.assertEqual(verify_fixed_binding(approved), approved.fixed_patch_sha256)
            self.assertEqual(load_fixed_patch(metadata, approved), PATCH)
            with self.assertRaisesRegex(ValueError, "already in"):
                register_swt_issue(project, prepared)
            self.assertFalse(registry.with_name(registry.name + ".lock").exists())

    def test_unavailable_image_or_unsupported_repository_cannot_register(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            project, _ = self._workspace(folder)
            registry = project / "config/approved_issues.json"
            before = registry.read_bytes()
            with patch("differential_feedback.swt_onboarding.inspect_local_image",
                       return_value={"ok": False, "reason": "unavailable"}), \
                 patch("differential_feedback.swt_onboarding.run_member_in_container") as smoke:
                prepared = prepare_swt_onboarding(project, URL, IMAGE)
            self.assertFalse(prepared["ready_to_register"])
            smoke.assert_not_called()
            with self.assertRaisesRegex(ValueError, "preflight"):
                register_swt_issue(project, prepared)
            self.assertEqual(registry.read_bytes(), before)
            with self.assertRaisesRegex(ValueError, "supports pytest"):
                prepare_swt_onboarding(project,
                                       "https://github.com/other/repo/issues/9001", IMAGE)

    def test_failed_fixed_smoke_blocks_registration(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            project, _ = self._workspace(folder)
            with patch("differential_feedback.swt_onboarding.inspect_local_image",
                       return_value={"ok": True}), \
                 patch("differential_feedback.swt_onboarding.run_member_in_container",
                       return_value=TestExecution("target", Outcome.PASSED, 0)), \
                 patch("differential_feedback.swt_onboarding.run_fixed_target_in_container",
                       return_value=TestExecution("target", Outcome.ERROR, 1)):
                prepared = prepare_swt_onboarding(project, URL, IMAGE)
            self.assertTrue(prepared["source_ready"])
            self.assertFalse(prepared["fixed_patch_ready"])
            self.assertFalse(prepared["ready_to_register"])
            with self.assertRaisesRegex(ValueError, "preflight"):
                register_swt_issue(project, prepared)

    def test_legacy_fixed_binding_rejects_added_conflicting_hash(self):
        approved = load_approved_issue(ROOT / "config/approved_issues.json",
                                       "pytest-dev__pytest-7432")
        changed = ApprovedIssue(approved.instance_id, approved.repo,
                                approved.base_commit, approved.image_id,
                                approved.runner, "0" * 64)
        with self.assertRaisesRegex(ValueError, "audited fixed source"):
            verify_fixed_binding(changed)


if __name__ == "__main__":
    unittest.main()
