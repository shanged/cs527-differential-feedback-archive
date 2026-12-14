"""Conservative, deterministic interpretation of generated-test execution.

Only strong evidence of nested pytest collecting zero tests changes a v2
decision. Other categories are explanatory and do not assert issue relevance.
"""

from __future__ import annotations

import re

from .evaluator import evaluate_pair
from .models import Decision, Outcome, PairFeedback, PairObservation, TestExecution


_NESTED_EXIT_FIVE = re.compile(r"\breturncode\s*=\s*5\b")
_NESTED_EXIT_THREE = re.compile(r"\breturncode\s*=\s*3\b")
# CompletedProcess repr escapes a newline as the literal two characters
# backslash+n, so a word boundary immediately before "no" is absent there.
_NO_TESTS = re.compile(r"(?:\\n|\b)no tests ran\b", re.IGNORECASE)
_EXIT_FIVE_ASSERTION = re.compile(r"\bassert\s+(?:5\s*==|[^\n]{0,60}==\s*5\b)")


def diagnosis(execution: TestExecution) -> dict[str, str]:
    """Return a bounded, JSON-safe diagnosis based on observed output only."""
    output = "\n".join((execution.combined_output, execution.runner_output_tail))
    observed_zero_collection = any(
        event.get("returncode") == 5 and _NO_TESTS.search(event.get("output_tail", ""))
        for event in execution.nested_pytest_runs
    )
    if execution.outcome is Outcome.FAILED and execution.exit_code == 1 \
            and observed_zero_collection \
            and (_NESTED_EXIT_FIVE.search(output) or _NO_TESTS.search(output)
                 or _EXIT_FIVE_ASSERTION.search(output)):
        return {
            "category": "nested_no_tests_collected",
            "evidence": "A traced nested pytest returned code 5, reported no tests collected, and the outer failure references that result.",
            "next_action": "Make the inner pytest file collect a test_ function, then check the issue-specific failure.",
        }
    if (execution.outcome is Outcome.FAILED and execution.exit_code == 1
            and any(event.get("returncode") == 5
                    for event in execution.nested_pytest_runs)
            and (_NESTED_EXIT_FIVE.search(output) or _NO_TESTS.search(output))):
        return {
            "category": "nested_no_tests_collected",
            "evidence": "Observed nested pytest return code 5 and related outer failure output.",
            "next_action": "Make the inner pytest file collect a test_ function, then check the issue-specific failure.",
        }
    if (execution.outcome is Outcome.FAILED and execution.exit_code == 1
            and _NESTED_EXIT_FIVE.search(output) and _NO_TESTS.search(output)):
        return {
            "category": "nested_no_tests_collected",
            "evidence": "Nested pytest returned exit code 5 and reported no tests ran.",
            "next_action": "Make the inner pytest file collect a test_ function, then check the issue-specific failure.",
        }
    if execution.outcome is Outcome.PASSED:
        category = "passed"
    elif execution.outcome is Outcome.TIMEOUT:
        category = "timeout"
    elif execution.outcome is Outcome.SKIPPED:
        category = "skipped"
    elif execution.outcome is Outcome.ERROR:
        category = "execution_error"
    elif execution.outcome is Outcome.FAILED and _NESTED_EXIT_THREE.search(output) \
            and "INTERNALERROR" in output:
        category = "nested_pytest_internal_error"
    elif "ModuleNotFoundError" in output or "ImportError" in output:
        category = "import_error"
    elif execution.outcome is Outcome.FAILED:
        category = "assertion_or_runtime_failure"
    else:
        category = "unknown"
    return {"category": category, "evidence": "", "next_action": ""}


def evaluate_pair_v2(observation: PairObservation) -> PairFeedback:
    """Apply the versioned incidental-failure guard after v1 classification."""
    feedback = evaluate_pair(observation)
    if feedback.decision is Decision.ACCEPT_PAIR \
            and diagnosis(observation.target)["category"] == "nested_no_tests_collected":
        return PairFeedback(
            Decision.REVISE_TARGET,
            "The target failure references a nested pytest run that collected no tests.",
            "Make the nested file collect a test_ function and reproduce the reported bug; keep the control's oracle aligned.",
            target_signature=feedback.target_signature,
        )
    return feedback


def candidate_error_diagnosis(execution: TestExecution) -> dict[str, str] | None:
    """Identify a repair opportunity, never an accepted reproduction.

    Phase comes from outer pytest hooks plus a consistent single-test JUnit
    report. Error strings and exit code 2 alone are insufficient: code 2 can
    also represent interruption. Unknown evidence remains terminal.
    """
    if type(execution.exit_code) is not int or execution.outcome is not Outcome.ERROR or not (
        execution.error_phase == "setup" and execution.exit_code == 1
        or execution.error_phase == "collection" and execution.exit_code == 2
    ):
        return None
    output = execution.combined_output + "\n" + execution.runner_output_tail
    missing = re.search(r"ModuleNotFoundError: No module named ['\"]([A-Za-z0-9_.]{1,160})['\"]", output)
    symbol = re.search(r"ImportError: cannot import name ['\"]([A-Za-z0-9_]{1,100})['\"] from ['\"]([A-Za-z0-9_.]{1,160})['\"]", output)
    import_hint = ""
    if missing:
        import_hint = "Observed missing module: " + missing.group(1) + ". "
    elif symbol:
        import_hint = "Observed unavailable import: " + symbol.group(2) + "." + symbol.group(1) + ". "
    if import_hint:
        import_hint += ("Verify the import against this buggy checkout and its public exports; "
                        "do not infer a module path from the symbol name or current-library documentation. "
                        "For a missing optional dependency, report the prerequisite or use an issue-faithful "
                        "installed alternative; do not skip, catch the error as success, or install packages. ")
    return {
        "category": f"candidate_{execution.error_phase}_error",
        "evidence": f"Outer pytest reported a {execution.error_phase} failure with a matching JUnit error and exit code.",
        "next_action": (
            import_hint + "Repair the candidate's imports, fixture requests, and setup using the available buggy-source context. "
            "Keep the issue-specific operation and intended oracle; do not suppress the error or install dependencies. "
            "If a required dependency or fixture is unavailable, use a supported self-contained setup."
        ),
    }


def diagnosis_v5(execution: TestExecution) -> dict[str, str]:
    return candidate_error_diagnosis(execution) or diagnosis(execution)


def evaluate_pair_v5(observation: PairObservation) -> PairFeedback:
    """V4 decisions plus bounded revision of observed setup/collection errors."""
    members = (observation.target, observation.control)
    repair = tuple(candidate_error_diagnosis(member) for member in members)
    # Any unknown error, timeout, skip, or inconsistent pass/fail wins over a
    # repairable peer. Never spend another model call repairing infrastructure.
    if any(
        member.outcome in {Outcome.TIMEOUT, Outcome.SKIPPED}
        or member.outcome is Outcome.ERROR and finding is None
        or member.outcome is Outcome.FAILED and member.exit_code != 1
        or member.outcome is Outcome.PASSED and member.exit_code != 0
        for member, finding in zip(members, repair)
    ):
        return evaluate_pair_v2(observation)
    if any(repair):
        decision = (Decision.REVISE_SHARED if all(repair) else
                    Decision.REVISE_TARGET if repair[0] else Decision.RECONSIDER_CONTROL)
        return PairFeedback(
            decision,
            "An observed candidate setup or collection error needs repair before interpreting the trigger.",
            " ".join(dict.fromkeys(item["next_action"] for item in repair if item)),
        )
    return evaluate_pair_v2(observation)
