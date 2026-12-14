"""Audit structural control risks across a source-bound study without API calls."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from differential_feedback.study_collection import collect_study  # noqa: E402
from differential_feedback.study_control_audit import audit_study_controls  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    try:
        collected = collect_study(ROOT, args.manifest)
        manifest_bytes = args.manifest.read_bytes()
        if sha256(manifest_bytes).hexdigest() != collected["manifest_sha256"]:
            raise ValueError("study manifest changed during the audit")
        manifest = json.loads(manifest_bytes)
        report = audit_study_controls(ROOT, manifest, collected["manifest_sha256"])
        runs_dir = ROOT / "runs"
        comparison_dir = runs_dir / "comparison"
        if runs_dir.is_symlink() or comparison_dir.is_symlink() \
                or comparison_dir.resolve(strict=True).parent != runs_dir.resolve(strict=True):
            raise ValueError("comparison directory is linked or outside the project")
        output = comparison_dir / collected["study_id"] / "control_audit.json"
        if output.parent.is_symlink() or (output.parent.exists() and
                output.parent.resolve(strict=True).parent !=
                comparison_dir.resolve(strict=True)):
            raise ValueError("comparison output directory is linked or outside the project")
        rendered = json.dumps(report, sort_keys=True, indent=2) + "\n"
        if output.is_symlink() or output.exists() and (
                output.stat().st_size > 1_000_000
                or output.read_bytes() != rendered.encode("utf-8")):
            raise ValueError("existing control audit differs; refusing to overwrite")
        if args.write and not output.exists():
            output.parent.mkdir(parents=True, exist_ok=True)
            with output.open("xb") as handle:
                handle.write(rendered.encode("utf-8"))
                handle.flush()
                os.fsync(handle.fileno())
        print(json.dumps({"study_id": report["study_id"],
                          "accepted_pairs": report["accepted_pairs"],
                          "flagged_pairs": report["flagged_pairs"],
                          "oracle_change_flags": report["oracle_change_flags"],
                          "flagged_instance_ids": [row["instance_id"] for row in report["issues"]
                                                   if row["requires_review"]],
                          "artifact": str(output) if args.write else None,
                          "api_requests_sent": 0}, indent=2))
        return 0
    except (OSError, UnicodeError, ValueError, TypeError, KeyError,
            RuntimeError, json.JSONDecodeError) as exc:
        parser.error(f"control audit stopped: {exc}; no API request was made")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
