"""Explicit human quality judgments bound to exact run artifacts."""

from __future__ import annotations

import json
from pathlib import Path
import re

from .metrics import IssueResult


_HASH = re.compile(r"[0-9a-f]{64}\Z")


def _source_hashes(path: Path) -> dict[tuple[str, str], str]:
    hashes: dict[tuple[str, str], str] = {}
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        data = json.loads(line)
        if not isinstance(data, dict):
            raise ValueError(f"result line {number} is not an object")
        digest = data.get("source_run_sha256")
        if not isinstance(digest, str) or not _HASH.fullmatch(digest):
            raise ValueError(f"result line {number} lacks a source run hash")
        key = (data.get("instance_id"), data.get("configuration"))
        if key in hashes:
            raise ValueError("duplicate issue in review source results")
        hashes[key] = digest
    return hashes


def summarize_quality_reviews(path: Path, baseline_file: Path, differential_file: Path,
                              results: list[IssueResult]) -> dict:
    """Require a decision for every accepted run and match its exact source."""
    if path.stat().st_size > 500_000:
        raise ValueError("quality review file is too large")
    source_hashes = _source_hashes(baseline_file) | _source_hashes(differential_file)
    expected = {(result.instance_id, result.configuration): result for result in results}
    rows: dict[tuple[str, str], dict] = {}
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict) or set(row) != {
            "instance_id", "configuration", "source_run_sha256", "reviewer",
            "target_issue_aligned", "control_applicable", "rationale",
        }:
            raise ValueError(f"quality review line {number} has invalid fields")
        key = (row["instance_id"], row["configuration"])
        if key not in expected or key in rows:
            raise ValueError("quality review has an extra or duplicate issue/arm")
        if row["source_run_sha256"] != source_hashes.get(key):
            raise ValueError("quality review differs from the selected source run")
        if not isinstance(row["reviewer"], str) or not 1 <= len(row["reviewer"].strip()) <= 100 \
                or not isinstance(row["rationale"], str) \
                or not 10 <= len(row["rationale"].strip()) <= 2000:
            raise ValueError("quality review needs a named reviewer and specific rationale")
        result = expected[key]
        if result.generation_accepted:
            if type(row["target_issue_aligned"]) is not bool:
                raise ValueError("accepted target requires an explicit alignment judgment")
            if result.configuration == "differential" and type(row["control_applicable"]) is not bool:
                raise ValueError("accepted pair requires an explicit control judgment")
            if result.configuration == "baseline" and row["control_applicable"] is not None:
                raise ValueError("baseline has no control to review")
        elif row["target_issue_aligned"] is not None or row["control_applicable"] is not None:
            raise ValueError("rejected generation cannot receive an accepted-test review")
        rows[key] = row
    if rows.keys() != expected.keys():
        raise ValueError("quality reviews must cover every declared issue in both arms")
    return {
        arm: {
            "accepted_targets_reviewed": sum(r.generation_accepted for r in results if r.configuration == arm),
            "aligned_fail_pass_successes": sum(
                r.fail_pass_success and rows[(r.instance_id, arm)]["target_issue_aligned"]
                for r in results if r.configuration == arm
            ),
            "valid_pair_fail_pass_successes": (
                sum(r.fail_pass_success
                    and rows[(r.instance_id, arm)]["target_issue_aligned"]
                    and rows[(r.instance_id, arm)]["control_applicable"]
                    for r in results if r.configuration == arm)
                if arm == "differential" else None
            ),
            "misaligned_accepted_targets": sorted(
                r.instance_id for r in results if r.configuration == arm
                and r.generation_accepted and not rows[(r.instance_id, arm)]["target_issue_aligned"]
            ),
            "inapplicable_controls": sorted(
                r.instance_id for r in results if arm == "differential"
                and r.configuration == arm and r.generation_accepted
                and not rows[(r.instance_id, arm)]["control_applicable"]
            ),
        }
        for arm in ("baseline", "differential")
    }
