import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from differential_feedback.approved_issues import load_approved_issue
from differential_feedback.dataset import load_public_issue_context
from differential_feedback.models import Outcome, TestExecution
from differential_feedback.swt_github_source import load_swt_github_binding
from differential_feedback.swt_issue_resolution import resolve_linked_swt_issue
from scripts.onboard_linked_swt_issue import onboard


ROOT = Path(__file__).resolve().parents[1]
INSTANCE = "pytest-dev__pytest-9001"  # fixing PR
URL = "https://github.com/pytest-dev/pytest/issues/8900"  # linked report
COMMIT = "a" * 40
IMAGE = "sha256:" + "b" * 64
REPORT = "Public issue title\nBuggy behavior details.\n"
PATCH = "diff --git a/src/_pytest/example.py b/src/_pytest/example.py\n"


class LinkedIssueResolutionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=ROOT / "tests")
        self.addCleanup(self.temp.cleanup)
        parent = Path(self.temp.name)
        self.root = parent / "differential-feedback"
        (self.root / "config").mkdir(parents=True)
        shutil.copyfile(ROOT / "config" / "approved_issues.json",
                        self.root / "config" / "approved_issues.json")
        self.metadata = (parent / "research" / "issue2test" /
                         "issue_to_test_generation" / "results" /
                         "swt_lite_instances.json")
        self.metadata.parent.mkdir(parents=True)
        self.row = {"instance_id": INSTANCE, "repo": "pytest-dev/pytest",
                    "base_commit": COMMIT, "problem_statement": REPORT,
                    "patch": PATCH}
        self.metadata.write_text(json.dumps([self.row]), encoding="utf-8")
        self.issue = {"number": 8900, "title": "Public issue title",
                      "body": "Buggy behavior details.", "html_url": URL}

    def fetch(self, url):
        return self.issue if "/issues/" in url else {"sha": COMMIT}

    def test_linked_issue_resolves_different_pr_and_onboards(self):
        source = resolve_linked_swt_issue(self.root, URL, COMMIT, self.fetch)
        self.assertEqual(source["instance_id"], INSTANCE)
        self.assertEqual(source["issue_url"], URL)
        with patch("differential_feedback.swt_onboarding.inspect_local_image",
                   return_value={"ok": True}), \
             patch("differential_feedback.swt_onboarding.run_member_in_container",
                   return_value=TestExecution("target", Outcome.PASSED, 0)), \
             patch("differential_feedback.swt_onboarding.run_fixed_target_in_container",
                   return_value=TestExecution("target", Outcome.PASSED, 0)):
            preview = onboard(self.root, URL, COMMIT, IMAGE, write=False,
                              fetch=self.fetch)
            self.assertTrue(preview["ready_to_register"])
            self.assertFalse(preview["written"])
            written = onboard(self.root, URL, COMMIT, IMAGE, write=True,
                              fetch=self.fetch)
            self.assertTrue(written["written"])
            original_binding = Path(written["source_binding"]).read_bytes()
            self.issue["updated_at"] = "2026-11-15T00:00:00Z"
            again = onboard(self.root, URL, COMMIT, IMAGE, write=True,
                            fetch=self.fetch)
            self.assertEqual(again["source_binding"], written["source_binding"])
            self.assertEqual(Path(written["source_binding"]).read_bytes(), original_binding)
        approved = load_approved_issue(self.root / "config" / "approved_issues.json",
                                       INSTANCE)
        self.assertEqual(approved.base_commit, COMMIT)
        context = load_swt_github_binding(self.root,
                                          Path(written["source_binding"]), INSTANCE)
        self.assertEqual(context.problem_statement, REPORT)

    def test_mismatch_ambiguity_and_pr_are_rejected(self):
        self.issue["body"] = "Changed report."
        with self.assertRaisesRegex(ValueError, "exactly one"):
            resolve_linked_swt_issue(self.root, URL, COMMIT, self.fetch)
        self.issue["body"] = "Buggy behavior details."
        self.metadata.write_text(json.dumps([self.row, self.row]), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "exactly one"):
            resolve_linked_swt_issue(self.root, URL, COMMIT, self.fetch)
        self.metadata.write_text(json.dumps([self.row]), encoding="utf-8")
        self.issue["pull_request"] = {}
        with self.assertRaisesRegex(ValueError, "not the requested issue"):
            resolve_linked_swt_issue(self.root, URL, COMMIT, self.fetch)

    def test_unavailable_image_is_reported_and_does_not_write(self):
        with patch("differential_feedback.swt_onboarding.inspect_local_image",
                   return_value={"ok": False, "reason": "Docker inaccessible"}):
            result = onboard(self.root, URL, COMMIT, IMAGE, write=True,
                             fetch=self.fetch)
        self.assertFalse(result["written"])
        self.assertEqual(result["image_failure_reason"], "Docker inaccessible")
        with self.assertRaisesRegex(ValueError, "not approved"):
            load_approved_issue(self.root / "config" / "approved_issues.json", INSTANCE)

    def test_actual_v4_report_resolves_with_mocked_public_response(self):
        instance_id = "pytest-dev__pytest-5227"
        metadata = (ROOT.parent / "research" / "issue2test" /
                    "issue_to_test_generation" / "results" /
                    "swt_lite_instances.json")
        public = load_public_issue_context(metadata, instance_id)
        title, body_with_newline = public.problem_statement.split("\n", 1)
        url = "https://github.com/pytest-dev/pytest/issues/5214"

        def fetch(url_requested):
            if "/issues/" in url_requested:
                return {"number": 5214, "title": title,
                        "body": body_with_newline[:-1], "html_url": url}
            return {"sha": public.base_commit}

        source = resolve_linked_swt_issue(ROOT, url, public.base_commit, fetch)
        self.assertEqual(source["instance_id"], instance_id)


if __name__ == "__main__":
    unittest.main()
