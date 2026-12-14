"""Validate benchmark golden tests separately from generation; preview by default.

--execute uses only approved, already-installed Docker images. No API calls,
downloads, generated-test revisions, or research quality judgments are made.
"""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from differential_feedback.approved_issues import load_approved_issue  # noqa: E402
from differential_feedback.reference_validation import (  # noqa: E402
    classify_reference_report, json_bytes, load_reference_input,
    run_reference_revision, summarize_reference,
)
from differential_feedback.study_inputs import validate_v4_input_bundle  # noqa: E402


def _publish(path: Path, value: dict) -> None:
    encoded = json_bytes(value)
    if path.is_symlink():
        raise ValueError("reference output is linked")
    if path.exists():
        if path.stat().st_size > 2_000_000 or path.read_bytes() != encoded:
            raise ValueError("existing reference output differs; refusing to replace first evidence")
        return
    with path.open("xb") as handle:
        handle.write(encoded)
        handle.flush()
        os.fsync(handle.fileno())


def _directory(path: Path) -> None:
    if path.parent.resolve(strict=True) != path.parent or path.is_symlink() \
            or (path.exists() and not path.is_dir()):
        raise ValueError("reference output directory is linked or invalid")
    path.mkdir(exist_ok=True)
    if path.resolve(strict=True) != path:
        raise ValueError("reference output has a linked ancestor")


def _saved_result(path: Path, reference, revision: str) -> dict:
    if path.is_symlink() or path.stat().st_size > 1_000_000:
        raise ValueError("saved reference result is linked or oversized")
    result = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(result, dict) or result.get("reference_sha256") != reference.digest \
            or result.get("revision") != revision:
        raise ValueError("saved reference result differs from frozen input")
    replayed = classify_reference_report(result.get("evidence"), reference.fail_to_pass + reference.pass_to_pass)
    if any(result.get(key) != value for key, value in replayed.items()):
        raise ValueError("saved reference outcome differs from phase evidence")
    return result


def validate(plan_path: Path, *, execute: bool = False, pass_sample: int = 5) -> dict:
    directory = ROOT / "config/studies"
    if plan_path.is_symlink() or plan_path.resolve(strict=True).parent != directory \
            or not plan_path.name.endswith(".plan.json") or plan_path.stat().st_size > 100_000:
        raise ValueError("expected a direct study plan in config/studies")
    raw_plan = plan_path.read_bytes()
    plan = json.loads(raw_plan)
    if not isinstance(plan, dict) or not isinstance(plan.get("study_id"), str) \
            or not re.fullmatch(r"[a-z][a-z0-9_]{0,39}", plan["study_id"]):
        raise ValueError("invalid reference study identifier")
    # Historical bundles are allowed: reference execution never changes their
    # generation inputs. Its own current implementation is bound independently.
    validate_v4_input_bundle(ROOT, plan, check_current=False)
    metadata = ROOT.parent / "research/issue2test/issue_to_test_generation/results/swt_lite_instances.json"
    references = [load_reference_input(metadata, load_approved_issue(ROOT / "config/approved_issues.json", issue),
                                       pass_sample=pass_sample) for issue in plan["instance_ids"]]
    code = ("scripts/validate_study_references.py", "src/differential_feedback/reference_validation.py",
            "src/differential_feedback/container_transport.py", "src/differential_feedback/container_plan.py",
            "src/differential_feedback/bounded_process.py", "src/differential_feedback/fixed_verification.py",
            "src/differential_feedback/approved_issues.py")
    declaration = {"version": 1, "study_id": plan["study_id"], "plan_sha256": sha256(raw_plan).hexdigest(),
                   "implementation_sha256": {p: sha256((ROOT / p).read_bytes()).hexdigest() for p in code},
                   "policy": {"all_fail_to_pass": True, "pass_to_pass_sample": pass_sample,
                              "selection": "lexicographically first node IDs", "pytest_timeout_seconds": 90,
                              "container_timeout_seconds": 180, "outer_traceback": "no",
                              "api_requests_sent": 0},
                   "references": [reference.to_dict() for reference in references]}
    encoded_declaration = json_bytes(declaration)
    if len(encoded_declaration) > 2_000_000:
        raise ValueError("reference declaration exceeds the output size limit")
    digest = sha256(encoded_declaration).hexdigest()
    parent = ROOT / "runs/reference_validation"
    output = parent / f"{plan['study_id']}-{digest[:16]}"
    preview = {"study_id": plan["study_id"], "declaration_sha256": digest, "output_directory": str(output),
               "api_requests_sent": 0, "image_pull_or_build": False,
               "issues": [{"instance_id": r.instance_id, "fail_to_pass": len(r.fail_to_pass),
                           "selected_pass_to_pass": len(r.pass_to_pass),
                           "available_pass_to_pass": r.available_pass_to_pass,
                           "excluded_pass_to_pass_artifacts": r.excluded_pass_to_pass_artifacts}
                          for r in references]}
    if not execute:
        return {**preview, "docker_requests_sent": 0, "will_execute": False}
    _directory(ROOT / "runs")
    _directory(parent)
    _directory(output)
    lock = output / "validation.lock"
    handle = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        os.write(handle, f"pid={os.getpid()}\n".encode("ascii"))
        _publish(output / "inputs.json", declaration)
        summaries = []
        result_hashes = {}
        for reference in references:
            results = {}
            for revision in ("buggy", "fixed"):
                if plan_path.read_bytes() != raw_plan or any(
                        sha256((ROOT / path).read_bytes()).hexdigest() != expected
                        for path, expected in declaration["implementation_sha256"].items()):
                    raise ValueError("reference implementation or plan changed during validation")
                path = output / f"{reference.instance_id}-{revision}.json"
                if path.exists() or path.is_symlink():
                    results[revision] = _saved_result(path, reference, revision)
                else:
                    print(f"Validating golden tests: {reference.instance_id} {revision}", flush=True)
                    results[revision] = run_reference_revision(reference, revision)
                    _publish(path, results[revision])
                result_hashes[path.name] = sha256(path.read_bytes()).hexdigest()
            summary = summarize_reference(reference, results["buggy"], results["fixed"])
            summaries.append(summary)
            print(json.dumps({"instance_id": reference.instance_id, "reference_status": summary["status"]}), flush=True)
        if plan_path.read_bytes() != raw_plan or any(
                sha256((ROOT / path).read_bytes()).hexdigest() != expected
                for path, expected in declaration["implementation_sha256"].items()):
            raise ValueError("reference implementation or plan changed during validation")
        report = {**preview, "results": summaries, "result_sha256": result_hashes,
                  "all_selected_transitions_verified": all(r["status"] == "verified" for r in summaries),
                  "all_issues_reproduced": all(r["issue_reproduction_verified"] for r in summaries),
                  "scope": "All declared fail-to-pass tests and a bounded pass-to-pass sample; not the full suite."}
        _publish(output / "summary.json", report)
        return report
    finally:
        os.close(handle)
        lock.unlink()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--pass-sample", type=int, default=5)
    args = parser.parse_args()
    try:
        result = validate(args.plan, execute=args.execute, pass_sample=args.pass_sample)
        print(json.dumps(result, indent=2))
        return 1 if args.execute and not result["all_selected_transitions_verified"] else 0
    except (OSError, ValueError, TypeError, KeyError, RuntimeError) as exc:
        parser.error(f"reference validation stopped: {exc}; no model request was made")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
