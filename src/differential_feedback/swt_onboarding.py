"""Review and register a pinned pytest SWT-Bench issue without model calls."""

from __future__ import annotations

from .dataset import benchmark_metadata_path

from hashlib import sha256
import json
import os
from pathlib import Path
import re
from uuid import uuid4
from typing import Any

from .approved_issues import ApprovedIssue, MAX_REGISTRY_BYTES, load_approved_issue
from .container_executor import run_fixed_target_in_container, run_member_in_container
from .container_plan import ContainerPlan, inspect_local_image
from .dataset import MAX_METADATA_BYTES, load_public_issue_context
from .fixed_verification import load_fixed_patch, verify_fixed_binding
from .github_intake import approved_issue_id, parse_github_issue_url
from .models import Outcome


def prepare_swt_onboarding(root: Path, issue_url: str, image_id: str) -> dict[str, Any]:
    """Check exact local benchmark, patch, pinned image, and buggy checkout."""
    repo, number, canonical = parse_github_issue_url(issue_url)
    if repo != "pytest-dev/pytest":
        raise ValueError("this execution adapter supports pytest-dev/pytest only")
    issue_id = approved_issue_id(canonical)
    if not issue_id.endswith(f"-{number}"):
        raise ValueError("issue URL conflicts with local benchmark metadata")
    return prepare_swt_instance_onboarding(root, issue_id, image_id, canonical)


def prepare_swt_instance_onboarding(root: Path, issue_id: str, image_id: str,
                                    issue_url: str) -> dict[str, Any]:
    """Smoke-check a resolved SWT PR instance and its linked issue URL."""
    repo, _, canonical = parse_github_issue_url(issue_url)
    if repo != "pytest-dev/pytest" or not isinstance(issue_id, str) \
            or not re.fullmatch(r"pytest-dev__pytest-[1-9][0-9]{0,9}", issue_id):
        raise ValueError("this execution adapter supports pytest SWT instances only")
    metadata = (root.parent / "research" / "issue2test" / "issue_to_test_generation"
                / "results" / "swt_lite_instances.json")
    metadata = benchmark_metadata_path(root, issue_id)
    if metadata.is_symlink() or metadata.stat().st_size > MAX_METADATA_BYTES:
        raise ValueError("benchmark metadata is linked or oversized")
    public = load_public_issue_context(benchmark_metadata_path(root, issue_id), issue_id)
    if public.repo != repo:
        raise ValueError("resolved SWT instance conflicts with local benchmark metadata")
    rows = json.loads(metadata.read_text(encoding="utf-8"))
    matches = [row for row in rows if isinstance(row, dict)
               and row.get("instance_id") == issue_id]
    if len(matches) != 1 or not isinstance(matches[0].get("patch"), str) \
            or len(matches[0]["patch"].encode("utf-8")) > 20_000:
        raise ValueError("benchmark issue has no bounded official patch")
    patch_hash = sha256(matches[0]["patch"].encode("utf-8")).hexdigest()
    approved = ApprovedIssue(issue_id, repo, public.base_commit,
                             image_id, "pytest_standalone_v1", patch_hash)
    ContainerPlan(image_id)
    verify_fixed_binding(approved)
    fixed_patch = load_fixed_patch(benchmark_metadata_path(root, approved.instance_id), approved)
    image = inspect_local_image(image_id)
    source_ready = False
    fixed_ready = False
    if image.get("ok") is True:
        smoke_source = "def test_environment():\n    assert True\n"
        execution = run_member_in_container(
            ContainerPlan(image_id), smoke_source,
            public.base_commit, "target")
        source_ready = execution.outcome is Outcome.PASSED and execution.exit_code == 0
        if source_ready:
            fixed_execution = run_fixed_target_in_container(
                ContainerPlan(image_id), smoke_source, public.base_commit,
                fixed_patch, patch_hash)
            fixed_ready = (fixed_execution.outcome is Outcome.PASSED
                           and fixed_execution.exit_code == 0)
    return {"issue_url": canonical, "instance_id": issue_id, "repo": repo,
            "base_commit": public.base_commit, "image_id": image_id,
            "runner": approved.runner, "fixed_patch_sha256": patch_hash,
            "image_ready": image.get("ok") is True, "source_ready": source_ready,
            "image_failure_reason": image.get("reason") if image.get("ok") is not True else None,
            "fixed_patch_ready": fixed_ready,
            "ready_to_register": image.get("ok") is True and source_ready and fixed_ready,
            "api_requests_sent": 0, "image_pull_or_build": False}


def register_swt_issue(root: Path, prepared: dict[str, Any]) -> Path:
    """Atomically append one verified binding; never replace an existing row."""
    if not isinstance(prepared, dict) or prepared.get("ready_to_register") is not True:
        raise ValueError("pinned image and buggy source must pass preflight before registration")
    registry = root / "config" / "approved_issues.json"
    if (root / "config").is_symlink() or registry.is_symlink() \
            or registry.stat().st_size > MAX_REGISTRY_BYTES:
        raise ValueError("approved registry is linked or oversized")
    lock = registry.with_name(registry.name + ".lock")
    try:
        handle = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        raise ValueError("approved registry is locked") from None
    temporary = registry.with_name(f".{registry.name}.{uuid4().hex}.pending")
    try:
        original = registry.read_bytes()
        data = json.loads(original)
        if not isinstance(data, dict) or set(data) != {"version", "issues"} \
                or type(data["version"]) is not int or data["version"] != 1 \
                or not isinstance(data["issues"], list) \
                or not 1 <= len(data["issues"]) < 500:
            raise ValueError("approved registry has an invalid format or is full")
        for row in data["issues"]:
            load_approved_issue(registry, row["instance_id"])
        if any(row["instance_id"] == prepared["instance_id"] for row in data["issues"]):
            raise ValueError("issue is already in the approved registry")
        new_row = {key: prepared[key] for key in (
            "instance_id", "repo", "base_commit", "image_id", "runner",
            "fixed_patch_sha256")}
        data["issues"].append(new_row)
        encoded = (json.dumps(data, indent=2) + "\n").encode("utf-8")
        if len(encoded) > MAX_REGISTRY_BYTES or registry.read_bytes() != original:
            raise ValueError("approved registry changed or exceeds its size limit")
        with temporary.open("xb") as output:
            output.write(encoded)
            output.flush()
            os.fsync(output.fileno())
        checked = load_approved_issue(temporary, prepared["instance_id"])
        if checked.fixed_patch_sha256 != prepared["fixed_patch_sha256"]:
            raise ValueError("new fixed patch binding was not preserved")
        os.replace(temporary, registry)
        return registry
    finally:
        os.close(handle)
        temporary.unlink(missing_ok=True)
        lock.unlink(missing_ok=True)
