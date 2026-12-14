from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from differential_feedback.dataset import PublicIssueContext
from differential_feedback.swt_github_source import (
    build_swt_github_binding, load_swt_github_binding,
    write_swt_github_binding,
)


ROOT = Path(__file__).resolve().parents[1]
INSTANCE = "pytest-dev__pytest-5227"
ISSUE_URL = "https://github.com/pytest-dev/pytest/issues/5214"
COMMIT = "a" * 40
PROBLEM = "Improve default logging format\nThe logger name should appear.\n"


class SwtGithubSourceTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(dir=ROOT / "tests")
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name) / "project"
        (self.root / "config").mkdir(parents=True)
        self.approved = SimpleNamespace(repo="pytest-dev/pytest", base_commit=COMMIT)
        self.public = PublicIssueContext(INSTANCE, "pytest-dev/pytest", COMMIT, PROBLEM)
        self.issue = {"number": 5214, "title": "Improve default logging format",
                      "body": "The logger name should appear.", "html_url": ISSUE_URL}
        self.commit = {"sha": COMMIT}

    def _fetch(self, url):
        return self.issue if "/issues/" in url else self.commit

    def test_linked_issue_not_pr_number_binds_exact_report(self):
        with patch("differential_feedback.swt_github_source.load_approved_issue",
                   return_value=self.approved), \
             patch("differential_feedback.swt_github_source.load_public_issue_context",
                   return_value=self.public):
            binding = build_swt_github_binding(self.root, INSTANCE, ISSUE_URL, self._fetch)
            self.assertEqual(binding["issue_number"], 5214)
            self.assertEqual(binding["instance_id"], INSTANCE)
            self.assertEqual(binding["problem_statement_sha256"],
                             sha256(PROBLEM.encode()).hexdigest())
            path = write_swt_github_binding(self.root, binding)
            self.assertEqual(write_swt_github_binding(self.root, binding), path)
            loaded = load_swt_github_binding(self.root, path, INSTANCE)
            self.assertEqual(loaded.problem_statement, PROBLEM)
            with self.assertRaisesRegex(ValueError, "differs"):
                write_swt_github_binding(self.root, binding | {"issue_number": 9999})

    def test_mismatched_issue_text_and_pull_request_are_rejected(self):
        with patch("differential_feedback.swt_github_source.load_approved_issue",
                   return_value=self.approved), \
             patch("differential_feedback.swt_github_source.load_public_issue_context",
                   return_value=self.public):
            self.issue["body"] = "Changed text."
            with self.assertRaisesRegex(ValueError, "differs from benchmark report"):
                build_swt_github_binding(self.root, INSTANCE, ISSUE_URL, self._fetch)
            self.issue["body"] = "The logger name should appear."
            self.issue["pull_request"] = {}
            with self.assertRaisesRegex(ValueError, "not the requested issue"):
                build_swt_github_binding(self.root, INSTANCE, ISSUE_URL, self._fetch)

    def test_tampered_archived_text_is_rejected(self):
        with patch("differential_feedback.swt_github_source.load_approved_issue",
                   return_value=self.approved), \
             patch("differential_feedback.swt_github_source.load_public_issue_context",
                   return_value=self.public):
            path = write_swt_github_binding(
                self.root, build_swt_github_binding(
                    self.root, INSTANCE, ISSUE_URL, self._fetch))
            data = json.loads(path.read_text(encoding="utf-8"))
            data["problem_statement"] = "Changed report.\n"
            data["problem_statement_sha256"] = sha256(
                data["problem_statement"].encode()).hexdigest()
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "differs from approved benchmark"):
                load_swt_github_binding(self.root, path, INSTANCE)


if __name__ == "__main__":
    unittest.main()
