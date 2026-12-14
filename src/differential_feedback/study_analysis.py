"""Descriptive attempt categories for an audited matched study.

These counts describe saved attempts; they are not independent issue samples
and do not replace the issue-level fail-pass denominator.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from .models import Outcome
from .run_records import _audited_execution
from .runtime_diagnosis import candidate_error_diagnosis, diagnosis


def _one_attempt(attempt: dict[str, Any], arm: str, profile: str = "v1") -> str:
    analysis = attempt["analysis"]
    if profile in {"v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} and attempt.get("kind") == "alignment_review":
        return "alignment_review_" + attempt["state"]
    if analysis.get("error") == "candidate failed local static validation":
        return "static_validation_rejected"
    if analysis.get("error") is not None or analysis.get("candidate") is None:
        return "model_output_unusable"
    observed = attempt.get("execution") if arm == "baseline" else attempt.get("observation")
    if observed is None:
        return "not_executed"
    target = _audited_execution(observed if arm == "baseline" else observed["target"],
                                "target")
    repair = candidate_error_diagnosis(target) if profile in {"v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} else None
    if repair is not None:
        return repair["category"]
    if target.outcome is Outcome.FAILED:
        category = diagnosis(target)["category"]
        if category == "nested_no_tests_collected":
            return category
        return "buggy_target_failed"
    return f"buggy_target_{target.outcome.value}"


def summarize_attempt_categories(runs: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    """Summarize already audited run objects without reading more files."""
    summary: dict[str, Any] = {}
    for arm in ("baseline", "differential"):
        categories: Counter[str] = Counter()
        stop_reasons: Counter[str] = Counter()
        control_outcomes: Counter[str] = Counter()
        issues = runs[arm]
        for run in issues:
            stop_reasons[run["status"]] += 1
            for attempt in run["attempts"]:
                categories[_one_attempt(attempt, arm, run.get("validation_profile", "v1"))] += 1
                if arm == "differential" and attempt.get("observation") is not None:
                    control = _audited_execution(attempt["observation"]["control"],
                                                 "control")
                    control_outcomes[control.outcome.value] += 1
        summary[arm] = {
            "issues": len(issues),
            "attempts": sum(categories.values()),
            "attempt_categories": dict(sorted(categories.items())),
            "run_stop_reasons": dict(sorted(stop_reasons.items())),
            "control_outcomes": dict(sorted(control_outcomes.items())) if arm == "differential" else None,
        }
    return summary
