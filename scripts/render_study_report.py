"""Audit and render a study report offline; optionally save it idempotently."""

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
from differential_feedback.study_report import render_study_report  # noqa: E402
from differential_feedback.review_provenance import validate_review_provenance  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--reviews", type=Path,
                        help="completed, source-bound quality-review JSONL")
    parser.add_argument("--provenance", type=Path,
                        help="hash-bound declared reviewer kind and worksheet provenance")
    parser.add_argument("--write", action="store_true",
                        help="save under the study comparison directory")
    args = parser.parse_args()
    if args.provenance and not args.reviews:
        parser.error("--provenance requires --reviews")
    try:
        base = collect_study(ROOT, args.manifest)
        output_dir = ROOT / "runs" / "comparison" / base["study_id"]
        if output_dir.is_symlink() or not output_dir.is_dir() \
                or output_dir.resolve(strict=True).parent != \
                (ROOT / "runs" / "comparison").resolve(strict=True):
            raise ValueError("collected study output directory is missing or linked")
        if (output_dir / "summary.json").read_text(encoding="utf-8") != base["summary_json"]:
            raise ValueError("saved mechanical summary differs from audited study")
        collected = (collect_study(ROOT, args.manifest, args.reviews)
                     if args.reviews else base)
        review_hash = sha256(args.reviews.read_bytes()).hexdigest() if args.reviews else None
        provenance = None
        if args.provenance:
            if args.provenance.is_symlink() or args.provenance.stat().st_size > 10_000 \
                    or args.provenance.resolve(strict=True).parent != output_dir.resolve(strict=True):
                raise ValueError("review provenance file is linked, oversized, or outside study output")
            provenance = validate_review_provenance(
                json.loads(args.provenance.read_text(encoding="utf-8")),
                base["manifest_sha256"], args.reviews.read_bytes())
            worksheet_path = output_dir / (
                f"review-worksheet-{provenance['worksheet_sha256'][:16]}.md")
            if worksheet_path.is_symlink() or not worksheet_path.is_file() \
                    or worksheet_path.stat().st_size > 500_000:
                raise ValueError("archived review worksheet is missing, linked, or oversized")
            validate_review_provenance(provenance, base["manifest_sha256"],
                                       args.reviews.read_bytes(), worksheet_path.read_bytes())
        report = render_study_report(collected, review_sha256=review_hash,
                                     review_provenance=provenance)
        if not args.write:
            sys.stdout.write(report)
            return 0
        name = (f"report-review-{review_hash[:16]}.md" if review_hash
                else "report-mechanical.md")
        target = output_dir / name
        if target.is_symlink():
            raise ValueError("report path may not be a symlink")
        if target.exists():
            if target.stat().st_size > 2_000_000 \
                    or target.read_text(encoding="utf-8") != report:
                raise ValueError("existing report differs from audited study")
        else:
            with target.open("x", encoding="utf-8") as handle:
                handle.write(report)
                handle.flush()
                os.fsync(handle.fileno())
        print(json.dumps({"report": str(target), "study_id": collected["study_id"],
                          "quality_review_included": review_hash is not None,
                          "api_requests_sent": 0}, indent=2))
        return 0
    except (OSError, UnicodeError, ValueError, TypeError, KeyError,
            RuntimeError, json.JSONDecodeError) as exc:
        parser.error(f"cannot render study report ({exc}); no API or Docker request was made")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
