"""Resolve a public GitHub report and buggy commit to one pytest SWT instance."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from differential_feedback.swt_issue_resolution import resolve_linked_swt_issue  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("issue_url", help="linked GitHub issue, not fixing PR")
    parser.add_argument("base_commit", help="exact buggy revision SHA-1")
    args = parser.parse_args()
    try:
        source = resolve_linked_swt_issue(ROOT, args.issue_url, args.base_commit)
        print(json.dumps({**source, "source_verified_online": True,
                          "paid_model_requests_sent": 0}, indent=2))
        return 0
    except (OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
        parser.error(f"linked SWT resolution stopped: {exc}; no model request was sent")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
