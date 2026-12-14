"""Onboard a linked GitHub report, buggy commit, and pinned pytest SWT image."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from differential_feedback.approved_issues import load_approved_issue  # noqa: E402
from differential_feedback.dataset import load_public_issue_context, benchmark_metadata_path  # noqa: E402
from differential_feedback.swt_github_source import (  # noqa: E402
    binding_path, load_swt_github_binding, write_swt_github_binding,
)
from differential_feedback.swt_issue_resolution import resolve_linked_swt_issue  # noqa: E402
from differential_feedback.swt_image_discovery import discover_local_swt_image  # noqa: E402
from differential_feedback.swt_onboarding import (  # noqa: E402
    prepare_swt_instance_onboarding, register_swt_issue,
)


def prepare_linked_onboarding(root: Path, issue_url: str, base_commit: str,
                              image_id: str | None, *, fetch=None) -> dict:
    """Verify public source, pinned image, and buggy/fixed Docker execution."""
    root = root.resolve(strict=True)
    kwargs = {} if fetch is None else {"fetch": fetch}
    source = resolve_linked_swt_issue(root, issue_url, base_commit, **kwargs)
    if image_id is None or image_id == "auto":
        image_id = discover_local_swt_image(source["instance_id"])
    prepared = prepare_swt_instance_onboarding(
        root, source["instance_id"], image_id, source["issue_url"])
    if prepared["base_commit"] != source["base_commit"] \
            or prepared["repo"] != source["repo"]:
        raise ValueError("resolved GitHub source differs from pinned SWT revision")
    result = {"instance_id": source["instance_id"],
              "issue_url": source["issue_url"],
              "base_commit": source["base_commit"],
              "problem_statement_sha256": source["problem_statement_sha256"],
              "image_id": image_id,
              "ready_to_register": prepared["ready_to_register"],
              "image_ready": prepared["image_ready"],
              "image_failure_reason": prepared["image_failure_reason"],
              "buggy_smoke_ready": prepared["source_ready"],
              "fixed_smoke_ready": prepared["fixed_patch_ready"],
              "source_verified_online": fetch is None,
              "written": False, "paid_model_requests_sent": 0}
    metadata = (root.parent / "research" / "issue2test" /
                "issue_to_test_generation" / "results" / "swt_lite_instances.json")
    public = load_public_issue_context(benchmark_metadata_path(root, source["instance_id"]), source["instance_id"])
    binding = {"version": 1, "source_kind": "swt_linked_github_issue",
               "source_verification": "github_api", "instance_id": source["instance_id"],
               "repo": source["repo"], "base_commit": source["base_commit"],
               "issue_url": source["issue_url"],
               "issue_number": int(source["issue_url"].rsplit("/", 1)[1]),
               "problem_statement": public.problem_statement,
               "problem_statement_sha256": source["problem_statement_sha256"],
               "issue_payload_sha256": source["issue_payload_sha256"],
               "commit_payload_sha256": source["commit_payload_sha256"]}
    registry = root / "config" / "approved_issues.json"
    try:
        existing = load_approved_issue(registry, source["instance_id"])
    except ValueError as exc:
        if str(exc) != "issue is not approved for live execution":
            raise
        existing = None
    if existing is not None and (existing.repo != prepared["repo"]
                                 or existing.base_commit != prepared["base_commit"]
                                 or existing.image_id != prepared["image_id"]
                                 or existing.runner != prepared["runner"]
                                 or existing.fixed_patch_sha256 != prepared["fixed_patch_sha256"]):
        raise ValueError("existing approved issue has a different execution binding")
    path = binding_path(root, source["instance_id"], source["base_commit"])
    if path.exists() or path.is_symlink():
        if existing is not None:
            archived = load_swt_github_binding(root, path, source["instance_id"])
            archived_data = json.loads(path.read_text(encoding="utf-8"))
            if archived_data["issue_url"] != source["issue_url"] \
                    or archived.problem_statement != public.problem_statement:
                raise ValueError("existing SWT GitHub source binding differs")
        else:
            encoded = (json.dumps(binding, ensure_ascii=False, sort_keys=True, indent=2)
                       + "\n").encode("utf-8")
            if path.is_symlink() or path.stat().st_size > 100_000 \
                    or path.read_bytes() != encoded:
                raise ValueError("existing SWT GitHub source binding differs")
    return {"result": result, "prepared": prepared, "binding": binding,
            "already_approved": existing is not None}


def commit_linked_onboarding(root: Path, package: dict) -> dict:
    """Save a prepared source and image binding without repeating network/Docker."""
    root = root.resolve(strict=True)
    result, prepared, binding = (package[key] for key in
                                 ("result", "prepared", "binding"))
    if not prepared["ready_to_register"]:
        raise ValueError("issue did not pass pinned-image and fixed smoke checks")
    registry = root / "config" / "approved_issues.json"
    try:
        existing = load_approved_issue(registry, result["instance_id"])
    except ValueError as exc:
        if str(exc) != "issue is not approved for live execution":
            raise
        existing = None
    if (existing is not None) != package["already_approved"]:
        raise ValueError("approved registry changed since cohort preview")
    if existing is not None and (existing.repo != prepared["repo"]
                                 or existing.base_commit != prepared["base_commit"]
                                 or existing.image_id != prepared["image_id"]
                                 or existing.fixed_patch_sha256 != prepared["fixed_patch_sha256"]):
        raise ValueError("approved registry binding changed since cohort preview")
    path = binding_path(root, result["instance_id"], result["base_commit"])
    if existing is not None and path.exists():
        load_swt_github_binding(root, path, result["instance_id"])
    else:
        path = write_swt_github_binding(root, binding)
    if existing is None:
        register_swt_issue(root, prepared)
    load_swt_github_binding(root, path, result["instance_id"])
    return {**result, "written": True, "source_binding": str(path),
            "registry": str(registry)}


def onboard(root: Path, issue_url: str, base_commit: str, image_id: str,
            *, write: bool, fetch=None) -> dict:
    """Resolve public source before smoke checks; write only verified bindings."""
    package = prepare_linked_onboarding(root, issue_url, base_commit,
                                        image_id, fetch=fetch)
    if not write or not package["result"]["ready_to_register"]:
        return package["result"]
    return commit_linked_onboarding(root, package)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("issue_url", help="linked GitHub issue, not fixing PR")
    parser.add_argument("base_commit", help="exact buggy revision SHA-1")
    parser.add_argument("image_id", nargs="?", default="auto",
                        help="complete local sha256: Docker image ID; omit to discover")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    try:
        result = onboard(ROOT, args.issue_url, args.base_commit, args.image_id,
                         write=args.write)
        print(json.dumps(result, indent=2))
        return 0 if result["ready_to_register"] else 1
    except (OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
        parser.error(f"linked SWT onboarding stopped: {exc}; no model request was sent")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
