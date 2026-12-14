"""Fetch and freeze a public GitHub issue with an exact buggy commit.

Intake never approves an execution image or reads a fix. Only a separate,
reviewed runner binding can authorize generated-code execution.
"""

from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import re
from typing import Any, Callable
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .dataset import PublicIssueContext


_OWNER = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})\Z")
_REPO = re.compile(r"[A-Za-z0-9_.-]{1,100}\Z")
_NUMBER = re.compile(r"[1-9][0-9]{0,9}\Z")
_COMMIT = re.compile(r"[0-9a-f]{40}\Z")
_HASH = re.compile(r"[0-9a-f]{64}\Z")


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        return None


def parse_github_issue_url(url: str) -> tuple[str, int, str]:
    """Return normalized repo, issue number, and canonical URL."""
    if not isinstance(url, str) or len(url) > 300:
        raise ValueError("GitHub issue URL is invalid or too long")
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.netloc.lower() != "github.com" \
            or parsed.query or parsed.fragment:
        raise ValueError("use an HTTPS github.com issue URL without query or fragment")
    parts = parsed.path.rstrip("/").split("/")
    if len(parts) != 5 or parts[0] != "":
        raise ValueError("URL must be /OWNER/REPO/issues/NUMBER")
    owner, repo, kind, number = parts[1:]
    if kind != "issues" or not _OWNER.fullmatch(owner) \
            or not _REPO.fullmatch(repo) or repo in {".", ".."} \
            or not _NUMBER.fullmatch(number):
        raise ValueError("URL must be /OWNER/REPO/issues/NUMBER")
    normalized_repo = f"{owner.lower()}/{repo.lower()}"
    issue_number = int(number)
    return normalized_repo, issue_number, (
        f"https://github.com/{normalized_repo}/issues/{issue_number}")


def approved_issue_id(reference: str) -> str:
    """Resolve a GitHub issue URL to the ID used by the approved runner."""
    if not isinstance(reference, str):
        raise ValueError("issue reference must be text")
    if not reference.startswith("https://"):
        return reference
    repo, number, _ = parse_github_issue_url(reference)
    owner, name = repo.split("/", 1)
    return f"{owner}__{name}-{number}"


def fetch_public_json(api_url: str, *, max_bytes: int = 200_000) -> dict[str, Any]:
    """Make one bounded GitHub API GET, with redirects disabled."""
    if not api_url.startswith("https://api.github.com/repos/") or max_bytes > 200_000:
        raise ValueError("unapproved GitHub API request")
    request = Request(api_url, headers={
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2026-03-10",
        "User-Agent": "differential-feedback-research-intake",
    })
    with build_opener(_NoRedirect).open(request, timeout=10) as response:
        if response.status != 200:
            raise ValueError("GitHub API did not return a successful response")
        raw = response.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise ValueError("GitHub API response exceeds intake size limit")
    payload = json.loads(raw)
    if not isinstance(payload, dict):
        raise ValueError("GitHub API response must be an object")
    return payload


def build_issue_snapshot(issue_url: str, base_commit: str,
                         fetch: Callable[[str], dict[str, Any]] = fetch_public_json,
                         *, source_verification: str = "github_api"
                         ) -> dict[str, Any]:
    """Validate GitHub issue and commit responses; exclude patches and secrets."""
    repo, number, canonical = parse_github_issue_url(issue_url)
    if source_verification not in {"github_api", "supplied_json_unverified"}:
        raise ValueError("unknown issue source verification")
    if not isinstance(base_commit, str) or not _COMMIT.fullmatch(base_commit):
        raise ValueError("base commit must be a full lowercase 40-character SHA-1")
    issue_api = f"https://api.github.com/repos/{repo}/issues/{number}"
    commit_api = f"https://api.github.com/repos/{repo}/commits/{base_commit}"
    issue = fetch(issue_api)
    commit = fetch(commit_api)
    if not isinstance(issue, dict) or issue.get("number") != number \
            or "pull_request" in issue or not isinstance(issue.get("title"), str) \
            or not issue["title"].strip() or not isinstance(issue.get("html_url"), str) \
            or parse_github_issue_url(issue["html_url"])[0:2] != (repo, number):
        raise ValueError("GitHub response is not the requested issue")
    body = issue.get("body")
    if body is not None and not isinstance(body, str):
        raise ValueError("GitHub issue body is malformed")
    problem = issue["title"].strip() + ("\n\n" + body if body else "")
    if len(problem.encode("utf-8")) > 40_000:
        raise ValueError("public issue report exceeds context size limit")
    if not isinstance(commit, dict) or commit.get("sha") != base_commit:
        raise ValueError("GitHub response does not confirm the exact buggy commit")
    owner, name = repo.split("/", 1)
    return {
        "version": 1,
        "source_kind": "github_issue",
        "source_verification": source_verification,
        "issue_url": canonical,
        "instance_id": f"{owner}__{name}-{number}",
        "repo": repo,
        "issue_number": number,
        "base_commit": base_commit,
        "problem_statement": problem,
        "issue_payload_sha256": sha256(json.dumps(issue, sort_keys=True).encode("utf-8")).hexdigest(),
        "commit_payload_sha256": sha256(json.dumps(commit, sort_keys=True).encode("utf-8")).hexdigest(),
    }


def snapshot_path(root: Path, snapshot: dict[str, Any]) -> Path:
    identifier = snapshot["instance_id"]
    if not isinstance(identifier, str) or not re.fullmatch(r"[a-z0-9_.-]+__[a-z0-9_.-]+-[0-9]+", identifier):
        raise ValueError("unsafe issue snapshot identifier")
    return root / "config" / "issue_intake" / f"{identifier}-{snapshot['base_commit'][:12]}.json"


def write_issue_snapshot(root: Path, snapshot: dict[str, Any]) -> Path:
    """Write one immutable local snapshot; refuse changed contents or links."""
    path = snapshot_path(root, snapshot)
    if (root / "config").is_symlink():
        raise ValueError("config directory is linked")
    if path.parent.is_symlink() or (path.parent.exists() and not path.parent.is_dir()):
        raise ValueError("issue intake directory is linked or invalid")
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = (json.dumps(snapshot, sort_keys=True, indent=2) + "\n").encode("utf-8")
    if path.is_symlink() or (path.exists() and
            (path.stat().st_size > 100_000 or path.read_bytes() != encoded)):
        raise ValueError("existing issue snapshot differs; refusing to overwrite")
    if not path.exists():
        with path.open("xb") as handle:
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
    return path


def load_issue_snapshot(root: Path, path: Path) -> PublicIssueContext:
    """Load only the public fields from a frozen local intake snapshot."""
    directory = root / "config" / "issue_intake"
    if (root / "config").is_symlink() or directory.is_symlink() \
            or path.is_symlink() or path.stat().st_size > 100_000 \
            or path.resolve(strict=True).parent != directory.resolve(strict=True):
        raise ValueError("issue snapshot must be a small direct intake file")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or set(data) != {
            "version", "source_kind", "source_verification", "issue_url", "instance_id", "repo",
            "issue_number", "base_commit", "problem_statement",
            "issue_payload_sha256", "commit_payload_sha256"} \
            or type(data["version"]) is not int or data["version"] != 1 \
            or data["source_kind"] != "github_issue" \
            or data["source_verification"] not in {"github_api", "supplied_json_unverified"} \
            or not all(isinstance(data[key], str) for key in (
                "issue_url", "instance_id", "repo", "base_commit", "problem_statement",
                "issue_payload_sha256", "commit_payload_sha256")) \
            or type(data["issue_number"]) is not int \
            or not _COMMIT.fullmatch(data["base_commit"]) \
            or not _HASH.fullmatch(data["issue_payload_sha256"]) \
            or not _HASH.fullmatch(data["commit_payload_sha256"]):
        raise ValueError("issue snapshot has an invalid schema")
    repo, number, canonical = parse_github_issue_url(data["issue_url"])
    owner, name = repo.split("/", 1)
    if repo != data["repo"] or number != data["issue_number"] \
            or canonical != data["issue_url"] \
            or data["instance_id"] != f"{owner}__{name}-{number}" \
            or snapshot_path(root, data).resolve(strict=True) != path.resolve(strict=True) \
            or not data["problem_statement"].strip() \
            or len(data["problem_statement"].encode("utf-8")) > 40_000:
        raise ValueError("issue snapshot fields conflict")
    return PublicIssueContext(data["instance_id"], repo,
                              data["base_commit"], data["problem_statement"])
