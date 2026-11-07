"""Read-only, issue-matched comparison for a declared research sample."""

from __future__ import annotations

import json
from pathlib import Path

from .metrics import IssueResult, load_results, summarize_experiment
from .quality_review import summarize_quality_reviews


def _declared_ids(path: Path) -> list[str]:
    if path.stat().st_size > 100_000:
        raise ValueError("issue-set file is too large")
    ids = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(ids, list) or not ids or any(
        not isinstance(item, str) or not item.strip() for item in ids
    ) or len(ids) != len(set(ids)):
        raise ValueError("issue-set file must be a nonempty JSON array of unique issue IDs")
    return ids


def _arm(path: Path, name: str, declared: set[str]) -> list[IssueResult]:
    if path.stat().st_size > 5_000_000:
        raise ValueError(f"{name} result file is too large")
    results = load_results(path)
    if any(result.configuration != name for result in results):
        raise ValueError(f"{name} file contains another configuration")
    actual = [result.instance_id for result in results]
    if len(actual) != len(set(actual)):
        raise ValueError(f"{name} file contains duplicate issue results")
    if set(actual) != declared:
        missing = sorted(declared - set(actual))
        extra = sorted(set(actual) - declared)
        raise ValueError(f"{name} issue coverage differs; missing={missing}, extra={extra}")
    return results


def compare_declared_sample(issue_set: Path, baseline_file: Path,
                            differential_file: Path,
                            quality_reviews: Path | None = None) -> dict:
    """Require one result per arm and issue, including unsuccessful runs.

    Pending fixed checks are retained and reported as unresolved. This function
    does not claim a comparative success rate until both arms are resolved.
    """
    ids = _declared_ids(issue_set)
    declared = set(ids)
    baseline = _arm(baseline_file, "baseline", declared)
    differential = _arm(differential_file, "differential", declared)
    summary = summarize_experiment(baseline + differential)
    by_arm = {"baseline": {r.instance_id: r for r in baseline},
              "differential": {r.instance_id: r for r in differential}}
    summary["declared_instance_ids"] = ids
    summary["issue_outcomes"] = [
        {"instance_id": issue_id, **{
            arm: {"generation_accepted": by_arm[arm][issue_id].generation_accepted,
                  "buggy_outcome": by_arm[arm][issue_id].buggy_outcome.value,
                  "fixed_outcome": (by_arm[arm][issue_id].fixed_outcome.value
                                    if by_arm[arm][issue_id].fixed_outcome else None),
                  "fail_pass_success": by_arm[arm][issue_id].fail_pass_success,
                  "outcome_resolved": by_arm[arm][issue_id].outcome_resolved}
            for arm in ("baseline", "differential")}}
        for issue_id in ids
    ]
    summary["comparison_complete"] = all(
        r.outcome_resolved for r in baseline + differential
    )
    if quality_reviews is None:
        summary["quality_review"] = "not_provided"
    else:
        summary["quality_review"] = summarize_quality_reviews(
            quality_reviews, baseline_file, differential_file, baseline + differential,
        )
    return summary
