"""V10 buggy-only repair hypotheses, never a semantic acceptance decision."""

from __future__ import annotations

from .models import Outcome, TestExecution


def repair_focus(target: TestExecution, control: TestExecution | None) -> dict:
    """Keep direct nested witnesses alongside bounded, non-authoritative guidance."""
    category = "target_only"
    action = (
        "Verify the operation's prerequisites and identify the first unmet assertion. "
        "Separate the issue-required property from assumed formatting or container structure. "
        "Derive the correct oracle from public issue and buggy-source context; do not guess "
        "future output or treat a reviewer verdict as proof of the oracle."
    )
    if control is not None:
        outcomes = target.outcome, control.outcome
        if outcomes == (Outcome.FAILED, Outcome.FAILED):
            category = "both_failed"
            action = (
                "Both members fail; shared setup/oracle assumptions or a trigger still present in the control "
                "are competing hypotheses, not established causes. Inspect the first unmet assertions and "
                "the control's actual output. Repair shared incidental logic consistently, preserving the "
                "issue-required invariant. If the control still exercises the bug, choose a documented "
                "non-triggering input that satisfies the same invariant. Do not change expected literals "
                "independently, suppress errors or weaken assertions to force a pass."
            )
        elif outcomes == (Outcome.PASSED, Outcome.PASSED):
            category = "both_passed"
            action = (
                "The pair does not distinguish the bug. Check that the operation and trigger actually ran "
                "and that the oracle observes the issue-required property. Revise the trigger or a publicly "
                "supported oracle; do not manufacture an unrelated failing expectation."
            )
        elif outcomes == (Outcome.PASSED, Outcome.FAILED):
            category = "inverted_contrast"
            action = (
                "The proposed control fails while the target passes. Reconsider the trigger distinction "
                "and check both prerequisites; do not just swap labels or change either member's oracle."
            )
        elif outcomes == (Outcome.FAILED, Outcome.PASSED):
            category = "mechanical_contrast"
            action = (
                "The control is a buggy-revision witness that shared prerequisites/oracle can hold for "
                "this input. It does not prove issue alignment, semantic control validity or fixed-code "
                "success. Preserve both observations when assessing a reviewer's repair suggestion."
            )
        else:
            category = "execution_problem"
    def observed(execution):
        return [{"returncode": event["returncode"], "output_tail": event.get("output_tail", "")[-1000:]}
                for event in execution.nested_pytest_runs[:8]]
    return {"category": category, "interpretation": "repair hypotheses, not ground truth",
            "next_action": action, "target_nested_runs": observed(target),
            **({"control_nested_runs": observed(control)} if control is not None else {})}
