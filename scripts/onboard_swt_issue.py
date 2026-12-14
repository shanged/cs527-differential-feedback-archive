"""Add a verified pytest SWT-Bench issue/image/fix binding to the live registry."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from differential_feedback.swt_onboarding import (  # noqa: E402
    prepare_swt_onboarding, register_swt_issue,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("issue_url", help="GitHub issue URL present in local SWT-Bench Lite metadata")
    parser.add_argument("image_id", help="complete local sha256: Docker image ID")
    parser.add_argument("--write", action="store_true", help="register only after pinned-image, buggy, and fixed-patch smoke checks")
    args = parser.parse_args()
    try:
        report = prepare_swt_onboarding(ROOT, args.issue_url, args.image_id)
        if args.write:
            if not report["ready_to_register"]:
                raise ValueError("pinned image/buggy/fixed preflight failed; registry was not changed")
            register_swt_issue(ROOT, report)
        print(json.dumps({**report, "registered": args.write}, indent=2))
        return 0 if report["ready_to_register"] else 1
    except (OSError, UnicodeError, ValueError, TypeError, KeyError,
            RuntimeError, json.JSONDecodeError) as exc:
        parser.error(f"SWT issue onboarding stopped: {exc}; no model request was sent")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
