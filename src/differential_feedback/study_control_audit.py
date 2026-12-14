"""Source-bound structural review flags for every accepted study pair."""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
from typing import Any

from .candidate_audit import audit_candidate


def audit_study_controls(root: Path, manifest: dict[str, Any],
                         manifest_sha256: str) -> dict[str, Any]:
    """Summarize advisory flags after the caller has audited the manifest."""
    if not isinstance(manifest, dict) or not isinstance(manifest.get("issues"), list) \
            or not isinstance(manifest_sha256, str) or len(manifest_sha256) != 64:
        raise ValueError("invalid audited study input")
    rows: list[dict[str, Any]] = []
    for issue in manifest["issues"]:
        selection = issue["differential"]
        relative = selection["run_artifact"]
        if not isinstance(relative, str) or not relative.startswith("runs/generation/") \
                or relative.count("/") != 2 or "\\" in relative:
            raise ValueError("invalid differential run path")
        path = root / relative
        if path.is_symlink() or path.stat().st_size > 1_000_000:
            raise ValueError("differential run is linked or oversized")
        run_bytes = path.read_bytes()
        digest = sha256(run_bytes).hexdigest()
        if digest != selection["source_run_sha256"]:
            raise ValueError("differential run differs from audited manifest")
        run = json.loads(run_bytes)
        if run.get("instance_id") != issue["instance_id"]:
            raise ValueError("differential run issue differs from manifest")
        accepted = run.get("status") == "accepted_on_buggy_revision"
        findings = []
        if accepted:
            candidate = run["attempts"][-1]["analysis"]["candidate"]
            findings = audit_candidate(candidate)["findings"]
            if manifest.get("validation_profile") in {"v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
                from .semantic_checks import audit_oracle_semantics, input_only_oracle_delta
                if input_only_oracle_delta(candidate["target_test"], candidate["control_test"]):
                    findings = [item for item in findings if item["code"] != "oracle_structure_differs"]
                findings += audit_oracle_semantics(candidate)["findings"]
        rows.append({"instance_id": issue["instance_id"],
                     "source_run_sha256": digest,
                     "accepted": accepted,
                     "requires_review": bool(findings),
                     "findings": findings})
    return {"study_id": manifest["study_id"],
            "manifest_sha256": manifest_sha256,
            "accepted_pairs": sum(row["accepted"] for row in rows),
            "flagged_pairs": sum(row["requires_review"] for row in rows),
            "oracle_change_flags": sum(any(finding["code"] in {
                "oracle_structure_differs", "source_dependent_oracle_changed",
                "oracle_expected_literal_changed", "oracle_resolved_expectation_changed",
                "oracle_resolved_exception_changed"}
                for finding in row["findings"]) for row in rows),
            "issues": rows,
            "interpretation": "Static flags are advisory; human review determines issue alignment and control applicability."}
