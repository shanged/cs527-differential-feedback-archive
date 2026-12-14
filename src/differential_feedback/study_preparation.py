"""Build a matched artifact manifest from an issue set declared before calls.

Selection is deterministic: the first saved run for each issue/arm and the
first fixed check for an accepted run. Missing work is reported, never filled
with a later successful generation run.
"""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re
from typing import Any

from .approved_issues import load_approved_issue
from .study_collection import _record, _require_first_run
from .spend_ledger import SpendLedger
from .study_inputs import validate_v4_input_bundle


_ID = re.compile(r"[a-z][a-z0-9_]{0,39}\Z")


def _result_candidates(root: Path, issue_id: str, arm: str,
                       run_hash: str, accepted: bool) -> list[Path]:
    result_dir = root / "runs" / "results"
    if result_dir.is_symlink() or (result_dir.exists() and not result_dir.is_dir()):
        raise ValueError("result directory is linked or invalid")
    if not result_dir.exists():
        return []
    directory = result_dir.resolve(strict=True)
    if directory.parent != (root / "runs").resolve(strict=True):
        raise ValueError("result directory escapes the project")
    paths = list(directory.glob(f"{issue_id}-*.jsonl"))
    if len(paths) > 1000:
        raise ValueError("too many result files for one issue")
    matches: list[tuple[int, str, Path]] = []
    for candidate in paths:
        if candidate.is_symlink() or candidate.stat().st_size > 100_000:
            continue
        path = candidate.resolve(strict=True)
        if path.parent != directory:
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        if len(lines) != 1:
            continue
        try:
            row = json.loads(lines[0])
        except ValueError:
            continue
        if not isinstance(row, dict) or row.get("instance_id") != issue_id \
                or row.get("configuration") != arm \
                or row.get("source_run_sha256") != run_hash:
            continue
        fixed = row.get("fixed_outcome") is not None
        if not accepted and fixed:
            continue
        # For accepted runs, use the first fixed check if one exists; pending
        # records are used only while no fixed check has been saved.
        matches.append((0 if accepted and fixed else 1, path.name, path))
    return [path for _, _, path in sorted(matches)]


def prepare_study_manifest(root: Path, plan_path: Path) -> dict[str, Any]:
    """Return a ready manifest or an exact list of missing issue/arm stages."""
    root = root.resolve(strict=True)
    if plan_path.is_symlink():
        raise ValueError("study plan may not be a symlink")
    plan_path = plan_path.resolve(strict=True)
    plan_dir = (root / "config" / "studies").resolve(strict=True)
    if plan_path.parent != plan_dir or not plan_path.name.endswith(".plan.json") \
            or plan_path.stat().st_size > 100_000:
        raise ValueError("plan must be a small JSON file directly in config/studies")
    raw_plan = plan_path.read_bytes()
    plan = json.loads(raw_plan)
    if not isinstance(plan, dict) or set(plan) != ({
        "version", "study_id", "validation_profile", "instance_ids",
        "input_bundle_sha256",
    } if plan.get("validation_profile") in {"v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} else {
        "version", "study_id", "validation_profile", "instance_ids",
    }) or type(plan["version"]) is not int or plan["version"] != 1 \
            or not isinstance(plan["study_id"], str) or not _ID.fullmatch(plan["study_id"]) \
            or plan["validation_profile"] not in {"v1", "v2", "v3", "v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} \
            or not isinstance(plan["instance_ids"], list) \
            or not 1 <= len(plan["instance_ids"]) <= 100 \
            or any(not isinstance(item, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+", item)
                   for item in plan["instance_ids"]) \
            or len(set(plan["instance_ids"])) != len(plan["instance_ids"]):
        raise ValueError("invalid declared study plan")
    if plan["validation_profile"] in {"v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        validate_v4_input_bundle(root, plan, check_current=False)
    # First-run selection is keyed by issue, arm, and profile, not study ID.
    # Reusing an issue under a different study ID would silently select the
    # earlier study's artifacts and make the new study appear prospective.
    for sibling in plan_dir.glob("*.json"):
        if sibling == plan_path:
            continue
        if sibling.is_symlink() or sibling.stat().st_size > 100_000:
            raise ValueError("another study declaration is linked or oversized")
        declared = json.loads(sibling.read_text(encoding="utf-8"))
        if not isinstance(declared, dict) or declared.get("study_id") == plan["study_id"]:
            continue
        if declared.get("validation_profile") != plan["validation_profile"]:
            continue
        prior_ids = (declared.get("instance_ids") if sibling.name.endswith(".plan.json")
                     else [entry.get("instance_id") for entry in declared.get("issues", [])]
                     if isinstance(declared.get("issues"), list) else [])
        if isinstance(prior_ids, list) and set(plan["instance_ids"]) & set(
                item for item in prior_ids if isinstance(item, str)):
            raise ValueError("issue/profile already declared in another study; use a new protocol version")
    runs_dir = root / "runs"
    if runs_dir.is_symlink() or not runs_dir.is_dir() or \
            runs_dir.resolve(strict=True).parent != root:
        raise ValueError("runs directory is missing, linked, or outside the project")
    generation_dir = runs_dir / "generation"
    if generation_dir.is_symlink() or (generation_dir.exists() and not generation_dir.is_dir()):
        raise ValueError("generation directory is linked or invalid")
    generation = generation_dir.resolve(strict=True) if generation_dir.exists() else generation_dir
    ledger = SpendLedger(generation / "ledger.jsonl")
    missing: list[dict[str, str]] = []
    issues: list[dict[str, Any]] = []
    for issue_id in plan["instance_ids"]:
        load_approved_issue(root / "config" / "approved_issues.json", issue_id)
        entry: dict[str, Any] = {"instance_id": issue_id}
        arm_contexts: dict[str, dict] = {}
        for arm, label in (("baseline", "baseline"), ("differential", "run")):
            version = (f"-{plan['validation_profile']}"
                       if plan["validation_profile"] != "v1" else "")
            pattern = re.compile(rf"{re.escape(issue_id)}-{label}{version}-"
                                 r"[0-9]{8}T[0-9]{6}Z-[0-9a-f]{8}\.json\Z")
            candidates = sorted(path for path in generation.glob(f"{issue_id}-{label}*.json")
                                if pattern.fullmatch(path.name))
            if len(candidates) > 1000:
                raise ValueError("too many generation files for one issue/arm")
            if not candidates:
                missing.append({"instance_id": issue_id, "arm": arm,
                                "stage": "generation"})
                continue
            run_path = candidates[0]
            if run_path.is_symlink() or run_path.stat().st_size > 1_000_000:
                raise ValueError("selected first run is unsafe or oversized")
            _require_first_run(root, run_path, issue_id, arm, plan["validation_profile"])
            run_bytes = run_path.read_bytes()
            run_hash = sha256(run_bytes).hexdigest()
            run = json.loads(run_bytes)
            if not isinstance(run, dict) or run.get("instance_id") != issue_id:
                raise ValueError("selected first run differs from declared issue")
            results = _result_candidates(root, issue_id, arm, run_hash,
                                         run.get("status") == "accepted_on_buggy_revision")
            if not results:
                missing.append({"instance_id": issue_id, "arm": arm,
                                "stage": "finalize-one"})
                continue
            result_path = results[0]
            selection = {
                "run_artifact": f"runs/generation/{run_path.name}",
                "result_artifact": f"runs/results/{result_path.name}",
                "source_run_sha256": run_hash,
                "result_sha256": sha256(result_path.read_bytes()).hexdigest(),
            }
            # Reuse the complete collector audit before emitting a selection.
            _, _, audited_run = _record(root, issue_id, arm, plan["validation_profile"],
                                        selection, ledger)
            if plan["validation_profile"] in {"v2", "v3", "v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
                arm_contexts[arm] = audited_run["buggy_source_context"]
            entry[arm] = selection
        if len(arm_contexts) == 2 and arm_contexts["baseline"] != arm_contexts["differential"]:
            raise ValueError("matched post-pilot arms received different buggy source context")
        issues.append(entry)
    return {"ready": not missing, "missing": missing, "selections": issues,
            "plan_sha256": sha256(raw_plan).hexdigest(),
            "manifest": ({"version": 1, "study_id": plan["study_id"],
                          "validation_profile": plan["validation_profile"],
                          **({"input_bundle_sha256": plan["input_bundle_sha256"]}
                             if plan["validation_profile"] in {"v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} else {}),
                          "issues": issues} if not missing else None)}
