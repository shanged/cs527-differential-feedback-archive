"""Check v5 outer pytest phase evidence with trusted fixed fixtures, no model calls."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from differential_feedback.approved_issues import load_approved_issue  # noqa: E402
from differential_feedback.container_executor import run_member_in_container  # noqa: E402
from differential_feedback.container_plan import ContainerPlan  # noqa: E402
from differential_feedback.models import Outcome  # noqa: E402
from differential_feedback.runtime_diagnosis import candidate_error_diagnosis  # noqa: E402


CASES = (
    ("setup", "def test_setup(diff_feedback_deliberately_missing_fixture):\n    assert True\n",
     Outcome.ERROR, "setup"),
    ("collection", "import diff_feedback_deliberately_missing_module\n\ndef test_import():\n    assert True\n",
     Outcome.ERROR, "collection"),
    ("pass", "def test_pass():\n    assert True\n", Outcome.PASSED, "unknown"),
    ("assertion", "def test_assertion():\n    assert 1 == 2\n", Outcome.FAILED, "unknown"),
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", help="execute only the four bundled trusted fixtures")
    parser.add_argument("--instance-id", default="pytest-dev__pytest-7432",
                        help="approved local image/source binding to smoke-check")
    args = parser.parse_args()
    try:
        approved = load_approved_issue(ROOT / "config/approved_issues.json", args.instance_id)
        report = {"instance_id": approved.instance_id, "image_id": approved.image_id,
                  "api_requests_sent": 0, "image_pull_or_build": False,
                  "synthetic_harness_check_only": True, "executed": args.run,
                  "cases": [case[0] for case in CASES]}
        if not args.run:
            print(json.dumps(report, indent=2))
            return 0
        results = []
        for label, source, outcome, phase in CASES:
            observed = run_member_in_container(ContainerPlan(approved.image_id), source,
                                                approved.base_commit, "target", evidence_profile="v5")
            repairable = candidate_error_diagnosis(observed) is not None
            ok = (observed.outcome is outcome and observed.error_phase == phase
                  and repairable == (phase in {"setup", "collection"}))
            results.append({"case": label, "outcome": observed.outcome.value,
                            "exit_code": observed.exit_code, "error_phase": observed.error_phase,
                            "repairable": repairable, "ok": ok,
                            **({"diagnostic": observed.stderr[-1000:]} if not ok else {})})
        report["results"] = results
        report["ok"] = all(row["ok"] for row in results)
        print(json.dumps(report, indent=2))
        return 0 if report["ok"] else 1
    except (OSError, RuntimeError, ValueError, TypeError) as exc:
        parser.error(f"trusted v5 smoke stopped: {exc}; no model request was made")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
