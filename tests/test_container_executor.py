import json
import hashlib
import unittest
from unittest.mock import patch

from differential_feedback.bounded_process import BoundedResult
from differential_feedback.candidate import parse_candidate_object
from differential_feedback.container_executor import (
    _BOOTSTRAP, run_fixed_target_in_container, run_member_in_container,
    run_pair_in_container,
)
from differential_feedback.container_plan import ContainerPlan
from differential_feedback.container_transport import ContainerTransportResult
from differential_feedback.models import Outcome


IMAGE_ID = "sha256:" + "a" * 64
COMMIT = "b" * 40
PASSED_XML = '<testsuite tests="1" failures="0" errors="0" skipped="0"><testcase name="test_one" /></testsuite>'
FAILED_XML = '<testsuite tests="1" failures="1" errors="0" skipped="0"><testcase name="test_one"><failure message="expected">AssertionError: expected</failure></testcase></testsuite>'


def transport(message, *, code=0, timed_out=False):
    return ContainerTransportResult(
        BoundedResult(code, json.dumps(message).encode(), b"", timed_out, False), IMAGE_ID,
    )


class ContainerExecutorTests(unittest.TestCase):
    def test_fixed_bootstrap_compiles(self):
        compile(_BOOTSTRAP, "<container-bootstrap>", "exec")

    @patch("differential_feedback.container_executor.run_fixed_python_container")
    def test_failed_and_passed_single_test_reports(self, run):
        run.side_effect = [
            transport({"kind": "result", "exit_code": 1, "junit_xml": FAILED_XML}),
            transport({"kind": "result", "exit_code": 0, "junit_xml": PASSED_XML}),
        ]
        plan = ContainerPlan(IMAGE_ID)
        source = "def test_one():\n    assert True\n"
        target = run_member_in_container(plan, source, COMMIT, "target")
        control = run_member_in_container(plan, source, COMMIT, "control")
        self.assertEqual(target.outcome, Outcome.FAILED)
        self.assertIn("AssertionError", target.stderr)
        self.assertEqual(control.outcome, Outcome.PASSED)
        sent = json.loads(run.call_args.args[2])
        self.assertEqual(sent["expected_commit"], COMMIT)
        self.assertEqual(sent["source"], source)
        self.assertNotIn(source, run.call_args.args[1])

    @patch("differential_feedback.container_executor.run_fixed_python_container")
    def test_revision_mismatch_or_malformed_report_is_infrastructure(self, run):
        run.side_effect = [
            transport({"kind": "infrastructure", "reason": "revision_mismatch"}),
            transport({"kind": "result", "exit_code": 0, "junit_xml": "<bad"}),
        ]
        plan = ContainerPlan(IMAGE_ID)
        source = "def test_one():\n    assert True\n"
        first = run_member_in_container(plan, source, COMMIT, "target")
        second = run_member_in_container(plan, source, COMMIT, "control")
        self.assertEqual(first.outcome, Outcome.ERROR)
        self.assertIn("revision_mismatch", first.stderr)
        self.assertEqual(second.outcome, Outcome.ERROR)

    @patch("differential_feedback.container_executor.run_fixed_python_container")
    def test_timeout_is_never_counted_as_failure(self, run):
        run.return_value = transport({"kind": "timeout"})
        result = run_member_in_container(ContainerPlan(IMAGE_ID),
                                         "def test_one():\n    assert True\n", COMMIT, "target")
        self.assertEqual(result.outcome, Outcome.TIMEOUT)

    @patch("differential_feedback.container_executor.run_fixed_python_container")
    def test_missing_junit_diagnostic_remains_infrastructure(self, run):
        run.return_value = transport({
            "kind": "infrastructure", "reason": "missing_junit",
            "diagnostic": "ModuleNotFoundError: example", "exit_code": 1,
        })
        result = run_member_in_container(ContainerPlan(IMAGE_ID),
                                         "def test_one():\n    assert True\n", COMMIT, "target")
        self.assertEqual(result.outcome, Outcome.ERROR)
        self.assertIn("ModuleNotFoundError", result.stderr)

    @patch("differential_feedback.container_executor.run_fixed_python_container")
    def test_pair_uses_two_fresh_transport_calls(self, run):
        run.side_effect = [
            transport({"kind": "result", "exit_code": 1, "junit_xml": FAILED_XML}),
            transport({"kind": "result", "exit_code": 0, "junit_xml": PASSED_XML}),
        ]
        candidate = parse_candidate_object({
            "target_test": "def test_one():\n    assert False\n",
            "control_test": "def test_one():\n    assert True\n",
            "intended_delta": "Only the asserted condition changes.",
            "expected_buggy_behavior": {"target": "fails", "control": "passes"},
        })
        observed = run_pair_in_container(ContainerPlan(IMAGE_ID), candidate, "issue-1", 1, COMMIT)
        self.assertEqual((observed.target.outcome, observed.control.outcome),
                         (Outcome.FAILED, Outcome.PASSED))
        self.assertEqual(run.call_count, 2)

    @patch("differential_feedback.container_executor.run_fixed_python_container")
    def test_fixed_target_sends_only_frozen_source_and_pinned_patch(self, run):
        run.return_value = transport({"kind": "result", "exit_code": 0, "junit_xml": PASSED_XML})
        source = "def test_one():\n    assert True\n"
        gold_patch = "diff --git a/a.py b/a.py\n"
        digest = hashlib.sha256(gold_patch.encode()).hexdigest()
        result = run_fixed_target_in_container(ContainerPlan(IMAGE_ID), source,
                                               COMMIT, gold_patch, digest)
        self.assertEqual(result.outcome, Outcome.PASSED)
        payload = json.loads(run.call_args.args[2])
        self.assertEqual(payload["source"], source)
        self.assertEqual(payload["fixed_patch"], gold_patch)
        self.assertEqual(payload["fixed_patch_sha256"], digest)
        self.assertNotIn(gold_patch, run.call_args.args[1])
        with self.assertRaisesRegex(ValueError, "pinned SHA-256"):
            run_fixed_target_in_container(ContainerPlan(IMAGE_ID), source,
                                          COMMIT, gold_patch, "0" * 64)
        self.assertEqual(run.call_count, 1)


if __name__ == "__main__":
    unittest.main()
