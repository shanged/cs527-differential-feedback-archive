"""Declare a v4 study from verified linked GitHub source bindings."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
from typing import Any

from .approved_issues import MAX_REGISTRY_BYTES, load_approved_issue
from .github_intake import parse_github_issue_url
from .github_source_cohort import _no_prior_generation
from .swt_github_source import binding_path, load_swt_github_binding


_STUDY_ID = re.compile(r"[a-z][a-z0-9_]{0,39}\Z")
_COMMIT = re.compile(r"[0-9a-f]{40}\Z")


def load_swt_cohort_request(root: Path, request_path: Path) -> dict[str, Any]:
    directory = root / "config" / "cohorts"
    if directory.is_symlink() or request_path.is_symlink() \
            or not request_path.is_file() or request_path.stat().st_size > 100_000 \
            or request_path.resolve(strict=True).parent != directory.resolve(strict=True):
        raise ValueError("cohort request must be a small direct file in config/cohorts")
    request = json.loads(request_path.read_text(encoding="utf-8"))
    if not isinstance(request, dict) or set(request) not in (
            {"version", "study_id", "issues"},
            {"version", "study_id", "issues", "validation_profile"}) \
            or request.get("validation_profile", "v4") not in {"v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} \
            or type(request["version"]) is not int or request["version"] != 1 \
            or not isinstance(request["study_id"], str) \
            or not _STUDY_ID.fullmatch(request["study_id"]) \
            or request_path.name != f"{request['study_id']}.cohort.json" \
            or not isinstance(request["issues"], list) \
            or not 1 <= len(request["issues"]) <= 100:
        raise ValueError("invalid v4 cohort request")
    seen = set()
    for issue in request["issues"]:
        if not isinstance(issue, dict) or set(issue) not in (
                {"issue_url", "base_commit"},
                {"issue_url", "base_commit", "image_id"}) \
                or not isinstance(issue["base_commit"], str) \
                or not _COMMIT.fullmatch(issue["base_commit"]):
            raise ValueError("cohort issue requires linked URL and exact buggy commit")
        if "image_id" in issue and (not isinstance(issue["image_id"], str)
                                    or not re.fullmatch(r"sha256:[0-9a-f]{64}",
                                                        issue["image_id"])):
            raise ValueError("cohort image ID must be a complete pinned sha256")
        repo, _, canonical = parse_github_issue_url(issue["issue_url"])
        if repo != "pytest-dev/pytest" or canonical != issue["issue_url"]:
            raise ValueError("cohort supports canonical pytest linked issues only")
        pair = canonical, issue["base_commit"]
        if pair in seen:
            raise ValueError("cohort repeats a linked issue and commit")
        seen.add(pair)
    return request


def build_swt_cohort_plan(root: Path, request_path: Path) -> dict[str, Any]:
    """Match each URL and commit to exactly one approved, verified SWT source."""
    root = root.resolve(strict=True)
    request = load_swt_cohort_request(root, request_path)
    registry = root / "config" / "approved_issues.json"
    if (root / "config").is_symlink() or registry.is_symlink() \
            or not registry.is_file() or registry.stat().st_size > MAX_REGISTRY_BYTES:
        raise ValueError("approved registry is missing, linked, or oversized")
    data = json.loads(registry.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("issues"), list):
        raise ValueError("approved registry is invalid")
    approved = [load_approved_issue(registry, row["instance_id"])
                for row in data["issues"]]
    ids = []
    for requested in request["issues"]:
        matches = []
        for item in approved:
            if item.base_commit != requested["base_commit"]:
                continue
            path = binding_path(root, item.instance_id, item.base_commit)
            if not path.exists() and not path.is_symlink():
                continue
            public = load_swt_github_binding(root, path, item.instance_id)
            binding = json.loads(path.read_text(encoding="utf-8"))
            if binding["issue_url"] == requested["issue_url"] \
                    and public.base_commit == requested["base_commit"] \
                    and ("image_id" not in requested
                         or item.image_id == requested["image_id"]):
                matches.append(item.instance_id)
        if len(matches) != 1:
            raise ValueError(f"linked issue must match one approved source: {requested['issue_url']}")
        ids.append(matches[0])
    if len(set(ids)) != len(ids):
        raise ValueError("cohort resolves multiple entries to the same SWT instance")
    plan = {"version": 1, "study_id": request["study_id"],
            "validation_profile": request.get("validation_profile", "v4"), "instance_ids": ids}
    directory = root / "config" / "studies"
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("study directory is missing or linked")
    for sibling in directory.glob("*.plan.json"):
        if sibling.is_symlink() or sibling.stat().st_size > 100_000:
            raise ValueError("another study plan is linked or oversized")
        other = json.loads(sibling.read_text(encoding="utf-8"))
        if isinstance(other, dict) and other.get("validation_profile") in {"v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} \
                and isinstance(other.get("instance_ids"), list) \
                and set(ids) & set(str(value) for value in other["instance_ids"]):
            raise ValueError("v4 issue was already declared in another study")
    _no_prior_generation(root, plan)
    return plan


def write_swt_cohort_plan(root: Path, request_path: Path) -> Path:
    plan = build_swt_cohort_plan(root, request_path)
    path = root / "config" / "studies" / f"{plan['study_id']}.plan.json"
    if path.exists() or path.is_symlink():
        raise ValueError("study plan already exists; refusing to replace it")
    encoded = (json.dumps(plan, indent=2) + "\n").encode("utf-8")
    with path.open("xb") as handle:
        handle.write(encoded)
        handle.flush()
        os.fsync(handle.fileno())
    return path
