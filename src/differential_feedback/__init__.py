"""Differential feedback for bug reproduction test generation."""

from .evaluator import evaluate_pair
from .models import Decision, Outcome, PairFeedback, PairObservation, TestExecution
from .runner import CommandSpec, PairRun, SubprocessTestRunner
from .junit import JUnitSummary, parse_junit_xml
from .metrics import IssueResult, paired_success_table, summarize_experiment
from .candidate import PairCandidate, load_candidate, validate_candidate

__all__ = [
    "Decision",
    "CommandSpec",
    "JUnitSummary",
    "IssueResult",
    "Outcome",
    "PairFeedback",
    "PairCandidate",
    "PairObservation",
    "PairRun",
    "SubprocessTestRunner",
    "TestExecution",
    "evaluate_pair",
    "parse_junit_xml",
    "paired_success_table",
    "load_candidate",
    "summarize_experiment",
    "validate_candidate",
]

