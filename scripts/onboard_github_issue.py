"""Freeze a public GitHub issue and exact buggy commit for later runner review."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from differential_feedback.approved_issues import load_approved_issue  # noqa: E402
from differential_feedback.fixed_verification import verify_fixed_binding  # noqa: E402
from differential_feedback.github_intake import (  # noqa: E402
    build_issue_snapshot, snapshot_path, write_issue_snapshot,
)


def _local_json(path: Path) -> dict:
    if path.is_symlink() or path.stat().st_size > 200_000:
        raise ValueError("offline GitHub response is linked or oversized")
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("offline GitHub response must be a JSON object")
    return value


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("issue_url", help="https://github.com/OWNER/REPO/issues/NUMBER")
    parser.add_argument("base_commit", help="full buggy revision SHA-1")
    parser.add_argument("--write", action="store_true", help="save an immutable local intake snapshot")
    parser.add_argument("--offline-issue-json", type=Path)
    parser.add_argument("--offline-commit-json", type=Path)
    args = parser.parse_args()
    if (args.offline_issue_json is None) != (args.offline_commit_json is None):
        parser.error("provide both offline GitHub responses or neither")
    try:
        if args.offline_issue_json is None:
            snapshot = build_issue_snapshot(args.issue_url, args.base_commit)
        else:
            from differential_feedback.github_intake import parse_github_issue_url
            repo, number, _ = parse_github_issue_url(args.issue_url)
            responses = {
                f"https://api.github.com/repos/{repo}/issues/{number}":
                    _local_json(args.offline_issue_json),
                f"https://api.github.com/repos/{repo}/commits/{args.base_commit}":
                    _local_json(args.offline_commit_json),
            }
            snapshot = build_issue_snapshot(args.issue_url, args.base_commit,
                                            fetch=lambda url: responses[url],
                                            source_verification="supplied_json_unverified")
        path = (write_issue_snapshot(ROOT, snapshot) if args.write
                else snapshot_path(ROOT, snapshot))
        runner_binding = fixed_binding = False
        try:
            approved = load_approved_issue(ROOT / "config/approved_issues.json",
                                           snapshot["instance_id"])
            runner_binding = (approved.repo == snapshot["repo"] and
                              approved.base_commit == snapshot["base_commit"])
            if runner_binding:
                verify_fixed_binding(approved)
                fixed_binding = True
        except (OSError, ValueError):
            pass
        print(json.dumps({
            "issue_url": snapshot["issue_url"],
            "instance_id": snapshot["instance_id"],
            "base_commit": snapshot["base_commit"],
            "source_verification": snapshot["source_verification"],
            "source_verified_online": snapshot["source_verification"] == "github_api",
            "snapshot": str(path) if args.write else None,
            "intake_ready": True,
            "runner_binding_matches": runner_binding,
            "fixed_binding_matches": fixed_binding,
            "ready_for_live_generation": False,
            "next_step": ("Run verify-issue with the pinned image before generation."
                          if runner_binding and fixed_binding else
                          "Review and pin a compatible execution image and fixed revision binding."),
            "paid_api_requests_sent": 0,
        }, indent=2))
        return 0
    except (OSError, UnicodeError, ValueError, TypeError, KeyError,
            json.JSONDecodeError) as exc:
        parser.error(f"issue intake stopped: {exc}; no model request was sent")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
