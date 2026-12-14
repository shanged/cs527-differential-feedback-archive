"""Extract final target files from an already audited study selection."""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re
from typing import Any

from .candidate import parse_candidate_object


_ISSUE = re.compile(r"[A-Za-z0-9_-]{1,120}\Z")


def build_target_exports(root: Path, manifest: dict[str, Any],
                         collected: dict[str, Any], *,
                         review_rows: list[dict[str, Any]] | None = None,
                         review_sha256: str | None = None,
                         review_kind: str | None = None,
                         review_provenance_sha256: str | None = None
                         ) -> tuple[dict[str, str], list[dict[str, str]]]:
    """Build standalone target and provenance files; caller audits first.

    Without a quality review, exports are labeled mechanical candidates. With
    a source-bound review, only issue-aligned, applicable pairs are exported.
    """
    if ((review_rows is None) != (review_sha256 is None)
            or (review_rows is None) != (review_kind is None)
            or review_kind not in {None, "ai", "human"}
            or review_provenance_sha256 is not None and (
                review_rows is None or not re.fullmatch(r"[0-9a-f]{64}",
                                                       review_provenance_sha256))):
        raise ValueError("review rows, hash, and kind must be supplied together")
    outcomes = {item["instance_id"]: item["differential"]
                for item in collected["summary"]["issue_outcomes"]}
    selected = manifest["issues"]
    if len(outcomes) != len(selected):
        raise ValueError("export issue coverage differs from audited study")
    reviews = {}
    if review_rows is not None:
        if manifest.get("validation_profile") in {"v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} and (
                review_provenance_sha256 is None or any(
                    row.get("issue_control_viability") not in {"yes", "no", "unclear"}
                    for row in review_rows)):
            raise ValueError("v4 reviewed export requires provenance and issue viability")
        reviews = {(row["instance_id"], row["configuration"]): row
                   for row in review_rows}
        if len(reviews) != len(review_rows) or len(reviews) != 2 * len(selected):
            raise ValueError("export review coverage differs from study")
    files: dict[str, str] = {}
    decisions: list[dict[str, str]] = []
    for item in selected:
        issue_id = item["instance_id"]
        if not isinstance(issue_id, str) or not _ISSUE.fullmatch(issue_id) \
                or issue_id not in outcomes:
            raise ValueError("invalid export issue ID")
        choice = item["differential"]
        if not outcomes[issue_id]["fail_pass_success"]:
            decisions.append({"instance_id": issue_id, "status": "not_fail_pass"})
            continue
        digest = choice["source_run_sha256"]
        if review_rows is not None:
            review = reviews.get((issue_id, "differential"))
            if review is None or review["source_run_sha256"] != digest:
                raise ValueError("export review differs from selected run")
            if (review["target_issue_aligned"] is not True or review["control_applicable"] is not True
                    or review.get("issue_control_viability", "yes") != "yes"):
                uncertain = (review["target_issue_aligned"] == "unclear" or review["control_applicable"] == "unclear"
                             or review.get("issue_control_viability") == "unclear")
                uncertain = uncertain and review["target_issue_aligned"] is not False \
                    and review["control_applicable"] is not False and review.get("issue_control_viability") != "no"
                decisions.append({"instance_id": issue_id,
                                  "status": "quality_review_unclear" if uncertain else "not_quality_approved"})
                continue
        run = json.loads((root / choice["run_artifact"]).read_text(encoding="utf-8"))
        result = json.loads((root / choice["result_artifact"]).read_text(encoding="utf-8"))
        if run.get("status") != "accepted_on_buggy_revision" \
                or result.get("fixed_outcome") != "passed" \
                or result.get("source_run_sha256") != digest:
            raise ValueError("export selection conflicts with audited outcome")
        candidate = parse_candidate_object(run["attempts"][-1]["analysis"]["candidate"])
        source = candidate.target_test
        source_hash = sha256(source.encode("utf-8")).hexdigest()
        if source_hash != result.get("frozen_target_sha256"):
            raise ValueError("export target differs from frozen fixed-check target")
        name = f"test_{issue_id.replace('-', '_')}.py"
        if name in files:
            raise ValueError("two issues have the same export filename")
        metadata = {
            "instance_id": issue_id,
            "study_id": collected["study_id"],
            "source_run_sha256": digest,
            "target_sha256": source_hash,
            "fixed_patch_sha256": result["fixed_patch_sha256"],
            "quality_status": ("reviewed_applicable" if review_rows is not None
                               else "mechanical_only_review_pending"),
            "quality_review_sha256": review_sha256,
        }
        if review_kind is not None:
            metadata["quality_review_kind"] = review_kind
        if review_provenance_sha256 is not None:
            metadata["quality_review_provenance_sha256"] = review_provenance_sha256
        # Preserve exact bytes: even appending a newline would change the
        # source hash that was checked on the fixed revision.
        files[name] = source
        files[name + ".json"] = json.dumps(metadata, sort_keys=True, indent=2) + "\n"
        decisions.append({"instance_id": issue_id, "status": "exported",
                          "target_sha256": source_hash})
    if review_rows is None:
        files["README.md"] = (
            "# Mechanical candidates only\n\n"
            "These exported tests passed the mechanical buggy/fixed check. "
            "They have not been approved for issue alignment or control applicability. "
            "Use a source-bound quality review before treating one as a validated reproduction.\n")
    return files, decisions
