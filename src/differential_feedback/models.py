from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Outcome(str, Enum):
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    ERROR = "error"
    TIMEOUT = "timeout"


class Decision(str, Enum):
    ACCEPT_PAIR = "accept_pair"
    REVISE_SHARED = "revise_shared_setup_or_logic"
    REVISE_TARGET = "revise_trigger_or_oracle"
    RECONSIDER_CONTROL = "reconsider_target_control_distinction"
    REVISE_AMBIGUOUS = "inspect_distinct_failures"
    RETRY_INFRASTRUCTURE = "repair_execution_or_environment"


@dataclass(frozen=True)
class TestExecution:
    name: str
    outcome: Outcome
    exit_code: int
    stdout: str = ""
    stderr: str = ""
    duration_seconds: float = 0.0
    runner_output_tail: str = ""
    nested_pytest_runs: tuple[dict, ...] = ()
    # Set only from bounded outer pytest hook evidence in the v5 adapter.
    # Unknown includes legacy records, malformed reports and infrastructure.
    error_phase: str = "unknown"

    @property
    def combined_output(self) -> str:
        return "\n".join(part for part in (self.stdout, self.stderr) if part)


@dataclass(frozen=True)
class PairObservation:
    instance_id: str
    iteration: int
    target: TestExecution
    control: TestExecution


@dataclass(frozen=True)
class PairFeedback:
    decision: Decision
    summary: str
    next_action: str
    target_signature: str | None = None
    control_signature: str | None = None

