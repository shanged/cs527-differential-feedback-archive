"""Prospectively bind a frozen v4 cohort to verified public GitHub reports."""

from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import re
from typing import Any

from .study_inputs import validate_v4_input_bundle
from .swt_github_source import binding_path, load_swt_github_binding


_STUDY_ID = re.compile(r"[a-z][a-z0-9_]{0,39}\Z")
_INSTANCE_ID = re.compile(r"pytest-dev__pytest-[1-9][0-9]{0,9}\Z")
_SHA = re.compile(r"[0-9a-f]{64}\Z")


def _small_direct(path: Path, parent: Path, limit: int) -> bytes:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > limit \
            or path.resolve(strict=True).parent != parent.resolve(strict=True):
        raise ValueError(f"missing, linked, or oversized study source: {path.name}")
    return path.read_bytes()


def _plan(root: Path, plan_path: Path) -> tuple[dict[str, Any], str]:
    directory = root / "config" / "studies"
    if directory.is_symlink():
        raise ValueError("study directory may not be linked")
    raw = _small_direct(plan_path, directory, 100_000)
    plan = json.loads(raw)
    if not isinstance(plan, dict) or set(plan) != {
            "version", "study_id", "validation_profile", "instance_ids",
            "input_bundle_sha256"} or type(plan["version"]) is not int \
            or plan["version"] != 1 or plan["validation_profile"] not in {"v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} \
            or not isinstance(plan["study_id"], str) \
            or not _STUDY_ID.fullmatch(plan["study_id"]) \
            or plan_path.name != f"{plan['study_id']}.plan.json" \
            or not isinstance(plan["instance_ids"], list) \
            or not 1 <= len(plan["instance_ids"]) <= 100 \
            or any(not isinstance(item, str) or not _INSTANCE_ID.fullmatch(item)
                   for item in plan["instance_ids"]) \
            or len(set(plan["instance_ids"])) != len(plan["instance_ids"]) \
            or not isinstance(plan["input_bundle_sha256"], str) \
            or not _SHA.fullmatch(plan["input_bundle_sha256"]):
        raise ValueError("invalid frozen v4 study plan")
    return plan, sha256(raw).hexdigest()


def _no_prior_generation(root: Path, plan: dict[str, Any]) -> None:
    directory = root / "runs" / "generation"
    if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
        raise ValueError("generation directory is linked or invalid")
    if not directory.exists():
        return
    batch = directory / "batch_plans" / f"{plan['study_id']}.json"
    if batch.exists() or batch.is_symlink():
        raise ValueError("study batch was already started; source declaration is late")
    for issue_id in plan["instance_ids"]:
        for arm in ("baseline", "run"):
            for profile in ("v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27"):
                if next(directory.glob(f"{issue_id}-{arm}-{profile}-*.json"), None) is not None:
                    raise ValueError("v4-v31 generation already exists; source declaration is late")


def _sources(root: Path, plan: dict[str, Any], bundle: dict[str, Any]) -> list[dict[str, str]]:
    sources = []
    for issue_id in plan["instance_ids"]:
        approved = bundle["approved_bindings"][issue_id]
        path = binding_path(root, issue_id, approved["base_commit"])
        raw = _small_direct(path, root / "config" / "issue_intake", 100_000)
        context = load_swt_github_binding(root, path, issue_id)
        if context.to_dict() != bundle["public_issues"][issue_id]:
            raise ValueError(f"GitHub report differs from frozen study input: {issue_id}")
        data = json.loads(raw)
        sources.append({"instance_id": issue_id,
                        "binding_path": f"config/issue_intake/{path.name}",
                        "binding_sha256": sha256(raw).hexdigest(),
                        "issue_url": data["issue_url"],
                        "problem_statement_sha256": data["problem_statement_sha256"]})
    return sources


def source_manifest_path(root: Path, study_id: str) -> Path:
    if not _STUDY_ID.fullmatch(study_id):
        raise ValueError("invalid study ID")
    return root / "config" / "studies" / f"{study_id}.github_sources.json"


def build_github_source_cohort(root: Path, plan_path: Path) -> dict[str, Any]:
    """Build declaration only before any arm or batch binding exists."""
    root = root.resolve(strict=True)
    plan, digest = _plan(root, plan_path)
    bundle = validate_v4_input_bundle(root, plan, check_current=True)
    _no_prior_generation(root, plan)
    return {"version": 1, "study_id": plan["study_id"],
            "plan_sha256": digest,
            "input_bundle_sha256": plan["input_bundle_sha256"],
            "source_kind": "github_verified_benchmark_mirror",
            "sources": _sources(root, plan, bundle)}


def write_github_source_cohort(root: Path, plan_path: Path) -> Path:
    declaration = build_github_source_cohort(root, plan_path)
    path = source_manifest_path(root, declaration["study_id"])
    if path.is_symlink() or path.exists():
        raise ValueError("GitHub source declaration already exists; refusing to replace it")
    encoded = (json.dumps(declaration, ensure_ascii=False, sort_keys=True, indent=2)
               + "\n").encode("utf-8")
    if len(encoded) > 100_000:
        raise ValueError("GitHub source declaration is oversized")
    with path.open("xb") as handle:
        handle.write(encoded)
        handle.flush()
        os.fsync(handle.fileno())
    return path


def validate_github_source_cohort(root: Path, plan_path: Path) -> dict[str, Any]:
    """Check declared source hashes and exact reports against frozen inputs."""
    root = root.resolve(strict=True)
    plan, digest = _plan(root, plan_path)
    bundle = validate_v4_input_bundle(root, plan, check_current=True)
    path = source_manifest_path(root, plan["study_id"])
    raw = _small_direct(path, root / "config" / "studies", 100_000)
    declaration = json.loads(raw)
    expected = {"version": 1, "study_id": plan["study_id"],
                "plan_sha256": digest,
                "input_bundle_sha256": plan["input_bundle_sha256"],
                "source_kind": "github_verified_benchmark_mirror",
                "sources": _sources(root, plan, bundle)}
    if declaration != expected:
        raise ValueError("GitHub source declaration differs from frozen sources")
    return declaration
