"""Import the completed v2 worksheet and collect a separate reviewed summary.

This uses only local files. It never calls a model or starts a container.
"""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from differential_feedback.review_import import (  # noqa: E402
    import_review_worksheet, write_review_outputs,
)
from differential_feedback.study_collection import collect_study  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review-kind", choices=("ai", "human"), required=True,
                        help="label the review provenance explicitly")
    parser.add_argument("--worksheet", type=Path,
                        default=ROOT / "docs" / "V2_QUALITY_REVIEW_HANDOFF.md",
                        help="completed target-first worksheet Markdown")
    parser.add_argument("--check", action="store_true",
                        help="validate the completed worksheet without writing files")
    args = parser.parse_args()
    manifest_path = ROOT / "config" / "studies" / "v2_four_issue.json"
    worksheet_path = args.worksheet
    if args.review_kind == "human" and worksheet_path.resolve() == \
            (ROOT / "docs" / "V2_QUALITY_REVIEW_HANDOFF.md").resolve():
        parser.error("human review requires a separate --worksheet file; the default contains AI judgments")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("study_id") != "v2_four_issue" or manifest.get("validation_profile") != "v2":
            raise ValueError("unexpected study manifest")
        # Audit frozen artifacts and the existing mechanical comparison first.
        base = collect_study(ROOT, manifest_path)
        output_dir = ROOT / "runs" / "comparison" / base["study_id"]
        if output_dir.is_symlink() or not output_dir.is_dir() \
                or output_dir.resolve(strict=True).parent != \
                (ROOT / "runs" / "comparison").resolve(strict=True):
            raise ValueError("collected study output directory is missing or linked")
        if (output_dir / "summary.json").read_text(encoding="utf-8") != base["summary_json"]:
            raise ValueError("saved mechanical summary differs from frozen study")
        rendered = import_review_worksheet(
            ROOT, manifest, worksheet_path.read_text(encoding="utf-8"))
        with TemporaryDirectory(dir=output_dir) as folder:
            temporary_review = Path(folder) / "review.jsonl"
            temporary_review.write_text(rendered, encoding="utf-8")
            reviewed = collect_study(ROOT, manifest_path, temporary_review)
        review_hash = sha256(rendered.encode("utf-8")).hexdigest()
        review_path = output_dir / f"{args.review_kind}_quality_review.jsonl"
        summary_path = output_dir / f"review-{review_hash[:16]}.json"
        outputs = ((review_path, rendered), (summary_path, reviewed["summary_json"]))
        write_review_outputs(outputs, write=not args.check)
        print(json.dumps({"validated": True, "written": not args.check,
                          "review_file": str(review_path),
                          "review_summary": str(summary_path),
                          "quality_review": reviewed["summary"]["quality_review"],
                          "api_requests_sent": 0}, indent=2))
        return 0
    except (OSError, UnicodeError, ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
        parser.error(f"review import failed ({exc}); no API or Docker request was made")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
