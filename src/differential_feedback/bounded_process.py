"""Bounded, shell-free child-process transport for the Docker adapter.

This module does not decide whether an argv is safe to execute. In particular,
it must not be used to run model-generated Python directly on the host.
"""

from __future__ import annotations

from dataclasses import dataclass
import subprocess
import threading
import time
from typing import Sequence


@dataclass(frozen=True)
class BoundedResult:
    returncode: int | None
    stdout: bytes
    stderr: bytes
    timed_out: bool
    output_exceeded: bool


def run_bounded_process(
    argv: Sequence[str], stdin: bytes, *, timeout_seconds: float, output_bytes: int,
) -> BoundedResult:
    """Run a trusted argv with a strict combined stdout/stderr memory ceiling.

    Output beyond the limit terminates the child. The bytes returned may end in
    the middle of a UTF-8 sequence; callers should decode with replacement.
    """
    if not argv or any(not isinstance(part, str) or not part for part in argv):
        raise ValueError("argv must contain nonempty strings")
    if not isinstance(stdin, bytes) or len(stdin) > 100_000:
        raise ValueError("stdin must be bytes no longer than 100 KB")
    if type(output_bytes) is not int or not 0 < timeout_seconds <= 600 \
            or not 1_000 <= output_bytes <= 5_000_000:
        raise ValueError("invalid process limits")

    process = subprocess.Popen(
        list(argv), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, shell=False,
    )
    chunks: dict[str, bytearray] = {"stdout": bytearray(), "stderr": bytearray()}
    lock = threading.Lock()
    overflow = threading.Event()
    write_errors: list[OSError] = []

    def drain(name: str, pipe) -> None:
        try:
            while True:
                part = pipe.read(4096)
                if not part:
                    break
                with lock:
                    remaining = output_bytes - len(chunks["stdout"]) - len(chunks["stderr"])
                    if len(part) > remaining:
                        chunks[name].extend(part[:max(remaining, 0)])
                        overflow.set()
                    else:
                        chunks[name].extend(part)
        finally:
            pipe.close()

    def feed() -> None:
        try:
            if stdin:
                process.stdin.write(stdin)
                process.stdin.flush()
        except OSError as exc:
            write_errors.append(exc)
        finally:
            process.stdin.close()

    readers = [
        threading.Thread(target=drain, args=("stdout", process.stdout), daemon=True),
        threading.Thread(target=drain, args=("stderr", process.stderr), daemon=True),
    ]
    writer = threading.Thread(target=feed, daemon=True)
    for thread in (*readers, writer):
        thread.start()
    deadline = time.monotonic() + timeout_seconds
    timed_out = False
    try:
        while process.poll() is None:
            if overflow.is_set():
                break
            if time.monotonic() >= deadline:
                timed_out = True
                break
            time.sleep(0.01)
        if process.poll() is None:
            process.kill()
        process.wait(timeout=5)
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=5)
    for thread in readers:
        thread.join(timeout=5)
    writer.join(timeout=5)
    if write_errors and not timed_out and not overflow.is_set():
        # A child that closed stdin early is expected; its exit/output carries
        # the useful diagnostic, so do not mask it with BrokenPipeError.
        pass
    return BoundedResult(
        process.returncode, bytes(chunks["stdout"]), bytes(chunks["stderr"]),
        timed_out, overflow.is_set(),
    )
