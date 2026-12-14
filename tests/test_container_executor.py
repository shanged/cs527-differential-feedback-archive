import json
import hashlib
import subprocess
import sys
import unittest
from unittest.mock import patch

from differential_feedback.bounded_process import BoundedResult
from differential_feedback.candidate import parse_candidate_object
from differential_feedback.container_executor import (
    _BOOTSTRAP, _TRACE_PLUGIN, run_fixed_target_in_container, run_member_in_container,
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
        compile(_TRACE_PLUGIN, "<trace-plugin>", "exec")

    def test_trace_keeps_nested_stderr_and_checked_failure(self):
        namespace = {"__name__": "diff_feedback_test_trace"}
        exec(_TRACE_PLUGIN, namespace)
        argv = ["python", "-m", "pytest", "test_inner.py"]
        expected = subprocess.CompletedProcess(argv, 5, b"", b"no tests ran")
        namespace["_original_run"] = lambda *args, **kwargs: expected
        self.assertIs(namespace["_observed_run"](argv), expected)
        self.assertEqual(namespace["_events"][-1],
                         {"returncode": 5, "output_tail": "no tests ran",
                          "reported_collected_count": 0})
        error = subprocess.CalledProcessError(5, argv, output=b"", stderr=b"no tests ran")
        def checked(*args, **kwargs):
            raise error
        namespace["_original_run"] = checked
        with self.assertRaises(subprocess.CalledProcessError):
            namespace["_observed_run"](argv, check=True)
        self.assertEqual(namespace["_events"][-1],
                         {"returncode": 5, "output_tail": "no tests ran",
                          "reported_collected_count": 0})

    def test_trace_observes_direct_popen_without_duplicate_run_event(self):
        namespace = {"__name__": "diff_feedback_test_trace"}
        exec(_TRACE_PLUGIN, namespace)
        argv = [sys.executable, "-m", "pytest", "--version"]
        namespace["pytest_configure"](None)
        try:
            process = subprocess.Popen(argv, stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE)
            stdout, stderr = process.communicate(timeout=10)
            self.assertEqual(len(namespace["_events"]), 1)
            self.assertEqual(namespace["_events"][0]["returncode"], process.returncode)
            self.assertTrue(stdout or stderr)
            namespace["_events"].clear()
            completed = subprocess.run(argv, capture_output=True, timeout=10)
            self.assertEqual(len(namespace["_events"]), 1)
            self.assertEqual(namespace["_events"][0]["returncode"], completed.returncode)
            namespace["_events"].clear()
            with subprocess.Popen(argv, stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL) as waited:
                waited.wait(timeout=10)
            self.assertEqual(len(namespace["_events"]), 1)
            self.assertEqual(namespace["_events"][0]["returncode"], waited.returncode)
        finally:
            namespace["pytest_unconfigure"](None)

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
    def test_v2_retains_bounded_runner_output_and_v1_does_not(self, run):
        run.return_value = transport({"kind": "result", "exit_code": 1,
                                      "junit_xml": FAILED_XML,
                                      "output_tail": "nested subprocess reported no tests ran"})
        plan = ContainerPlan(IMAGE_ID)
        source = "def test_one():\n    assert False\n"
        v2 = run_member_in_container(plan, source, COMMIT, "target", evidence_profile="v2")
        v1 = run_member_in_container(plan, source, COMMIT, "target")
        self.assertEqual(v2.runner_output_tail, "nested subprocess reported no tests ran")
        self.assertEqual(v1.runner_output_tail, "")
        run.return_value = transport({"kind": "result", "exit_code": 1,
                                      "junit_xml": FAILED_XML,
                                      "output_tail": "x" * 12_001})
        invalid = run_member_in_container(plan, source, COMMIT, "target", evidence_profile="v2")
        self.assertEqual(invalid.outcome, Outcome.ERROR)
        with self.assertRaisesRegex(ValueError, "evidence profile"):
            run_member_in_container(plan, source, COMMIT, "target", evidence_profile="v3")

    @patch("differential_feedback.container_executor.run_fixed_python_container")
    def test_v2_records_bounded_nested_pytest_return_code(self, run):
        event = {"returncode": 5, "output_tail": "no tests ran",
                 "reported_collected_count": 0}
        run.return_value = transport({"kind": "result", "exit_code": 1,
                                      "junit_xml": FAILED_XML,
                                      "nested_pytest_runs": [event]})
        plan = ContainerPlan(IMAGE_ID)
        source = "def test_one():\n    assert False\n"
        execution = run_member_in_container(plan, source, COMMIT, "target",
                                            evidence_profile="v2")
        self.assertEqual(execution.nested_pytest_runs, (event,))
        sent = json.loads(run.call_args.args[2])
        self.assertEqual(sent["evidence_profile"], "v2")
        self.assertIn("pytest_unconfigure", sent["trace_plugin"])
        run.return_value = transport({"kind": "result", "exit_code": 1,
                                      "junit_xml": FAILED_XML,
                                      "nested_pytest_runs": [{"returncode": "5",
                                                               "output_tail": "no tests ran"}]})
        invalid = run_member_in_container(plan, source, COMMIT, "target",
                                          evidence_profile="v2")
        self.assertEqual(invalid.outcome, Outcome.ERROR)
        run.return_value = transport({"kind": "result", "exit_code": 1,
                                      "junit_xml": FAILED_XML,
                                      "nested_pytest_runs": [{"returncode": 5,
                                                               "output_tail": "no tests ran",
                                                               "reported_collected_count": True}]})
        invalid = run_member_in_container(plan, source, COMMIT, "target",
                                          evidence_profile="v2")
        self.assertEqual(invalid.outcome, Outcome.ERROR)

    def test_trace_reports_only_explicit_collection_counts(self):
        from differential_feedback.container_executor import _TRACE_PLUGIN
        namespace = {}
        exec(_TRACE_PLUGIN, namespace)
        record = namespace["_record"]
        record(["python", "-m", "pytest"], 5,
               "no tests ran in 0.00s", "")
        record(["python", "-m", "pytest"], 1,
               "collected 2 items\n1 failed, 1 passed", "")
        record(["python", "-m", "pytest", "-q"], 0, "1 passed", "")
        self.assertEqual(namespace["_events"][0]["reported_collected_count"], 0)
        self.assertEqual(namespace["_events"][1]["reported_collected_count"], 2)
        self.assertNotIn("reported_collected_count", namespace["_events"][2])

    def test_trace_recognizes_only_simple_shell_pytest_commands(self):
        namespace = {}
        exec(_TRACE_PLUGIN, namespace)
        record = namespace["_record"]
        record("python -m pytest -q test_inner.py", 5, "no tests ran", "")
        record("python -m pytest test_inner.py; echo done", 5, "no tests ran", "")
        record("echo -m pytest test_inner.py", 5, "no tests ran", "")
        self.assertEqual(len(namespace["_events"]), 1)
        self.assertEqual(namespace["_events"][0]["reported_collected_count"], 0)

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
