from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import json
import math

from .models import Outcome


@dataclass(frozen=True)
class IssueResult:
    instance_id: str
    configuration: str
    generation_accepted: bool
    buggy_outcome: Outcome
    fixed_outcome: Outcome | None
    attempts: int
    runtime_seconds: float
    input_tokens: int = 0
    output_tokens: int = 0
    estimated_cost_usd: float = 0.0
    control_applicable: bool | None = None

    @property
    def fail_pass_success(self) -> bool:
        return (
            self.generation_accepted
            and self.buggy_outcome is Outcome.FAILED
            and self.fixed_outcome is Outcome.PASSED
        )

    @property
    def outcome_resolved(self) -> bool:
        """Only a fixed pass/fail resolves an accepted candidate's outcome."""
        return not self.generation_accepted or self.fixed_outcome in {Outcome.PASSED, Outcome.FAILED}

    @property
    def executable(self) -> bool:
        """Historical last-executed outcome flag; not a final-candidate rate.

        See execution_coverage for explicit generation/execution denominators.
        Preserve this definition for frozen result and summary reproduction.
        """
        return self.buggy_outcome in {Outcome.PASSED, Outcome.FAILED}

    @property
    def false_acceptance(self) -> bool:
        return self.generation_accepted and self.fixed_outcome is Outcome.FAILED


@dataclass(frozen=True)
class ConfigurationSummary:
    configuration: str
    issues: int
    fail_pass_successes: int
    fail_pass_rate: float | None
    outcome_resolved_issues: int
    executable_tests: int
    executable_rate: float
    accepted_during_generation: int
    false_acceptances: int
    accepted_awaiting_fixed_evaluation: int
    accepted_fixed_evaluation_inconclusive: int
    attempts: int
    runtime_seconds: float
    input_tokens: int
    output_tokens: int
    estimated_cost_usd: float


def summarize_configuration(results: list[IssueResult]) -> ConfigurationSummary:
    if not results:
        raise ValueError("cannot summarize an empty result set")
    configurations = {result.configuration for result in results}
    if len(configurations) != 1:
        raise ValueError("configuration summary requires exactly one configuration")
    count = len(results)
    successes = sum(result.fail_pass_success for result in results)
    resolved = sum(result.outcome_resolved for result in results)
    executable = sum(result.executable for result in results)
    return ConfigurationSummary(
        configuration=results[0].configuration,
        issues=count,
        fail_pass_successes=successes,
        # A partial pilot has no measured overall rate. Treating an accepted
        # but unverified test as a failure would silently bias comparisons.
        fail_pass_rate=successes / count if resolved == count else None,
        outcome_resolved_issues=resolved,
        executable_tests=executable,
        executable_rate=executable / count,
        accepted_during_generation=sum(result.generation_accepted for result in results),
        false_acceptances=sum(result.false_acceptance for result in results),
        accepted_awaiting_fixed_evaluation=sum(result.generation_accepted and result.fixed_outcome is None for result in results),
        accepted_fixed_evaluation_inconclusive=sum(
            result.generation_accepted and result.fixed_outcome in {Outcome.ERROR, Outcome.TIMEOUT, Outcome.SKIPPED}
            for result in results
        ),
        attempts=sum(result.attempts for result in results),
        runtime_seconds=sum(result.runtime_seconds for result in results),
        input_tokens=sum(result.input_tokens for result in results),
        output_tokens=sum(result.output_tokens for result in results),
        estimated_cost_usd=sum(result.estimated_cost_usd for result in results),
    )


def paired_success_table(
    baseline: list[IssueResult], differential: list[IssueResult]
) -> dict[str, int | list[str]]:
    if len({r.instance_id for r in baseline}) != len(baseline) or len({r.instance_id for r in differential}) != len(differential):
        raise ValueError("duplicate instance IDs cannot be paired")
    baseline_by_id = {result.instance_id: result for result in baseline}
    differential_by_id = {result.instance_id: result for result in differential}
    shared = sorted(baseline_by_id.keys() & differential_by_id.keys())
    unverified: list[str] = []
    table: dict[str, int | list[str]] = {
        "shared_instance_ids": shared,
        "paired_evaluated_issues": 0,
        "unverified_instance_ids": unverified,
        "both_succeed": 0,
        "baseline_only": 0,
        "differential_only": 0,
        "neither_succeeds": 0,
    }
    for instance_id in shared:
        baseline_result = baseline_by_id[instance_id]
        differential_result = differential_by_id[instance_id]
        if not baseline_result.outcome_resolved or not differential_result.outcome_resolved:
            unverified.append(instance_id)
            continue
        table["paired_evaluated_issues"] += 1
        baseline_success = baseline_result.fail_pass_success
        differential_success = differential_result.fail_pass_success
        if baseline_success and differential_success:
            table["both_succeed"] += 1
        elif baseline_success:
            table["baseline_only"] += 1
        elif differential_success:
            table["differential_only"] += 1
        else:
            table["neither_succeeds"] += 1
    return table


def load_results(path: Path) -> list[IssueResult]:
    def nonnegative_int(value: object, name: str) -> int:
        if type(value) is not int or value < 0:
            raise ValueError(f"{name} must be a nonnegative integer")
        return value

    def nonnegative_number(value: object, name: str) -> float:
        if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
            raise ValueError(f"{name} must be a finite nonnegative number")
        return float(value)

    results = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        data = json.loads(line)
        try:
            fixed = data.get("fixed_outcome")
            if type(data["generation_accepted"]) is not bool:
                raise ValueError("generation_accepted must be a JSON boolean")
            if data["configuration"] not in {"baseline", "differential"}:
                raise ValueError("unknown configuration")
            if not isinstance(data["instance_id"], str) or not data["instance_id"].strip():
                raise ValueError("instance_id must be nonempty text")
            if data.get("control_applicable") is not None and type(data["control_applicable"]) is not bool:
                raise ValueError("control_applicable must be a JSON boolean or null")
            record = IssueResult(
                    instance_id=data["instance_id"],
                    configuration=data["configuration"],
                    generation_accepted=data["generation_accepted"],
                    buggy_outcome=Outcome(data["buggy_outcome"]),
                    fixed_outcome=Outcome(fixed) if fixed is not None else None,
                    attempts=nonnegative_int(data["attempts"], "attempts"),
                    runtime_seconds=nonnegative_number(data["runtime_seconds"], "runtime_seconds"),
                    input_tokens=nonnegative_int(data.get("input_tokens", 0), "input_tokens"),
                    output_tokens=nonnegative_int(data.get("output_tokens", 0), "output_tokens"),
                    estimated_cost_usd=nonnegative_number(data.get("estimated_cost_usd", 0.0), "estimated_cost_usd"),
                    control_applicable=data.get("control_applicable"),
                )
            if record.attempts > 4:
                raise ValueError("attempts exceed the four-call experiment limit")
            if record.generation_accepted and record.buggy_outcome is not Outcome.FAILED:
                raise ValueError("accepted generation must have a buggy assertion failure")
            if not record.generation_accepted and record.fixed_outcome is not None:
                raise ValueError("rejected generation cannot have a fixed outcome")
            fixed_status = data.get("fixed_verification_status")
            if fixed_status is not None:
                expected_status = ("not_run" if record.fixed_outcome is None else
                                   "conclusive" if record.fixed_outcome in {Outcome.PASSED, Outcome.FAILED}
                                   else "inconclusive")
                if fixed_status != expected_status:
                    raise ValueError("fixed verification status disagrees with outcome")
            results.append(record)
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"invalid result at {path}:{line_number}: {exc}") from exc
    return results


def summarize_experiment(results: list[IssueResult]) -> dict:
    grouped: dict[str, list[IssueResult]] = {}
    for result in results:
        grouped.setdefault(result.configuration, []).append(result)
    for name, items in grouped.items():
        if len({item.instance_id for item in items}) != len(items):
            raise ValueError(f"duplicate instance ID in {name}")
    summary = {
        name: asdict(summarize_configuration(items))
        for name, items in sorted(grouped.items())
    }
    if "baseline" in grouped and "differential" in grouped:
        summary["paired_success_table"] = paired_success_table(
            grouped["baseline"], grouped["differential"]
        )
    return summary

