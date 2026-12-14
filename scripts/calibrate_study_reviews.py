"""Prepare all-call blinded v7 review calibration or summarize completed judgments.

No model requests, containers or generation changes. Give a reviewer only the
packet directory and template, never the private index or completed reports.
"""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from differential_feedback.review_calibration import (build_study_calibration,
    summarize_calibration, write_calibration_outputs, _json_bytes)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "summarize"))
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--worksheet", type=Path, action="append", default=[],
                        help="completed independent worksheet; repeat for up to ten reviewers")
    parser.add_argument("--write", action="store_true", help="save immutable outputs; default previews only")
    args = parser.parse_args()
    if args.action == "prepare" and args.worksheet or args.action == "summarize" and not args.worksheet:
        parser.error("prepare takes no worksheet; summarize requires at least one --worksheet")
    try:
        study_id, materials = build_study_calibration(ROOT, args.manifest)
        parent = ROOT / "runs" / "comparison" / study_id
        if parent.is_symlink() or not parent.is_dir() or parent.resolve(strict=True) != parent:
            raise ValueError("calibration study directory is missing or linked")
        output_dir = parent / "review-calibration"
        # Archive the exact evidence set even when summarize is invoked before
        # prepare --write, so a completed report never relies on regeneration.
        outputs = {"private-index.json": _json_bytes(materials["index"]),
                   "worksheet-template.json": _json_bytes(materials["worksheet"])}
        outputs.update({"packets/" + name: body for name, body in materials["packets"].items()})
        report = None
        if args.action == "summarize":
            if len(args.worksheet) > 10:
                raise ValueError("at most ten calibration reviewers are supported")
            worksheets = []
            for path in args.worksheet:
                if path.is_symlink() or not path.is_file() or path.stat().st_size > 2_000_000:
                    raise ValueError("calibration worksheet is linked, missing or oversized")
                worksheets.append(path.read_bytes())
            report = summarize_calibration(materials, worksheets)
            encoded = _json_bytes(report)
            outputs[f"report-{sha256(encoded).hexdigest()}.json"] = encoded
            outputs.update({f"worksheet-{sha256(raw).hexdigest()}.json": raw for raw in worksheets})
        if args.write:
            write_calibration_outputs(output_dir, outputs)
        print(json.dumps({"study_id": study_id, "action": args.action, "written": args.write,
            "review_calls": materials["index"]["review_calls"],
            "output_directory": str(output_dir), "api_requests_sent": 0,
            "docker_requests_sent": 0, "report": report,
            "reviewer_handoff": "Share only packets/ and worksheet-template.json. Keep private-index.json and reports hidden until judgments are recorded."},
            ensure_ascii=False, indent=2))
        return 0
    except (OSError, UnicodeError, ValueError, TypeError, KeyError, RuntimeError) as exc:
        parser.error(f"calibration stopped: {exc}; no API or Docker request was made")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
