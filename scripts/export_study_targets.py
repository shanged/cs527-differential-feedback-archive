"""Export frozen differential target tests as standalone Python files, offline."""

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
from differential_feedback.target_export import build_target_exports  # noqa: E402
from differential_feedback.review_provenance import validate_review_provenance  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--reviews", type=Path,
                        help="completed source-bound quality-review JSONL")
    parser.add_argument("--review-kind", choices=("ai", "human"),
                        help="required with --reviews to label export provenance")
    parser.add_argument("--provenance", type=Path,
                        help="required for reviewed v4 exports; binds kind to exact worksheet and review")
    parser.add_argument("--write", action="store_true",
                        help="write immutable standalone test and provenance files")
    args = parser.parse_args()
    if (args.reviews is None) != (args.review_kind is None):
        parser.error("--reviews and --review-kind must be supplied together")
    if args.provenance and args.reviews is None:
        parser.error("--provenance requires --reviews")
    try:
        base = collect_study(ROOT, args.manifest)
        comparison_dir = ROOT / "runs" / "comparison"
        output_dir = comparison_dir / base["study_id"]
        if output_dir.is_symlink() or not output_dir.is_dir() \
                or output_dir.resolve(strict=True).parent != comparison_dir.resolve(strict=True):
            raise ValueError("collected study output directory is missing or linked")
        if (output_dir / "summary.json").read_text(encoding="utf-8") != base["summary_json"]:
            raise ValueError("saved mechanical summary differs from audited study")
        collected = collect_study(ROOT, args.manifest, args.reviews) if args.reviews else base
        manifest_bytes = args.manifest.read_bytes()
        if sha256(manifest_bytes).hexdigest() != collected["manifest_sha256"]:
            raise ValueError("study manifest changed during export")
        manifest = json.loads(manifest_bytes)
        if manifest["validation_profile"] in {"v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} and args.reviews and not args.provenance:
            raise ValueError("reviewed v4 export requires review provenance")
        review_bytes = args.reviews.read_bytes() if args.reviews else None
        review_hash = sha256(review_bytes).hexdigest() if review_bytes is not None else None
        provenance_hash = None
        if args.provenance:
            if args.provenance.is_symlink() or args.provenance.stat().st_size > 10_000 \
                    or args.provenance.resolve(strict=True).parent != output_dir.resolve(strict=True):
                raise ValueError("review provenance is linked, oversized, or outside study output")
            provenance_bytes = args.provenance.read_bytes()
            provenance = validate_review_provenance(
                json.loads(provenance_bytes), collected["manifest_sha256"], review_bytes)
            if provenance["review_kind_declared"] != args.review_kind:
                raise ValueError("export review kind differs from bound provenance")
            worksheet_path = output_dir / (
                f"review-worksheet-{provenance['worksheet_sha256'][:16]}.md")
            if worksheet_path.is_symlink() or not worksheet_path.is_file() \
                    or worksheet_path.stat().st_size > 500_000:
                raise ValueError("archived review worksheet is missing, linked, or oversized")
            validate_review_provenance(provenance, collected["manifest_sha256"],
                                       review_bytes, worksheet_path.read_bytes())
            provenance_hash = sha256(provenance_bytes).hexdigest()
        review_rows = ([json.loads(line) for line in review_bytes.decode("utf-8").splitlines()
                        if line.strip()] if review_bytes is not None else None)
        files, decisions = build_target_exports(ROOT, manifest, collected,
                                                review_rows=review_rows,
                                                review_sha256=review_hash,
                                                review_kind=args.review_kind,
                                                review_provenance_sha256=provenance_hash)
        folder_name = (f"exports-{args.review_kind}-review-{review_hash[:16]}" if review_hash
                       else "exports-mechanical")
        export_dir = output_dir / folder_name
        if export_dir.is_symlink():
            raise ValueError("export directory may not be a symlink")
        if export_dir.exists() and not export_dir.is_dir():
            raise ValueError("export directory is not a directory")
        for name, content in files.items():
            path = export_dir / name
            if path.is_symlink() or (path.exists() and
                    (path.stat().st_size > 100_000
                     or path.read_bytes() != content.encode("utf-8"))):
                raise ValueError(f"existing export differs: {name}")
        if args.write:
            export_dir.mkdir(exist_ok=True)
            for name, content in files.items():
                path = export_dir / name
                if not path.exists():
                    with path.open("xb") as handle:
                        handle.write(content.encode("utf-8"))
                        handle.flush()
                        os.fsync(handle.fileno())
        print(json.dumps({"export_dir": str(export_dir), "written": args.write,
                          "decisions": decisions, "api_requests_sent": 0}, indent=2))
        return 0
    except (OSError, UnicodeError, ValueError, TypeError, KeyError,
            RuntimeError, json.JSONDecodeError) as exc:
        parser.error(f"cannot export study targets ({exc}); no API or Docker request was made")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
