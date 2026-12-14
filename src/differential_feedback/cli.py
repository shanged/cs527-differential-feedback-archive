from __future__ import annotations

from .dataset import benchmark_metadata_path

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
from .candidate_audit import audit_completed_run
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
from .live_guard import LiveGenerationLockError, paid_generation_lock
from .artifact_store import save_generation_run
from .github_intake import approved_issue_id, load_issue_snapshot
from .budget import BudgetLimits
from .container_executor import run_fixed_target_in_container, run_member_in_container, run_pair_in_container
from .container_plan import ContainerPlan, inspect_local_image
from .workflow import ResumeSeed, run_issue_with_callbacks, validate_resume_seed
from .baseline import run_baseline_with_callbacks
from .run_records import accepted_run_to_issue_result, rejected_run_to_issue_result
from .fixed_verification import (
    freeze_accepted_target, load_fixed_patch, read_frozen_digest, verify_fixed_binding,
)
from .source_context import retrieve_buggy_source_context
from .review_packets import build_review_packets
from .study_collection import collect_study
from .study_preparation import prepare_study_manifest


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


def _checked_generation_artifact(project_root: Path, given: Path) -> tuple[Path, bytes]:
    generation_dir = (project_root / "runs" / "generation").resolve()
    if given.is_symlink():
        raise ValueError("run artifact may not be a symlink")
    source_path = given.resolve(strict=True)
    if source_path.parent != generation_dir or source_path.suffix != ".json" \
            or source_path.stat().st_size > 1_000_000:
        raise ValueError("run artifact must be a small JSON file directly in runs/generation")
    return source_path, source_path.read_bytes()


def _record_run_impl(project_root: Path, given: Path) -> dict:
    source_path, source_bytes = _checked_generation_artifact(project_root, given)
    run_data = json.loads(source_bytes)
    if not isinstance(run_data, dict):
        raise ValueError("run artifact must be a JSON object")
    record = (accepted_run_to_issue_result(run_data)
              if run_data.get("status") == "accepted_on_buggy_revision"
              else rejected_run_to_issue_result(run_data))
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", record.instance_id):
        raise ValueError("instance ID is unsafe for a result filename")
    ledger = SpendLedger(source_path.parent / "ledger.jsonl")
    for attempt in run_data["attempts"]:
        analysis = attempt["analysis"]
        usage = analysis["usage"]
        cost = (usage["input_tokens"] * FIRST_RUN_INPUT_USD_PER_MILLION
                + usage["output_tokens"] * FIRST_RUN_OUTPUT_USD_PER_MILLION) / 1_000_000
        if not ledger.has_settled_response(record.instance_id, attempt["request_sha256"],
                                           analysis.get("response_id"), cost):
            raise ValueError("run attempt has no matching settled request in the spend ledger")
    source_hash = hashlib.sha256(source_bytes).hexdigest()
    result_data = asdict(record) | {"source_run_sha256": source_hash,
                                    "fixed_verification_status": "not_run"}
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
    return {"record_artifact": str(result_path), "instance_id": record.instance_id,
            "generation_accepted": record.generation_accepted, "fixed_outcome": None,
            "fixed_verification_status": "not_run", "api_requests_sent": 0}


def _fixed_one_impl(project_root: Path, given: Path, execute_generated: bool) -> dict:
    source_path, source_bytes = _checked_generation_artifact(project_root, given)
    run_data = json.loads(source_bytes)
    if not isinstance(run_data, dict) or not isinstance(run_data.get("instance_id"), str):
        raise ValueError("run artifact lacks an issue ID")
    approved = load_approved_issue(project_root / "config" / "approved_issues.json",
                                   run_data["instance_id"])
    patch_hash = verify_fixed_binding(approved)
    frozen = freeze_accepted_target(
        source_bytes, SpendLedger(source_path.parent / "ledger.jsonl"),
        expected_issue_id=approved.instance_id,
        expected_base_commit=approved.base_commit,
        expected_image_id=approved.image_id,
        frozen_sha256=read_frozen_digest(source_path),
    )
    metadata = (project_root.parent / "research" / "issue2test"
                / "issue_to_test_generation" / "results" / "swt_lite_instances.json")
    patch = load_fixed_patch(benchmark_metadata_path(project_root, approved.instance_id), approved)
    if not execute_generated:
        return {"instance_id": frozen.result.instance_id,
                "source_run_sha256": frozen.source_run_sha256,
                "frozen_target_sha256": frozen.target_sha256,
                "fixed_patch_sha256": patch_hash,
                "image_id": approved.image_id,
                "will_execute": False, "api_requests_sent": 0,
                "next_step": "Start Docker Desktop Linux engine, then rerun fixed-one with --execute-generated; no API key is needed."}
    image_check = inspect_local_image(approved.image_id)
    if image_check.get("ok") is not True:
        raise ValueError("pinned local Linux image is unavailable; no container was started")
    observed = run_fixed_target_in_container(
        ContainerPlan(approved.image_id), frozen.target_source,
        approved.base_commit, patch, patch_hash,
    )
    fixed_result = replace(frozen.result, fixed_outcome=observed.outcome,
                           runtime_seconds=frozen.result.runtime_seconds + observed.duration_seconds)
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
    return {"result_artifact": str(result_path),
            "fixed_outcome": observed.outcome.value,
            "fixed_verification_status": final_data["fixed_verification_status"],
            "fail_pass_success": fixed_result.fail_pass_success,
            "api_requests_sent": 0}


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
    intake_prompt = subparsers.add_parser("issue-prompt-intake", help="print a prompt from a frozen GitHub issue intake snapshot; no model call")
    intake_prompt.add_argument("snapshot", type=Path)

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

    for command, description in (
        ("run-one-v2", "versioned pair workflow with structural preflight"),
        ("baseline-one-v2", "versioned single-target workflow with structural preflight"),
        ("run-one-v3", "pair workflow with source-dependent oracle preflight"),
        ("baseline-one-v3", "matched single-target workflow for v3"),
        ("run-one-v4", "pair workflow with strengthened oracle preflight"),
        ("baseline-one-v4", "matched single-target workflow for v4"),
        ("run-one-v5", "pair workflow with observed candidate-error repair"),
        ("baseline-one-v5", "matched single-target workflow for v5"),
        ("run-one-v6", "pair workflow with bounded semantic oracle checks"),
        ("baseline-one-v6", "matched single-target workflow for v6"),
        ("run-one-v7", "paired generation with shared-budget target alignment review"),
        ("baseline-one-v7", "single-target generation with shared-budget alignment review"),
        ("run-one-v8", "pair workflow with literal-list contrast and short evidence quotations"),
        ("baseline-one-v8", "matched single-target workflow with short evidence quotations"),
        ("run-one-v9", "pair workflow with source-bound direct nested failure evidence"),
        ("baseline-one-v9", "matched target workflow with direct nested failure evidence"),
        ("run-one-v10", "paired workflow with control-aware repair and oracle review"),
        ("baseline-one-v10", "matched target workflow with prerequisite and oracle review"),
        ("run-one-v11", "paired workflow with literal pytest configuration-value contrasts"),
        ("baseline-one-v11", "matched target workflow with prerequisite and oracle review"),
        ("run-one-v12", "paired workflow with bounded review-contract repair and source oracle cues"),
        ("baseline-one-v12", "matched target workflow with bounded review-contract repair"),
        ("run-one-v20", "single-use bound argv contrast support"),
        ("baseline-one-v20", "matched baseline for bound argv support"),
        ("run-one-v21", "repository-grounded test context with bound argv support"),
        ("baseline-one-v21", "matched baseline with repository-grounded test context"),
        ("run-one-v22", "source-bound control repair memory and structural diagnostics"),
        ("baseline-one-v22", "matched baseline with retained target repair history"),
        ("run-one-v23", "deterministic source-bound control repair memory"),
        ("baseline-one-v23", "matched baseline with deterministic repair history"),
        ("run-one-v24", "construct a control from one typed literal trigger binding"),
        ("baseline-one-v24", "matched baseline for typed-binding pair construction"),
        ("run-one-v25", "typed paired controls with full-reproducer causal review"),
        ("baseline-one-v25", "matched baseline with full-reproducer causal review"),
        ("run-one-v26", "typed paired controls with isolated pytest child drivers"),
        ("baseline-one-v26", "matched baseline for isolated paired pytest drivers"),
        ("run-one-v37", "joint paired revision"),
        ("baseline-one-v37", "matched baseline for V37"),
        ("run-one-v36", "binding-use verification (standard tier)"),
        ("baseline-one-v36", "matched baseline for V36"),
        ("run-one-v35", "controlled budget experiment (standard tier)"),
        ("baseline-one-v35", "matched budget experiment baseline"),
        ("run-one-v34", "budget-aware concise review"),
        ("baseline-one-v34", "matched baseline for V34"),
        ("run-one-v33", "intervention effect feedback"),
        ("baseline-one-v33", "matched baseline for V33"),
        ("run-one-v32", "grounded contrast repair"),
        ("baseline-one-v32", "matched baseline for V32"),
        ("run-one-v31", "lossless repair-context compaction"),
        ("baseline-one-v31", "matched baseline for V31"),
        ("run-one-v30", "unchanged V29 method for the broader replication"),
        ("baseline-one-v30", "matched baseline for the broader replication"),
        ("run-one-v29", "fixture binding preflight and Linux execution contract"),
        ("baseline-one-v29", "matched baseline for V29"),
        ("run-one-v28", "source-bound INI controls and repair-aware scheduling"),
        ("baseline-one-v28", "matched baseline for V28"),
        ("run-one-v27", "contrast-aware target and control verification"),
        ("baseline-one-v27", "matched baseline with target-only verification"),
        ("run-one-v19", "paired target-quality checkpoints before control acceptance"),
        ("baseline-one-v19", "matched baseline for target-quality checkpoint scheduling"),
        ("run-one-v18", "invariant-first control planning with exact control edits"),
        ("baseline-one-v18", "unchanged matched baseline for the control-planning experiment"),
        ("run-one-v17", "single target plus bounded control edit"),
        ("baseline-one-v17", "matched baseline for the control-edit experiment"),
        ("run-one-v16", "v13 paired workflow with exact evidence reference IDs"),
        ("baseline-one-v16", "matched v13 baseline with exact evidence reference IDs"),
        ("run-one-v15", "paired workflow with source-constrained review quotations"),
        ("baseline-one-v15", "matched target workflow with source-constrained review quotations"),
        ("run-one-v14", "paired workflow with retained witnesses and counterfactual repair"),
        ("baseline-one-v14", "matched target workflow with retained execution witnesses"),
        ("run-one-v13", "paired workflow with observed XML root prerequisites"),
        ("baseline-one-v13", "matched target workflow with observed XML root prerequisites"),
    ):
        versioned = subparsers.add_parser(command, help=description)
        versioned.add_argument("instance_id", help="ID in config/approved_issues.json")
        versioned.add_argument("--send", action="store_true", help="authorize up to four paid model requests")
        versioned.add_argument("--execute-generated", action="store_true", help="authorize isolated Docker execution")
        versioned.add_argument("--confirm-provider-limit", action="store_true", help="confirm a provider project hard spend limit")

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

    collect = subparsers.add_parser(
        "collect-study", help="audit a declared matched study and write reproducible comparison files; no API or Docker",
    )
    collect.add_argument("manifest", type=Path)
    collect.add_argument("--reviews", type=Path,
                         help="optional completed source-bound quality-review JSONL")

    prepare_study = subparsers.add_parser(
        "prepare-study", help="select first saved runs from a declared plan; no API or Docker",
    )
    prepare_study.add_argument("plan", type=Path)
    prepare_study.add_argument("--write", action="store_true",
                               help="write the complete audited manifest once all arms are ready")

    record_run = subparsers.add_parser(
        "record-run", help="audit one accepted or rejected run into a JSONL result; no API or Docker",
    )
    record_run.add_argument("run_artifact", type=Path)

    audit_run = subparsers.add_parser(
        "audit-run", help="flag structural quality risks in a saved model run; no API or Docker",
    )
    audit_run.add_argument("run_artifact", type=Path)

    review_packet = subparsers.add_parser(
        "review-packet", help="prepare blinded target and separate control review packets; no API or Docker",
    )
    review_packet.add_argument("run_artifact", type=Path)

    fixed_one = subparsers.add_parser(
        "fixed-one", help="preview or locally evaluate a frozen accepted target with its pinned gold fix; no API call or image build",
    )
    fixed_one.add_argument("run_artifact", type=Path)
    fixed_one.add_argument("--execute-generated", action="store_true",
                           help="authorize one isolated Docker test on an ephemeral patched source tree")

    finalize_one = subparsers.add_parser(
        "finalize-one", help="record a rejected run or preview/check a frozen accepted target; no API call",
    )
    finalize_one.add_argument("run_artifact", type=Path)
    finalize_one.add_argument("--execute-generated", action="store_true",
                              help="for accepted runs, authorize one isolated fixed-code Docker check")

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
    elif args.subcommand == "prepare-study":
        project_root = Path(__file__).resolve().parents[2]
        try:
            prepared = prepare_study_manifest(project_root, args.plan)
            manifest = prepared["manifest"]
            target = (project_root / "config" / "studies" / f"{manifest['study_id']}.json"
                      if manifest is not None else None)
            if args.write and target is not None:
                rendered = json.dumps(manifest, indent=2) + "\n"
                if target.exists():
                    if target.is_symlink() or target.stat().st_size > 100_000 \
                            or target.read_text(encoding="utf-8") != rendered:
                        raise ValueError("existing study manifest differs; refusing to overwrite")
                else:
                    with target.open("x", encoding="utf-8") as handle:
                        handle.write(rendered)
                        handle.flush()
                        os.fsync(handle.fileno())
            result = {"ready": prepared["ready"], "missing": prepared["missing"],
                      "plan_sha256": prepared["plan_sha256"],
                      "manifest_path": str(target) if target is not None else None,
                      "manifest_written": bool(args.write and target is not None),
                      "api_requests_sent": 0}
        except (OSError, UnicodeError, ValueError, TypeError, KeyError, RuntimeError) as exc:
            parser.error(f"cannot prepare study ({exc}); no API or Docker request was made")
    elif args.subcommand == "collect-study":
        project_root = Path(__file__).resolve().parents[2]
        try:
            collected = collect_study(project_root, args.manifest)
            output_dir = project_root / "runs" / "comparison" / collected["study_id"]
            output_dir.mkdir(parents=True, exist_ok=True)
            output_files = {
                "baseline.jsonl": collected["baseline_jsonl"],
                "differential.jsonl": collected["differential_jsonl"],
                "summary.json": collected["summary_json"],
                "attempt_analysis.json": collected["attempt_analysis_json"],
                "manifest.sha256": collected["manifest_sha256"] + "\n",
            }
            review_summary_path = None
            if args.reviews is not None:
                reviewed = collect_study(project_root, args.manifest, args.reviews)
                review_hash = hashlib.sha256(args.reviews.read_bytes()).hexdigest()
                review_summary_path = output_dir / f"review-{review_hash[:16]}.json"
                output_files[review_summary_path.name] = reviewed["summary_json"]
            for name, content in output_files.items():
                path = output_dir / name
                if path.exists():
                    if path.stat().st_size > 5_000_000 or path.read_text(encoding="utf-8") != content:
                        raise ValueError("existing study output differs; choose a new study ID")
            for name, content in output_files.items():
                path = output_dir / name
                if not path.exists():
                    with path.open("x", encoding="utf-8") as handle:
                        handle.write(content)
                        handle.flush()
                        os.fsync(handle.fileno())
            result = {"study_id": collected["study_id"],
                      "manifest_sha256": collected["manifest_sha256"],
                      "comparison_complete": collected["summary"]["comparison_complete"],
                      "output_dir": str(output_dir),
                      "review_summary_path": (str(review_summary_path)
                                              if review_summary_path is not None else None),
                      "api_requests_sent": 0}
        except (OSError, UnicodeError, ValueError, TypeError, KeyError, RuntimeError) as exc:
            parser.error(f"cannot collect study ({exc}); no API or Docker request was made")
    elif args.subcommand == "audit-run":
        project_root = Path(__file__).resolve().parents[2]
        generation_dir = (project_root / "runs" / "generation").resolve()
        try:
            source_path = args.run_artifact.resolve(strict=True)
            if source_path.parent != generation_dir or source_path.suffix != ".json" \
                    or source_path.stat().st_size > 1_000_000:
                raise ValueError("run artifact must be a small JSON file directly in runs/generation")
            source_bytes = source_path.read_bytes()
            digest_path = source_path.with_suffix(".sha256")
            if digest_path.exists():
                if digest_path.stat().st_size > 128:
                    raise ValueError("frozen digest sidecar is too large")
                expected = digest_path.read_text(encoding="ascii").strip()
                if not re.fullmatch(r"[0-9a-f]{64}", expected) \
                        or hashlib.sha256(source_bytes).hexdigest() != expected:
                    raise ValueError("run artifact differs from its frozen digest")
            result = audit_completed_run(json.loads(source_bytes))
            result["source_run_sha256"] = hashlib.sha256(source_bytes).hexdigest()
            result["frozen_digest_verified"] = digest_path.exists()
            result["api_requests_sent"] = 0
        except (OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
            parser.error(f"cannot audit run ({exc}); no API or Docker request was made")
    elif args.subcommand == "review-packet":
        project_root = Path(__file__).resolve().parents[2]
        generation_dir = (project_root / "runs" / "generation").resolve()
        metadata = (project_root.parent / "research" / "issue2test"
                    / "issue_to_test_generation" / "results" / "swt_lite_instances.json")
        try:
            source_path = args.run_artifact.resolve(strict=True)
            if source_path.parent != generation_dir or source_path.suffix != ".json" \
                    or source_path.stat().st_size > 1_000_000:
                raise ValueError("run artifact must be a small JSON file directly in runs/generation")
            source_bytes = source_path.read_bytes()
            run_data = json.loads(source_bytes)
            if not isinstance(run_data, dict) or not isinstance(run_data.get("instance_id"), str):
                raise ValueError("run artifact lacks an issue ID")
            approved = load_approved_issue(project_root / "config" / "approved_issues.json",
                                           run_data["instance_id"])
            frozen = freeze_accepted_target(
                source_bytes, SpendLedger(generation_dir / "ledger.jsonl"),
                expected_issue_id=approved.instance_id,
                expected_base_commit=approved.base_commit,
                expected_image_id=approved.image_id,
                frozen_sha256=read_frozen_digest(source_path),
            )
            issue = load_public_issue_context(benchmark_metadata_path(project_root, approved.instance_id), approved.instance_id)
            if issue.repo != approved.repo or issue.base_commit != approved.base_commit:
                raise ValueError("public issue differs from the approved binding")
            packets = build_review_packets(run_data, issue, frozen.source_run_sha256)
            output_dir = project_root / "runs" / "review_packets"
            output_dir.mkdir(parents=True, exist_ok=True)
            paths: dict[str, str] = {}
            for kind, content in packets.items():
                path = output_dir / f"{issue.instance_id}-{frozen.source_run_sha256[:16]}-{kind}.md"
                if path.exists():
                    if path.stat().st_size > 100_000 or path.read_text(encoding="utf-8") != content:
                        raise ValueError("existing review packet differs; refusing to overwrite")
                else:
                    with path.open("x", encoding="utf-8") as handle:
                        handle.write(content)
                        handle.flush()
                        os.fsync(handle.fileno())
                paths[kind] = str(path)
            result = {"instance_id": issue.instance_id,
                      "source_run_sha256": frozen.source_run_sha256,
                      "packets": paths, "api_requests_sent": 0,
                      "fixed_result_included": False}
        except (OSError, UnicodeError, ValueError, TypeError, KeyError, RuntimeError) as exc:
            parser.error(f"cannot prepare review packet ({exc}); no API or Docker request was made")
    elif args.subcommand == "record-run":
        try:
            result = _record_run_impl(Path(__file__).resolve().parents[2], args.run_artifact)
        except (OSError, UnicodeError, ValueError, TypeError, KeyError, RuntimeError) as exc:
            parser.error(f"cannot record run ({exc}); no API or Docker request was made")
    elif args.subcommand == "fixed-one":
        try:
            result = _fixed_one_impl(Path(__file__).resolve().parents[2],
                                     args.run_artifact, args.execute_generated)
        except (OSError, UnicodeError, ValueError, TypeError, KeyError, RuntimeError) as exc:
            parser.error(f"fixed verification unavailable ({exc}); no API request was made")
    elif args.subcommand == "finalize-one":
        project_root = Path(__file__).resolve().parents[2]
        try:
            _, source_bytes = _checked_generation_artifact(project_root, args.run_artifact)
            run_data = json.loads(source_bytes)
            if not isinstance(run_data, dict):
                raise ValueError("run artifact must be a JSON object")
            if run_data.get("status") == "accepted_on_buggy_revision":
                result = _fixed_one_impl(project_root, args.run_artifact,
                                         args.execute_generated)
                result["finalization_route"] = "fixed_check"
                if not args.execute_generated:
                    result["next_step"] = (
                        "Rerun finalize-one with --execute-generated for one isolated "
                        "fixed-code check; no API key is needed."
                    )
            else:
                result = _record_run_impl(project_root, args.run_artifact)
                result["finalization_route"] = "rejected_record"
        except (OSError, UnicodeError, ValueError, TypeError, KeyError, RuntimeError) as exc:
            parser.error(f"cannot finalize run ({exc}); no API request was made")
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
        issue = load_public_issue_context(benchmark_metadata_path(project_root, args.instance_id), args.instance_id)
        instructions = (project_root / "prompts" / "pair_generation_issue_only_v1.txt").read_text(encoding="utf-8")
        sys.stdout.write(render_pair_prompt(instructions, issue))
        return
    elif args.subcommand == "issue-prompt-intake":
        project_root = Path(__file__).resolve().parents[2]
        try:
            issue = load_issue_snapshot(project_root, args.snapshot)
        except (OSError, UnicodeError, ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
            parser.error(f"invalid issue intake snapshot ({exc})")
        instructions = (project_root / "prompts" / "pair_generation_issue_only_v1.txt").read_text(encoding="utf-8")
        sys.stdout.write(render_pair_prompt(instructions, issue))
        return
    elif args.subcommand == "generate-one":
        project_root = Path(__file__).resolve().parents[2]
        metadata = project_root.parent / "research" / "issue2test" / "issue_to_test_generation" / "results" / "swt_lite_instances.json"
        issue = load_public_issue_context(benchmark_metadata_path(project_root, args.instance_id), args.instance_id)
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
                                     transport=post_once, archive_requests=True)(payload)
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
            issue_id = approved_issue_id(args.instance_id)
            approved = load_approved_issue(project_root / "config" / "approved_issues.json",
                                           issue_id)
        except (OSError, UnicodeError, ValueError, json.JSONDecodeError) as exc:
            parser.error(f"issue is not approved for this runner ({exc}); no request was sent")
        metadata = project_root.parent / "research" / "issue2test" / "issue_to_test_generation" / "results" / "swt_lite_instances.json"
        issue = load_public_issue_context(benchmark_metadata_path(project_root, issue_id), issue_id)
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
    elif args.subcommand in {"run-one", "baseline-one", "run-one-v2", "baseline-one-v2",
                             "run-one-v3", "baseline-one-v3",
                             "run-one-v4", "baseline-one-v4", "run-one-v5", "baseline-one-v5", "run-one-v6", "baseline-one-v6", "run-one-v7", "baseline-one-v7", "run-one-v8", "baseline-one-v8", "run-one-v9", "baseline-one-v9", "run-one-v10", "baseline-one-v10", "run-one-v11", "baseline-one-v11", "run-one-v12", "baseline-one-v12", "run-one-v13", "baseline-one-v13", "run-one-v14", "baseline-one-v14", "run-one-v15", "baseline-one-v15", "run-one-v16", "baseline-one-v16", "run-one-v17", "baseline-one-v17", "run-one-v18", "baseline-one-v18", "run-one-v19", "baseline-one-v19", "run-one-v20", "baseline-one-v20", "run-one-v21", "baseline-one-v21", "run-one-v22", "baseline-one-v22", "run-one-v23", "baseline-one-v23", "run-one-v24", "baseline-one-v24", "run-one-v25", "baseline-one-v25", "run-one-v26", "baseline-one-v26", "run-one-v27", "baseline-one-v27", "run-one-v28", "baseline-one-v28", "run-one-v29", "baseline-one-v29", "run-one-v30", "baseline-one-v30", "run-one-v31", "baseline-one-v31", "run-one-v32", "baseline-one-v32", "run-one-v33", "baseline-one-v33", "run-one-v34", "baseline-one-v34", "run-one-v35", "baseline-one-v35", "run-one-v36", "baseline-one-v36", "run-one-v37", "baseline-one-v37"}:
        baseline_mode = args.subcommand.startswith("baseline-one")
        validation_profile = ("v37" if args.subcommand.endswith("-v37") else "v36" if args.subcommand.endswith("-v36") else "v35" if args.subcommand.endswith("-v35") else "v34" if args.subcommand.endswith("-v34") else "v33" if args.subcommand.endswith("-v33") else "v32" if args.subcommand.endswith("-v32") else "v31" if args.subcommand.endswith("-v31") else
                              "v30" if args.subcommand.endswith("-v30") else
                              "v29" if args.subcommand.endswith("-v29") else
                              "v28" if args.subcommand.endswith("-v28") else
                              "v27" if args.subcommand.endswith("-v27") else
                              "v26" if args.subcommand.endswith("-v26") else
                              "v25" if args.subcommand.endswith("-v25") else
                              "v24" if args.subcommand.endswith("-v24") else
                              "v23" if args.subcommand.endswith("-v23") else
                              "v22" if args.subcommand.endswith("-v22") else
                              "v21" if args.subcommand.endswith("-v21") else
                              "v20" if args.subcommand.endswith("-v20") else
                              "v19" if args.subcommand.endswith("-v19") else
                              "v18" if args.subcommand.endswith("-v18") else
                              "v17" if args.subcommand.endswith("-v17") else
                              "v16" if args.subcommand.endswith("-v16") else
                              "v15" if args.subcommand.endswith("-v15") else
                              "v14" if args.subcommand.endswith("-v14") else
                              "v13" if args.subcommand.endswith("-v13") else
                              "v12" if args.subcommand.endswith("-v12") else
                              "v11" if args.subcommand.endswith("-v11") else
                              "v10" if args.subcommand.endswith("-v10") else
                              "v9" if args.subcommand.endswith("-v9") else
                              "v8" if args.subcommand.endswith("-v8") else
                              "v7" if args.subcommand.endswith("-v7") else
                              "v6" if args.subcommand.endswith("-v6") else
                              "v5" if args.subcommand.endswith("-v5") else
                              "v4" if args.subcommand.endswith("-v4") else
                              "v3" if args.subcommand.endswith("-v3") else
                              "v2" if args.subcommand.endswith("-v2") else "v1")
        project_root = Path(__file__).resolve().parents[2]
        try:
            issue_id = approved_issue_id(args.instance_id)
            approved = load_approved_issue(project_root / "config" / "approved_issues.json",
                                           issue_id)
        except (OSError, UnicodeError, ValueError, json.JSONDecodeError) as exc:
            parser.error(f"issue is not approved for this runner ({exc}); no request was sent")
        metadata = project_root.parent / "research" / "issue2test" / "issue_to_test_generation" / "results" / "swt_lite_instances.json"
        issue = load_public_issue_context(benchmark_metadata_path(project_root, issue_id), issue_id)
        if issue.base_commit != approved.base_commit or issue.repo != approved.repo:
            parser.error("issue metadata differs from the approved image binding; no request was sent")
        prefix = "target" if baseline_mode else "pair"
        initial = (project_root / "prompts" / f"{prefix}_generation_issue_only_{validation_profile}.txt").read_text(encoding="utf-8")
        revision = (project_root / "prompts" / f"{prefix}_revision_issue_only_{validation_profile}.txt").read_text(encoding="utf-8")
        schema = json.loads((project_root / "schemas" / f"{'pair_joint' if validation_profile == 'v37' and not baseline_mode else 'pair_binding_ini' if validation_profile in {'v28', 'v29', 'v30', 'v31', 'v32', 'v33', 'v34', 'v35', 'v36', "v37"} and not baseline_mode else 'pair_binding' if validation_profile in {'v24', 'v25', 'v26', 'v27', 'v28', 'v29', 'v30', 'v31', 'v32', 'v33', 'v34', 'v35', 'v36', "v37"} and not baseline_mode else 'pair_edit' if validation_profile in {'v17', 'v18', 'v19', 'v20', 'v21', 'v22', 'v23', 'v24', 'v25', 'v26', 'v27', 'v28', 'v29', 'v30', 'v31', 'v32', 'v33', 'v34', 'v35', 'v36', "v37"} and not baseline_mode else prefix}_candidate.schema.json").read_text(encoding="utf-8"))
        config = OneShotConfig(
            FIRST_RUN_MODEL, 60_000, 4_000, 0.025,
            FIRST_RUN_INPUT_USD_PER_MILLION, FIRST_RUN_OUTPUT_USD_PER_MILLION,
        )
        output_dir = project_root / "runs" / "generation"
        runs_dir = project_root / "runs"
        if runs_dir.is_symlink() or (runs_dir.exists() and
                (not runs_dir.is_dir() or
                 runs_dir.resolve(strict=True).parent != project_root.resolve(strict=True))) \
                or output_dir.is_symlink() or (output_dir.exists() and not output_dir.is_dir()):
            parser.error("generation artifact directory is invalid; no request was sent")
        from .budget_experiment import project_ledger_options
        ledger = SpendLedger(output_dir / "ledger.jsonl", **project_ledger_options(validation_profile))
        resume_seed = None
        source_context = None
        if validation_profile in {"v2", "v3", "v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
            try:
                source_context = retrieve_buggy_source_context(
                    ContainerPlan(approved.image_id), issue,
                    **({"validation_profile": validation_profile} if validation_profile in {"v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} else {}),
                )
            except (OSError, RuntimeError, ValueError, TypeError) as exc:
                parser.error(f"buggy-source context retrieval failed ({exc}); no API request was sent")
        if not baseline_mode and validation_profile == "v1" and args.resume_artifact is not None:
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
                source_context=source_context,
                format_name="target_candidate" if baseline_mode else "pair_candidate",
            )
        flags = (args.send, args.execute_generated, args.confirm_provider_limit)
        if not any(flags):
            result = {
                "instance_id": issue.instance_id, "will_send": False,
                "configuration": "baseline" if baseline_mode else "differential",
                "validation_profile": validation_profile,
                "source_context_files": ([item["path"] for item in source_context["files"]]
                                         if source_context is not None else []),
                "model": FIRST_RUN_MODEL, "image_id": approved.image_id,
                "runner": approved.runner,
                "first_request": first_preview, "max_calls": 3 if resume_seed else 4,
                "per_issue_local_budget_usd": 0.05, "project_ledger_cap_usd": ledger.max_cost_usd,
                "resuming_prior_attempt": resume_seed is not None,
                "next_step": "Set a provider project hard spend limit, provide OPENAI_API_KEY, then use --send --execute-generated --confirm-provider-limit.",
            }
        else:
            if not all(flags):
                parser.error("live run requires --send --execute-generated --confirm-provider-limit together; no request was sent")
            api_key = (os.environ.get("OPENAI_API_KEY") or "").strip()
            if not api_key:
                parser.error("OPENAI_API_KEY is not set; no request was sent")
            output_dir.mkdir(parents=True, exist_ok=True)
            try:
                with paid_generation_lock(output_dir / "batch.lock",
                                          os.environ.get("DIFF_FEEDBACK_BATCH_PID")):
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
                    sender = DurableSender(ledger, issue.instance_id, config, api_key, transport=post_once, archive_requests=True)
                    if baseline_mode:
                        run = run_baseline_with_callbacks(
                            issue, initial, revision, schema, config,
                            BudgetLimits(4, 60_000, 16_000, 0.05),
                            send_request=sender,
                            execute_target=lambda source, number: run_member_in_container(
                                plan, source, issue.base_commit, "target",
                                evidence_profile=("v13" if validation_profile in {"v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} else "v5" if validation_profile in {"v6", "v7", "v8", "v9", "v10", "v11", "v12"} else
                                                  "v2" if validation_profile in {"v3", "v4"} else validation_profile),
                            ),
                            validation_profile=validation_profile,
                            source_context=source_context,
                        )
                    else:
                        run = run_issue_with_callbacks(
                            issue, initial, revision, schema, config,
                            BudgetLimits(4, 60_000, 16_000, 0.05),
                            send_request=sender,
                            execute_pair=lambda pair, number: run_pair_in_container(
                                plan, pair, issue.instance_id, number, issue.base_commit,
                                evidence_profile=("v13" if validation_profile in {"v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} else "v5" if validation_profile in {"v6", "v7", "v8", "v9", "v10", "v11", "v12"} else
                                                  "v2" if validation_profile in {"v3", "v4"} else validation_profile),
                            ),
                            resume_seed=resume_seed,
                            validation_profile=validation_profile,
                            source_context=source_context,
                        )
                    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
                    label = (("baseline" if baseline_mode else "run")
                             + (f"-{validation_profile}" if validation_profile != "v1" else ""))
                    output_path = save_generation_run(
                        output_dir, f"{issue.instance_id}-{label}-{stamp}-{uuid4().hex[:8]}.json",
                        run.to_dict() | {
                            "repo": approved.repo,
                            "base_commit": approved.base_commit,
                            "image_id": approved.image_id,
                            "validation_profile": validation_profile,
                            **({"buggy_source_context": source_context}
                               if source_context is not None else {}),
                        })
                    result = {"artifact": str(output_path), "status": run.status,
                              "calls": run.usage.calls, "estimated_cost_from_usage_usd": run.usage.cost_usd,
                              "attempts": len(run.attempts),
                              "new_calls": run.usage.calls - (1 if resume_seed else 0),
                              "new_estimated_cost_from_usage_usd": (
                                  run.usage.cost_usd - resume_usage.cost_usd if resume_seed
                                  else run.usage.cost_usd
                              )}
            except LiveGenerationLockError as exc:
                parser.error(f"{exc}; no request was sent")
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

