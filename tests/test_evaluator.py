import unittest
import sys
import tempfile
import json
from pathlib import Path

from differential_feedback import (
    Decision,
    Outcome,
    PairObservation,
    TestExecution,
    evaluate_pair,
    CommandSpec,
    SubprocessTestRunner,
    parse_junit_xml,
    IssueResult,
    paired_success_table,
    summarize_experiment,
    PairCandidate,
    validate_candidate,
)


def execution(name: str, outcome: Outcome, output: str = "") -> TestExecution:
    return TestExecution(
        name=name,
        outcome=outcome,
        exit_code=0 if outcome is Outcome.PASSED else 1,
        stdout=output,
    )


class EvaluatorTests(unittest.TestCase):
    def test_inconsistent_process_exit_cannot_accept_pair(self):
        for target_exit, control_exit in ((0, 0), (1, 1)):
            with self.subTest(target_exit=target_exit, control_exit=control_exit):
                observed = PairObservation(
                    "demo", 1,
                    TestExecution("target", Outcome.FAILED, target_exit),
                    TestExecution("control", Outcome.PASSED, control_exit),
                )
                self.assertIs(evaluate_pair(observed).decision,
                              Decision.RETRY_INFRASTRUCTURE)

    def test_primary_decisions(self):
        cases = [
            (Outcome.FAILED, Outcome.PASSED, Decision.ACCEPT_PAIR),
            (Outcome.PASSED, Outcome.PASSED, Decision.REVISE_TARGET),
            (Outcome.PASSED, Outcome.FAILED, Decision.RECONSIDER_CONTROL),
            (Outcome.ERROR, Outcome.PASSED, Decision.RETRY_INFRASTRUCTURE),
            (Outcome.SKIPPED, Outcome.PASSED, Decision.RETRY_INFRASTRUCTURE),
            (Outcome.PASSED, Outcome.TIMEOUT, Decision.RETRY_INFRASTRUCTURE),
        ]
        for target, control, expected in cases:
            with self.subTest(target=target, control=control):
                observation = PairObservation(
                    instance_id="demo",
                    iteration=1,
                    target=execution("target", target, "AssertionError: target"),
                    control=execution("control", control, "AssertionError: control"),
                )
                self.assertIs(evaluate_pair(observation).decision, expected)

    def test_matching_failures_point_to_shared_setup(self):
        observation = PairObservation(
            instance_id="demo",
            iteration=1,
            target=execution(
                "target", Outcome.FAILED, 'File "C:/tmp/a.py", line 22\nImportError: missing x'
            ),
            control=execution(
                "control", Outcome.FAILED, 'File "D:/other/b.py", line 91\nImportError: missing x'
            ),
        )
        self.assertIs(evaluate_pair(observation).decision, Decision.REVISE_SHARED)

    def test_distinct_failures_are_not_accepted(self):
        observation = PairObservation(
            instance_id="demo",
            iteration=1,
            target=execution("target", Outcome.FAILED, "AssertionError: wrong value"),
            control=execution("control", Outcome.FAILED, "TypeError: invalid fixture"),
        )
        self.assertIs(evaluate_pair(observation).decision, Decision.REVISE_AMBIGUOUS)

    def test_subprocess_runner_executes_pair_independently(self):
        # Keep scratch files under the project because the Windows sandbox may
        # expose a system temp directory that this process cannot write to.
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as temp_dir:
            root = Path(temp_dir)
            target = root / "target.py"
            control = root / "control.py"
            target.write_text("raise AssertionError('bug reproduced')\n", encoding="utf-8")
            control.write_text("assert 1 + 1 == 2\n", encoding="utf-8")
            runner = SubprocessTestRunner(
                CommandSpec(
                    command=(sys.executable, "{test_file}"),
                    cwd=root,
                    timeout_seconds=5,
                )
            )

            pair_run = runner.run_pair(
                instance_id="demo",
                iteration=1,
                target_file=target,
                control_file=control,
            )

            self.assertIs(pair_run.observation.target.outcome, Outcome.FAILED)
            self.assertIs(pair_run.observation.control.outcome, Outcome.PASSED)
            self.assertIs(pair_run.feedback.decision, Decision.ACCEPT_PAIR)

    def test_junit_parser_distinguishes_failure_error_and_skip(self):
        cases = [
            ('<testsuite tests="1" failures="1" errors="0" skipped="0"><testcase name="test_a"><failure/></testcase></testsuite>', Outcome.FAILED),
            ('<testsuite tests="1" failures="0" errors="1" skipped="0"><testcase name="test_a"><error/></testcase></testsuite>', Outcome.ERROR),
            ('<testsuite tests="1" failures="0" errors="0" skipped="1"><testcase name="test_a"><skipped/></testcase></testsuite>', Outcome.SKIPPED),
            ('<testsuite tests="1" failures="0" errors="0" skipped="0"><testcase name="test_a"/></testsuite>', Outcome.PASSED),
        ]
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as temp_dir:
            report = Path(temp_dir) / "report.xml"
            for xml, expected in cases:
                with self.subTest(expected=expected):
                    report.write_text(xml, encoding="utf-8")
                    self.assertIs(parse_junit_xml(report).outcome, expected)

    def test_junit_rejects_empty_or_multiple_tests(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as temp_dir:
            report = Path(temp_dir) / "report.xml"
            for tests in (0, 2):
                report.write_text(f'<testsuite tests="{tests}" failures="0" errors="0" skipped="0"/>', encoding="utf-8")
                with self.assertRaises(ValueError):
                    parse_junit_xml(report)

    def test_junit_rejects_inconsistent_case_details(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as temp_dir:
            report = Path(temp_dir) / "report.xml"
            report.write_text('<testsuite tests="1" failures="1" errors="0" skipped="0"><testcase name="test_a"/></testsuite>', encoding="utf-8")
            with self.assertRaises(ValueError):
                parse_junit_xml(report)

    def test_junit_rejects_entity_declarations(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as temp_dir:
            report = Path(temp_dir) / "report.xml"
            report.write_text(
                '<!DOCTYPE testsuite [<!ENTITY payload "expanded">]>'
                '<testsuite tests="1" failures="0" errors="0" skipped="0">'
                '<testcase name="test_a"/></testsuite>', encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "DTD or entity"):
                parse_junit_xml(report)

    def test_metrics_and_paired_table(self):
        baseline = [
            IssueResult("one", "baseline", True, Outcome.FAILED, Outcome.FAILED, 2, 1.0),
            IssueResult("two", "baseline", True, Outcome.FAILED, Outcome.PASSED, 1, 1.0),
        ]
        differential = [
            IssueResult("one", "differential", True, Outcome.FAILED, Outcome.PASSED, 2, 1.0),
            IssueResult("two", "differential", False, Outcome.PASSED, None, 3, 1.0),
        ]

        summary = summarize_experiment(baseline + differential)
        table = paired_success_table(baseline, differential)

        self.assertEqual(summary["baseline"]["fail_pass_successes"], 1)
        self.assertEqual(summary["baseline"]["false_acceptances"], 1)
        self.assertEqual(summary["differential"]["fail_pass_rate"], 0.5)
        self.assertEqual(table["paired_evaluated_issues"], 2)
        self.assertEqual(table["baseline_only"], 1)
        self.assertEqual(table["differential_only"], 1)

    def test_metrics_reject_nonfinite_and_mistyped_usage(self):
        from differential_feedback.metrics import load_results

        base = {
            "instance_id": "one", "configuration": "baseline",
            "generation_accepted": False, "buggy_outcome": "passed",
            "fixed_outcome": None, "attempts": 1, "runtime_seconds": 1.0,
        }
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as temp_dir:
            records = Path(temp_dir) / "records.jsonl"
            for field, value in (("runtime_seconds", float("nan")),
                                 ("estimated_cost_usd", float("inf")),
                                 ("input_tokens", True),
                                 ("attempts", 1.5)):
                with self.subTest(field=field):
                    records.write_text(json.dumps(base | {field: value}) + "\n", encoding="utf-8")
                    with self.assertRaises(ValueError):
                        load_results(records)

    def test_candidate_validation_accepts_minimal_pair(self):
        candidate = PairCandidate(
            target_test="def test_value():\n    assert f(0) == 1\n",
            control_test="def test_value():\n    assert f(1) == 1\n",
            intended_delta="Only the input changes from a valid value to the boundary value.",
            expected_target_behavior="fails",
            expected_control_behavior="passes",
        )
        report = validate_candidate(candidate)
        self.assertTrue(report.valid)
        self.assertIn("-    assert f(1) == 1", report.unified_diff)

    def test_candidate_validation_rejects_deleted_control_oracle(self):
        candidate = PairCandidate(
            target_test="def test_value():\n    assert f(0) == 1\n",
            control_test="def test_value():\n    f(1)\n",
            intended_delta="input changes",
            expected_target_behavior="fails",
            expected_control_behavior="passes",
        )
        report = validate_candidate(candidate)
        self.assertFalse(report.valid)
        self.assertIn("control_missing_oracle", {finding.code for finding in report.findings})

    def test_candidate_rejects_oracle_outside_test(self):
        candidate = PairCandidate(
            target_test="assert True\ndef test_value():\n    f(0)\n",
            control_test="assert True\ndef test_value():\n    f(1)\n",
            intended_delta="boundary input",
            expected_target_behavior="fails",
            expected_control_behavior="passes",
        )
        self.assertFalse(validate_candidate(candidate).valid)

    def test_candidate_rejects_unavailable_pytester_fixture_even_with_assert(self):
        candidate = PairCandidate(
            target_test="def test_case(pytester):\n    assert pytester is not None\n",
            control_test="def test_case(pytester):\n    assert pytester is None\n",
            intended_delta="Only the assertion input changes.",
            expected_target_behavior="fails",
            expected_control_behavior="passes",
        )
        report = validate_candidate(candidate)
        self.assertFalse(report.valid)
        self.assertEqual(
            {finding.code for finding in report.findings if finding.code.endswith("unsupported_fixture")},
            {"target_unsupported_fixture", "control_unsupported_fixture"},
        )

    def test_helper_assertions_alone_do_not_satisfy_conservative_oracle(self):
        candidate = PairCandidate(
            target_test="def test_case(pytester):\n    result = pytester.runpytest('--runxfail')\n    result.assert_outcomes(skipped=1)\n",
            control_test="def test_case(pytester):\n    result = pytester.runpytest()\n    result.assert_outcomes(skipped=1)\n",
            intended_delta="Only the command-line option changes.",
            expected_target_behavior="fails",
            expected_control_behavior="passes",
        )
        codes = {finding.code for finding in validate_candidate(candidate).findings}
        self.assertEqual(codes, {
            "target_unsupported_fixture", "control_unsupported_fixture",
            "target_missing_oracle", "control_missing_oracle",
        })

    def test_raw_process_does_not_accept_error_message_containing_failed(self):
        from differential_feedback.runner import _classify_process

        self.assertIs(_classify_process(2, "collection failed: ImportError"), Outcome.ERROR)
        self.assertIs(_classify_process(1, ""), Outcome.ERROR)

    def test_budget_rejects_excess_before_a_call(self):
        from differential_feedback.budget import BudgetLimits, BudgetUsage, reserve_call

        limits = BudgetLimits(2, 100, 20, 0.10)
        reserve_call(limits, BudgetUsage(1, 40, 5, 0.03), input_tokens=50, output_tokens=10, estimated_cost_usd=0.05)
        with self.assertRaises(RuntimeError):
            reserve_call(limits, BudgetUsage(1, 40, 5, 0.03), input_tokens=61, output_tokens=10, estimated_cost_usd=0.05)

    def test_missing_fixed_result_is_unverified_not_false_acceptance(self):
        result = IssueResult("pending", "baseline", True, Outcome.FAILED, None, 1, 1.0)
        summary = summarize_experiment([result])["baseline"]
        self.assertEqual(summary["false_acceptances"], 0)
        self.assertEqual(summary["accepted_awaiting_fixed_evaluation"], 1)
        self.assertEqual(summary["outcome_resolved_issues"], 0)
        self.assertIsNone(summary["fail_pass_rate"])

    def test_paired_table_excludes_unverified_accepted_result(self):
        baseline = [
            IssueResult("pending", "baseline", True, Outcome.FAILED, Outcome.PASSED, 1, 1.0),
            IssueResult("rejected", "baseline", False, Outcome.PASSED, None, 1, 1.0),
        ]
        differential = [
            IssueResult("pending", "differential", True, Outcome.FAILED, None, 1, 1.0),
            IssueResult("rejected", "differential", False, Outcome.PASSED, None, 1, 1.0),
        ]
        summary = summarize_experiment(baseline + differential)
        self.assertIsNone(summary["differential"]["fail_pass_rate"])
        table = summary["paired_success_table"]
        self.assertEqual(table["shared_instance_ids"], ["pending", "rejected"])
        self.assertEqual(table["unverified_instance_ids"], ["pending"])
        self.assertEqual(table["paired_evaluated_issues"], 1)
        self.assertEqual(table["neither_succeeds"], 1)
        self.assertEqual(table["baseline_only"], 0)

    def test_fixed_infrastructure_outcome_is_inconclusive_not_false_acceptance(self):
        for outcome in (Outcome.ERROR, Outcome.TIMEOUT, Outcome.SKIPPED):
            with self.subTest(outcome=outcome):
                result = IssueResult("inconclusive", "differential", True,
                                     Outcome.FAILED, outcome, 2, 1.0)
                summary = summarize_experiment([result])["differential"]
                self.assertFalse(result.outcome_resolved)
                self.assertFalse(result.false_acceptance)
                self.assertIsNone(summary["fail_pass_rate"])
                self.assertEqual(summary["accepted_fixed_evaluation_inconclusive"], 1)

    def test_rejected_generation_cannot_count_as_fail_pass_success(self):
        result = IssueResult("rejected", "baseline", False,
                             Outcome.FAILED, Outcome.PASSED, 1, 1.0)
        self.assertFalse(result.fail_pass_success)
        self.assertTrue(result.outcome_resolved)

    def test_generation_context_excludes_gold_fields(self):
        from differential_feedback.dataset import load_public_issue_context

        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as temp_dir:
            metadata = Path(temp_dir) / "instances.json"
            metadata.write_text(json.dumps([{
                "instance_id": "org__repo-1", "repo": "org/repo",
                "base_commit": "abc123", "problem_statement": "Boundary case fails",
                "patch": "SECRET_GOLD_FIX", "test_patch": "SECRET_GOLD_TEST",
                "hints_text": "SECRET_HINT",
            }]), encoding="utf-8")
            context = load_public_issue_context(metadata, "org__repo-1")
            serialized = json.dumps(context.to_dict())
            self.assertIn("Boundary case fails", serialized)
            self.assertNotIn("SECRET_", serialized)

    def test_generation_context_rejects_duplicate_issue_records(self):
        from differential_feedback.dataset import load_public_issue_context

        row = {"instance_id": "x", "repo": "a/b", "base_commit": "abc", "problem_statement": "bug"}
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as temp_dir:
            metadata = Path(temp_dir) / "instances.json"
            metadata.write_text(json.dumps([row, row]), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_public_issue_context(metadata, "x")

    def test_container_plan_is_pinned_and_restricted(self):
        from differential_feedback.container_plan import ContainerPlan

        plan = ContainerPlan("sha256:" + "a" * 64)
        command = plan.docker_argv()
        self.assertEqual(command[:2], ("docker", "run"))
        for required in ("--pull=never", "--network=none", "--cap-drop=ALL",
                         "--security-opt=no-new-privileges", "--read-only",
                         "--user=65534:65534", "--rm"):
            self.assertIn(required, command)
        self.assertNotIn("--volume", command)
        self.assertNotIn("--mount", command)
        self.assertNotIn("--privileged", command)
        self.assertEqual(command[-1], plan.image_id)

    def test_container_plan_rejects_mutable_or_invalid_config(self):
        from differential_feedback.container_plan import ContainerLimits, ContainerPlan

        for image in ("python:latest", "sha256:" + "x" * 64, ""):
            with self.assertRaises(ValueError):
                ContainerPlan(image)
        with self.assertRaises(ValueError):
            ContainerPlan("sha256:" + "a" * 64, workdir="/testbed/../host")
        with self.assertRaises(ValueError):
            ContainerLimits(cpus=float("nan"))

    def test_container_image_check_is_read_only(self):
        from unittest.mock import patch
        from subprocess import CompletedProcess
        from differential_feedback.container_plan import inspect_local_image

        image = "sha256:" + "a" * 64
        report = json.dumps({"Id": image, "Os": "linux", "Size": 123})
        with patch("differential_feedback.container_plan.subprocess.run",
                   return_value=CompletedProcess([], 0, report, "")) as run:
            self.assertTrue(inspect_local_image(image)["ok"])
        args = run.call_args.args[0]
        self.assertEqual(args[:3], ["docker", "image", "inspect"])
        self.assertNotIn("pull", args)

    def test_prompt_uses_only_public_issue_fields(self):
        from differential_feedback.dataset import PublicIssueContext
        from differential_feedback.prompting import render_pair_prompt

        issue = PublicIssueContext("org__repo-1", "org/repo", "abc", "A boundary input fails")
        prompt = render_pair_prompt("Generate a pair.", issue)
        self.assertIn("A boundary input fails", prompt)
        self.assertNotIn("test_patch", prompt)
        self.assertNotIn('"patch"', prompt)
        self.assertIn("untrusted issue data", prompt)

    def test_prompt_rejects_oversized_issue(self):
        from differential_feedback.dataset import PublicIssueContext
        from differential_feedback.prompting import render_pair_prompt

        issue = PublicIssueContext("x", "a/b", "abc", "a" * 20_001)
        with self.assertRaises(ValueError):
            render_pair_prompt("Generate.", issue)


if __name__ == "__main__":
    unittest.main()

