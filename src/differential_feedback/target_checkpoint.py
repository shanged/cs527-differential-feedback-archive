"""Target review scheduling, distinct from mechanical pair acceptance."""
from __future__ import annotations

from .models import Outcome, TestExecution
from .runtime_diagnosis import diagnosis_v5


def checkpoint_eligible(target: TestExecution, control: TestExecution | None, *,
                        calls_remaining: int | None = None) -> bool:
    """Review interpretable both-fail pairs, never errors or missing test collection.

    Eligibility is not evidence of relevance. The target-only reviewer must
    still distinguish an incidental assertion from the reported behavior.
    """
    if calls_remaining is not None and (type(calls_remaining) is not int or calls_remaining < 3):
        return False
    return (control is not None
            and target.outcome is Outcome.FAILED and target.exit_code == 1
            and control.outcome is Outcome.FAILED and control.exit_code == 1
            and diagnosis_v5(target)["category"] != "nested_no_tests_collected")
