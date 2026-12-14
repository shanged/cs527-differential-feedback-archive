"""Assemble a declared, source-bound matched study without model or Docker I/O."""

from __future__ import annotations

from hashlib import sha256
import json
import math
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from typing import Any

from .approved_issues import load_approved_issue
from .comparison import compare_declared_sample
from .fixed_verification import freeze_accepted_target, read_frozen_digest, verify_fixed_binding
from .metrics import IssueResult, load_results
from .models import Outcome
from .openai_generation import FIRST_RUN_INPUT_USD_PER_MILLION, FIRST_RUN_OUTPUT_USD_PER_MILLION
from .run_records import accepted_run_to_issue_result, rejected_run_to_issue_result
from .spend_ledger import SpendLedger
from .study_analysis import summarize_attempt_categories
from .study_inputs import validate_v4_input_bundle


_STUDY_ID = re.compile(r"[a-z][a-z0-9_]{0,39}\Z")
_SHA = re.compile(r"[0-9a-f]{64}\Z")
_ARMS = ("baseline", "differential")
_CONTEXT_PATH = re.compile(r"[A-Za-z0-9_./-]+\.py\Z")


def _member_path(root: Path, relative: object, directory: str, suffix: str) -> Path:
    if not isinstance(relative, str) or not relative.startswith(f"runs/{directory}/") \
            or "\\" in relative or relative.count("/") != 2 or not relative.endswith(suffix):
        raise ValueError(f"invalid {directory} artifact path")
    candidate = root / relative
    if candidate.is_symlink():
        raise ValueError(f"{directory} artifact may not be a symlink")
    path = candidate.resolve(strict=True)
    expected_dir = (root / "runs" / directory).resolve(strict=True)
    if not expected_dir.is_relative_to(root) or path.parent != expected_dir:
        raise ValueError(f"{directory} artifact escapes its directory")
    return path


def _settled(run: dict[str, Any], ledger: SpendLedger, issue_id: str) -> None:
    for attempt in run["attempts"]:
        analysis = attempt["analysis"]
        usage = analysis["usage"]
        cost = (usage["input_tokens"] * FIRST_RUN_INPUT_USD_PER_MILLION
                + usage["output_tokens"] * FIRST_RUN_OUTPUT_USD_PER_MILLION) / 1_000_000
        request_hash = attempt.get("request_sha256")
        if not isinstance(request_hash, str) or not _SHA.fullmatch(request_hash) \
                or not ledger.has_settled_response(issue_id, request_hash,
                                                   analysis.get("response_id"), cost):
            raise ValueError("run attempt is not settled in the spend ledger")


def _validate_source_context(run: dict[str, Any], profile: str, base_commit: str) -> None:
    """Reject missing, malformed, or cross-revision v2 prompt context."""
    if profile == "v1":
        if "buggy_source_context" in run:
            raise ValueError("v1 run unexpectedly contains source context")
        return
    context = run.get("buggy_source_context")
    if not isinstance(context, dict) or set(context) != {"base_commit", "files"} \
            or context["base_commit"] != base_commit \
            or not isinstance(context["files"], list) or len(context["files"]) > 3:
        raise ValueError("v2 run has invalid buggy source context")
    seen: set[str] = set()
    for item in context["files"]:
        if not isinstance(item, dict) or set(item) != {"path", "blob_sha256", "snippet"} \
                or not isinstance(item["path"], str) \
                or not _CONTEXT_PATH.fullmatch(item["path"]) \
                or ".." in item["path"].split("/") or item["path"] in seen \
                or not isinstance(item["blob_sha256"], str) \
                or not _SHA.fullmatch(item["blob_sha256"]) \
                or not isinstance(item["snippet"], str) \
                or len(item["snippet"]) > 1800:
            raise ValueError("v2 run has invalid buggy source context file")
        seen.add(item["path"])


def _require_first_run(root: Path, selected: Path, issue_id: str,
                       arm: str, profile: str) -> None:
    label = "baseline" if arm == "baseline" else "run"
    version = f"-{profile}" if profile != "v1" else ""
    pattern = re.compile(
        rf"{re.escape(issue_id)}-{label}{version}-[0-9]{{8}}T[0-9]{{6}}Z-[0-9a-f]{{8}}\.json\Z"
    )
    if not pattern.fullmatch(selected.name):
        raise ValueError("selected run filename does not match issue, arm, or protocol")
    directory = root / "runs" / "generation"
    candidates = [path for path in directory.glob(f"{issue_id}-{label}*.json")
                  if pattern.fullmatch(path.name)]
    if len(candidates) > 1000 or not candidates:
        raise ValueError("cannot establish first run for selected issue/arm")
    if selected.name != min(path.name for path in candidates):
        raise ValueError("selected run is not the first saved issue/arm artifact")


def _record(root: Path, issue_id: str, arm: str, profile: str,
            selection: dict[str, Any], ledger: SpendLedger) -> tuple[dict, IssueResult, dict]:
    if not isinstance(selection, dict) or set(selection) != {
        "run_artifact", "result_artifact", "source_run_sha256", "result_sha256",
    } or not isinstance(selection["source_run_sha256"], str) \
            or not _SHA.fullmatch(selection["source_run_sha256"]) \
            or not isinstance(selection["result_sha256"], str) \
            or not _SHA.fullmatch(selection["result_sha256"]):
        raise ValueError("study selection needs exact artifact paths and run hash")
    run_path = _member_path(root, selection["run_artifact"], "generation", ".json")
    _require_first_run(root, run_path, issue_id, arm, profile)
    result_path = _member_path(root, selection["result_artifact"], "results", ".jsonl")
    if run_path.stat().st_size > 1_000_000 or result_path.stat().st_size > 100_000:
        raise ValueError("study artifact exceeds size limit")
    run_bytes = run_path.read_bytes()
    run_hash = sha256(run_bytes).hexdigest()
    if run_hash != selection["source_run_sha256"]:
        raise ValueError("selected run hash differs from manifest")
    if sha256(result_path.read_bytes()).hexdigest() != selection["result_sha256"]:
        raise ValueError("selected result hash differs from manifest")
    run = json.loads(run_bytes)
    if not isinstance(run, dict) or run.get("instance_id") != issue_id \
            or run.get("configuration", "differential") != arm \
            or run.get("validation_profile", "v1") != profile:
        raise ValueError("selected run differs from issue, arm, or protocol")
    approved = load_approved_issue(root / "config" / "approved_issues.json", issue_id)
    if run.get("base_commit") != approved.base_commit \
            or run.get("image_id") != approved.image_id:
        raise ValueError("run differs from approved source/image binding")
    _validate_source_context(run, profile, approved.base_commit)
    if run.get("status") == "accepted_on_buggy_revision":
        frozen = freeze_accepted_target(
            run_bytes, ledger, expected_issue_id=issue_id,
            expected_base_commit=approved.base_commit,
            expected_image_id=approved.image_id,
            frozen_sha256=read_frozen_digest(run_path),
        )
        expected = frozen.result
    else:
        expected = rejected_run_to_issue_result(run)
        _settled(run, ledger, issue_id)
    rows = result_path.read_text(encoding="utf-8").splitlines()
    if len(rows) != 1 or not rows[0].strip():
        raise ValueError("result artifact must contain exactly one row")
    row = json.loads(rows[0])
    parsed = load_results(result_path)
    if not isinstance(row, dict) or len(parsed) != 1 or row.get("source_run_sha256") != run_hash:
        raise ValueError("result is not bound to selected run")
    result = parsed[0]
    if result.instance_id != issue_id or result.configuration != arm \
            or any(getattr(result, field) != getattr(expected, field) for field in (
                "generation_accepted", "buggy_outcome", "attempts", "input_tokens",
                "output_tokens", "estimated_cost_usd", "control_applicable",
            )):
        raise ValueError("result metrics conflict with audited generation run")
    if not expected.generation_accepted:
        if row.get("fixed_verification_status") != "not_run" \
                or any(key in row for key in ("fixed_execution", "fixed_patch_sha256",
                                               "frozen_target_sha256", "fixed_image_id")):
            raise ValueError("rejected run has unexpected fixed evidence")
        if result.fixed_outcome is not None or not math.isclose(
                result.runtime_seconds, expected.runtime_seconds, abs_tol=1e-8):
            raise ValueError("rejected run has inconsistent result")
    elif result.fixed_outcome is None:
        if row.get("fixed_verification_status") != "not_run" \
                or any(key in row for key in ("fixed_execution", "fixed_patch_sha256",
                                               "frozen_target_sha256", "fixed_image_id")):
            raise ValueError("pending result has unexpected fixed evidence")
        if not math.isclose(result.runtime_seconds, expected.runtime_seconds, abs_tol=1e-8):
            raise ValueError("pending result has inconsistent runtime")
    else:
        patch_hash = verify_fixed_binding(approved)
        fixed = row.get("fixed_execution")
        if not isinstance(fixed, dict) or fixed.get("name") != "target" \
                or fixed.get("outcome") != result.fixed_outcome.value \
                or row.get("frozen_target_sha256") != frozen.target_sha256 \
                or row.get("fixed_patch_sha256") != patch_hash \
                or row.get("fixed_image_id") != approved.image_id:
            raise ValueError("fixed result differs from pinned target or patch")
        duration = fixed.get("duration_seconds")
        if type(duration) not in (int, float) or not math.isfinite(duration) or duration < 0 \
                or not math.isclose(result.runtime_seconds,
                                    expected.runtime_seconds + duration, abs_tol=1e-8):
            raise ValueError("fixed result runtime conflicts with execution")
        exit_code = fixed.get("exit_code")
        if type(exit_code) is not int or (result.fixed_outcome is Outcome.PASSED and exit_code != 0) \
                or (result.fixed_outcome is Outcome.FAILED and exit_code != 1):
            raise ValueError("fixed outcome conflicts with execution exit code")
    return row, result, run


def collect_study(root: Path, manifest_path: Path, reviews: Path | None = None) -> dict[str, Any]:
    """Validate every selected artifact, then return deterministic aggregate text."""
    root = root.resolve(strict=True)
    manifest_path = manifest_path.resolve(strict=True)
    if manifest_path.parent != (root / "config" / "studies").resolve(strict=True) \
            or manifest_path.suffix != ".json":
        raise ValueError("study manifest must be a JSON file directly in config/studies")
    if manifest_path.stat().st_size > 100_000:
        raise ValueError("study manifest exceeds size limit")
    manifest_bytes = manifest_path.read_bytes()
    manifest = json.loads(manifest_bytes)
    if not isinstance(manifest, dict) or set(manifest) != ({
        "version", "study_id", "validation_profile", "issues",
        "input_bundle_sha256",
    } if manifest.get("validation_profile") in {"v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} else {
        "version", "study_id", "validation_profile", "issues",
    }) or type(manifest["version"]) is not int or manifest["version"] != 1 \
            or not isinstance(manifest["study_id"], str) \
            or not _STUDY_ID.fullmatch(manifest["study_id"]) \
            or manifest["validation_profile"] not in {"v1", "v2", "v3", "v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} \
            or not isinstance(manifest["issues"], list) \
            or not 1 <= len(manifest["issues"]) <= 100:
        raise ValueError("invalid study manifest")
    ids: list[str] = []
    rows: dict[str, list[dict]] = {arm: [] for arm in _ARMS}
    runs: dict[str, list[dict]] = {arm: [] for arm in _ARMS}
    ledger = SpendLedger(root / "runs" / "generation" / "ledger.jsonl")
    for item in manifest["issues"]:
        if not isinstance(item, dict) or set(item) != {"instance_id", *_ARMS} \
                or not isinstance(item["instance_id"], str):
            raise ValueError("invalid study issue entry")
        issue_id = item["instance_id"]
        if issue_id in ids:
            raise ValueError("duplicate study issue")
        ids.append(issue_id)
        for arm in _ARMS:
            row, _, run = _record(root, issue_id, arm, manifest["validation_profile"],
                                  item[arm], ledger)
            rows[arm].append(row)
            runs[arm].append(run)
        if manifest["validation_profile"] in {"v2", "v3", "v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} and \
                runs["baseline"][-1]["buggy_source_context"] != \
                runs["differential"][-1]["buggy_source_context"]:
            raise ValueError("matched post-pilot arms received different buggy source context")
        if manifest["validation_profile"] in {"v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} and any(
            runs["baseline"][-1].get(field) != runs["differential"][-1].get(field)
            for field in ("model_config", "limits", "max_revisions")
        ):
            raise ValueError("v7 matched arms have different model or resource settings")
    if manifest["validation_profile"] in {"v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        bundle = validate_v4_input_bundle(root, {
            "validation_profile": manifest["validation_profile"],
            "study_id": manifest["study_id"], "instance_ids": ids,
            "input_bundle_sha256": manifest["input_bundle_sha256"],
        }, check_current=False)
        if manifest["validation_profile"] in {"v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
            for arm, prefix in (("baseline", "target"), ("differential", "pair")):
                for run in runs[arm]:
                    settings = bundle["model_settings"]
                    expected_limits = {"max_calls": settings["max_calls_per_arm"],
                        "max_input_tokens": settings["max_input_tokens_per_arm"],
                        "max_output_tokens": settings["max_output_tokens_per_arm"],
                        "max_cost_usd": settings["local_cost_cap_per_arm_usd"]}
                    expected_config = {"model": settings["model"],
                        "max_input_tokens": settings["max_input_tokens_per_arm"],
                        "max_output_tokens": settings["max_output_tokens_per_call"],
                        "max_cost_usd": settings["local_cost_cap_per_call_usd"],
                        "input_usd_per_million": settings["input_usd_per_million"],
                        "output_usd_per_million": settings["output_usd_per_million"]}
                    if run.get("limits") != expected_limits or run.get("model_config") != expected_config \
                            or run.get("max_revisions") != settings["max_generation_revisions"]:
                        raise ValueError("v7 run resources differ from frozen input settings")
                    if run.get("public_issue") != bundle["public_issues"][run["instance_id"]] or any(
                        run.get(field) != bundle["request_files"][f"prompts/{prefix}_{phase}_issue_only_{manifest['validation_profile']}.txt"].replace("\r\n", "\n").replace("\r", "\n")
                        for field, phase in (("generation_instructions", "generation"), ("revision_instructions", "revision"))
                    ):
                        raise ValueError("v7 run issue/prompt differs from frozen inputs")
    rendered = {arm: "".join(json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n"
                              for row in rows[arm]) for arm in _ARMS}
    comparison_dir = root / "runs" / "comparison"
    comparison_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=comparison_dir) as folder:
        temporary = Path(folder)
        issue_file = temporary / "issues.json"
        baseline_file = temporary / "baseline.jsonl"
        differential_file = temporary / "differential.jsonl"
        issue_file.write_text(json.dumps(ids), encoding="utf-8")
        baseline_file.write_text(rendered["baseline"], encoding="utf-8")
        differential_file.write_text(rendered["differential"], encoding="utf-8")
        summary = compare_declared_sample(issue_file, baseline_file,
                                          differential_file, reviews)
    if manifest["validation_profile"] in {"v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} and reviews is not None \
            and "issue_control_viability" not in summary["quality_review"]:
        raise ValueError("v4 quality review requires issue-level control viability")
    summary["study_id"] = manifest["study_id"]
    summary["validation_profile"] = manifest["validation_profile"]
    if manifest["validation_profile"] in {"v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        for arm in _ARMS:
            events = [event for run in runs[arm] for event in run["attempts"]]
            summary[arm]["generation_calls"] = sum(event["kind"] == "generation" for event in events)
            summary[arm]["alignment_review_calls"] = sum(event["kind"] == "alignment_review" for event in events)
            summary[arm]["model_latency_seconds"] = sum(event["model_latency_seconds"] for event in events)
            for kind, label in (("generation", "generation"), ("alignment_review", "alignment_review")):
                selected = [event for event in events if event["kind"] == kind]
                summary[arm][label + "_latency_seconds"] = sum(event["model_latency_seconds"] for event in selected)
                summary[arm][label + "_estimated_cost_usd"] = sum(
                    (event["analysis"]["usage"]["input_tokens"] * FIRST_RUN_INPUT_USD_PER_MILLION
                     + event["analysis"]["usage"]["output_tokens"] * FIRST_RUN_OUTPUT_USD_PER_MILLION) / 1_000_000
                    for event in selected)
    summary["manifest_sha256"] = sha256(manifest_bytes).hexdigest()
    attempt_analysis = summarize_attempt_categories(runs)
    return {"study_id": manifest["study_id"], "manifest_sha256": summary["manifest_sha256"],
            "baseline_jsonl": rendered["baseline"],
            "differential_jsonl": rendered["differential"],
            "summary_json": json.dumps(summary, sort_keys=True, indent=2) + "\n",
            "attempt_analysis_json": json.dumps(attempt_analysis, sort_keys=True, indent=2) + "\n",
            "attempt_analysis": attempt_analysis,
            "summary": summary}
