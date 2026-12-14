"""Check v6 diagnostic preconditions with fixed trusted fixtures, no model calls."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from differential_feedback.approved_issues import load_approved_issue  # noqa: E402
from differential_feedback.candidate import PairCandidate  # noqa: E402
from differential_feedback.container_executor import run_pair_in_container  # noqa: E402
from differential_feedback.container_plan import ContainerPlan  # noqa: E402
from differential_feedback.models import Decision  # noqa: E402
from differential_feedback.quality_policy import validate_pair_v6  # noqa: E402
from differential_feedback.runtime_diagnosis import evaluate_pair_v5  # noqa: E402


def source(inner: str, *, guarded: bool) -> str:
    precondition = "    assert result.returncode == 1\n" if guarded else ""
    inner_source = "def test_inner():\n    assert " + inner + "\n"
    return ("import subprocess\nimport sys\n"
            "def test_outer(tmp_path):\n    path = tmp_path / 'test_inner.py'\n"
            f"    path.write_text({inner_source!r})\n"
            "    result = subprocess.run([sys.executable, '-m', 'pytest', '-q', str(path)],\n"
            "                            capture_output=True, text=True)\n" + precondition +
            "    output = result.stdout + result.stderr\n"
            "    assert 'assert 1 == 2' not in output\n")


def candidate(control: str, *, guarded: bool = True) -> PairCandidate:
    return PairCandidate(source("1 == 2", guarded=guarded), source(control, guarded=guarded),
                         "Only the inner operands change in these synthetic fixtures.",
                         "target fails", "control is evaluated with the same diagnostic precondition")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", help="run only fixed trusted fixtures in isolated containers")
    parser.add_argument("--instance-id", default="pytest-dev__pytest-7432")
    args = parser.parse_args()
    try:
        approved = load_approved_issue(ROOT / "config/approved_issues.json", args.instance_id)
        weak = validate_pair_v6(candidate("1 == 1", guarded=False))
        cases = [("vacuous_inner_pass", candidate("1 == 1"), False),
                 ("both_diagnostics_exercised", candidate("2 == 3"), True)]
        if weak.valid or any(not validate_pair_v6(pair).valid for _, pair, _ in cases):
            raise ValueError("trusted fixture validation did not match the v6 contract")
        report = {"api_requests_sent": 0, "image_pull_or_build": False,
                  "synthetic_harness_check_only": True, "executed": args.run,
                  "weak_pair_rejected_before_execution": True,
                  "instance_id": approved.instance_id, "image_id": approved.image_id}
        if args.run:
            rows = []
            for index, (label, pair, accepted) in enumerate(cases, 1):
                observed = run_pair_in_container(ContainerPlan(approved.image_id), pair,
                    approved.instance_id, index, approved.base_commit, evidence_profile="v5")
                decision = evaluate_pair_v5(observed)
                inner = [[event["returncode"] for event in member.nested_pytest_runs]
                         for member in (observed.target, observed.control)]
                ok = ((decision.decision is Decision.ACCEPT_PAIR) == accepted and
                      inner == [[1], [1 if accepted else 0]])
                rows.append({"case": label, "target": observed.target.outcome.value,
                             "control": observed.control.outcome.value, "nested_exit_codes": inner,
                             "decision": decision.decision.value, "ok": ok})
            report["results"] = rows
            report["ok"] = all(row["ok"] for row in rows)
        print(json.dumps(report, indent=2))
        return 0 if report.get("ok", True) else 1
    except (OSError, RuntimeError, ValueError, TypeError) as exc:
        parser.error(f"trusted v6 smoke stopped: {exc}; no model request was made")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
