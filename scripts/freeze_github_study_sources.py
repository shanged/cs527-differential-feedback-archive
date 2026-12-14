"""Freeze verified linked GitHub reports before any v4 generation arm."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from differential_feedback.github_source_cohort import (  # noqa: E402
    build_github_source_cohort, source_manifest_path, validate_github_source_cohort,
    write_github_source_cohort,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    try:
        if args.write:
            path = write_github_source_cohort(ROOT, args.plan)
            declaration = validate_github_source_cohort(ROOT, args.plan)
        else:
            name = args.plan.name.removesuffix(".plan.json")
            candidate = source_manifest_path(ROOT, name)
            if candidate.exists() or candidate.is_symlink():
                declaration = validate_github_source_cohort(ROOT, args.plan)
                path = candidate
            else:
                declaration = build_github_source_cohort(ROOT, args.plan)
                path = None
        print(json.dumps({"study_id": declaration["study_id"],
                          "issue_urls": [row["issue_url"] for row in declaration["sources"]],
                          "declaration": str(path) if path else None,
                          "written": args.write, "api_requests_sent": 0}, indent=2))
        return 0
    except (OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
        parser.error(f"GitHub source freeze stopped: {exc}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
