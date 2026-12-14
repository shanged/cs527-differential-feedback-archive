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
    viability_mode: bool | None = None
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        required = {
            "instance_id", "configuration", "source_run_sha256", "reviewer",
            "target_issue_aligned", "control_applicable", "rationale",
        }
        viability_fields = {"issue_control_viability", "issue_control_viability_reason"}
        if not isinstance(row, dict) or set(row) not in (required,
                                                         required | viability_fields):
            raise ValueError(f"quality review line {number} has invalid fields")
        has_viability = "issue_control_viability" in row
        if viability_mode is None:
            viability_mode = has_viability
        elif viability_mode != has_viability:
            raise ValueError("quality review mixes issue viability schemas")
        if has_viability:
            verdict = row["issue_control_viability"]
            reason = row["issue_control_viability_reason"]
            if not isinstance(verdict, str) or verdict not in {"yes", "no", "unclear"}:
                raise ValueError("issue control viability must be yes, no, or unclear")
            if not isinstance(reason, str) or not 10 <= len(reason.strip()) <= 900:
                raise ValueError("issue control viability needs a specific reason")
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
            if type(row["target_issue_aligned"]) is not bool and row["target_issue_aligned"] != "unclear":
                raise ValueError("accepted target requires an explicit alignment judgment")
            if result.configuration == "differential" and type(row["control_applicable"]) is not bool \
                    and row["control_applicable"] != "unclear":
                raise ValueError("accepted pair requires an explicit control judgment")
            if result.configuration == "baseline" and row["control_applicable"] is not None:
                raise ValueError("baseline has no control to review")
        elif row["target_issue_aligned"] is not None or row["control_applicable"] is not None:
            raise ValueError("rejected generation cannot receive an accepted-test review")
        rows[key] = row
    if rows.keys() != expected.keys():
        raise ValueError("quality reviews must cover every declared issue in both arms")
    viability_by_issue = {}
    if viability_mode:
        for issue_id, _arm in expected:
            values = {(rows[(issue_id, arm)]["issue_control_viability"],
                       rows[(issue_id, arm)]["issue_control_viability_reason"])
                      for arm in ("baseline", "differential")}
            if len(values) != 1:
                raise ValueError("issue viability differs between matched arms")
            viability_by_issue[issue_id] = values.pop()
            if rows[(issue_id, "differential")]["control_applicable"] is True \
                    and viability_by_issue[issue_id][0] != "yes":
                raise ValueError("an applicable control requires issue viability yes")
    result = {
        arm: {
            "accepted_targets_reviewed": sum(r.generation_accepted for r in results if r.configuration == arm),
            "aligned_fail_pass_successes": sum(
                r.fail_pass_success and rows[(r.instance_id, arm)]["target_issue_aligned"] is True
                for r in results if r.configuration == arm
            ),
            "valid_pair_fail_pass_successes": (
                sum(r.fail_pass_success
                    and rows[(r.instance_id, arm)]["target_issue_aligned"] is True
                    and rows[(r.instance_id, arm)]["control_applicable"] is True
                    for r in results if r.configuration == arm)
                if arm == "differential" else None
            ),
            "misaligned_accepted_targets": sorted(
                r.instance_id for r in results if r.configuration == arm
                and r.generation_accepted and rows[(r.instance_id, arm)]["target_issue_aligned"] is False
            ),
            "inapplicable_controls": sorted(
                r.instance_id for r in results if arm == "differential"
                and r.configuration == arm and r.generation_accepted
                and rows[(r.instance_id, arm)]["control_applicable"] is False
            ),
        }
        for arm in ("baseline", "differential")
    }
    # Preserve exact historical binary summaries. Explicit uncertainty adds
    # separate lists rather than converting an abstention to yes or no.
    if any(row[field] == "unclear" for row in rows.values()
           for field in ("target_issue_aligned", "control_applicable")):
        result["quality_judgments_conclusive"] = False
        for arm in ("baseline", "differential"):
            for field, label in (("target_issue_aligned", "unclear_accepted_targets"),
                                 ("control_applicable", "unclear_controls")):
                result[arm][label] = sorted(issue for (issue, configuration), row in rows.items()
                                           if configuration == arm and row[field] == "unclear")
    if viability_mode:
        result["issue_control_viability"] = {
            verdict: sorted(issue_id for issue_id, value in viability_by_issue.items()
                            if value[0] == verdict)
            for verdict in ("yes", "no", "unclear")
        }
        result["issue_control_viability_reasons"] = {
            issue_id: value[1] for issue_id, value in sorted(viability_by_issue.items())
        }
    return result
