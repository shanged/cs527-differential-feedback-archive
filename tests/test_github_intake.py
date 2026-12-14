import io
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from differential_feedback.github_intake import (
    approved_issue_id, build_issue_snapshot, load_issue_snapshot,
    parse_github_issue_url, snapshot_path, write_issue_snapshot,
)


ROOT = Path(__file__).resolve().parents[1]
URL = "https://github.com/ExampleOrg/SampleRepo/issues/42"
COMMIT = "a" * 40


def responses():
    issue = {"number": 42, "title": "Broken behavior", "body": "Expected X, got Y.",
             "html_url": URL, "patch": "MUST NOT ENTER PROMPT"}
    commit = {"sha": COMMIT, "commit": {"message": "Commit metadata"}}
    return issue, commit


class GithubIntakeTests(unittest.TestCase):
    def test_strict_url_parsing_and_approved_alias(self):
        self.assertEqual(parse_github_issue_url(URL),
                         ("exampleorg/samplerepo", 42,
                          "https://github.com/exampleorg/samplerepo/issues/42"))
        self.assertEqual(approved_issue_id(URL), "exampleorg__samplerepo-42")
        self.assertEqual(approved_issue_id("pytest-dev__pytest-7432"),
                         "pytest-dev__pytest-7432")
        for bad in ("http://github.com/a/b/issues/42", "https://github.com.evil/a/b/issues/42",
                    "https://github.com/a/b/pull/42", "https://github.com/a/b/issues/42?q=x",
                    "https://github.com/a/b/issues/42#x", "https://github.com/a/b/issues/%34%32",
                    "https://github.com/a/../issues/42", "https://github.com/a/b/issues/0"):
            with self.subTest(url=bad), self.assertRaises(ValueError):
                parse_github_issue_url(bad)

    def test_frozen_snapshot_excludes_untrusted_extra_fields_and_checks_commit(self):
        issue, commit = responses()
        fetched = []
        def fetch(url):
            fetched.append(url)
            return issue if "/issues/" in url else commit
        snapshot = build_issue_snapshot(URL, COMMIT, fetch)
        self.assertEqual(len(fetched), 2)
        self.assertEqual(snapshot["repo"], "exampleorg/samplerepo")
        self.assertEqual(snapshot["base_commit"], COMMIT)
        self.assertIn("Expected X, got Y", snapshot["problem_statement"])
        self.assertNotIn("MUST NOT ENTER PROMPT", json.dumps(snapshot))
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            path = write_issue_snapshot(root, snapshot)
            self.assertEqual(path, snapshot_path(root, snapshot))
            self.assertEqual(load_issue_snapshot(root, path).problem_statement,
                             snapshot["problem_statement"])
            self.assertEqual(write_issue_snapshot(root, snapshot), path)
            with self.assertRaisesRegex(ValueError, "differs"):
                write_issue_snapshot(root, snapshot | {"problem_statement": "edited"})
        with self.assertRaisesRegex(ValueError, "exact buggy commit"):
            build_issue_snapshot(URL, "b" * 40, fetch)

    def test_pull_request_and_mismatched_issue_are_rejected(self):
        issue, commit = responses()
        for altered in (issue | {"pull_request": {}}, issue | {"number": 43},
                        issue | {"html_url": "https://github.com/a/b/issues/42"}):
            with self.assertRaisesRegex(ValueError, "requested issue"):
                build_issue_snapshot(URL, COMMIT,
                                     lambda url: altered if "/issues/" in url else commit)

    def test_snapshot_can_render_issue_only_prompt_without_model_call(self):
        import differential_feedback.cli as cli
        issue, commit = responses()
        snapshot = build_issue_snapshot(URL, COMMIT,
                                        lambda url: issue if "/issues/" in url else commit)
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            project = Path(folder)
            (project / "prompts").mkdir()
            (project / "prompts/pair_generation_issue_only_v1.txt").write_text(
                "Generate a pair.", encoding="utf-8")
            path = write_issue_snapshot(project, snapshot)
            with patch.object(cli, "__file__", str(project / "src/differential_feedback/cli.py")), \
                 patch.object(sys, "argv", ["diff-feedback", "issue-prompt-intake", str(path)]), \
                 patch.object(cli, "post_once") as send, \
                 io.StringIO() as output, redirect_stdout(output):
                cli.main()
                rendered = output.getvalue()
            self.assertIn("Broken behavior", rendered)
            self.assertNotIn("MUST NOT ENTER PROMPT", rendered)
            send.assert_not_called()

    def test_offline_onboarding_labels_unverified_source_and_is_idempotent(self):
        spec = importlib.util.spec_from_file_location(
            "onboard_github_issue", ROOT / "scripts/onboard_github_issue.py")
        self.assertIsNotNone(spec)
        script = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(script)
        issue, commit = responses()
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            issue_file = root / "issue.json"
            commit_file = root / "commit.json"
            issue_file.write_text(json.dumps(issue), encoding="utf-8")
            commit_file.write_text(json.dumps(commit), encoding="utf-8")
            argv = ["onboard_github_issue.py", URL, COMMIT, "--write",
                    "--offline-issue-json", str(issue_file),
                    "--offline-commit-json", str(commit_file)]
            with patch.object(script, "ROOT", root), patch.object(sys, "argv", argv):
                for _ in range(2):
                    with io.StringIO() as output, redirect_stdout(output):
                        self.assertEqual(script.main(), 0)
                        result = json.loads(output.getvalue())
                    self.assertTrue(result["intake_ready"])
                    self.assertFalse(result["source_verified_online"])
                    self.assertFalse(result["ready_for_live_generation"])
                    saved = json.loads(Path(result["snapshot"]).read_text())
                    self.assertEqual(saved["source_verification"], "supplied_json_unverified")


if __name__ == "__main__":
    unittest.main()
