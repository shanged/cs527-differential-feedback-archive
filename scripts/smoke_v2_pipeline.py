"""Rehearse the v2 baseline/pair/revision/fixed path with saved candidates.

All model replies are scripted from frozen v1 artifacts. This is a no-API
integration check of current code, not a new model run or research result.
Preview is the default; --run executes only in the pinned Docker image.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from differential_feedback.approved_issues import load_approved_issue
from differential_feedback.baseline import run_baseline_with_callbacks
from differential_feedback.budget import BudgetLimits
from differential_feedback.container_executor import (
    run_fixed_target_in_container, run_member_in_container, run_pair_in_container,
)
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
from differential_feedback.source_context import retrieve_buggy_source_context
from differential_feedback.spend_ledger import SpendLedger
from differential_feedback.workflow import run_issue_with_callbacks


ROOT = Path(__file__).resolve().parents[1]
ISSUE_ID = "pytest-dev__pytest-7168"
BASELINE_NAME = "pytest-dev__pytest-7168-baseline-20261109T043509Z-74b372d1.json"
PAIR_NAME = "pytest-dev__pytest-7168-run-20261109T043832Z-367179e2.json"


def scripted_response(candidate: dict, number: int) -> dict:
    return {
        "id": f"offline_v2_rehearsal_{number}", "model": FIRST_RUN_MODEL,
        "status": "completed", "service_tier": "default",
        "usage": {"input_tokens": 100, "output_tokens": 200},
        "output": [{"type": "message", "content": [{
            "type": "output_text", "text": json.dumps(candidate),
        }]}],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true",
                        help="execute in pinned, network-isolated Docker; no API call or image pull")
    args = parser.parse_args()
    approved = load_approved_issue(ROOT / "config/approved_issues.json", ISSUE_ID)
    generation = ROOT / "runs/generation"
    ledger = SpendLedger(generation / "ledger.jsonl")

    def saved_candidate(filename: str) -> dict:
        path = generation / filename
        frozen = freeze_accepted_target(
            path.read_bytes(), ledger, expected_issue_id=approved.instance_id,
            expected_base_commit=approved.base_commit,
            expected_image_id=approved.image_id,
            frozen_sha256=read_frozen_digest(path),
        )
        data = json.loads(path.read_text(encoding="utf-8"))
        if frozen.source_run_sha256 != read_frozen_digest(path):
            raise ValueError("saved rehearsal input differs from frozen digest")
        return data["attempts"][-1]["analysis"]["candidate"]

    baseline_first = saved_candidate(BASELINE_NAME)
    pair_candidate = saved_candidate(PAIR_NAME)
    baseline_revised = {
        "target_test": pair_candidate["target_test"],
        "expected_buggy_behavior": "Scripted test of the reported repr failure.",
    }
    preview = {
        "instance_id": ISSUE_ID, "profile": "v2",
        "scripted_pair_replies": 1, "scripted_baseline_replies": 2,
        "provider_requests_sent": 0, "image_pull_or_build": False,
        "will_execute": args.run,
        "note": "Saved v1 code is replayed as synthetic v2 responses; outcomes are not a v2 model evaluation.",
    }
    if not args.run:
        print(json.dumps(preview, indent=2))
        return 0
    if inspect_local_image(approved.image_id).get("ok") is not True:
        parser.error("pinned local Linux image unavailable; no API request was made")
    metadata = (ROOT.parent / "research/issue2test/issue_to_test_generation/results"
                / "swt_lite_instances.json")
    issue = load_public_issue_context(metadata, ISSUE_ID)
    if (issue.repo, issue.base_commit) != (approved.repo, approved.base_commit):
        parser.error("public issue differs from approved image binding")
    plan = ContainerPlan(approved.image_id)
    source_context = retrieve_buggy_source_context(plan, issue)
    config = OneShotConfig(FIRST_RUN_MODEL, 60_000, 4_000, 0.025,
                           FIRST_RUN_INPUT_USD_PER_MILLION, FIRST_RUN_OUTPUT_USD_PER_MILLION)
    limits = BudgetLimits(4, 60_000, 16_000, 0.05)
    sent: list[dict] = []

    def scripted_send(candidates: list[dict]):
        replies = iter(candidates)
        def send(payload: dict) -> dict:
            sent.append(payload)
            try:
                candidate = next(replies)
            except StopIteration as exc:
                raise RuntimeError("rehearsal requested more replies than scripted") from exc
            return scripted_response(candidate, len(sent))
        return send

    baseline = run_baseline_with_callbacks(
        issue,
        (ROOT / "prompts/target_generation_issue_only_v2.txt").read_text(encoding="utf-8"),
        (ROOT / "prompts/target_revision_issue_only_v2.txt").read_text(encoding="utf-8"),
        json.loads((ROOT / "schemas/target_candidate.schema.json").read_text(encoding="utf-8")),
        config, limits, send_request=scripted_send([baseline_first, baseline_revised]),
        execute_target=lambda source, number: run_member_in_container(
            plan, source, approved.base_commit, "target", evidence_profile="v2"),
        validation_profile="v2", source_context=source_context,
    )
    pair = run_issue_with_callbacks(
        issue,
        (ROOT / "prompts/pair_generation_issue_only_v2.txt").read_text(encoding="utf-8"),
        (ROOT / "prompts/pair_revision_issue_only_v2.txt").read_text(encoding="utf-8"),
        json.loads((ROOT / "schemas/pair_candidate.schema.json").read_text(encoding="utf-8")),
        config, limits, send_request=scripted_send([pair_candidate]),
        execute_pair=lambda candidate, number: run_pair_in_container(
            plan, candidate, issue.instance_id, number, approved.base_commit,
            evidence_profile="v2"),
        validation_profile="v2", source_context=source_context,
    )
    requests = [json.loads(payload["input"]) for payload in sent]
    if any(item.get("buggy_source_context") != source_context for item in requests):
        raise RuntimeError("v2 rehearsal requests received inconsistent source context")
    if baseline.status != "accepted_on_buggy_revision" or pair.status != "accepted_on_buggy_revision" \
            or len(baseline.attempts) != 2 or len(pair.attempts) != 1:
        print(json.dumps(preview | {"baseline_status": baseline.status,
                                    "pair_status": pair.status}, indent=2))
        return 1
    # Read the official fix only after both generation loops have completed.
    patch_hash = verify_fixed_binding(approved)
    patch = load_fixed_patch(metadata, approved)
    fixed = run_fixed_target_in_container(
        plan, baseline_revised["target_test"], approved.base_commit,
        patch, patch_hash,
    )
    result = preview | {
        "baseline_status": baseline.status, "baseline_attempts": len(baseline.attempts),
        "baseline_first_static_rejected": baseline.attempts[0].execution is None,
        "pair_status": pair.status, "pair_attempts": len(pair.attempts),
        "pair_decision": pair.attempts[-1].decision.value,
        "fixed_outcome": fixed.outcome.value,
        "source_context_paths": [item["path"] for item in source_context["files"]],
        "provider_requests_sent": 0, "synthetic_rehearsal_only": True,
    }
    print(json.dumps(result, indent=2))
    return 0 if baseline.attempts[0].execution is None \
        and pair.attempts[-1].observation.target.outcome is Outcome.FAILED \
        and pair.attempts[-1].observation.control.outcome is Outcome.PASSED \
        and fixed.outcome is Outcome.PASSED else 1


if __name__ == "__main__":
    raise SystemExit(main())
