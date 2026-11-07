"""Fail-closed plan for isolated execution of generated tests in Docker.

This module constructs and checks an invocation. It does not itself run
generated code; the executor admits only reviewed issue/image bindings.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
import re
import subprocess


_IMAGE_ID = re.compile(r"sha256:[0-9a-f]{64}\Z")
_POSIX_ABSOLUTE = re.compile(r"/(?:[A-Za-z0-9._-]+/)*[A-Za-z0-9._-]+\Z")


@dataclass(frozen=True)
class ContainerLimits:
    """CPU/memory/pid limits are in Docker argv; caller enforces time/output."""
    cpus: float = 1.0
    memory_mb: int = 2048
    pids: int = 128
    timeout_seconds: float = 120.0
    output_bytes: int = 1_000_000

    def __post_init__(self) -> None:
        if type(self.memory_mb) is not int or type(self.pids) is not int \
                or type(self.output_bytes) is not int:
            raise ValueError("memory, pids, and output limits must be integers")
        if not math.isfinite(self.cpus) or not 0 < self.cpus <= 4:
            raise ValueError("cpus must be finite and in (0, 4]")
        if not 256 <= self.memory_mb <= 8192:
            raise ValueError("memory_mb must be between 256 and 8192")
        if not 16 <= self.pids <= 512:
            raise ValueError("pids must be between 16 and 512")
        if not math.isfinite(self.timeout_seconds) or not 0 < self.timeout_seconds <= 600:
            raise ValueError("timeout_seconds must be finite and in (0, 600]")
        if not 1_000 <= self.output_bytes <= 5_000_000:
            raise ValueError("output_bytes must be between 1,000 and 5,000,000")


@dataclass(frozen=True)
class ContainerPlan:
    image_id: str
    workdir: str = "/testbed"
    python_executable: str = "/opt/miniconda3/envs/testbed/bin/python"
    limits: ContainerLimits = ContainerLimits()

    def __post_init__(self) -> None:
        if not _IMAGE_ID.fullmatch(self.image_id):
            raise ValueError("image_id must be a complete local sha256 image ID, not a mutable tag")
        if not _POSIX_ABSOLUTE.fullmatch(self.workdir) or ".." in self.workdir.split("/"):
            raise ValueError("workdir must be a simple absolute container path")
        if not _POSIX_ABSOLUTE.fullmatch(self.python_executable) or ".." in self.python_executable.split("/"):
            raise ValueError("python_executable must be a simple absolute container path")

    def docker_argv(self) -> tuple[str, ...]:
        """Return fixed Docker arguments; no shell, host mounts, or auto-pull."""
        return (
            "docker", "run", "--rm", "--interactive", "--pull=never",
            "--network=none", "--cap-drop=ALL",
            "--security-opt=no-new-privileges", "--read-only",
            "--user=65534:65534", "--pids-limit", str(self.limits.pids),
            "--memory", f"{self.limits.memory_mb}m",
            "--memory-swap", f"{self.limits.memory_mb}m",
            "--cpus", str(self.limits.cpus),
            "--tmpfs", "/tmp:rw,nosuid,nodev,size=256m,uid=65534,gid=65534",
            "--workdir", self.workdir,
            self.image_id,
        )


def inspect_local_image(image_id: str, *, timeout_seconds: float = 10.0) -> dict[str, object]:
    """Read-only image check; never builds, downloads, or starts a container."""
    if not _IMAGE_ID.fullmatch(image_id):
        raise ValueError("image_id must be a complete sha256 image ID")
    try:
        result = subprocess.run(
            ["docker", "image", "inspect", image_id, "--format", "{{json .}}"],
            capture_output=True, text=True, timeout=timeout_seconds, check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"ok": False, "reason": type(exc).__name__}
    if result.returncode != 0:
        return {"ok": False, "reason": "image unavailable or Docker inaccessible"}
    try:
        data = json.loads(result.stdout)
    except ValueError:
        return {"ok": False, "reason": "invalid Docker inspect output"}
    if not isinstance(data, dict):
        return {"ok": False, "reason": "invalid Docker inspect output"}
    actual_id = data.get("Id")
    os_name = data.get("Os")
    if actual_id != image_id or os_name != "linux":
        return {"ok": False, "reason": "image ID mismatch or not Linux"}
    return {"ok": True, "image_id": image_id, "size_bytes": data.get("Size")}
