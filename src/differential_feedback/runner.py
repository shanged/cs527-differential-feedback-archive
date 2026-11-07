from __future__ import annotations

import subprocess
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from .evaluator import evaluate_pair
from .models import Outcome, PairFeedback, PairObservation, TestExecution


@dataclass(frozen=True)
class CommandSpec:
    command: tuple[str, ...]
    cwd: Path
    timeout_seconds: float = 300.0


@dataclass(frozen=True)
class PairRun:
    observation: PairObservation
    feedback: PairFeedback

    def to_dict(self) -> dict:
        return asdict(self)


def _classify_process(exit_code: int, output: str) -> Outcome:
    if exit_code == 0:
        return Outcome.PASSED
    # This local runner is for trusted smoke tests. Real pytest results must
    # come from a fresh structured report; arbitrary text is not proof.
    lines = output.strip().splitlines()
    if lines and lines[-1].startswith("AssertionError:"):
        return Outcome.FAILED
    return Outcome.ERROR


class SubprocessTestRunner:
    """Run one test artifact at a time using a placeholder-based command.

    Trusted local smoke tests only. Never pass model-generated code here.
    Repository-level isolation is not provided by separate processes.
    """

    def __init__(self, spec: CommandSpec):
        if "{test_file}" not in spec.command:
            raise ValueError("command must contain a {test_file} token")
        if spec.timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")
        self.spec = spec

    def run(self, name: str, test_file: Path) -> TestExecution:
        resolved_file = test_file.resolve()
        command = tuple(
            str(resolved_file) if part == "{test_file}" else part
            for part in self.spec.command
        )
        started = time.monotonic()
        try:
            completed = subprocess.run(
                command,
                cwd=self.spec.cwd,
                capture_output=True,
                text=True,
                timeout=self.spec.timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            duration = time.monotonic() - started
            return TestExecution(
                name=name,
                outcome=Outcome.TIMEOUT,
                exit_code=-1,
                stdout=_decode_timeout_stream(exc.stdout),
                stderr=_decode_timeout_stream(exc.stderr),
                duration_seconds=duration,
            )
        except OSError as exc:
            duration = time.monotonic() - started
            return TestExecution(
                name=name,
                outcome=Outcome.ERROR,
                exit_code=-1,
                stderr=f"{type(exc).__name__}: {exc}",
                duration_seconds=duration,
            )

        duration = time.monotonic() - started
        combined = "\n".join((completed.stdout, completed.stderr))
        return TestExecution(
            name=name,
            outcome=_classify_process(completed.returncode, combined),
            exit_code=completed.returncode,
            stdout=completed.stdout,
            stderr=completed.stderr,
            duration_seconds=duration,
        )

    def run_pair(
        self,
        *,
        instance_id: str,
        iteration: int,
        target_file: Path,
        control_file: Path,
    ) -> PairRun:
        # Separate processes prevent in-memory state from leaking between tests.
        target = self.run("target", target_file)
        control = self.run("control", control_file)
        observation = PairObservation(
            instance_id=instance_id,
            iteration=iteration,
            target=target,
            control=control,
        )
        return PairRun(observation=observation, feedback=evaluate_pair(observation))


def _decode_timeout_stream(value: bytes | str | None) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode(errors="replace")
    return value



