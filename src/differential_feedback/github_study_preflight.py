"""Repeat bounded Docker smoke checks for a declared GitHub-verified cohort."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .approved_issues import load_approved_issue
from .swt_onboarding import prepare_swt_instance_onboarding


def smoke_github_source_cohort(root: Path, declaration: dict[str, Any]) -> list[dict[str, Any]]:
    """Check each exact approved image on buggy and official-patch revisions."""
    root = root.resolve(strict=True)
    reports = []
    for source in declaration["sources"]:
        issue_id = source["instance_id"]
        approved = load_approved_issue(root / "config" / "approved_issues.json", issue_id)
        checked = prepare_swt_instance_onboarding(
            root, issue_id, approved.image_id, source["issue_url"])
        if checked["base_commit"] != approved.base_commit \
                or checked["fixed_patch_sha256"] != approved.fixed_patch_sha256 \
                or checked["repo"] != approved.repo \
                or checked["image_id"] != approved.image_id:
            raise ValueError(f"Docker smoke binding differs for {issue_id}")
        report = {"instance_id": issue_id, "issue_url": source["issue_url"],
                  "image_id": approved.image_id,
                  "image_ready": checked["image_ready"],
                  "image_failure_reason": checked["image_failure_reason"],
                  "buggy_smoke_ready": checked["source_ready"],
                  "fixed_smoke_ready": checked["fixed_patch_ready"],
                  "ready": checked["ready_to_register"]}
        reports.append(report)
        if not report["ready"]:
            raise ValueError(f"Docker buggy/fixed smoke failed for {issue_id}: {report}")
    return reports
