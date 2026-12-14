"""Preview or declare a multi-issue v4 plan from verified linked issue URLs."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from differential_feedback.swt_cohort_plan import (  # noqa: E402
    build_swt_cohort_plan, write_swt_cohort_plan,
)
from differential_feedback.spend_ledger import SpendLedger  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=Path,
                        help="config/cohorts/STUDY_ID.cohort.json")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    try:
        plan = build_swt_cohort_plan(ROOT, args.request)
        ledger = SpendLedger(ROOT / "runs" / "generation" / "ledger.jsonl")
        state = ledger.state()
        worst_calls = len(plan["instance_ids"]) * 2 * 4
        worst_usd = len(plan["instance_ids"]) * 2 * 0.05
        path = write_swt_cohort_plan(ROOT, args.request) if args.write else None
        print(json.dumps({"study_id": plan["study_id"],
                          "instance_ids": plan["instance_ids"],
                          "plan": str(path) if path else None,
                          "written": args.write,
                          "local_budget_preview": {
                              "worst_case_calls": worst_calls,
                              "worst_case_usd": round(worst_usd, 2),
                              "remaining_calls": ledger.max_calls - state.calls,
                              "remaining_usd": round(ledger.max_cost_usd - state.cost_usd, 8),
                              "pending_request": state.pending_id is not None,
                              "can_cover_worst_case": (
                                  state.pending_id is None
                                  and ledger.max_calls - state.calls >= worst_calls
                                  and ledger.max_cost_usd - state.cost_usd >= worst_usd)},
                          "next_step": "Freeze study inputs, then GitHub sources before generation.",
                          "paid_model_requests_sent": 0}, indent=2))
        return 0
    except (OSError, UnicodeError, ValueError, TypeError, KeyError, RuntimeError) as exc:
        parser.error(f"SWT cohort declaration stopped: {exc}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
