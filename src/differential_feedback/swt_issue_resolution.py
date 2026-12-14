"""Resolve a linked public GitHub issue to one local pytest SWT-Bench instance."""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re
from typing import Any, Callable

from .dataset import MAX_METADATA_BYTES, benchmark_metadata_paths
from .github_intake import build_issue_snapshot, fetch_public_json, parse_github_issue_url


_INSTANCE = re.compile(r"pytest-dev__pytest-[1-9][0-9]{0,9}\Z")


def resolve_linked_swt_issue(
    root: Path, issue_url: str, base_commit: str,
    fetch: Callable[[str], dict[str, Any]] = fetch_public_json,
) -> dict[str, str]:
    """Require one exact report and buggy commit match.

    The SWT instance number is a fixing PR number, not the linked issue number.
    No official patch is returned or used in source matching.
    """
    root = root.resolve(strict=True)
    repo, number, canonical = parse_github_issue_url(issue_url)
    if repo != "pytest-dev/pytest":
        raise ValueError("only pytest-dev/pytest has a supported SWT runner")
    responses: dict[str, dict[str, Any]] = {}

    def capture(url: str) -> dict[str, Any]:
        response = fetch(url)
        responses[url] = response
        return response

    snapshot = build_issue_snapshot(canonical, base_commit, capture)
    issue = responses[f"https://api.github.com/repos/{repo}/issues/{number}"]
    problem = issue["title"].strip() + "\n" + (issue.get("body") or "") + "\n"
    if len(problem.encode("utf-8")) > 40_000:
        raise ValueError("linked issue report is oversized")
    metadata = (root.parent / "research" / "issue2test" /
                "issue_to_test_generation" / "results" / "swt_lite_instances.json")
    if metadata.is_symlink() or not metadata.is_file() \
            or metadata.stat().st_size > MAX_METADATA_BYTES:
        raise ValueError("local SWT-Bench metadata is missing, linked, or oversized")
    rows = []
    for source in benchmark_metadata_paths(root):
        if source.is_symlink() or source.stat().st_size > MAX_METADATA_BYTES:
            raise ValueError("benchmark source is linked or oversized")
        chunk = json.loads(source.read_text(encoding="utf-8"))
        if not isinstance(chunk, list):
            raise ValueError("benchmark metadata must be a list")
        rows.extend(chunk)
    if not isinstance(rows, list):
        raise ValueError("local SWT-Bench metadata must be a list")
    matches = [row for row in rows if isinstance(row, dict)
               and row.get("repo") == repo
               and row.get("base_commit") == base_commit
               and row.get("problem_statement") == problem
               and isinstance(row.get("instance_id"), str)
               and _INSTANCE.fullmatch(row["instance_id"])]
    if len(matches) != 1:
        raise ValueError("linked issue and buggy commit must match exactly one SWT instance")
    instance_id = matches[0]["instance_id"]
    return {"instance_id": instance_id, "issue_url": canonical,
            "repo": repo, "base_commit": base_commit,
            "problem_statement_sha256": sha256(problem.encode("utf-8")).hexdigest(),
            "issue_payload_sha256": snapshot["issue_payload_sha256"],
            "commit_payload_sha256": snapshot["commit_payload_sha256"]}
