"""Exercise the single-target buggy/revision/fixed path without an API call.

Replies are scripted from one previously saved pair. This validates wiring and
Docker behavior only; it is not a new model result or an experimental baseline.
Preview is the default. --run starts five disposable local containers.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from differential_feedback.approved_issues import load_approved_issue
from differential_feedback.baseline import run_baseline_with_callbacks
from differential_feedback.budget import BudgetLimits
from differential_feedback.candidate import parse_target_candidate_object, validate_target_candidate
from differential_feedback.container_executor import run_fixed_target_in_container, run_member_in_container
from differential_feedback.container_plan import ContainerPlan, inspect_local_image
from differential_feedback.dataset import load_public_issue_context
from differential_feedback.fixed_verification import (
    freeze_accepted_target, load_fixed_patch, read_frozen_digest, verify_fixed_binding,
)
from differential_feedback.models import Outcome
from differential_feedback.openai_generation import (
    FIRST_RUN_INPUT_USD_PER_MILLION, FIRST_RUN_MODEL,
    FIRST_RUN_OUTPUT_USD_PER_MILLION, OneShotConfig,
)
from differential_feedback.spend_ledger import SpendLedger


ROOT = Path(__file__).resolve().parents[1]
ISSUE_ID = "pytest-dev__pytest-7432"
RUN_NAME = "pytest-dev__pytest-7432-run-20261021T015330Z-cdc6b31a.json"


def _scripted_response(source: str, number: int) -> dict:
    candidate = {"target_test": source,
                 "expected_buggy_behavior": "scripted local pipeline check"}
    return {
        "id": f"resp_synthetic_baseline_smoke_{number}",
        "model": FIRST_RUN_MODEL,
        "status": "completed",
        "service_tier": "default",
        "usage": {"input_tokens": 100, "output_tokens": 200},
        "output": [{"type": "message", "content": [
            {"type": "output_text", "text": json.dumps(candidate)},
        ]}],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true",
                        help="run five disposable local containers; no API or image pull")
    args = parser.parse_args()
    generation = ROOT / "runs" / "generation"
    run_path = generation / RUN_NAME
    approved = load_approved_issue(ROOT / "config" / "approved_issues.json", ISSUE_ID)
    frozen = freeze_accepted_target(
        run_path.read_bytes(), SpendLedger(generation / "ledger.jsonl"),
        expected_issue_id=approved.instance_id,
        expected_base_commit=approved.base_commit,
        expected_image_id=approved.image_id,
        frozen_sha256=read_frozen_digest(run_path),
    )
    pair = json.loads(run_path.read_text(encoding="utf-8"))["attempts"][-1]["analysis"]["candidate"]
    passing_source, failing_source = pair["control_test"], frozen.target_source
    for source in (passing_source, failing_source):
        candidate = parse_target_candidate_object({
            "target_test": source, "expected_buggy_behavior": "scripted local pipeline check",
        })
        if not validate_target_candidate(candidate).valid:
            raise RuntimeError("scripted smoke source fails current static validation")
    preview = {
        "instance_id": ISSUE_ID,
        "source_run_sha256": frozen.source_run_sha256,
        "scripted_replies": 4,
        "expected_buggy_executions": 4,
        "expected_fixed_executions": 1,
        "provider_requests_sent": 0,
        "image_pull_or_build": False,
        "will_execute": args.run,
        "synthetic_smoke_only": True,
    }
    if not args.run:
        print(json.dumps(preview, indent=2))
        return 0
    if inspect_local_image(approved.image_id).get("ok") is not True:
        parser.error("pinned local Linux image is unavailable; no API request was made")
    metadata = (ROOT.parent / "research" / "issue2test" / "issue_to_test_generation"
                / "results" / "swt_lite_instances.json")
    issue = load_public_issue_context(metadata, ISSUE_ID)
    if (issue.repo, issue.base_commit) != (approved.repo, approved.base_commit):
        parser.error("public issue differs from the approved image binding")
    initial = (ROOT / "prompts" / "target_generation_issue_only_v1.txt").read_text(encoding="utf-8")
    revision = (ROOT / "prompts" / "target_revision_issue_only_v1.txt").read_text(encoding="utf-8")
    schema = json.loads((ROOT / "schemas" / "target_candidate.schema.json").read_text(encoding="utf-8"))
    config = OneShotConfig(FIRST_RUN_MODEL, 60_000, 4_000, 0.025,
                           FIRST_RUN_INPUT_USD_PER_MILLION, FIRST_RUN_OUTPUT_USD_PER_MILLION)
    calls = 0

    def scripted_send(_payload: dict) -> dict:
        nonlocal calls
        calls += 1
        return _scripted_response(passing_source if calls < 4 else failing_source, calls)

    plan = ContainerPlan(approved.image_id)
    run = run_baseline_with_callbacks(
        issue, initial, revision, schema, config,
        BudgetLimits(4, 60_000, 16_000, 0.05),
        send_request=scripted_send,
        execute_target=lambda source, number: run_member_in_container(
            plan, source, approved.base_commit, "target",
        ),
    )
    outcomes = [attempt.execution.outcome.value if attempt.execution else None
                for attempt in run.attempts]
    if run.status != "accepted_on_buggy_revision" or outcomes != ["passed"] * 3 + ["failed"]:
        print(json.dumps(preview | {"status": run.status, "buggy_outcomes": outcomes}, indent=2))
        return 1
    # The official fix is read only after all scripted generation/revision has ended.
    patch_hash = verify_fixed_binding(approved)
    patch = load_fixed_patch(metadata, approved)
    observed = run_fixed_target_in_container(plan, failing_source, approved.base_commit,
                                             patch, patch_hash)
    result = preview | {
        "status": run.status,
        "buggy_outcomes": outcomes,
        "fixed_outcome": observed.outcome.value,
        "fixed_exit_code": observed.exit_code,
        "provider_requests_sent": 0,
    }
    print(json.dumps(result, indent=2))
    return 0 if observed.outcome is Outcome.PASSED and observed.exit_code == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
