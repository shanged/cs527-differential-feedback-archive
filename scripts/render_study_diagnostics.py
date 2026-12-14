"""Write a source-bound per-issue diagnostic report without API or Docker calls."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from differential_feedback.study_collection import collect_study  # noqa: E402
from differential_feedback.study_diagnostics import render_study_diagnostics  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    try:
        collected = collect_study(ROOT, args.manifest)
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        report = render_study_diagnostics(ROOT, manifest, collected)
        if not args.write:
            sys.stdout.write(report)
            return 0
        directory = ROOT / "runs" / "comparison" / collected["study_id"]
        if directory.is_symlink() or not directory.is_dir() \
                or directory.resolve(strict=True).parent != \
                (ROOT / "runs" / "comparison").resolve(strict=True):
            raise ValueError("diagnostic output directory is missing or linked")
        output = directory / "report-diagnostics.md"
        if output.is_symlink() or output.exists() and (
                output.stat().st_size > 2_000_000
                or output.read_bytes() != report.encode("utf-8")):
            raise ValueError("existing diagnostic report differs")
        if not output.exists():
            with output.open("xb") as handle:
                handle.write(report.encode("utf-8"))
                handle.flush()
                os.fsync(handle.fileno())
        print(json.dumps({"report": str(output), "api_requests_sent": 0}, indent=2))
        return 0
    except (OSError, UnicodeError, ValueError, TypeError, KeyError,
            RuntimeError, json.JSONDecodeError) as exc:
        parser.error(f"diagnostic report stopped: {exc}; no API or Docker request was made")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
