"""Pinned-image Docker transport for the audited generated-test executor.

Only trusted, fixed in-container scripts should be passed here. The benchmark
revision, Python environment, and result contract must be checked separately.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
import subprocess
import uuid

from .bounded_process import BoundedResult, run_bounded_process
from .container_plan import ContainerPlan, inspect_local_image


_CONTAINER_ID = re.compile(r"[0-9a-f]{64}\Z")
_RUNS_DIR = Path(__file__).resolve().parents[2] / "runs"


@dataclass(frozen=True)
class ContainerTransportResult:
    process: BoundedResult
    image_id: str


def _read_created_id(cidfile: Path) -> str | None:
    try:
        raw = cidfile.read_bytes()
    except FileNotFoundError:
        return None
    if len(raw) > 128:
        raise RuntimeError("Docker cidfile is unexpectedly large")
    value = raw.decode("ascii", errors="strict").strip()
    if not _CONTAINER_ID.fullmatch(value):
        raise RuntimeError("Docker cidfile has an invalid container ID")
    return value


def _force_remove_created_container(container_id: str) -> None:
    """Remove only the exact container ID written by this Docker invocation."""
    result = subprocess.run(
        ["docker", "container", "rm", "--force", container_id],
        capture_output=True, timeout=15, check=False,
    )
    if result.returncode == 0:
        return
    # `--rm` may already have removed the container after the client died.
    probe = subprocess.run(
        ["docker", "container", "inspect", container_id],
        capture_output=True, timeout=10, check=False,
    )
    if probe.returncode == 0 or b"No such" not in probe.stderr:
        raise RuntimeError("Docker container cleanup could not be verified; inspect it manually")


def run_fixed_python_container(
    plan: ContainerPlan, script: str, payload: bytes,
) -> ContainerTransportResult:
    """Execute a trusted script in a fresh pinned container with bounded I/O.

    The script must be project-owned, not model output. The audited container
    executor delivers generated test source through `payload` only.
    """
    if not isinstance(script, str) or not script or len(script) > 20_000:
        raise ValueError("script must be a nonempty trusted string under 20 KB")
    if not _RUNS_DIR.is_dir():
        raise RuntimeError("project runs directory is missing")
    preflight = inspect_local_image(plan.image_id)
    if preflight.get("ok") is not True:
        raise RuntimeError("pinned local Linux image is unavailable")
    cidfile = _RUNS_DIR / f".docker-cid-{uuid.uuid4().hex}"
    if cidfile.exists():
        raise RuntimeError("generated Docker cidfile path already exists")
    base = plan.docker_argv()
    command = (
        *base[:-1], "--cidfile", str(cidfile), "--entrypoint", plan.python_executable,
        "--env", "PYTHONDONTWRITEBYTECODE=1", "--env", "HOME=/tmp",
        "--env", f"PYTHONPATH={plan.workdir}/src:{plan.workdir}",
        base[-1], "-c", script,
    )
    cleanup_attempted = False
    try:
        result = run_bounded_process(
            command, payload, timeout_seconds=plan.limits.timeout_seconds,
            output_bytes=plan.limits.output_bytes,
        )
        if result.timed_out or result.output_exceeded:
            container_id = _read_created_id(cidfile)
            if container_id is None:
                raise RuntimeError("Docker client stopped without a container ID; cleanup cannot be verified")
            cleanup_attempted = True
            _force_remove_created_container(container_id)
        return ContainerTransportResult(result, plan.image_id)
    except Exception:
        # If the transport itself failed after container creation, do not
        # leave a potentially running container behind.
        if not cleanup_attempted:
            container_id = _read_created_id(cidfile)
            if container_id is not None:
                _force_remove_created_container(container_id)
        raise
    finally:
        # This exact randomly named file was selected by this invocation.
        cidfile.unlink(missing_ok=True)
