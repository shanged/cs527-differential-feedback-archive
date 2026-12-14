import json
import unittest
from unittest.mock import patch

from differential_feedback.bounded_process import BoundedResult
from differential_feedback.container_plan import ContainerPlan
from differential_feedback.container_transport import ContainerTransportResult
from differential_feedback.dataset import PublicIssueContext
from differential_feedback.openai_generation import OneShotConfig, prepare_request
from differential_feedback.source_context import _SOURCE_SCRIPT, query_from_issue, retrieve_buggy_source_context


COMMIT = "a" * 40
ISSUE = PublicIssueContext("pytest-dev__pytest-1", "pytest-dev/pytest", COMMIT,
                           "INTERNALERROR in __repr__. Traceback: src/_pytest/_io/saferepr.py")
PLAN = ContainerPlan("sha256:" + "b" * 64)
CONFIG = OneShotConfig("gpt-5.6-luna", 20_000, 4_000, 0.025, 0.25, 1.20)


class SourceContextTests(unittest.TestCase):
    def test_container_retriever_compiles(self):
        compile(_SOURCE_SCRIPT, "<source-retriever>", "exec")

    def test_query_prioritizes_issue_identifiers_and_repo_paths(self):
        statement = ("INTERNALERROR when __repr__ raises. Session traceback:\n"
                     "File /usr/lib/site-packages/_pytest/_io/saferepr.py, line 8\n"
                     "File /usr/lib/pluggy/hooks.py, line 12")
        query = query_from_issue(statement)
        self.assertIn("repr", query["terms"])
        self.assertNotIn("site", query["terms"])
        self.assertIn("_pytest/_io/saferepr.py", query["path_hints"])
        self.assertNotIn("usr/lib/pluggy/hooks.py", query["path_hints"])

    def test_query_extracts_cli_option_without_repeating_it(self):
        query = query_from_issue("Display fixture scope with --fixtures; --fixtures omits it")
        self.assertEqual(query["options"], ["--fixtures"])

    @patch("differential_feedback.source_context.run_fixed_python_container")
    def test_retrieval_contract_is_bounded_and_uses_exact_commit(self, container):
        body = {"kind": "context", "base_commit": COMMIT,
                "files": [{"path": "src/_pytest/_io/saferepr.py",
                           "blob_sha256": "c" * 64, "snippet": "10: def saferepr(obj):"}]}
        container.return_value = ContainerTransportResult(
            BoundedResult(0, json.dumps(body).encode(), b"", False, False), PLAN.image_id)
        context = retrieve_buggy_source_context(PLAN, ISSUE)
        self.assertEqual(context["base_commit"], COMMIT)
        self.assertEqual(context["files"][0]["path"], "src/_pytest/_io/saferepr.py")
        payload = json.loads(container.call_args.args[2])
        self.assertEqual(payload["base_commit"], COMMIT)
        self.assertNotIn("patch", payload)

    @patch("differential_feedback.source_context.run_fixed_python_container")
    def test_rejects_mismatched_commit_or_unsafe_path(self, container):
        for body in (
            {"kind": "context", "base_commit": "d" * 40, "files": []},
            {"kind": "context", "base_commit": COMMIT,
             "files": [{"path": "../gold.py", "blob_sha256": "c" * 64, "snippet": "x"}]},
        ):
            container.return_value = ContainerTransportResult(
                BoundedResult(0, json.dumps(body).encode(), b"", False, False), PLAN.image_id)
            with self.assertRaises(RuntimeError):
                retrieve_buggy_source_context(PLAN, ISSUE)

    def test_generation_request_includes_same_buggy_context_without_gold_fields(self):
        context = {"base_commit": COMMIT, "files": [
            {"path": "src/_pytest/_io/saferepr.py", "blob_sha256": "c" * 64,
             "snippet": "10: def saferepr(obj):"}]}
        schema = {"type": "object", "properties": {}, "required": [],
                  "additionalProperties": False}
        initial, _ = prepare_request(ISSUE, "Generate.", schema, CONFIG,
                                     source_context=context)
        revision, _ = prepare_request(ISSUE, "Revise.", schema, CONFIG,
                                      source_context=context,
                                      revision_context={"feedback": {"kind": "static_validation"}})
        initial_input = json.loads(initial["input"])
        revision_input = json.loads(revision["input"])
        self.assertEqual(initial_input["buggy_source_context"], context)
        self.assertEqual(revision_input["buggy_source_context"], context)
        self.assertNotIn("gold_patch", initial_input)
        self.assertNotIn("gold_patch", revision_input)
        self.assertFalse(initial["store"])
        self.assertEqual(initial["tools"], [])

    def test_source_context_must_match_buggy_revision(self):
        schema = {"type": "object", "properties": {}, "required": [],
                  "additionalProperties": False}
        with self.assertRaisesRegex(ValueError, "buggy revision"):
            prepare_request(ISSUE, "Generate.", schema, CONFIG,
                            source_context={"base_commit": "d" * 40, "files": []})


if __name__ == "__main__":
    unittest.main()
