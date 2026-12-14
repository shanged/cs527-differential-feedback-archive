"""Explicit buggy-generation execution denominators, separate from old metrics.

Every run is audited; study mode also verifies first-run selection and ledger
settlement. This report never rewrites a frozen result or counts review calls
as generated/executed candidates. Fixed executions are outside these rates.
"""

from __future__ import annotations

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from .models import Outcome
from .run_records import _audited_execution, accepted_run_to_issue_result, rejected_run_to_issue_result
from .study_collection import _member_path, collect_study


def _executable(execution) -> bool:
    return ((execution.outcome is Outcome.PASSED and execution.exit_code == 0)
            or (execution.outcome is Outcome.FAILED and execution.exit_code == 1))


def _rate(numerator: int, denominator: int) -> dict:
    return {"numerator": numerator, "denominator": denominator,
            "rate": numerator / denominator if denominator else None}


def execution_coverage(run: dict) -> dict:
    """Distinguish the last generated candidate from the last executed target."""
    result = (accepted_run_to_issue_result(run) if run.get("status") == "accepted_on_buggy_revision"
              else rejected_run_to_issue_result(run))
    reviewed = run.get("validation_profile") in {"v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}
    generations = [event for event in run["attempts"] if not reviewed or event["kind"] == "generation"]
    outcomes = Counter()
    executed = executable = executable_pairs = 0
    last_executed_outcome = None
    last_executed = last_executable = None
    for event in generations:
        observed = event.get("execution") if result.configuration == "baseline" else event.get("observation")
        last_executed, last_executable = observed is not None, False
        if observed is None:
            continue
        target = _audited_execution(observed if result.configuration == "baseline" else observed["target"], "target")
        executed += 1
        executable += _executable(target)
        outcomes[target.outcome.value] += 1
        last_executed_outcome = target.outcome.value
        last_executable = _executable(target)
        if result.configuration == "differential":
            control = _audited_execution(observed["control"], "control")
            executable_pairs += _executable(target) and _executable(control)
    parsed = sum(isinstance(event["analysis"].get("candidate"), dict) for event in generations)
    return {"instance_id": result.instance_id, "configuration": result.configuration,
        "generation_calls": len(generations), "review_calls": len(run["attempts"]) - len(generations),
        "parsed_candidates": parsed, "executed_targets": executed, "executable_targets": executable,
        "executable_pairs": executable_pairs if result.configuration == "differential" else None,
        "target_outcomes": dict(sorted(outcomes.items())),
        "any_executable_target": executable > 0,
        "last_generation_executed": last_executed,
        "last_generation_target_executable": last_executable,
        "last_executed_target_outcome": last_executed_outcome,
        "historical_issue_executable": result.executable,
        "target_executable_per_generation_call": _rate(executable, len(generations)),
        "target_executable_per_execution": _rate(executable, executed),
        "target_executable_per_parsed_candidate": _rate(executable, parsed)}


def summarize_execution_coverage(rows: list[dict]) -> dict:
    summary = {}
    for arm in ("baseline", "differential"):
        selected = [row for row in rows if row["configuration"] == arm]
        calls = sum(row["generation_calls"] for row in selected)
        executed = sum(row["executed_targets"] for row in selected)
        executable = sum(row["executable_targets"] for row in selected)
        parsed = sum(row["parsed_candidates"] for row in selected)
        summary[arm] = {"issues": len(selected), "generation_calls": calls,
            "review_calls": sum(row["review_calls"] for row in selected),
            "parsed_candidates": parsed, "executed_targets": executed, "executable_targets": executable,
            "target_executable_per_generation_call": _rate(executable, calls),
            "target_executable_per_execution": _rate(executable, executed),
            "target_executable_per_parsed_candidate": _rate(executable, parsed),
            "issues_with_any_executable_target": _rate(sum(row["any_executable_target"] for row in selected), len(selected)),
            "issues_with_executable_last_generated_target": _rate(sum(
                row["last_generation_target_executable"] is True for row in selected), len(selected)),
            "pair_executable_per_generation_call": (_rate(sum(row["executable_pairs"] for row in selected), calls)
                                                     if arm == "differential" else None)}
    return summary


def audit_study_execution(root: Path, manifest_path: Path) -> dict:
    """Re-audit a study, then hash-bind every coverage row to its source run."""
    collected = collect_study(root, manifest_path)
    raw_manifest = manifest_path.read_bytes()
    if sha256(raw_manifest).hexdigest() != collected["manifest_sha256"]:
        raise ValueError("execution coverage manifest changed after collection")
    manifest = json.loads(raw_manifest)
    rows = []
    for issue in manifest["issues"]:
        for arm in ("baseline", "differential"):
            selected = issue[arm]
            path = _member_path(root, selected["run_artifact"], "generation", ".json")
            if path.stat().st_size > 1_000_000:
                raise ValueError("execution coverage run is oversized")
            raw = path.read_bytes()
            if sha256(raw).hexdigest() != selected["source_run_sha256"]:
                raise ValueError("execution coverage run changed after collection")
            row = execution_coverage(json.loads(raw))
            if row["instance_id"] != issue["instance_id"] or row["configuration"] != arm:
                raise ValueError("execution coverage issue/arm differs from study")
            rows.append(row | {"source_run_sha256": selected["source_run_sha256"]})
    return {"version": 1, "study_id": collected["study_id"],
        "manifest_sha256": collected["manifest_sha256"], "issues": rows,
        "summary": summarize_execution_coverage(rows),
        "definitions": {
            "generation_calls": "Every generation request, including unusable/static-rejected responses; excludes alignment reviews.",
            "parsed_candidates": "Generation responses containing a parsed candidate object; not necessarily statically valid.",
            "executable_targets": "Observed buggy target pass/exit 0 or fail/exit 1. Error, timeout, skip and inconsistent exits are not executable.",
            "executable_pairs": "Both members have matching pass/fail exit evidence. This does not require a passing control and is not pair acceptance.",
            "last_generated": "The last generation event, even if unexecuted or rejected; later review events are excluded.",
            "historical_issue_executable": "Unchanged IssueResult.executable: stored last-executed buggy outcome is pass/fail. It can remain true after a later static rejection.",
            "rates": "Each rate includes its numerator and denominator; zero denominators are null. Calls are dependent observations, not independent issue samples.",
            "scope": "Buggy-generation execution only. Fixed execution and semantic test/control validity are not inferred."}}


def render_execution_coverage(report: dict) -> str:
    lines = [f"# Execution coverage: {report['study_id']}", "",
        "These source-bound rates distinguish generation requests, actual buggy execution, and the last generated candidate.",
        "They do not change frozen mechanical results or establish issue alignment/control validity.", "",
        "| Arm | Generation calls | Review calls | Parsed candidates | Executed targets | Executable targets | Last-generated executable / issues |",
        "|---|---:|---:|---:|---:|---:|---:|"]
    for arm, row in report["summary"].items():
        last = row["issues_with_executable_last_generated_target"]
        lines.append(f"| {arm} | {row['generation_calls']} | {row['review_calls']} | {row['parsed_candidates']} "
                     f"| {row['executed_targets']} | {row['executable_targets']} | {last['numerator']}/{last['denominator']} |")
    lines += ["", "| Arm | Executable / generation calls | Executable / executed targets | Executable / parsed candidates | Both members executable / generation calls |",
              "|---|---|---|---|---|"]
    def fraction(value):
        return (f"{value['numerator']}/{value['denominator']} ({value['rate']:.1%})" if value["rate"] is not None
                else f"{value['numerator']}/{value['denominator']} (undefined)")
    for arm, row in report["summary"].items():
        lines.append(f"| {arm} | {fraction(row['target_executable_per_generation_call'])} "
                     f"| {fraction(row['target_executable_per_execution'])} | {fraction(row['target_executable_per_parsed_candidate'])} "
                     f"| {fraction(row['pair_executable_per_generation_call']) if row['pair_executable_per_generation_call'] is not None else 'n/a'} |")
    lines += ["", "## Per-issue distinction", "",
        "| Issue | Arm | Last generation executed? | Last generation executable? | Any executable target? | Historical executable flag |",
        "|---|---|---|---|---|"]
    def flag(value):
        return "n/a" if value is None else "yes" if value else "no"
    for row in report["issues"]:
        lines.append(f"| {row['instance_id']} | {row['configuration']} | {flag(row['last_generation_executed'])} "
                     f"| {flag(row['last_generation_target_executable'])} | {flag(row['any_executable_target'])} "
                     f"| {flag(row['historical_issue_executable'])} |")
    lines += ["", "## Definitions", ""]
    lines += [f"- {key}: {value}" for key, value in report["definitions"].items()]
    lines += ["", f"Manifest SHA-256: `{report['manifest_sha256']}`.", ""]
    return "\n".join(lines)
