"""Single-target revision arm for a matched issue-level comparison.

The caller supplies the same isolated Docker runner and durable sender used by
the paired arm. Fixed-code evaluation is deliberately outside this controller.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Callable

from .budget import BudgetLimits, BudgetUsage, reserve_call
from .candidate import parse_target_candidate_object
from .dataset import PublicIssueContext
from .models import Outcome, TestExecution
from .openai_generation import OneShotConfig, analyze_response, prepare_request
from .quality_policy import validate_target_v2, validate_target_v6
from .runtime_diagnosis import candidate_error_diagnosis, diagnosis, diagnosis_v5
from .reviewed_workflow import ReviewedRun, run_reviewed_issue


@dataclass(frozen=True)
class BaselineAttempt:
    number: int
    request_sha256: str
    analysis: dict[str, Any]
    execution: TestExecution | None = None


@dataclass(frozen=True)
class BaselineRun:
    instance_id: str
    configuration: str
    status: str
    attempts: tuple[BaselineAttempt, ...]
    usage: BudgetUsage

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def run_baseline_with_callbacks(
    issue: PublicIssueContext,
    initial_instructions: str,
    revision_instructions: str,
    schema: dict[str, Any],
    config: OneShotConfig,
    limits: BudgetLimits,
    *,
    send_request: Callable[[dict[str, Any]], dict[str, Any]],
    execute_target: Callable[[str, int], TestExecution],
    max_revisions: int = 3,
    validation_profile: str = "v1",
    source_context: dict[str, Any] | None = None,
) -> BaselineRun | ReviewedRun:
    """Revise one target using only its buggy-revision result.

    A failed assertion is a provisional acceptance. The separate fixed stage
    must still check that the frozen test passes with the official fix.
    """
    if validation_profile in {"v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        return run_reviewed_issue(issue, initial_instructions, revision_instructions, schema,
            config, limits, arm="baseline", send_request=send_request, execute=execute_target,
            max_revisions=max_revisions, source_context=source_context, validation_profile=validation_profile)
    if type(max_revisions) is not int or not 0 <= max_revisions <= 3:
        raise ValueError("max_revisions must be an integer in [0, 3]")
    if validation_profile not in {"v1", "v2", "v3", "v4", "v5", "v6"}:
        raise ValueError("unknown validation profile")
    if validation_profile == "v1" and source_context is not None:
        raise ValueError("v1 cannot receive post-pilot source context")
    if not initial_instructions.strip() or not revision_instructions.strip():
        raise ValueError("baseline instructions cannot be empty")
    used = BudgetUsage()
    attempts: list[BaselineAttempt] = []
    context: dict[str, Any] | None = None

    def finish(status: str) -> BaselineRun:
        return BaselineRun(issue.instance_id, "baseline", status, tuple(attempts), used)

    for number in range(1, max_revisions + 2):
        try:
            payload, preview = prepare_request(
                issue, initial_instructions if number == 1 else revision_instructions,
                schema, config, revision_context=context, format_name="target_candidate",
                source_context=source_context,
            )
        except RuntimeError:
            return finish("budget_exhausted_before_request")
        except ValueError:
            return finish("request_invalid_before_send")
        try:
            reserve_call(
                limits, used,
                input_tokens=preview["conservative_input_token_estimate"],
                output_tokens=config.max_output_tokens,
                estimated_cost_usd=(
                    preview["conservative_input_token_estimate"] * config.input_usd_per_million
                    + config.max_output_tokens * config.output_usd_per_million
                ) / 1_000_000,
            )
        except RuntimeError:
            return finish("budget_exhausted_before_request")

        # Transport exceptions propagate. A request may have been billed, so it
        # must never be retried automatically.
        analysis = analyze_response(send_request(payload), config, candidate_kind="target")
        raw_usage = analysis["usage"]
        if not isinstance(raw_usage, dict) or type(raw_usage.get("input_tokens")) is not int \
                or type(raw_usage.get("output_tokens")) is not int \
                or raw_usage["input_tokens"] < 0 or raw_usage["output_tokens"] < 0:
            attempts.append(BaselineAttempt(number, preview["request_sha256"], analysis))
            return finish("usage_unknown_stop")
        call_cost = (
            raw_usage["input_tokens"] * config.input_usd_per_million
            + raw_usage["output_tokens"] * config.output_usd_per_million
        ) / 1_000_000
        used = BudgetUsage(used.calls + 1, used.input_tokens + raw_usage["input_tokens"],
                           used.output_tokens + raw_usage["output_tokens"], used.cost_usd + call_cost)
        if used.calls > limits.max_calls or used.input_tokens > limits.max_input_tokens \
                or used.output_tokens > limits.max_output_tokens or used.cost_usd > limits.max_cost_usd:
            attempts.append(BaselineAttempt(number, preview["request_sha256"], analysis))
            return finish("budget_exceeded_after_response")
        candidate_data = analysis["candidate"]
        if not isinstance(candidate_data, dict):
            attempts.append(BaselineAttempt(number, preview["request_sha256"], analysis))
            return finish("model_response_unusable")
        if analysis["error"] == "candidate failed local static validation":
            attempts.append(BaselineAttempt(number, preview["request_sha256"], analysis))
            context = {"previous_candidate": candidate_data, "feedback": {
                "kind": "static_validation", "findings": analysis["validation"]["findings"],
            }}
            continue
        if analysis["error"] is not None:
            attempts.append(BaselineAttempt(number, preview["request_sha256"], analysis))
            return finish("model_response_unusable")
        candidate = parse_target_candidate_object(candidate_data)
        if validation_profile in {"v2", "v3", "v4", "v5", "v6"}:
            quality = validate_target_v6(candidate) if validation_profile == "v6" else validate_target_v2(candidate)
            if not quality.valid:
                analysis = {**analysis, "validation": quality.to_dict(),
                            "error": "candidate failed local static validation"}
                attempts.append(BaselineAttempt(number, preview["request_sha256"], analysis))
                context = {"previous_candidate": candidate_data,
                           "feedback": {"kind": "static_validation",
                                        "findings": analysis["validation"]["findings"]}}
                continue
        execution = execute_target(candidate.target_test, number)
        if execution.name != "target":
            raise ValueError("executor returned a non-target result")
        attempts.append(BaselineAttempt(number, preview["request_sha256"], analysis, execution))
        runtime_diagnosis = (diagnosis_v5(execution) if validation_profile in {"v5", "v6"} else
                             diagnosis(execution) if validation_profile in {"v2", "v3", "v4"} else None)
        if (execution.outcome is Outcome.FAILED and execution.exit_code != 1) \
                or (execution.outcome in {Outcome.PASSED, Outcome.SKIPPED}
                    and execution.exit_code != 0):
            return finish("infrastructure_stop")
        if execution.outcome is Outcome.FAILED and not (
                runtime_diagnosis is not None
                and runtime_diagnosis["category"] == "nested_no_tests_collected"):
            return finish("accepted_on_buggy_revision")
        repairable = validation_profile in {"v5", "v6"} and candidate_error_diagnosis(execution) is not None
        if execution.outcome in {Outcome.ERROR, Outcome.TIMEOUT} and not repairable:
            return finish("infrastructure_stop")
        target_feedback = {"outcome": execution.outcome.value, "exit_code": execution.exit_code,
                           "stdout_tail": execution.stdout[-2000:], "stderr_tail": execution.stderr[-2000:]}
        if runtime_diagnosis is not None:
            target_feedback["diagnosis"] = runtime_diagnosis
            target_feedback["runner_output_tail"] = execution.runner_output_tail[-2000:]
        context = {"previous_candidate": candidate_data, "feedback": {
            "kind": "buggy_revision_execution",
            "target": target_feedback,
            "next_action": (runtime_diagnosis["next_action"] if runtime_diagnosis is not None
                            and (runtime_diagnosis["category"] == "nested_no_tests_collected" or repairable)
                            else "Revise the target to fail for the reported bug on the buggy revision."),
        }}
    return finish("revision_limit_reached")
