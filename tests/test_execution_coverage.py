"""Execution denominators use audited scripted runs, not model effectiveness data."""

from contextlib import redirect_stdout
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from differential_feedback.budget import BudgetLimits
from differential_feedback.execution_coverage import (execution_coverage,
    summarize_execution_coverage, audit_study_execution, render_execution_coverage)
from differential_feedback.models import TestExecution, PairObservation, Outcome
import test_v5_repair as fixtures
from test_v7_review import run_case
from test_study_collection import fixture


ROOT = Path(__file__).resolve().parents[1]


class ExecutionCoverageTests(unittest.TestCase):
    def test_review_calls_are_excluded_from_generation_and_execution_denominators(self):
        for arm in ("baseline", "differential"):
            _, run, _, _ = run_case(arm, profile="v9")
            row = execution_coverage(run)
            self.assertEqual(row["generation_calls"], 1)
            self.assertEqual(row["review_calls"], 1)
            self.assertEqual(row["executed_targets"], 1)
            self.assertEqual(row["target_executable_per_generation_call"], {"numerator": 1, "denominator": 1, "rate": 1})
            self.assertIs(row["last_generation_target_executable"], True)
            self.assertEqual(row["executable_pairs"], 1 if arm == "differential" else None)

    def test_later_static_rejection_is_not_reported_as_executable_last_generation(self):
        bad = dict(fixtures.PAIR, target_test="def test_boundary():\n    assert False\n")
        _, run, _, _ = run_case(profile="v9", candidates=[fixtures.PAIR, bad], verdicts=("misaligned",))
        row = execution_coverage(run)
        self.assertTrue(row["historical_issue_executable"])
        self.assertTrue(row["any_executable_target"])
        self.assertFalse(row["last_generation_executed"])
        self.assertFalse(row["last_generation_target_executable"])
        self.assertEqual(row["last_executed_target_outcome"], "failed")
        self.assertEqual(row["target_executable_per_generation_call"]["rate"], .5)
        self.assertEqual(row["target_executable_per_execution"]["rate"], 1)

    def test_setup_repair_counts_both_executions_but_only_one_executable_candidate(self):
        def execute(_, number):
            target = (TestExecution("target", Outcome.ERROR, 1, error_phase="setup") if number == 1 else
                      TestExecution("target", Outcome.FAILED, 1, stderr="boundary mismatch"))
            return PairObservation(fixtures.ISSUE.instance_id, number, target, TestExecution("control", Outcome.PASSED, 0))
        _, run, _, _ = run_case(profile="v9", execute_override=execute)
        row = execution_coverage(run)
        self.assertEqual(row["target_outcomes"], {"error": 1, "failed": 1})
        self.assertEqual(row["executed_targets"], 2)
        self.assertEqual(row["executable_targets"], 1)
        self.assertEqual(row["executable_pairs"], 1)
        self.assertEqual(row["target_executable_per_execution"]["rate"], .5)

    def test_no_generation_or_execution_has_null_rates_and_no_final_candidate(self):
        _, run, _, _ = run_case(profile="v9", limits=BudgetLimits(1, 60_000, 16_000, .05))
        row = execution_coverage(run)
        self.assertIsNone(row["last_generation_executed"])
        self.assertIsNone(row["last_generation_target_executable"])
        self.assertIsNone(row["last_executed_target_outcome"])
        self.assertIsNone(row["target_executable_per_generation_call"]["rate"])
        total = summarize_execution_coverage([row])
        self.assertEqual(total["differential"]["issues_with_executable_last_generated_target"],
                         {"numerator": 0, "denominator": 1, "rate": 0})
        self.assertIsNone(total["baseline"]["target_executable_per_generation_call"]["rate"])

    def test_skip_timeout_and_inconsistent_exit_are_not_executable(self):
        for outcome, code in ((Outcome.SKIPPED, 0), (Outcome.TIMEOUT, -1), (Outcome.FAILED, 2)):
            _, run, _, _ = run_case("baseline", profile="v9", execute_override=lambda *_: TestExecution("target", outcome, code))
            row = execution_coverage(run)
            self.assertEqual(row["executed_targets"], 1)
            self.assertEqual(row["executable_targets"], 0)
            self.assertFalse(row["last_generation_target_executable"])

    def test_study_audit_handles_legacy_runs_and_rejects_changed_source(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            path, manifest = fixture(root)
            report = audit_study_execution(root, path)
            for arm in ("baseline", "differential"):
                self.assertEqual(report["summary"][arm]["generation_calls"], 1)
                self.assertEqual(report["summary"][arm]["review_calls"], 0)
            markdown = render_execution_coverage(report)
            self.assertIn("Last generation executable?", markdown)
            self.assertIn(report["manifest_sha256"], markdown)
            source = root / manifest["issues"][0]["baseline"]["run_artifact"]
            source.write_bytes(b"{}")
            with self.assertRaises(ValueError):
                audit_study_execution(root, path)

    def test_unjustified_termination_or_tampered_usage_is_not_measured(self):
        _, run, _, _ = run_case(profile="v9")
        run["usage"]["calls"] = 1
        with self.assertRaises(ValueError):
            execution_coverage(run)

    def test_cli_writes_idempotent_separate_reports_without_altering_primary_outputs(self):
        specification = importlib.util.spec_from_file_location("execution_cli", ROOT / "scripts/audit_study_execution.py")
        cli = importlib.util.module_from_spec(specification)
        specification.loader.exec_module(cli)
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            root = Path(folder)
            path, _ = fixture(root)
            original = path.read_bytes()
            for _ in range(2):
                with patch.object(cli, "ROOT", root), patch.object(sys, "argv", ["audit_study_execution.py", str(path), "--write"]), \
                     io.StringIO() as output, redirect_stdout(output):
                    self.assertEqual(cli.main(), 0)
                    result = json.loads(output.getvalue())
                    self.assertEqual(result["api_requests_sent"], 0)
                    self.assertEqual(result["docker_requests_sent"], 0)
            self.assertEqual(path.read_bytes(), original)
            directory = root / "runs/comparison/mock_study"
            self.assertEqual(len(list(directory.glob("execution-coverage-*.json"))), 1)
            self.assertFalse((directory / "summary.json").exists())
            self.assertFalse((directory / "report-mechanical.md").exists())


if __name__ == "__main__":
    unittest.main()
