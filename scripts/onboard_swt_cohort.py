"""Verify a repository cohort before saving any new SWT execution bindings."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from differential_feedback.swt_cohort_plan import load_swt_cohort_request  # noqa: E402
from scripts.onboard_linked_swt_issue import (  # noqa: E402
    commit_linked_onboarding, prepare_linked_onboarding,
)


def run_cohort(root: Path, request_path: Path, *, write: bool,
               prepare=None, commit=None) -> dict:
    """Run all source/Docker checks; do not write when any entry fails."""
    root = root.resolve(strict=True)
    request = load_swt_cohort_request(root, request_path)
    prepare = prepare or prepare_linked_onboarding
    commit = commit or commit_linked_onboarding
    packages = []
    rows = []
    for index, issue in enumerate(request["issues"]):
        row = {"index": index + 1, "issue_url": issue["issue_url"],
               "base_commit": issue["base_commit"]}
        try:
            package = prepare(root, issue["issue_url"], issue["base_commit"],
                              issue.get("image_id"))
            row.update(package["result"])
            if package["result"]["ready_to_register"]:
                packages.append((index, package))
            else:
                row["error"] = "source, image, or buggy/fixed smoke is not ready"
        except (OSError, UnicodeError, ValueError, TypeError, KeyError,
                RuntimeError) as exc:
            row["error"] = str(exc)
        rows.append(row)
    ids = [package["result"]["instance_id"] for _, package in packages]
    if len(set(ids)) != len(ids):
        raise ValueError("cohort resolves more than one entry to the same SWT instance")
    ready = len(packages) == len(request["issues"])
    commit_started = False
    if write and ready:
        for index, package in packages:
            commit_started = True
            try:
                rows[index].update(commit(root, package))
            except (OSError, UnicodeError, ValueError, TypeError, KeyError,
                    RuntimeError) as exc:
                rows[index]["error"] = str(exc)
                ready = False
                break
    return {"study_id": request["study_id"], "repo": "pytest-dev/pytest",
            "issues": rows, "all_ready": ready,
            "written": write and ready,
            "partial_write": commit_started and not ready,
            "paid_model_requests_sent": 0}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=Path,
                        help="config/cohorts/STUDY_ID.cohort.json")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    try:
        result = run_cohort(ROOT, args.request, write=args.write)
        print(json.dumps(result, indent=2))
        return 0 if result["all_ready"] else 1
    except (OSError, UnicodeError, ValueError, TypeError, KeyError,
            RuntimeError) as exc:
        parser.error(f"SWT cohort onboarding stopped: {exc}; no model request was sent")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
