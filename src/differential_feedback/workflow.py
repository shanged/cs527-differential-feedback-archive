"""Mockable one-issue revision controller.

The narrow run-one CLI supplies the verified pinned-image executor. This module
itself is independent of Docker and does not run generated code directly.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import re
from typing import Any, Callable

from .budget import BudgetLimits, BudgetUsage, reserve_call
from .candidate import PairCandidate, parse_candidate_object, validate_candidate
from .dataset import PublicIssueContext
from .evaluator import evaluate_pair
from .models import Decision, PairObservation
from .openai_generation import OneShotConfig, analyze_response, prepare_request
from .quality_policy import validate_pair_v2, validate_pair_v3, validate_pair_v4, validate_pair_v6
from .runtime_diagnosis import diagnosis, diagnosis_v5, evaluate_pair_v2, evaluate_pair_v5
from .reviewed_workflow import ReviewedRun, run_reviewed_issue


SendRequest = Callable[[dict[str, Any]], dict[str, Any]]
ExecutePair = Callable[[PairCandidate, int], PairObservation]


@dataclass(frozen=True)
class AttemptTrace:
    number: int
    request_sha256: str
    analysis: dict[str, Any]
    observation: PairObservation | None = None
    decision: Decision | None = None


@dataclass(frozen=True)
class IssueRun:
    instance_id: str
    status: str
    attempts: tuple[AttemptTrace, ...]
    usage: BudgetUsage

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ResumeSeed:
    """Previously completed one-shot result; source is never executed directly."""

    request_sha256: str
    analysis: dict[str, Any]


def validate_resume_seed(seed: ResumeSeed, config: OneShotConfig) -> tuple[AttemptTrace, BudgetUsage, dict[str, Any]]:
    """Recheck untrusted saved output under current static and budget rules."""
    if not isinstance(seed, ResumeSeed) or not isinstance(seed.request_sha256, str) \
            or not re.fullmatch(r"[0-9a-f]{64}", seed.request_sha256):
        raise ValueError("invalid resume request hash")
    analysis = seed.analysis
    if not isinstance(analysis, dict) or analysis.get("status") != "completed" \
            or analysis.get("served_model") != config.model \
            or analysis.get("service_tier") not in (None, "default"):
        raise ValueError("resume artifact is not a completed response from the configured model")
    usage = analysis.get("usage")
    if not isinstance(usage, dict) or type(usage.get("input_tokens")) is not int \
            or type(usage.get("output_tokens")) is not int \
            or usage["input_tokens"] < 0 or usage["output_tokens"] < 0:
        raise ValueError("resume artifact has invalid token usage")
    candidate_data = analysis.get("candidate")
    candidate = parse_candidate_object(candidate_data)
    validation = validate_candidate(candidate)
    if validation.valid:
        raise ValueError("resume requires a statically invalid initial candidate")
    cost = (
        usage["input_tokens"] * config.input_usd_per_million
        + usage["output_tokens"] * config.output_usd_per_million
    ) / 1_000_000
    checked_analysis = {
        "response_id": analysis.get("response_id"),
        "served_model": config.model,
        "status": "completed",
        "usage": {"input_tokens": usage["input_tokens"], "output_tokens": usage["output_tokens"]},
        "estimated_cost_from_usage_usd": round(cost, 6),
        "candidate": candidate_data,
        "validation": validation.to_dict(),
        "error": "candidate failed local static validation",
    }
    context = {
        "previous_candidate": candidate_data,
        "feedback": {"kind": "static_validation", "findings": checked_analysis["validation"]["findings"]},
    }
    return (
        AttemptTrace(1, seed.request_sha256, checked_analysis),
        BudgetUsage(1, usage["input_tokens"], usage["output_tokens"], cost),
        context,
    )


def _feedback_context(candidate: dict[str, Any], observation: PairObservation, decision: Decision,
                      next_action: str, *, validation_profile: str = "v1") -> dict[str, Any]:
    def test_result(name: str) -> dict[str, Any]:
        execution = getattr(observation, name)
        result = {
            "outcome": execution.outcome.value,
            "exit_code": execution.exit_code,
            "stdout_tail": execution.stdout[-2_000:],
            "stderr_tail": execution.stderr[-2_000:],
        }
        if validation_profile in {"v2", "v3", "v4", "v5", "v6"}:
            result["diagnosis"] = (diagnosis_v5(execution) if validation_profile in {"v5", "v6"}
                                   else diagnosis(execution))
            result["runner_output_tail"] = execution.runner_output_tail[-2_000:]
        return result

    return {
        "previous_candidate": candidate,
        "feedback": {
            "kind": "buggy_revision_execution",
            "target": test_result("target"),
            "control": test_result("control"),
            "decision": decision.value,
            "next_action": next_action,
        },
    }


def run_issue_with_callbacks(
    issue: PublicIssueContext,
    initial_instructions: str,
    revision_instructions: str,
    schema: dict[str, Any],
    config: OneShotConfig,
    limits: BudgetLimits,
    *,
    send_request: SendRequest,
    execute_pair: ExecutePair,
    max_revisions: int = 3,
    resume_seed: ResumeSeed | None = None,
    validation_profile: str = "v1",
    source_context: dict[str, Any] | None = None,
) -> IssueRun | ReviewedRun:
    """Try one initial pair and at most three revisions, with matched budgets.

    No retries occur after a transport error; such errors propagate because a
    request may already have been billed. The caller owns persistent spend
    tracking and must supply an isolated executor for generated code.
    """
    if validation_profile in {"v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        if resume_seed is not None:
            raise ValueError("v7 cannot resume a legacy generation seed")
        return run_reviewed_issue(issue, initial_instructions, revision_instructions, schema,
            config, limits, arm="differential", send_request=send_request, execute=execute_pair,
            max_revisions=max_revisions, source_context=source_context, validation_profile=validation_profile)
    if type(max_revisions) is not int or not 0 <= max_revisions <= 3:
        raise ValueError("max_revisions must be an integer in [0, 3]")
    if validation_profile not in {"v1", "v2", "v3", "v4", "v5", "v6"}:
        raise ValueError("unknown validation profile")
    if validation_profile in {"v2", "v3", "v4", "v5", "v6"} and resume_seed is not None:
        raise ValueError("post-pilot profiles do not resume a v1 generation artifact")
    if validation_profile == "v1" and source_context is not None:
        raise ValueError("v1 cannot receive post-pilot source context")
    if not revision_instructions.strip():
        raise ValueError("revision instructions cannot be empty")

    if resume_seed is None:
        used = BudgetUsage()
        attempts: list[AttemptTrace] = []
        context: dict[str, Any] | None = None
    else:
        initial, used, context = validate_resume_seed(resume_seed, config)
        attempts = [initial]
        if used.calls > limits.max_calls or used.input_tokens > limits.max_input_tokens \
                or used.output_tokens > limits.max_output_tokens or used.cost_usd > limits.max_cost_usd:
            return IssueRun(issue.instance_id, "budget_exhausted_before_request", tuple(attempts), used)
    for number in range(len(attempts) + 1, max_revisions + 2):
        instructions = initial_instructions if number == 1 else revision_instructions
        try:
            payload, preview = prepare_request(
                issue, instructions, schema, config, revision_context=context,
                source_context=source_context,
            )
        except RuntimeError:
            return IssueRun(issue.instance_id, "budget_exhausted_before_request", tuple(attempts), used)
        except ValueError:
            return IssueRun(issue.instance_id, "request_invalid_before_send", tuple(attempts), used)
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
            return IssueRun(issue.instance_id, "budget_exhausted_before_request", tuple(attempts), used)
        response = send_request(payload)
        analysis = analyze_response(response, config)
        raw_usage = analysis["usage"]
        if not isinstance(raw_usage, dict) or type(raw_usage.get("input_tokens")) is not int \
                or type(raw_usage.get("output_tokens")) is not int \
                or raw_usage["input_tokens"] < 0 or raw_usage["output_tokens"] < 0:
            attempts.append(AttemptTrace(number, preview["request_sha256"], analysis))
            return IssueRun(issue.instance_id, "usage_unknown_stop", tuple(attempts), used)
        call_cost = (
            raw_usage["input_tokens"] * config.input_usd_per_million
            + raw_usage["output_tokens"] * config.output_usd_per_million
        ) / 1_000_000
        used = BudgetUsage(
            calls=used.calls + 1,
            input_tokens=used.input_tokens + raw_usage["input_tokens"],
            output_tokens=used.output_tokens + raw_usage["output_tokens"],
            cost_usd=used.cost_usd + call_cost,
        )
        if (used.calls > limits.max_calls or used.input_tokens > limits.max_input_tokens
                or used.output_tokens > limits.max_output_tokens or used.cost_usd > limits.max_cost_usd):
            attempts.append(AttemptTrace(number, preview["request_sha256"], analysis))
            return IssueRun(issue.instance_id, "budget_exceeded_after_response", tuple(attempts), used)
        candidate_data = analysis["candidate"]
        if not isinstance(candidate_data, dict):
            attempts.append(AttemptTrace(number, preview["request_sha256"], analysis))
            return IssueRun(issue.instance_id, "model_response_unusable", tuple(attempts), used)
        if analysis["error"] == "candidate failed local static validation":
            attempts.append(AttemptTrace(number, preview["request_sha256"], analysis))
            context = {
                "previous_candidate": candidate_data,
                "feedback": {"kind": "static_validation", "findings": analysis["validation"]["findings"]},
            }
            continue
        if analysis["error"] is not None:
            attempts.append(AttemptTrace(number, preview["request_sha256"], analysis))
            return IssueRun(issue.instance_id, "model_response_unusable", tuple(attempts), used)

        candidate = parse_candidate_object(candidate_data)
        if validation_profile in {"v2", "v3", "v4", "v5", "v6"}:
            quality = (validate_pair_v6(candidate) if validation_profile == "v6" else
                       validate_pair_v4(candidate) if validation_profile in {"v4", "v5"} else
                       validate_pair_v3(candidate) if validation_profile == "v3" else
                       validate_pair_v2(candidate))
            if not quality.valid:
                analysis = {**analysis, "validation": quality.to_dict(),
                            "error": "candidate failed local static validation"}
                attempts.append(AttemptTrace(number, preview["request_sha256"], analysis))
                context = {"previous_candidate": candidate_data,
                           "feedback": {"kind": "static_validation",
                                        "findings": analysis["validation"]["findings"]}}
                continue
        observation = execute_pair(candidate, number)
        if observation.instance_id != issue.instance_id or observation.iteration != number:
            raise ValueError("executor returned an observation for the wrong issue or iteration")
        feedback = (evaluate_pair_v5(observation) if validation_profile in {"v5", "v6"} else
                    evaluate_pair_v2(observation) if validation_profile in {"v2", "v3", "v4"}
                    else evaluate_pair(observation))
        attempts.append(AttemptTrace(number, preview["request_sha256"], analysis,
                                     observation, feedback.decision))
        if feedback.decision is Decision.ACCEPT_PAIR:
            return IssueRun(issue.instance_id, "accepted_on_buggy_revision", tuple(attempts), used)
        if feedback.decision is Decision.RETRY_INFRASTRUCTURE:
            return IssueRun(issue.instance_id, "infrastructure_stop", tuple(attempts), used)
        context = _feedback_context(candidate_data, observation, feedback.decision,
                                    feedback.next_action, validation_profile=validation_profile)
    return IssueRun(issue.instance_id, "revision_limit_reached", tuple(attempts), used)
