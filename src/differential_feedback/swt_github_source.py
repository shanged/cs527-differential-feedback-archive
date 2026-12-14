"""Bind a pytest SWT-Bench instance to its actual public GitHub issue report.

SWT instance IDs identify fixing pull requests, not necessarily issue numbers.
This binding names the linked issue explicitly and requires its live public
text to match the benchmark report byte-for-byte before freezing it.
"""

from __future__ import annotations

from .dataset import benchmark_metadata_path

from hashlib import sha256
import json
import os
from pathlib import Path
import re
from typing import Any, Callable

from .approved_issues import load_approved_issue
from .dataset import PublicIssueContext, load_public_issue_context
from .github_intake import (build_issue_snapshot, fetch_public_json,
                            parse_github_issue_url)


_ID = re.compile(r"pytest-dev__pytest-[1-9][0-9]{0,9}\Z")
_SHA = re.compile(r"[0-9a-f]{64}\Z")


def _metadata(root: Path) -> Path:
    return (root.parent / "research" / "issue2test"
            / "issue_to_test_generation" / "results" / "swt_lite_instances.json")


def binding_path(root: Path, instance_id: str, base_commit: str) -> Path:
    if not isinstance(instance_id, str) or not _ID.fullmatch(instance_id) \
            or not isinstance(base_commit, str) or not re.fullmatch(r"[0-9a-f]{40}", base_commit):
        raise ValueError("unsafe SWT GitHub binding name")
    return (root / "config" / "issue_intake"
            / f"{instance_id}-{base_commit[:12]}-source.json")


def build_swt_github_binding(root: Path, instance_id: str, issue_url: str,
                             fetch: Callable[[str], dict[str, Any]] = fetch_public_json
                             ) -> dict[str, Any]:
    """Verify live issue and commit responses against approved benchmark data."""
    if not _ID.fullmatch(instance_id):
        raise ValueError("SWT source binding requires a pytest instance ID")
    approved = load_approved_issue(root / "config" / "approved_issues.json", instance_id)
    benchmark = load_public_issue_context(benchmark_metadata_path(root, instance_id), instance_id)
    if benchmark.repo != approved.repo or benchmark.base_commit != approved.base_commit:
        raise ValueError("benchmark report differs from approved buggy revision")
    responses: dict[str, dict[str, Any]] = {}
    def capture(url: str) -> dict[str, Any]:
        response = fetch(url)
        responses[url] = response
        return response
    snapshot = build_issue_snapshot(issue_url, approved.base_commit, capture)
    if snapshot["repo"] != approved.repo or snapshot["source_verification"] != "github_api":
        raise ValueError("GitHub issue repo or verification differs from approved source")
    issue_api = (f"https://api.github.com/repos/{snapshot['repo']}/issues/"
                 f"{snapshot['issue_number']}")
    issue = responses[issue_api]
    problem = issue["title"].strip() + "\n" + (issue.get("body") or "") + "\n"
    if problem != benchmark.problem_statement:
        raise ValueError("live GitHub issue text differs from benchmark report")
    return {"version": 1, "source_kind": "swt_linked_github_issue",
            "source_verification": "github_api", "instance_id": instance_id,
            "repo": approved.repo, "base_commit": approved.base_commit,
            "issue_url": snapshot["issue_url"],
            "issue_number": snapshot["issue_number"],
            "problem_statement": problem,
            "problem_statement_sha256": sha256(problem.encode("utf-8")).hexdigest(),
            "issue_payload_sha256": snapshot["issue_payload_sha256"],
            "commit_payload_sha256": snapshot["commit_payload_sha256"]}


def write_swt_github_binding(root: Path, binding: dict[str, Any]) -> Path:
    """Save exact source evidence once; never replace differing bytes."""
    path = binding_path(root, binding["instance_id"], binding["base_commit"])
    if (root / "config").is_symlink() or path.parent.is_symlink() \
            or path.parent.exists() and not path.parent.is_dir():
        raise ValueError("issue intake directory is linked or invalid")
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = (json.dumps(binding, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
    if len(encoded) > 100_000 or path.is_symlink() or path.exists() and (
            path.stat().st_size > 100_000 or path.read_bytes() != encoded):
        raise ValueError("existing SWT GitHub source binding differs")
    if not path.exists():
        with path.open("xb") as handle:
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
    return path


def load_swt_github_binding(root: Path, path: Path, instance_id: str) -> PublicIssueContext:
    """Recheck archived public text against both approved and benchmark inputs."""
    directory = root / "config" / "issue_intake"
    if (root / "config").is_symlink() or directory.is_symlink() \
            or path.is_symlink() or path.stat().st_size > 100_000 \
            or path.resolve(strict=True).parent != directory.resolve(strict=True):
        raise ValueError("SWT GitHub source binding must be a direct small file")
    binding = json.loads(path.read_text(encoding="utf-8"))
    fields = {"version", "source_kind", "source_verification", "instance_id",
              "repo", "base_commit", "issue_url", "issue_number",
              "problem_statement", "problem_statement_sha256",
              "issue_payload_sha256", "commit_payload_sha256"}
    if not isinstance(binding, dict) or set(binding) != fields \
            or type(binding["version"]) is not int or binding["version"] != 1 \
            or binding["source_kind"] != "swt_linked_github_issue" \
            or binding["source_verification"] != "github_api" \
            or binding["instance_id"] != instance_id \
            or type(binding["issue_number"]) is not int \
            or not all(isinstance(binding[key], str) for key in (
                "repo", "base_commit", "issue_url", "problem_statement",
                "problem_statement_sha256", "issue_payload_sha256",
                "commit_payload_sha256")) \
            or any(not _SHA.fullmatch(binding[key]) for key in (
                "problem_statement_sha256", "issue_payload_sha256",
                "commit_payload_sha256")) \
            or sha256(binding["problem_statement"].encode("utf-8")).hexdigest() != \
            binding["problem_statement_sha256"] \
            or binding_path(root, instance_id, binding["base_commit"]).resolve(strict=True) != \
            path.resolve(strict=True):
        raise ValueError("SWT GitHub source binding has invalid fields")
    approved = load_approved_issue(root / "config" / "approved_issues.json", instance_id)
    benchmark = load_public_issue_context(benchmark_metadata_path(root, instance_id), instance_id)
    repo, number, canonical = parse_github_issue_url(binding["issue_url"])
    if (binding["repo"] != approved.repo or binding["base_commit"] != approved.base_commit
            or repo != approved.repo or number != binding["issue_number"]
            or canonical != binding["issue_url"]
            or binding["problem_statement"] != benchmark.problem_statement
            or benchmark.repo != approved.repo or benchmark.base_commit != approved.base_commit):
        raise ValueError("SWT GitHub source binding differs from approved benchmark report")
    return PublicIssueContext(instance_id, binding["repo"],
                              binding["base_commit"], binding["problem_statement"])
