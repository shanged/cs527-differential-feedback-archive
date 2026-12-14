"""Verify and freeze the linked GitHub issue report for an approved SWT instance."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from differential_feedback.swt_github_source import (  # noqa: E402
    binding_path, build_swt_github_binding, load_swt_github_binding,
    write_swt_github_binding,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("instance_id", help="SWT instance ID, usually a fixing PR number")
    parser.add_argument("issue_url", help="linked public GitHub issue, not the fixing PR")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    try:
        binding = build_swt_github_binding(ROOT, args.instance_id, args.issue_url)
        path = (write_swt_github_binding(ROOT, binding) if args.write else
                binding_path(ROOT, args.instance_id, binding["base_commit"]))
        if args.write:
            load_swt_github_binding(ROOT, path, args.instance_id)
        print(json.dumps({"instance_id": args.instance_id,
                          "issue_url": binding["issue_url"],
                          "problem_statement_sha256": binding["problem_statement_sha256"],
                          "binding_sha256": sha256(path.read_bytes()).hexdigest() if args.write else None,
                          "binding": str(path) if args.write else None,
                          "written": args.write, "paid_api_requests_sent": 0}, indent=2))
        return 0
    except (OSError, UnicodeError, ValueError, TypeError, KeyError,
            RuntimeError, json.JSONDecodeError) as exc:
        parser.error(f"SWT GitHub source binding stopped: {exc}; no model request was made")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
