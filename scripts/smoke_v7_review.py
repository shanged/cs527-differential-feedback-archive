"""Trusted Docker + scripted-review rehearsal; never a live model evaluation."""

from __future__ import annotations

from dataclasses import asdict
import json
from pathlib import Path
import sys
import argparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from smoke_v6_oracles import candidate  # Fixed project-owned source fixtures only.
from differential_feedback.approved_issues import load_approved_issue
from differential_feedback.budget import BudgetLimits
from differential_feedback.container_executor import run_pair_in_container
from differential_feedback.container_plan import ContainerPlan
from differential_feedback.dataset import PublicIssueContext
from differential_feedback.openai_generation import (OneShotConfig, FIRST_RUN_MODEL,
    FIRST_RUN_INPUT_USD_PER_MILLION, FIRST_RUN_OUTPUT_USD_PER_MILLION)
from differential_feedback.reviewed_workflow import run_reviewed_issue, audit_reviewed_run
from differential_feedback.source_context import retrieve_buggy_source_context


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", help="execute fixed fixtures and scripted review responses")
    parser.add_argument("--instance-id", default="pytest-dev__pytest-7432")
    args = parser.parse_args()
    try:
        approved = load_approved_issue(ROOT / "config/approved_issues.json", args.instance_id)
        report = {"executed": args.run, "api_requests_sent": 0, "image_pull_or_build": False,
                  "synthetic_harness_check_only": True, "reviewer_is_scripted": True,
                  "instance_id": approved.instance_id, "image_id": approved.image_id}
        if args.run:
            pair = candidate("3 == 2")
            body = {"target_test": pair.target_test, "control_test": pair.control_test,
                    "intended_delta": pair.intended_delta, "expected_buggy_behavior": {
                        "target": pair.expected_target_behavior, "control": pair.expected_control_behavior}}
            issue = PublicIssueContext(approved.instance_id, approved.repo, approved.base_commit,
                "Synthetic harness fixture, not this benchmark issue: inspect differing inner assertion diagnostics. "
                "For the trusted source-retrieval rehearsal, locate `saferepr` in the buggy source and existing tests.")
            context = retrieve_buggy_source_context(ContainerPlan(approved.image_id), issue,
                                                    validation_profile="v7")
            if not context["files"]:
                raise ValueError("trusted v7 retrieval returned no source for the saferepr fixture")
            report["source_retrieval"] = {"validation_profile": "v7",
                "base_commit": context["base_commit"],
                "files": [item["path"] for item in context["files"]],
                "snippet_bytes": sum(len(item["snippet"].encode("utf-8")) for item in context["files"])}
            config = OneShotConfig(FIRST_RUN_MODEL, 60_000, 4000, .025,
                                  FIRST_RUN_INPUT_USD_PER_MILLION, FIRST_RUN_OUTPUT_USD_PER_MILLION)
            rows = []
            for verdict in ("aligned", "unclear"):
                calls = []
                def scripted(payload):
                    calls.append(payload)
                    output = body
                    if payload["text"]["format"]["name"] == "issue_alignment_review":
                        supplied = json.loads(payload["input"])
                        evidence = supplied["untrusted_revision_context"]["alignment_evidence"]
                        failure = evidence["buggy_execution"]["failure_text"]
                        quote = next(line for line in failure.splitlines() if line.strip())[:200]
                        output = {"verdict": verdict, "issue_quote": issue.problem_statement[:40],
                                  "test_quote": "assert result.returncode == 1", "failure_quote": quote,
                                  "reasoning": "This is a scripted fixture verdict, not a model quality judgment.",
                                  "repair_guidance": "Preserve the synthetic operation and its explicit diagnostic precondition."}
                    return {"id": f"scripted_{len(calls)}", "model": config.model, "status": "completed",
                            "service_tier": "default", "usage": {"input_tokens": 100, "output_tokens": 200},
                            "output": [{"type": "message", "content": [{"type": "output_text", "text": json.dumps(output)}]}]}
                run = run_reviewed_issue(issue, "Generate the trusted synthetic fixture.", "Revise the fixture.",
                    json.loads((ROOT / "schemas/pair_candidate.schema.json").read_text()), config,
                    BudgetLimits(2, 60_000, 16_000, .05), arm="differential", send_request=scripted,
                    source_context=context,
                    execute=lambda pair, number: run_pair_in_container(ContainerPlan(approved.image_id), pair,
                        approved.instance_id, number, approved.base_commit, evidence_profile="v5"))
                record = json.loads(json.dumps(run.to_dict(), default=lambda value: value.value))
                accepted = verdict == "aligned"
                result = audit_reviewed_run(record, accepted=accepted)
                ok = result.generation_accepted == accepted and len(calls) == 2
                rows.append({"scripted_verdict": verdict, "status": run.status,
                             "scripted_model_calls": len(calls), "audited": True, "ok": ok})
            report["results"] = rows
            report["ok"] = all(row["ok"] for row in rows)
        print(json.dumps(report, indent=2))
        return 0 if report.get("ok", True) else 1
    except (OSError, RuntimeError, ValueError, TypeError, StopIteration) as exc:
        parser.error(f"trusted v7 smoke stopped: {exc}; no API request was made")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
