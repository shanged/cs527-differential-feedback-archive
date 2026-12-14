"""Convert a completed buggy-revision run into a conservative result record.

This module never executes code or calls a model. A fixed outcome is deliberately
left unknown until a separate fixed-revision evaluator supplies real evidence.
"""

from __future__ import annotations

import json
import math
from typing import Any

from .candidate import (parse_candidate_object, parse_target_candidate_object,
                        validate_candidate, validate_target_candidate)
from .metrics import IssueResult
from .models import Decision, Outcome, PairObservation, TestExecution
from .evaluator import evaluate_pair
from .openai_generation import (
    FIRST_RUN_INPUT_USD_PER_MILLION,
    FIRST_RUN_MODEL,
    FIRST_RUN_OUTPUT_USD_PER_MILLION,
)
from .quality_policy import (validate_pair_v2, validate_pair_v3,
                             validate_pair_v4, validate_pair_v6, validate_target_v2, validate_target_v6)
from .runtime_diagnosis import candidate_error_diagnosis, diagnosis, evaluate_pair_v2, evaluate_pair_v5


def _profile(data: dict) -> str:
    profile = data.get("validation_profile", "v1")
    if profile not in {"v1", "v2", "v3", "v4", "v5", "v6"}:
        raise ValueError("unknown validation profile")
    return profile


def _pair_validation(candidate: Any, profile: str):
    if profile == "v6":
        return validate_pair_v6(candidate)
    if profile in {"v4", "v5", "v6"}:
        return validate_pair_v4(candidate)
    if profile == "v3":
        return validate_pair_v3(candidate)
    if profile == "v2":
        return validate_pair_v2(candidate)
    return validate_candidate(candidate)


def _target_validation(candidate: Any, profile: str):
    if profile == "v6":
        return validate_target_v6(candidate)
    return (validate_target_v2(candidate) if profile in {"v2", "v3", "v4", "v5", "v6"}
            else validate_target_candidate(candidate))


def _audit_versioned_accepted_trace(issue_id: str, attempts: list[dict[str, Any]],
                                    profile: str) -> None:
    """Recheck every v3/v4 revision under its original structural policy."""
    for index, attempt in enumerate(attempts):
        analysis = attempt["analysis"]
        candidate = parse_candidate_object(analysis.get("candidate"))
        checked = _pair_validation(candidate, profile)
        observation = attempt.get("observation")
        if not checked.valid:
            if index == len(attempts) - 1 or observation is not None \
                    or attempt.get("decision") is not None \
                    or analysis.get("error") != "candidate failed local static validation" \
                    or analysis.get("validation") != json.loads(json.dumps(checked.to_dict())):
                raise ValueError(f"{profile} structural rejection conflicts with saved attempt")
            continue
        if analysis.get("error") is not None or not isinstance(observation, dict) \
                or observation.get("instance_id") != issue_id \
                or observation.get("iteration") != index + 1:
            raise ValueError(f"{profile} valid attempt lacks matching execution")
        target = _audited_execution(observation.get("target"), "target")
        control = _audited_execution(observation.get("control"), "control")
        decision = (evaluate_pair_v5 if profile in {"v5", "v6"} else evaluate_pair_v2)(
            PairObservation(issue_id, index + 1, target, control)).decision
        if attempt.get("decision") != decision.value \
                or (index == len(attempts) - 1) != (decision is Decision.ACCEPT_PAIR) \
                or index < len(attempts) - 1 and decision is Decision.RETRY_INFRASTRUCTURE:
            raise ValueError(f"{profile} attempt decision conflicts with execution")


def _nonnegative_int(value: object, name: str) -> int:
    if type(value) is not int or value < 0:
        raise ValueError(f"{name} must be a nonnegative integer")
    return value


def _nonnegative_float(value: object, name: str) -> float:
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} must be a finite nonnegative number")
    return float(value)


def accepted_run_to_issue_result(data: object) -> IssueResult:
    """Audit one accepted pilot run; never infer success on the fixed revision."""
    if not isinstance(data, dict) or data.get("status") != "accepted_on_buggy_revision":
        raise ValueError("run was not accepted on the buggy revision")
    if data.get("validation_profile") in {"v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        from .reviewed_workflow import audit_reviewed_run
        return audit_reviewed_run(data, accepted=True)
    profile = _profile(data)
    if data.get("configuration") == "baseline":
        return accepted_baseline_to_issue_result(data)
    if data.get("configuration") not in (None, "differential"):
        raise ValueError("unknown run configuration")
    issue_id = data.get("instance_id")
    attempts = data.get("attempts")
    if not isinstance(issue_id, str) or not issue_id.strip() \
            or not isinstance(attempts, list) or not 1 <= len(attempts) <= 4:
        raise ValueError("run has an invalid issue or attempt count")
    input_tokens = output_tokens = 0
    runtime = 0.0
    for number, attempt in enumerate(attempts, 1):
        if not isinstance(attempt, dict) or type(attempt.get("number")) is not int \
                or attempt["number"] != number:
            raise ValueError("run has nonsequential attempts")
        analysis = attempt.get("analysis")
        if not isinstance(analysis, dict) or analysis.get("status") != "completed" \
                or analysis.get("served_model") != FIRST_RUN_MODEL \
                or analysis.get("service_tier") not in (None, "default"):
            raise ValueError("run has an invalid model response")
        usage = analysis.get("usage")
        if not isinstance(usage, dict):
            raise ValueError("run has missing token usage")
        input_tokens += _nonnegative_int(usage.get("input_tokens"), "input_tokens")
        output_tokens += _nonnegative_int(usage.get("output_tokens"), "output_tokens")
        observation = attempt.get("observation")
        if observation is not None:
            if not isinstance(observation, dict) or observation.get("instance_id") != issue_id \
                    or type(observation.get("iteration")) is not int \
                    or observation["iteration"] != number:
                raise ValueError("run has a mismatched observation")
            for name in ("target", "control"):
                execution = observation.get(name)
                if not isinstance(execution, dict) or execution.get("name") != name:
                    raise ValueError("run has an invalid execution record")
                runtime += _nonnegative_float(execution.get("duration_seconds"), "duration_seconds")
    if profile in {"v3", "v4", "v5", "v6"}:
        _audit_versioned_accepted_trace(issue_id, attempts, profile)
    final = attempts[-1]
    analysis = final["analysis"]
    candidate = parse_candidate_object(analysis.get("candidate"))
    if not _pair_validation(candidate, profile).valid:
        raise ValueError("accepted candidate fails current static validation")
    observation = final.get("observation")
    target = observation.get("target") if isinstance(observation, dict) else None
    control = observation.get("control") if isinstance(observation, dict) else None
    if final.get("decision") != "accept_pair" or not isinstance(target, dict) \
            or not isinstance(control, dict) \
            or target.get("outcome") != Outcome.FAILED.value \
            or type(target.get("exit_code")) is not int or target["exit_code"] != 1 \
            or control.get("outcome") != Outcome.PASSED.value \
            or type(control.get("exit_code")) is not int or control["exit_code"] != 0:
        raise ValueError("accepted run lacks target-fail/control-pass evidence")
    if profile in {"v2", "v3", "v4", "v5", "v6"} and diagnosis(_audited_execution(target, "target"))["category"] \
            == "nested_no_tests_collected":
        raise ValueError("accepted run contains an incidental zero-collection failure")
    totals = data.get("usage")
    expected_cost = (
        input_tokens * FIRST_RUN_INPUT_USD_PER_MILLION
        + output_tokens * FIRST_RUN_OUTPUT_USD_PER_MILLION
    ) / 1_000_000
    if not isinstance(totals, dict) or type(totals.get("calls")) is not int \
            or totals["calls"] != len(attempts) \
            or type(totals.get("input_tokens")) is not int or totals["input_tokens"] != input_tokens \
            or type(totals.get("output_tokens")) is not int or totals["output_tokens"] != output_tokens \
            or not math.isclose(_nonnegative_float(totals.get("cost_usd"), "cost_usd"),
                                 expected_cost, rel_tol=0, abs_tol=1e-9):
        raise ValueError("run usage totals are inconsistent")
    return IssueResult(
        instance_id=issue_id,
        configuration="differential",
        generation_accepted=True,
        buggy_outcome=Outcome.FAILED,
        fixed_outcome=None,
        attempts=len(attempts),
        runtime_seconds=runtime,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        estimated_cost_usd=expected_cost,
        # Minimality/applicability is a human pilot audit, not implied by a
        # passing control test or high textual similarity.
        control_applicable=None,
    )


def accepted_baseline_to_issue_result(data: object) -> IssueResult:
    """Audit an accepted single-target run without inferring a fixed result."""
    if not isinstance(data, dict) or data.get("configuration") != "baseline" \
            or data.get("status") != "accepted_on_buggy_revision":
        raise ValueError("run is not an accepted baseline")
    if data.get("validation_profile") in {"v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        from .reviewed_workflow import audit_reviewed_run
        return audit_reviewed_run(data, accepted=True)
    profile = _profile(data)
    issue_id, attempts, totals = data.get("instance_id"), data.get("attempts"), data.get("usage")
    if not isinstance(issue_id, str) or not issue_id.strip() \
            or not isinstance(attempts, list) or not 1 <= len(attempts) <= 4:
        raise ValueError("baseline has an invalid issue or attempt count")
    input_tokens = output_tokens = 0
    runtime = 0.0
    for number, attempt in enumerate(attempts, 1):
        if not isinstance(attempt, dict) or type(attempt.get("number")) is not int \
                or attempt["number"] != number:
            raise ValueError("baseline has nonsequential attempts")
        analysis = attempt.get("analysis")
        if not isinstance(analysis, dict) or analysis.get("status") != "completed" \
                or analysis.get("served_model") != FIRST_RUN_MODEL \
                or analysis.get("service_tier") not in (None, "default"):
            raise ValueError("baseline has an invalid model response")
        usage = analysis.get("usage")
        if not isinstance(usage, dict):
            raise ValueError("baseline has missing token usage")
        input_tokens += _nonnegative_int(usage.get("input_tokens"), "input_tokens")
        output_tokens += _nonnegative_int(usage.get("output_tokens"), "output_tokens")
        candidate = parse_target_candidate_object(analysis.get("candidate"))
        validation = _target_validation(candidate, profile)
        execution = attempt.get("execution")
        if not validation.valid:
            if execution is not None or number == len(attempts) \
                    or analysis.get("error") != "candidate failed local static validation":
                raise ValueError("baseline executed or accepted an invalid target")
            if profile == "v6" and (attempt.get("decision") is not None or
                    analysis.get("validation") != json.loads(json.dumps(validation.to_dict()))):
                raise ValueError("v6 baseline static findings conflict with saved validation")
            continue
        if analysis.get("error") is not None or not isinstance(execution, dict) \
                or execution.get("name") != "target":
            raise ValueError("baseline has an invalid execution record")
        outcome = execution.get("outcome")
        exit_code = execution.get("exit_code")
        incidental = (profile in {"v2", "v3", "v4", "v5", "v6"} and isinstance(execution, dict)
                      and diagnosis(_audited_execution(execution, "target"))["category"]
                      == "nested_no_tests_collected")
        repairable = (profile in {"v5", "v6"} and
                      candidate_error_diagnosis(_audited_execution(execution, "target")) is not None)
        if type(exit_code) is not int or not (
            (outcome == "failed" and exit_code == 1 and number == len(attempts) and not incidental)
            or (outcome == "failed" and exit_code == 1 and number < len(attempts) and incidental)
            or (outcome in {"passed", "skipped"} and exit_code == 0 and number < len(attempts))
            or (repairable and number < len(attempts))
        ):
            raise ValueError("baseline attempt outcomes conflict with acceptance")
        runtime += _nonnegative_float(execution.get("duration_seconds"), "duration_seconds")
    expected_cost = (input_tokens * FIRST_RUN_INPUT_USD_PER_MILLION
                     + output_tokens * FIRST_RUN_OUTPUT_USD_PER_MILLION) / 1_000_000
    if not isinstance(totals, dict) or type(totals.get("calls")) is not int \
            or totals["calls"] != len(attempts) \
            or type(totals.get("input_tokens")) is not int or totals["input_tokens"] != input_tokens \
            or type(totals.get("output_tokens")) is not int or totals["output_tokens"] != output_tokens \
            or not math.isclose(_nonnegative_float(totals.get("cost_usd"), "cost_usd"),
                                expected_cost, rel_tol=0, abs_tol=1e-9):
        raise ValueError("baseline usage totals are inconsistent")
    return IssueResult(issue_id, "baseline", True, Outcome.FAILED, None,
                       len(attempts), runtime, input_tokens, output_tokens,
                       expected_cost, None)


def rejected_run_to_issue_result(data: object) -> IssueResult:
    """Audit a completed nonacceptance so failures remain in the denominator.

    Uncertain provider usage is intentionally excluded: it requires manual
    reconciliation before a cost-comparable research record can be made.
    """
    if isinstance(data, dict) and data.get("validation_profile") in {"v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        from .reviewed_workflow import audit_reviewed_run
        return audit_reviewed_run(data, accepted=False)
    allowed = {"revision_limit_reached", "infrastructure_stop",
               "model_response_unusable", "budget_exhausted_before_request",
               "request_invalid_before_send", "budget_exceeded_after_response"}
    if not isinstance(data, dict) or data.get("status") not in allowed:
        raise ValueError("run has no auditable nonacceptance status")
    profile = _profile(data)
    arm = data.get("configuration", "differential")
    if arm not in {"baseline", "differential"}:
        raise ValueError("unknown run configuration")
    issue_id, attempts, totals = data.get("instance_id"), data.get("attempts"), data.get("usage")
    if not isinstance(issue_id, str) or not issue_id.strip() \
            or not isinstance(attempts, list) or len(attempts) > 4:
        raise ValueError("run has an invalid issue or attempt count")
    if not attempts and data["status"] not in {"budget_exhausted_before_request",
                                             "request_invalid_before_send"}:
        raise ValueError("run status requires at least one attempt")
    input_tokens = output_tokens = 0
    runtime = 0.0
    last_outcome = Outcome.ERROR
    last_stage = "before_request"
    for number, attempt in enumerate(attempts, 1):
        if not isinstance(attempt, dict) or type(attempt.get("number")) is not int \
                or attempt["number"] != number:
            raise ValueError("run has nonsequential attempts")
        analysis = attempt.get("analysis")
        if not isinstance(analysis, dict) or analysis.get("status") != "completed" \
                or analysis.get("served_model") != FIRST_RUN_MODEL \
                or analysis.get("service_tier") not in (None, "default"):
            raise ValueError("run has an unauditable model response")
        usage = analysis.get("usage")
        if not isinstance(usage, dict):
            raise ValueError("run has missing token usage")
        input_tokens += _nonnegative_int(usage.get("input_tokens"), "input_tokens")
        output_tokens += _nonnegative_int(usage.get("output_tokens"), "output_tokens")
        candidate_data = analysis.get("candidate")
        execution_data = attempt.get("execution") if arm == "baseline" else attempt.get("observation")
        if number == len(attempts) and data["status"] == "budget_exceeded_after_response":
            if execution_data is not None:
                raise ValueError("budget-stopped attempt was executed")
            last_stage = "budget_stop"
            continue
        if candidate_data is None:
            if number != len(attempts) or analysis.get("error") is None:
                raise ValueError("unusable response occurs before the final attempt")
            last_stage = "unusable"
            continue
        candidate = (parse_target_candidate_object(candidate_data) if arm == "baseline"
                     else parse_candidate_object(candidate_data))
        checked = (_target_validation(candidate, profile) if arm == "baseline"
                   else _pair_validation(candidate, profile))
        valid = checked.valid
        if not valid:
            if analysis.get("error") != "candidate failed local static validation" \
                    or execution_data is not None:
                raise ValueError("invalid candidate was executed or mislabeled")
            if profile == "v6" and (attempt.get("decision") is not None or
                    analysis.get("validation") != json.loads(json.dumps(checked.to_dict()))):
                raise ValueError("v6 static findings conflict with saved validation")
            last_stage = "static_invalid"
            continue
        if analysis.get("error") is not None:
            raise ValueError("valid candidate has an unexpected analysis error")
        if execution_data is None:
            if number != len(attempts) or data["status"] != "budget_exceeded_after_response":
                raise ValueError("valid candidate lacks execution evidence")
            last_stage = "budget_stop"
            continue
        if arm == "baseline":
            if not isinstance(execution_data, dict) or execution_data.get("name") != "target":
                raise ValueError("invalid baseline execution")
            target = _audited_execution(execution_data, "target")
            incidental = (profile in {"v2", "v3", "v4", "v5", "v6"} and diagnosis(target)["category"]
                          == "nested_no_tests_collected")
            if target.outcome is Outcome.FAILED and target.exit_code == 1 and not incidental:
                raise ValueError("accepted target was recorded as rejected")
            repairable = profile in {"v5", "v6"} and candidate_error_diagnosis(target) is not None
            last_stage = ("revisable" if repairable else "infrastructure" if target.outcome in {Outcome.ERROR, Outcome.TIMEOUT}
                          or (target.outcome in {Outcome.PASSED, Outcome.SKIPPED}
                              and target.exit_code != 0)
                          or (target.outcome is Outcome.FAILED and target.exit_code != 1)
                          else "revisable")
            runtime += target.duration_seconds
            last_outcome = target.outcome
        else:
            if not isinstance(execution_data, dict) \
                    or execution_data.get("instance_id") != issue_id \
                    or type(execution_data.get("iteration")) is not int \
                    or execution_data["iteration"] != number:
                raise ValueError("invalid pair observation")
            target = _audited_execution(execution_data.get("target"), "target")
            control = _audited_execution(execution_data.get("control"), "control")
            observation = PairObservation(issue_id, number, target, control)
            decision = (evaluate_pair_v5(observation) if profile in {"v5", "v6"} else
                        evaluate_pair_v2(observation) if profile in {"v2", "v3", "v4"}
                        else evaluate_pair(observation)).decision
            if decision is Decision.ACCEPT_PAIR or attempt.get("decision") != decision.value:
                raise ValueError("pair decision disagrees with execution evidence")
            last_stage = "infrastructure" if decision is Decision.RETRY_INFRASTRUCTURE else "revisable"
            runtime += target.duration_seconds + control.duration_seconds
            last_outcome = target.outcome
        if number < len(attempts) and last_stage != "revisable":
            raise ValueError("run continued after a terminal attempt")
    status = data["status"]
    if (status == "revision_limit_reached" and (len(attempts) != 4 or last_stage not in {"revisable", "static_invalid"})) \
            or (status == "infrastructure_stop" and last_stage != "infrastructure") \
            or (status == "model_response_unusable" and last_stage != "unusable") \
            or (status == "budget_exceeded_after_response" and last_stage != "budget_stop") \
            or (status in {"budget_exhausted_before_request", "request_invalid_before_send"}
                and attempts and last_stage not in {"revisable", "static_invalid"}):
        raise ValueError("run status conflicts with attempt evidence")
    expected_cost = (input_tokens * FIRST_RUN_INPUT_USD_PER_MILLION
                     + output_tokens * FIRST_RUN_OUTPUT_USD_PER_MILLION) / 1_000_000
    if not isinstance(totals, dict) or type(totals.get("calls")) is not int \
            or totals["calls"] != len(attempts) \
            or type(totals.get("input_tokens")) is not int or totals["input_tokens"] != input_tokens \
            or type(totals.get("output_tokens")) is not int or totals["output_tokens"] != output_tokens \
            or not math.isclose(_nonnegative_float(totals.get("cost_usd"), "cost_usd"),
                                expected_cost, rel_tol=0, abs_tol=1e-9):
        raise ValueError("run usage totals are inconsistent")
    return IssueResult(issue_id, arm, False, last_outcome, None,
                       len(attempts), runtime, input_tokens, output_tokens,
                       expected_cost, None)


def _audited_execution(data: object, name: str) -> TestExecution:
    if not isinstance(data, dict) or data.get("name") != name \
            or type(data.get("exit_code")) is not int:
        raise ValueError("invalid test execution")
    try:
        outcome = Outcome(data.get("outcome"))
    except ValueError as exc:
        raise ValueError("invalid test outcome") from exc
    duration = _nonnegative_float(data.get("duration_seconds"), "duration_seconds")
    for field in ("stdout", "stderr", "runner_output_tail"):
        if not isinstance(data.get(field, ""), str):
            raise ValueError("test output must be text")
    if len(data.get("runner_output_tail", "").encode("utf-8")) > 12_000:
        raise ValueError("runner output tail is too large")
    nested = data.get("nested_pytest_runs", [])
    phase = data.get("error_phase", "unknown")
    if not isinstance(phase, str) or phase not in {"unknown", "collection", "setup", "teardown"} \
            or phase != "unknown" and not (
                outcome is Outcome.ERROR and (
                    phase == "collection" and data["exit_code"] == 2
                    or phase in {"setup", "teardown"} and data["exit_code"] == 1
                )):
        raise ValueError("invalid pytest error phase")
    if not isinstance(nested, (list, tuple)) or len(nested) > 8:
        raise ValueError("invalid nested pytest evidence")
    for event in nested:
        if not isinstance(event, dict) or not {"returncode", "output_tail"} <= set(event) \
                or set(event) - {"returncode", "output_tail", "reported_collected_count"} \
                or type(event["returncode"]) is not int \
                or not isinstance(event["output_tail"], str) \
                or len(event["output_tail"].encode("utf-8")) > 3000 \
                or ("reported_collected_count" in event and
                    (type(event["reported_collected_count"]) is not int
                     or not 0 <= event["reported_collected_count"] <= 999999)):
            raise ValueError("invalid nested pytest evidence")
    return TestExecution(name, outcome, data["exit_code"], data.get("stdout", ""),
                         data.get("stderr", ""), duration,
                         data.get("runner_output_tail", ""), tuple(nested), phase)
