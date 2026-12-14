"""Retrospective, source-bound v6 screens; never rewrite study outcomes."""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path

from .semantic_checks import audit_oracle_semantics
from .study_collection import collect_study


def audit_study_oracles(root: Path, manifest_path: Path) -> dict:
    root = root.resolve(strict=True)
    collected = collect_study(root, manifest_path)
    raw = manifest_path.read_bytes()
    if sha256(raw).hexdigest() != collected["manifest_sha256"]:
        raise ValueError("manifest changed during oracle screening")
    manifest = json.loads(raw)
    analyzer_files = ("semantic_checks.py", "semantic_study_audit.py")
    hashes = {name: sha256((root / "src/differential_feedback" / name).read_bytes()).hexdigest()
              for name in analyzer_files}
    rows = []
    for issue in manifest["issues"]:
        for arm in ("baseline", "differential"):
            selected = issue[arm]
            run_bytes = (root / selected["run_artifact"]).read_bytes()
            if sha256(run_bytes).hexdigest() != selected["source_run_sha256"]:
                raise ValueError("selected run changed during oracle screening")
            run = json.loads(run_bytes)
            accepted = run["status"] == "accepted_on_buggy_revision"
            screen = (audit_oracle_semantics(run["attempts"][-1]["analysis"]["candidate"])
                      if accepted else None)
            rows.append({"instance_id": issue["instance_id"], "configuration": arm,
                         "source_run_sha256": selected["source_run_sha256"],
                         "accepted_in_original_study": accepted, "screen": screen})
    return {"version": 1, "study_id": manifest["study_id"],
            "original_validation_profile": manifest["validation_profile"],
            "manifest_sha256": collected["manifest_sha256"],
            "screen_policy": "v6_bounded_oracle_screen", "analyzer_sha256": hashes,
            "interpretation": "Retrospective static risks, not independent review or revised study outcomes. No semantic validity is established.",
            "api_requests_sent": 0, "docker_executions": 0, "issues": rows}
