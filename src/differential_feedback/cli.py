from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from dataclasses import asdict, replace
import os
from pathlib import Path
import re
import sys
from uuid import uuid4

from .evaluator import evaluate_pair
from .models import Outcome, PairObservation, TestExecution
from .runner import CommandSpec, SubprocessTestRunner
from .metrics import load_results, summarize_experiment
from .comparison import compare_declared_sample
from .candidate import load_candidate, validate_candidate
from .doctor import readiness
from .dataset import load_public_issue_context
from .approved_issues import load_approved_issue
from .prompting import render_pair_prompt
from .openai_generation import (
    FIRST_RUN_INPUT_USD_PER_MILLION,
    FIRST_RUN_MODEL,
    FIRST_RUN_OUTPUT_USD_PER_MILLION,
    OneShotConfig,
    analyze_response,
    post_once,
    prepare_request,
)
from .spend_ledger import DurableSender, SpendLedger
from .budget import BudgetLimits
from .container_executor import run_fixed_target_in_container, run_member_in_container, run_pair_in_container
from .container_plan import ContainerPlan, inspect_local_image
from .workflow import ResumeSeed, run_issue_with_callbacks, validate_resume_seed
from .baseline import run_baseline_with_callbacks
from .run_records import accepted_run_to_issue_result, rejected_run_to_issue_result
from .fixed_verification import (
    freeze_accepted_target, load_fixed_patch, read_frozen_digest, verify_fixed_binding,
)


PILOT_INSTANCE_ID = "pytest-dev__pytest-7432"
PILOT_IMAGE_ID = "sha256:8c3e3a3b9bc22d51c79424211e1e4e659d753b2f5eb6e434abf1a334dd7ef252"
PILOT_BASE_COMMIT = "e6e300e729dd33956e5448d8be9a0b1540b4e53a"


def _execution(data: dict) -> TestExecution:
    return TestExecution(
        name=data["name"],
        outcome=Outcome(data["outcome"]),
        exit_code=int(data["exit_code"]),
        stdout=data.get("stdout", ""),
        stderr=data.get("stderr", ""),
        duration_seconds=float(data.get("duration_seconds", 0.0)),
    )


def _classify(result_file: Path) -> dict:
    data = json.loads(result_file.read_text(encoding="utf-8"))
    observation = PairObservation(
        instance_id=data["instance_id"],
        iteration=int(data["iteration"]),
        target=_execution(data["target"]),
        control=_execution(data["control"]),
    )
    return asdict(evaluate_pair(observation))


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Differential test feedback prototype")
    subparsers = parser.add_subparsers(dest="subcommand", required=True)

    classify = subparsers.add_parser("classify", help="classify saved pair results")
    classify.add_argument("result_file", type=Path)

    subparsers.add_parser("demo-pair", help="run only the bundled trusted example")
    subparsers.add_parser("doctor", help="read-only real-test readiness check")
    subparsers.add_parser("api-doctor", help="check first-call configuration without printing a key or making a request")

    issue_prompt = subparsers.add_parser("issue-prompt", help="print a public-field prompt for one local SWT-Bench issue; no model call")
    issue_prompt.add_argument("instance_id")

    generate = subparsers.add_parser("generate-one", help="preview one OpenAI pair request; --send makes exactly one paid call")
    generate.add_argument("instance_id")
    generate.add_argument("--model", choices=(FIRST_RUN_MODEL,), default=FIRST_RUN_MODEL)
    generate.add_argument("--max-input-tokens", type=int, default=12_000)
    generate.add_argument("--max-output-tokens", type=int, default=4_000)
    generate.add_argument("--max-cost-usd", type=float, default=0.01)
    generate.add_argument("--send", action="store_true", help="explicitly authorize the single API request")

    run_one = subparsers.add_parser(
        "run-one", help="preview the one-issue model/revision/container pilot; live mode requires all safety flags",
    )
    run_one.add_argument("instance_id", help="ID in config/approved_issues.json")
    run_one.add_argument("--send", action="store_true", help="authorize up to four paid model requests")
    run_one.add_argument("--execute-generated", action="store_true", help="authorize isolated Docker execution of generated tests")
    run_one.add_argument("--confirm-provider-limit", action="store_true", help="confirm a project hard spend limit is set in the provider dashboard")
    run_one.add_argument("--resume-artifact", type=Path,
                         help="reuse a completed, statically invalid generate-one artifact as the first attempt")

    baseline_one = subparsers.add_parser(
        "baseline-one", help="preview one single-target comparison run; live mode requires all safety flags",
    )
    baseline_one.add_argument("instance_id", help="ID in config/approved_issues.json")
    baseline_one.add_argument("--send", action="store_true", help="authorize up to four paid model requests")
    baseline_one.add_argument("--execute-generated", action="store_true", help="authorize isolated Docker execution")
    baseline_one.add_argument("--confirm-provider-limit", action="store_true", help="confirm a provider project hard spend limit")

    verify_issue = subparsers.add_parser(
        "verify-issue", help="no-API image/source smoke check for an approved pytest issue",
    )
    verify_issue.add_argument("instance_id")

    summarize = subparsers.add_parser(
        "summarize", help="summarize final issue results from JSONL"
    )
    summarize.add_argument("results_file", type=Path)

    compare = subparsers.add_parser(
        "compare-results", help="compare both arms on an exact declared issue set; read-only",
    )
    compare.add_argument("issue_set", type=Path, help="JSON array of all attempted issue IDs")
    compare.add_argument("baseline_results", type=Path)
    compare.add_argument("differential_results", type=Path)
    compare.add_argument("--reviews", type=Path,
                         help="optional complete human quality-review JSONL bound to source hashes")

    record_run = subparsers.add_parser(
        "record-run", help="audit one accepted or rejected run into a JSONL result; no API or Docker",
    )
    record_run.add_argument("run_artifact", type=Path)

    fixed_one = subparsers.add_parser(
        "fixed-one", help="preview or locally evaluate a frozen accepted target with its pinned gold fix; no API call or image build",
    )
    fixed_one.add_argument("run_artifact", type=Path)
    fixed_one.add_argument("--execute-generated", action="store_true",
                           help="authorize one isolated Docker test on an ephemeral patched source tree")

    validate = subparsers.add_parser(
        "validate-candidate", help="statically validate a generated pair"
    )
    validate.add_argument("candidate_file", type=Path)
    validate.add_argument("--minimum-similarity", type=float, default=0.65)
    return parser


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()
    if args.subcommand == "classify":
        result = _classify(args.result_file)
    elif args.subcommand == "summarize":
        result = summarize_experiment(load_results(args.results_file))
    elif args.subcommand == "compare-results":
        try:
            result = compare_declared_sample(args.issue_set, args.baseline_results,
                                             args.differential_results, args.reviews)
        except (OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
            parser.error(f"cannot compare declared sample ({exc}); no API or Docker request was made")
    elif args.subcommand == "record-run":
        project_root = Path(__file__).resolve().parents[2]
        generation_dir = project_root / "runs" / "generation"
        try:
            source_path = args.run_artifact.resolve(strict=True)
            if source_path.parent != generation_dir.resolve() or source_path.suffix != ".json" \
                    or source_path.stat().st_size > 1_000_000:
                raise ValueError("run artifact must be a small JSON file directly in runs/generation")
            source_bytes = source_path.read_bytes()
            run_data = json.loads(source_bytes)
            if not isinstance(run_data, dict):
                raise ValueError("run artifact must be a JSON object")
            record = (accepted_run_to_issue_result(run_data)
                      if run_data.get("status") == "accepted_on_buggy_revision"
                      else rejected_run_to_issue_result(run_data))
            if not re.fullmatch(r"[A-Za-z0-9_.-]+", record.instance_id):
                raise ValueError("instance ID is unsafe for a result filename")
            ledger = SpendLedger(generation_dir / "ledger.jsonl")
            for attempt in run_data["attempts"]:
                analysis = attempt["analysis"]
                usage = analysis["usage"]
                cost = (
                    usage["input_tokens"] * FIRST_RUN_INPUT_USD_PER_MILLION
                    + usage["output_tokens"] * FIRST_RUN_OUTPUT_USD_PER_MILLION
                ) / 1_000_000
                if not ledger.has_settled_response(record.instance_id, attempt["request_sha256"],
                                                   analysis.get("response_id"), cost):
                    raise ValueError("run attempt has no matching settled request in the spend ledger")
            source_hash = hashlib.sha256(source_bytes).hexdigest()
            result_data = asdict(record) | {
                "source_run_sha256": source_hash,
                "fixed_verification_status": "not_run",
            }
            if not record.generation_accepted:
                result_data["run_status"] = run_data["status"]
            results_dir = project_root / "runs" / "results"
            results_dir.mkdir(parents=True, exist_ok=True)
            result_path = results_dir / f"{record.instance_id}-{source_hash[:16]}.jsonl"
            rendered = json.dumps(result_data, sort_keys=True, separators=(",", ":")) + "\n"
            if result_path.exists():
                if result_path.stat().st_size > 50_000 \
                        or result_path.read_text(encoding="utf-8") != rendered:
                    raise ValueError("existing result file differs; refusing to overwrite")
            else:
                with result_path.open("x", encoding="utf-8") as handle:
                    handle.write(rendered)
                    handle.flush()
                    os.fsync(handle.fileno())
        except (OSError, UnicodeError, ValueError, TypeError, KeyError, RuntimeError) as exc:
            parser.error(f"cannot record run ({exc}); no API or Docker request was made")
        result = {"record_artifact": str(result_path), "instance_id": record.instance_id,
                  "generation_accepted": record.generation_accepted, "fixed_outcome": None,
                  "fixed_verification_status": "not_run"}
    elif args.subcommand == "fixed-one":
        project_root = Path(__file__).resolve().parents[2]
        generation_dir = project_root / "runs" / "generation"
        metadata = project_root.parent / "research" / "issue2test" / "issue_to_test_generation" / "results" / "swt_lite_instances.json"
        try:
            source_path = args.run_artifact.resolve(strict=True)
            if source_path.parent != generation_dir.resolve() or source_path.suffix != ".json" \
                    or source_path.stat().st_size > 1_000_000:
                raise ValueError("run artifact must be a small JSON file directly in runs/generation")
            source_bytes = source_path.read_bytes()
            run_data = json.loads(source_bytes)
            if not isinstance(run_data, dict) or not isinstance(run_data.get("instance_id"), str):
                raise ValueError("run artifact lacks an issue ID")
            approved = load_approved_issue(project_root / "config" / "approved_issues.json",
                                           run_data["instance_id"])
            patch_hash = verify_fixed_binding(approved)
            frozen = freeze_accepted_target(
                source_bytes, SpendLedger(generation_dir / "ledger.jsonl"),
                expected_issue_id=approved.instance_id,
                expected_base_commit=approved.base_commit,
                expected_image_id=approved.image_id,
                frozen_sha256=read_frozen_digest(source_path),
            )
            patch = load_fixed_patch(metadata, approved)
            if args.execute_generated:
                image_check = inspect_local_image(approved.image_id)
                if image_check.get("ok") is not True:
                    raise ValueError("pinned local Linux image is unavailable; no container was started")
                observed = run_fixed_target_in_container(
                    ContainerPlan(approved.image_id), frozen.target_source,
                    approved.base_commit, patch, patch_hash,
                )
                fixed_result = replace(
                    frozen.result, fixed_outcome=observed.outcome,
                    runtime_seconds=frozen.result.runtime_seconds + observed.duration_seconds,
                )
                final_data = asdict(fixed_result) | {
                    "source_run_sha256": frozen.source_run_sha256,
                    "frozen_target_sha256": frozen.target_sha256,
                    "fixed_patch_sha256": patch_hash,
                    "fixed_image_id": approved.image_id,
                    "fixed_execution": asdict(observed),
                    "fixed_verification_status": (
                        "conclusive" if observed.outcome in (Outcome.PASSED, Outcome.FAILED)
                        else "inconclusive"
                    ),
                }
                results_dir = project_root / "runs" / "results"
                results_dir.mkdir(parents=True, exist_ok=True)
                stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
                result_path = results_dir / f"{frozen.result.instance_id}-fixed-{stamp}-{uuid4().hex[:8]}.jsonl"
                with result_path.open("x", encoding="utf-8") as handle:
                    json.dump(final_data, handle, sort_keys=True, default=lambda value: value.value)
                    handle.write("\n")
                    handle.flush()
                    os.fsync(handle.fileno())
                result = {
                    "result_artifact": str(result_path),
                    "fixed_outcome": observed.outcome.value,
                    "fixed_verification_status": final_data["fixed_verification_status"],
                    "fail_pass_success": fixed_result.fail_pass_success,
                    "api_requests_sent": 0,
                }
            else:
                result = {
                    "instance_id": frozen.result.instance_id,
                    "source_run_sha256": frozen.source_run_sha256,
                    "frozen_target_sha256": frozen.target_sha256,
                    "fixed_patch_sha256": patch_hash,
                    "image_id": approved.image_id,
                    "will_execute": False,
                    "api_requests_sent": 0,
                    "next_step": "Start Docker Desktop Linux engine, then rerun fixed-one with --execute-generated; no API key is needed.",
                }
        except (OSError, UnicodeError, ValueError, TypeError, KeyError, RuntimeError,
                json.JSONDecodeError) as exc:
            parser.error(f"fixed verification unavailable ({exc}); no API request was made")
    elif args.subcommand == "validate-candidate":
        result = validate_candidate(
            load_candidate(args.candidate_file),
            minimum_similarity=args.minimum_similarity,
        ).to_dict()
    elif args.subcommand == "doctor":
        result = readiness(Path(__file__).resolve().parents[2])
    elif args.subcommand == "api-doctor":
        result = {
            "model": FIRST_RUN_MODEL,
            "api_key_present": bool((os.environ.get("OPENAI_API_KEY") or "").strip()),
            "network_request_sent": False,
            "project_hard_spend_limit": "verify manually in the OpenAI Platform dashboard",
            "live_api_compatibility": "not checked by api-doctor; this command makes no request",
        }
    elif args.subcommand == "issue-prompt":
        project_root = Path(__file__).resolve().parents[2]
        metadata = project_root.parent / "research" / "issue2test" / "issue_to_test_generation" / "results" / "swt_lite_instances.json"
        issue = load_public_issue_context(metadata, args.instance_id)
        instructions = (project_root / "prompts" / "pair_generation_issue_only_v1.txt").read_text(encoding="utf-8")
        sys.stdout.write(render_pair_prompt(instructions, issue))
        return
    elif args.subcommand == "generate-one":
        project_root = Path(__file__).resolve().parents[2]
        metadata = project_root.parent / "research" / "issue2test" / "issue_to_test_generation" / "results" / "swt_lite_instances.json"
        issue = load_public_issue_context(metadata, args.instance_id)
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", issue.instance_id):
            parser.error("instance ID is unsafe for an artifact filename")
        instructions = (project_root / "prompts" / "pair_generation_issue_only_v1.txt").read_text(encoding="utf-8")
        schema = json.loads((project_root / "schemas" / "pair_candidate.schema.json").read_text(encoding="utf-8"))
        config = OneShotConfig(
            model=args.model,
            max_input_tokens=args.max_input_tokens,
            max_output_tokens=args.max_output_tokens,
            max_cost_usd=args.max_cost_usd,
            input_usd_per_million=FIRST_RUN_INPUT_USD_PER_MILLION,
            output_usd_per_million=FIRST_RUN_OUTPUT_USD_PER_MILLION,
        )
        payload, preview = prepare_request(issue, instructions, schema, config)
        preview["instance_id"] = issue.instance_id
        preview["will_send"] = args.send
        if not args.send:
            result = preview
        else:
            api_key = os.environ.get("OPENAI_API_KEY")
            if not api_key:
                parser.error("OPENAI_API_KEY is not set; no request was sent")
            output_dir = project_root / "runs" / "generation"
            ledger = SpendLedger(output_dir / "ledger.jsonl")
            response = DurableSender(ledger, issue.instance_id, config, api_key,
                                     transport=post_once)(payload)
            analysis = analyze_response(response, config)
            record = {"preview": preview, "analysis": analysis,
                      "note": "Generated code has not been executed or verified on a benchmark revision."}
            output_dir.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            filename = f"{issue.instance_id}-{stamp}-{uuid4().hex[:8]}.json"
            output_path = output_dir / filename
            with output_path.open("x", encoding="utf-8") as handle:
                json.dump(record, handle, indent=2)
                handle.write("\n")
            result = {"artifact": str(output_path), "status": analysis["status"],
                      "valid": bool(analysis["validation"] and analysis["validation"]["valid"]),
                      "error": analysis["error"], "usage": analysis["usage"],
                      "estimated_cost_from_usage_usd": analysis["estimated_cost_from_usage_usd"]}
    elif args.subcommand == "verify-issue":
        project_root = Path(__file__).resolve().parents[2]
        try:
            approved = load_approved_issue(project_root / "config" / "approved_issues.json",
                                           args.instance_id)
        except (OSError, UnicodeError, ValueError, json.JSONDecodeError) as exc:
            parser.error(f"issue is not approved for this runner ({exc}); no request was sent")
        metadata = project_root.parent / "research" / "issue2test" / "issue_to_test_generation" / "results" / "swt_lite_instances.json"
        issue = load_public_issue_context(metadata, args.instance_id)
        if issue.base_commit != approved.base_commit or issue.repo != approved.repo:
            parser.error("issue metadata differs from the approved image binding; no request was sent")
        image_check = inspect_local_image(approved.image_id)
        ready = False
        if image_check.get("ok") is True:
            try:
                smoke = run_member_in_container(
                    ContainerPlan(approved.image_id),
                    "def test_environment():\n    assert True\n",
                    approved.base_commit, "target",
                )
                ready = smoke.outcome is Outcome.PASSED and smoke.exit_code == 0
            except (OSError, RuntimeError, ValueError):
                pass
        result = {
            "instance_id": issue.instance_id,
            "image_id": approved.image_id,
            "image_size_bytes": image_check.get("size_bytes") if image_check.get("ok") else None,
            "runner": approved.runner,
            "ready_for_live_buggy_run": ready,
            "api_requests_sent": 0,
            "image_pull_or_build": False,
        }
    elif args.subcommand in {"run-one", "baseline-one"}:
        baseline_mode = args.subcommand == "baseline-one"
        project_root = Path(__file__).resolve().parents[2]
        try:
            approved = load_approved_issue(project_root / "config" / "approved_issues.json",
                                           args.instance_id)
        except (OSError, UnicodeError, ValueError, json.JSONDecodeError) as exc:
            parser.error(f"issue is not approved for this runner ({exc}); no request was sent")
        metadata = project_root.parent / "research" / "issue2test" / "issue_to_test_generation" / "results" / "swt_lite_instances.json"
        issue = load_public_issue_context(metadata, args.instance_id)
        if issue.base_commit != approved.base_commit or issue.repo != approved.repo:
            parser.error("issue metadata differs from the approved image binding; no request was sent")
        prefix = "target" if baseline_mode else "pair"
        initial = (project_root / "prompts" / f"{prefix}_generation_issue_only_v1.txt").read_text(encoding="utf-8")
        revision = (project_root / "prompts" / f"{prefix}_revision_issue_only_v1.txt").read_text(encoding="utf-8")
        schema = json.loads((project_root / "schemas" / f"{prefix}_candidate.schema.json").read_text(encoding="utf-8"))
        config = OneShotConfig(
            FIRST_RUN_MODEL, 60_000, 4_000, 0.025,
            FIRST_RUN_INPUT_USD_PER_MILLION, FIRST_RUN_OUTPUT_USD_PER_MILLION,
        )
        output_dir = project_root / "runs" / "generation"
        ledger = SpendLedger(output_dir / "ledger.jsonl")
        resume_seed = None
        if not baseline_mode and args.resume_artifact is not None:
            try:
                artifact_path = args.resume_artifact.resolve(strict=True)
                if artifact_path.parent != output_dir.resolve() or artifact_path.suffix != ".json" \
                        or artifact_path.stat().st_size > 250_000:
                    raise ValueError("artifact must be a small JSON file directly in runs/generation")
                artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
                preview = artifact["preview"]
                if not isinstance(preview, dict) or preview.get("instance_id") != issue.instance_id \
                        or preview.get("model") != config.model or preview.get("will_send") is not True:
                    raise ValueError("artifact does not match this paid pilot issue and model")
                resume_seed = ResumeSeed(preview["request_sha256"], artifact["analysis"])
                _, resume_usage, resume_context = validate_resume_seed(resume_seed, config)
                if not ledger.has_settled_response(issue.instance_id, resume_seed.request_sha256,
                                                   resume_seed.analysis.get("response_id"),
                                                   resume_usage.cost_usd):
                    raise ValueError("artifact has no matching settled request in the local spend ledger")
            except (OSError, UnicodeError, ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
                parser.error(f"invalid resume artifact ({exc}); no request was sent")
            _, first_preview = prepare_request(issue, revision, schema, config,
                                               revision_context=resume_context)
        else:
            _, first_preview = prepare_request(
                issue, initial, schema, config,
                format_name="target_candidate" if baseline_mode else "pair_candidate",
            )
        flags = (args.send, args.execute_generated, args.confirm_provider_limit)
        if not any(flags):
            result = {
                "instance_id": issue.instance_id, "will_send": False,
                "configuration": "baseline" if baseline_mode else "differential",
                "model": FIRST_RUN_MODEL, "image_id": approved.image_id,
                "runner": approved.runner,
                "first_request": first_preview, "max_calls": 3 if resume_seed else 4,
                "per_issue_local_budget_usd": 0.05, "project_ledger_cap_usd": 1.0,
                "resuming_prior_attempt": resume_seed is not None,
                "next_step": "Set a provider project hard spend limit, provide OPENAI_API_KEY, then use --send --execute-generated --confirm-provider-limit.",
            }
        else:
            if not all(flags):
                parser.error("live run requires --send --execute-generated --confirm-provider-limit together; no request was sent")
            api_key = (os.environ.get("OPENAI_API_KEY") or "").strip()
            if not api_key:
                parser.error("OPENAI_API_KEY is not set; no request was sent")
            image_check = inspect_local_image(approved.image_id)
            if not image_check.get("ok"):
                parser.error(f"pinned Linux image unavailable ({image_check.get('reason')}); no request was sent")
            state = ledger.state()
            if state.pending_id is not None:
                parser.error("a prior API charge is uncertain; reconcile ledger before sending")
            plan = ContainerPlan(approved.image_id)
            try:
                trusted_smoke = run_member_in_container(
                    plan, "def test_environment():\n    assert True\n",
                    approved.base_commit, "target",
                )
            except (OSError, RuntimeError, ValueError):
                parser.error("trusted image/source smoke check errored; no request was sent")
            if trusted_smoke.outcome is not Outcome.PASSED or trusted_smoke.exit_code != 0:
                parser.error("trusted image/source smoke check failed; no request was sent")
            sender = DurableSender(ledger, issue.instance_id, config, api_key, transport=post_once)
            if baseline_mode:
                run = run_baseline_with_callbacks(
                    issue, initial, revision, schema, config,
                    BudgetLimits(4, 60_000, 16_000, 0.05),
                    send_request=sender,
                    execute_target=lambda source, number: run_member_in_container(
                        plan, source, issue.base_commit, "target",
                    ),
                )
            else:
                run = run_issue_with_callbacks(
                    issue, initial, revision, schema, config,
                    BudgetLimits(4, 60_000, 16_000, 0.05),
                    send_request=sender,
                    execute_pair=lambda pair, number: run_pair_in_container(
                        plan, pair, issue.instance_id, number, issue.base_commit,
                    ),
                    resume_seed=resume_seed,
                )
            output_dir.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            label = "baseline" if baseline_mode else "run"
            output_path = output_dir / f"{issue.instance_id}-{label}-{stamp}-{uuid4().hex[:8]}.json"
            with output_path.open("x", encoding="utf-8") as handle:
                json.dump(run.to_dict() | {
                    "repo": approved.repo,
                    "base_commit": approved.base_commit,
                    "image_id": approved.image_id,
                }, handle, indent=2, default=lambda value: value.value)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            if run.status == "accepted_on_buggy_revision":
                # This digest freezes the complete buggy-run evidence. It is a
                # local accidental-tampering guard, not a signature against a
                # malicious user who can edit both project files.
                digest_path = output_path.with_suffix(".sha256")
                with digest_path.open("x", encoding="ascii") as handle:
                    handle.write(hashlib.sha256(output_path.read_bytes()).hexdigest() + "\n")
                    handle.flush()
                    os.fsync(handle.fileno())
            result = {"artifact": str(output_path), "status": run.status,
                      "calls": run.usage.calls, "estimated_cost_from_usage_usd": run.usage.cost_usd,
                      "attempts": len(run.attempts),
                      "new_calls": run.usage.calls - (1 if resume_seed else 0),
                      "new_estimated_cost_from_usage_usd": (
                          run.usage.cost_usd - resume_usage.cost_usd if resume_seed
                          else run.usage.cost_usd
                      )}
    else:
        project_root = Path(__file__).resolve().parents[2]
        examples = project_root / "examples"
        runner = SubprocessTestRunner(
            CommandSpec(
                command=(sys.executable, "{test_file}"),
                cwd=examples,
                timeout_seconds=5.0,
            )
        )
        result = runner.run_pair(
            instance_id="demo__project-1",
            iteration=1,
            target_file=examples / "demo_target.py",
            control_file=examples / "demo_control.py",
        ).to_dict()

    json.dump(result, sys.stdout, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()

