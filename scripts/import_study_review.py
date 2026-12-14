"""Validate and import a completed study worksheet, then render reviewed outputs."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from differential_feedback.review_import import (  # noqa: E402
    import_review_worksheet, write_review_outputs,
)
from differential_feedback.study_collection import collect_study  # noqa: E402
from differential_feedback.review_provenance import build_review_provenance  # noqa: E402


def _offline_command(argv: list[str]) -> None:
    environment = os.environ.copy()
    environment.pop("OPENAI_API_KEY", None)
    environment["PYTHONPATH"] = str(ROOT / "src")
    result = subprocess.run([sys.executable, *argv], cwd=ROOT,
                            env=environment, check=False)
    if result.returncode:
        raise RuntimeError(f"offline output command failed (exit {result.returncode})")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("worksheet", type=Path)
    parser.add_argument("--review-kind", choices=("ai", "human"), required=True)
    parser.add_argument("--check", action="store_true",
                        help="validate without writing review, report, or exports")
    args = parser.parse_args()
    if args.review_kind == "human" and args.worksheet.resolve() == \
            (ROOT / "docs" / "V2_QUALITY_REVIEW_HANDOFF.md").resolve():
        parser.error("the saved v2 worksheet contains AI judgments; use a separate human worksheet")
    try:
        base = collect_study(ROOT, args.manifest)
        output_dir = ROOT / "runs" / "comparison" / base["study_id"]
        if output_dir.is_symlink() or not output_dir.is_dir() or \
                output_dir.resolve(strict=True).parent != \
                (ROOT / "runs" / "comparison").resolve(strict=True) or \
                (output_dir / "summary.json").read_text(encoding="utf-8") != base["summary_json"]:
            raise ValueError("saved mechanical summary differs from audited study")
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        worksheet_bytes = args.worksheet.read_bytes()
        rendered = import_review_worksheet(
            ROOT, manifest, worksheet_bytes.decode("utf-8"),
            manifest_sha256=base["manifest_sha256"])
        with TemporaryDirectory(dir=output_dir) as folder:
            temporary = Path(folder) / "review.jsonl"
            temporary.write_bytes(rendered.encode("utf-8"))
            reviewed = collect_study(ROOT, args.manifest, temporary)
        review_hash = sha256(rendered.encode("utf-8")).hexdigest()
        review_path = output_dir / f"{args.review_kind}-quality-review-{review_hash[:16]}.jsonl"
        summary_path = output_dir / f"review-{review_hash[:16]}.json"
        provenance = (build_review_provenance(base["manifest_sha256"], worksheet_bytes,
                                              rendered.encode("utf-8"), args.review_kind)
                      if manifest["validation_profile"] in {"v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} else None)
        provenance_path = (output_dir / f"{args.review_kind}-review-provenance-"
                           f"{review_hash[:16]}.json" if provenance else None)
        outputs = [(review_path, rendered), (summary_path, reviewed["summary_json"])]
        if provenance_path is not None:
            worksheet_hash = provenance["worksheet_sha256"]
            worksheet_path = output_dir / f"review-worksheet-{worksheet_hash[:16]}.md"
            outputs.append((worksheet_path, worksheet_bytes.decode("utf-8")))
            outputs.append((provenance_path, json.dumps(provenance, sort_keys=True, indent=2) + "\n"))
        write_review_outputs(tuple(outputs),
                             write=not args.check)
        if not args.check:
            _offline_command(["scripts/render_study_report.py", str(args.manifest),
                              "--reviews", str(review_path),
                              *(["--provenance", str(provenance_path)] if provenance_path else []),
                              "--write"])
            _offline_command(["scripts/export_study_targets.py", str(args.manifest),
                              "--reviews", str(review_path),
                              "--review-kind", args.review_kind,
                              *(["--provenance", str(provenance_path)] if provenance_path else []),
                              "--write"])
        print(json.dumps({"study_id": base["study_id"], "validated": True,
                          "written": not args.check, "review_file": str(review_path),
                          "review_summary": str(summary_path),
                          "review_provenance": str(provenance_path) if provenance_path else None,
                          "archived_worksheet": str(worksheet_path) if provenance_path else None,
                          "api_requests_sent": 0}, indent=2))
        return 0
    except (OSError, UnicodeError, ValueError, TypeError, KeyError,
            RuntimeError, json.JSONDecodeError) as exc:
        parser.error(f"cannot import study review ({exc}); no API or Docker request was made")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
