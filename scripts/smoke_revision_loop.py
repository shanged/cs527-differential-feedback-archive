"""No-API four-attempt orchestration smoke test on the pinned buggy issue.

Model replies are scripted, not generated. This verifies the actual Docker
execution and feedback loop up to the third revision; it is not research
evidence of model quality. Preview is the default; --run starts containers.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from differential_feedback.budget import BudgetLimits
from differential_feedback.candidate import parse_candidate_object, validate_candidate
from differential_feedback.cli import PILOT_IMAGE_ID, PILOT_INSTANCE_ID
from differential_feedback.container_executor import run_pair_in_container
from differential_feedback.container_plan import ContainerPlan, inspect_local_image
from differential_feedback.dataset import load_public_issue_context
from differential_feedback.fixed_verification import freeze_accepted_target
from differential_feedback.openai_generation import (
    FIRST_RUN_INPUT_USD_PER_MILLION, FIRST_RUN_MODEL,
    FIRST_RUN_OUTPUT_USD_PER_MILLION, OneShotConfig,
)
from differential_feedback.spend_ledger import SpendLedger
from differential_feedback.workflow import run_issue_with_callbacks


ROOT = Path(__file__).resolve().parents[1]
RUN_NAME = "pytest-dev__pytest-7432-run-20261021T015330Z-cdc6b31a.json"


def _scripted_response(candidate: dict, number: int) -> dict:
    return {
        "id": f"resp_synthetic_revision_smoke_{number}",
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
                        help="execute eight locally pinned Docker containers; never call an API")
    args = parser.parse_args()

    generation = ROOT / "runs" / "generation"
    run_path = generation / RUN_NAME
    frozen = freeze_accepted_target(run_path.read_bytes(),
                                    SpendLedger(generation / "ledger.jsonl"))
    data = json.loads(run_path.read_text(encoding="utf-8"))
    accepted = data["attempts"][-1]["analysis"]["candidate"]
    reversed_pair = dict(accepted)
    reversed_pair["target_test"] = accepted["control_test"]
    reversed_pair["control_test"] = accepted["target_test"]
    reversed_pair["intended_delta"] = "Only the control adds --runxfail."
    reversed_pair["expected_buggy_behavior"] = {
        "target": "passes without the reported trigger",
        "control": "fails with the reported trigger",
    }
    for name, value in (("reversed", reversed_pair), ("accepted", accepted)):
        if not validate_candidate(parse_candidate_object(value)).valid:
            raise RuntimeError(f"{name} smoke candidate failed static validation")
    preview = {
        "instance_id": PILOT_INSTANCE_ID,
        "frozen_target_sha256": frozen.target_sha256,
        "scripted_model_replies": 4,
        "provider_requests_sent": 0,
        "expected_buggy_pair_executions": 4,
        "expected_docker_containers": 8,
        "will_execute": args.run,
        "warning": "Synthetic replies test orchestration, not model quality or new benchmark success.",
    }
    if not args.run:
        print(json.dumps(preview, indent=2))
        return 0
    if inspect_local_image(PILOT_IMAGE_ID).get("ok") is not True:
        parser.error("pinned local Linux image unavailable; no API request was made")
    metadata = ROOT.parent / "research" / "issue2test" / "issue_to_test_generation" / "results" / "swt_lite_instances.json"
    issue = load_public_issue_context(metadata, PILOT_INSTANCE_ID)
    initial = (ROOT / "prompts" / "pair_generation_issue_only_v1.txt").read_text(encoding="utf-8")
    revision = (ROOT / "prompts" / "pair_revision_issue_only_v1.txt").read_text(encoding="utf-8")
    schema = json.loads((ROOT / "schemas" / "pair_candidate.schema.json").read_text(encoding="utf-8"))
    config = OneShotConfig(FIRST_RUN_MODEL, 60_000, 4_000, 0.025,
                           FIRST_RUN_INPUT_USD_PER_MILLION, FIRST_RUN_OUTPUT_USD_PER_MILLION)
    sent = 0

    def send_scripted(_payload: dict) -> dict:
        nonlocal sent
        sent += 1
        return _scripted_response(reversed_pair if sent < 4 else accepted, sent)

    plan = ContainerPlan(PILOT_IMAGE_ID)
    run = run_issue_with_callbacks(
        issue, initial, revision, schema, config,
        BudgetLimits(4, 60_000, 16_000, 0.05),
        send_request=send_scripted,
        execute_pair=lambda pair, number: run_pair_in_container(
            plan, pair, issue.instance_id, number, issue.base_commit,
        ),
    )
    result = {
        "status": run.status,
        "attempts": len(run.attempts),
        "decisions": [attempt.decision.value if attempt.decision else None
                      for attempt in run.attempts],
        "target_outcomes": [attempt.observation.target.outcome.value if attempt.observation else None
                            for attempt in run.attempts],
        "control_outcomes": [attempt.observation.control.outcome.value if attempt.observation else None
                             for attempt in run.attempts],
        "scripted_model_replies": sent,
        "provider_requests_sent": 0,
        "synthetic_smoke_only": True,
    }
    print(json.dumps(result, indent=2))
    expected = ["reconsider_target_control_distinction"] * 3 + ["accept_pair"]
    return 0 if run.status == "accepted_on_buggy_revision" and result["decisions"] == expected else 1


if __name__ == "__main__":
    raise SystemExit(main())
