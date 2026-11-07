from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess


def readiness(project_root: Path) -> dict:
    """Read-only local prerequisites for the next benchmark smoke test."""
    workspace = project_root.parent
    metadata = workspace / "research" / "issue2test" / "issue_to_test_generation" / "results" / "swt_lite_instances.json"
    checks: dict[str, dict] = {}
    checks["metadata"] = {"ok": metadata.is_file(), "path": str(metadata)}
    if metadata.is_file():
        try:
            entries = json.loads(metadata.read_text(encoding="utf-8"))
            checks["pilot_instance"] = {"ok": isinstance(entries, list) and any(
                isinstance(item, dict) and item.get("instance_id") == "pytest-dev__pytest-7432"
                for item in entries
            )}
        except (OSError, ValueError) as exc:
            checks["pilot_instance"] = {"ok": False, "reason": type(exc).__name__}
    else:
        checks["pilot_instance"] = {"ok": False, "reason": "metadata unavailable"}

    docker = shutil.which("docker")
    checks["docker_cli"] = {"ok": docker is not None}
    if docker:
        try:
            result = subprocess.run(
                [docker, "info", "--format", "{{.ServerVersion}}"],
                capture_output=True, text=True, timeout=5, check=False,
            )
            checks["docker_engine"] = {
                "ok": result.returncode == 0,
                "version": result.stdout.strip() if result.returncode == 0 else None,
            }
            if result.returncode != 0:
                checks["docker_engine"]["reason"] = "inaccessible from this process (engine may still be running)"
        except (OSError, subprocess.TimeoutExpired):
            checks["docker_engine"] = {"ok": False, "reason": "unavailable or timed out"}
    else:
        checks["docker_engine"] = {"ok": False, "reason": "Docker CLI unavailable"}

    # The pilot smoke test was run manually; the doctor has no durable signed
    # result record to verify after code or image changes, so remain cautious.
    checks["isolated_adapter"] = {"ok": False, "reason": "pilot smoke passed manually, but readiness is not automatically reverified"}
    return {"ready_for_generated_tests": all(item["ok"] for item in checks.values()), "checks": checks}

