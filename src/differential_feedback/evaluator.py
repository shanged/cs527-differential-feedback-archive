from __future__ import annotations

import re

from .models import Decision, Outcome, PairFeedback, PairObservation


_ANSI_ESCAPE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
_HEX_ADDRESS = re.compile(r"0x[0-9a-fA-F]+")
_FILE_LINE = re.compile(r'File "[^"]+", line \d+')
_DURATION = re.compile(r"\b\d+(?:\.\d+)?s\b")
_WHITESPACE = re.compile(r"\s+")


def failure_signature(output: str) -> str:
    """Remove common volatile fragments while retaining failure semantics."""
    normalized = _ANSI_ESCAPE.sub("", output)
    normalized = _HEX_ADDRESS.sub("<addr>", normalized)
    normalized = _FILE_LINE.sub('File "<path>", line <n>', normalized)
    normalized = _DURATION.sub("<time>", normalized)
    normalized = _WHITESPACE.sub(" ", normalized).strip().lower()
    return normalized[-1000:]


def evaluate_pair(observation: PairObservation) -> PairFeedback:
    """Classify a target/control execution pair and prescribe the next action."""
    target = observation.target
    control = observation.control

    # A failed pytest member exits 1 and a passing member exits 0. Keep this
    # check at the decision boundary as well as in the Docker/JUnit adapter:
    # an inconsistent callback must never produce a provisional acceptance.
    if any(
        (member.outcome is Outcome.FAILED and member.exit_code != 1)
        or (member.outcome is Outcome.PASSED and member.exit_code != 0)
        for member in (target, control)
    ):
        return PairFeedback(
            decision=Decision.RETRY_INFRASTRUCTURE,
            summary="Execution outcome conflicts with its process exit code.",
            next_action="Check the test runner and result parser before revising the candidate.",
        )

    if target.outcome in {Outcome.ERROR, Outcome.TIMEOUT, Outcome.SKIPPED} or control.outcome in {
        Outcome.ERROR,
        Outcome.TIMEOUT,
        Outcome.SKIPPED,
    }:
        return PairFeedback(
            decision=Decision.RETRY_INFRASTRUCTURE,
            summary="At least one test did not produce an interpretable pass/fail result.",
            next_action=(
                "Repair imports, collection, environment, or timeout problems before "
                "reasoning about the proposed trigger."
            ),
        )

    if target.outcome is Outcome.FAILED and control.outcome is Outcome.PASSED:
        return PairFeedback(
            decision=Decision.ACCEPT_PAIR,
            summary="The target fails while the minimally changed control passes.",
            next_action=(
                "Freeze the target candidate and evaluate that target on the fixed revision."
            ),
            target_signature=failure_signature(target.combined_output),
        )

    if target.outcome is Outcome.PASSED and control.outcome is Outcome.PASSED:
        return PairFeedback(
            decision=Decision.REVISE_TARGET,
            summary="Neither test reproduces a failure on the buggy revision.",
            next_action=(
                "Revise the hypothesized trigger or the target oracle while keeping the "
                "shared setup stable."
            ),
        )

    if target.outcome is Outcome.PASSED and control.outcome is Outcome.FAILED:
        return PairFeedback(
            decision=Decision.RECONSIDER_CONTROL,
            summary="The control fails but the proposed target passes.",
            next_action=(
                "Reconsider which condition distinguishes the bug and regenerate the pair."
            ),
            control_signature=failure_signature(control.combined_output),
        )

    target_signature = failure_signature(target.combined_output)
    control_signature = failure_signature(control.combined_output)
    if target_signature and target_signature == control_signature:
        return PairFeedback(
            decision=Decision.REVISE_SHARED,
            summary="Target and control fail with the same normalized signature.",
            next_action=(
                "Repair shared setup, imports, fixture usage, or shared test logic; do not "
                "treat this as evidence of a trigger-specific bug."
            ),
            target_signature=target_signature,
            control_signature=control_signature,
        )

    return PairFeedback(
        decision=Decision.REVISE_AMBIGUOUS,
        summary="Target and control both fail, but their normalized signatures differ.",
        next_action=(
            "Inspect both failures and revise the pair so the control passes before acceptance."
        ),
        target_signature=target_signature,
        control_signature=control_signature,
    )

