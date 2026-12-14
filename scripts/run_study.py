"""Run or inspect every declared post-pilot study arm, then collect its outputs.

Default mode is an offline status preview. Live mode is sequential and resumes
from the first saved run; it never regenerates an arm with an existing run.
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from differential_feedback.spend_ledger import SpendLedger  # noqa: E402
from differential_feedback.study_preparation import prepare_study_manifest  # noqa: E402
from differential_feedback.study_inputs import validate_v4_input_bundle  # noqa: E402
from differential_feedback.budget_experiment import project_ledger_options  # noqa: E402
from run_v2_arm import _private_key  # noqa: E402


@contextmanager
def _batch_lock():
    """Prevent two batch launchers from scheduling the same paid arm."""
    directory = ROOT / "runs" / "generation"
    if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
        raise ValueError("generation directory is linked or invalid")
    directory.mkdir(exist_ok=True)
    path = directory / "batch.lock"
    try:
        handle = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        raise RuntimeError("another batch lock exists; inspect its owner and ledger before retry") from None
    try:
        os.write(handle, f"pid={os.getpid()}\n".encode("ascii"))
        yield
    finally:
        os.close(handle)
        path.unlink()


def _first_run(issue_id: str, arm: str, profile: str = "v2") -> Path:
    label = "baseline" if arm == "baseline" else "run"
    pattern = re.compile(rf"{re.escape(issue_id)}-{label}-{re.escape(profile)}-"
                         r"[0-9]{8}T[0-9]{6}Z-[0-9a-f]{8}\.json\Z")
    directory = ROOT / "runs" / "generation"
    matches = sorted(path for path in directory.glob(f"{issue_id}-{label}-{profile}-*.json")
                     if pattern.fullmatch(path.name))
    if not matches:
        raise ValueError(f"no saved generation for {issue_id} {arm}")
    if matches[0].is_symlink() or matches[0].stat().st_size > 1_000_000:
        raise ValueError("first generation artifact is linked or oversized")
    return matches[0]


def _command(argv: list[str], *, key: str | None = None) -> None:
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(ROOT / "src")
    environment.pop("OPENAI_API_KEY", None)
    if key is not None:
        environment["OPENAI_API_KEY"] = key
        environment["DIFF_FEEDBACK_BATCH_PID"] = str(os.getpid())
    result = subprocess.run([sys.executable, *argv], cwd=ROOT,
                            env=environment, check=False)
    if result.returncode:
        raise RuntimeError(f"command failed (exit {result.returncode}); inspect artifacts and ledger before retry")


def _offline_json_command(argv: list[str]) -> dict:
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(ROOT / "src")
    environment.pop("OPENAI_API_KEY", None)
    result = subprocess.run([sys.executable, "-m", "differential_feedback.cli", *argv],
                            cwd=ROOT, env=environment, check=False, capture_output=True,
                            text=True, timeout=180)
    if result.returncode or len(result.stdout) > 100_000:
        raise RuntimeError(f"offline {argv[0]} check failed")
    data = json.loads(result.stdout)
    if not isinstance(data, dict) or not (
            data.get("api_requests_sent") == 0 if argv[0] == "verify-issue"
            else data.get("will_send") is False):
        raise ValueError("offline check returned an invalid contract")
    return data


def _preflight(plan: dict, missing: dict[tuple[str, str], str]) -> dict:
    ledger = SpendLedger(ROOT / "runs" / "generation" / "ledger.jsonl",
                         **project_ledger_options(plan.get('validation_profile', 'v2')))
    state = ledger.state()
    new_arms = sum(stage == "generation" for stage in missing.values())
    issues = []
    for issue_id in plan["instance_ids"]:
        image_ready = False
        context_ready = False
        reason = None
        try:
            checked = _offline_json_command(["verify-issue", issue_id])
            image_ready = checked.get("ready_for_live_buggy_run") is True
            if image_ready:
                preview = _offline_json_command([f"run-one-{plan['validation_profile']}", issue_id])
                context_ready = (preview.get("will_send") is False and
                                 preview.get("validation_profile") == plan["validation_profile"] and
                                 preview.get("instance_id") == issue_id)
            if not image_ready or not context_ready:
                reason = "pinned image smoke or source-context preview failed"
        except (OSError, UnicodeError, ValueError, RuntimeError,
                subprocess.TimeoutExpired, json.JSONDecodeError):
            reason = "offline image or source-context command failed"
        issues.append({"instance_id": issue_id, "image_ready": image_ready,
                       "source_context_ready": context_ready, "reason": reason})
    remaining_calls = ledger.max_calls - state.calls
    remaining_usd = ledger.max_cost_usd - state.cost_usd
    worst_case_calls = new_arms * 4
    worst_case_usd = new_arms * 0.05
    return {"study_id": plan["study_id"], "issues": issues,
            "missing_generation_arms": new_arms,
            "local_budget": {"pending_request": state.pending_id is not None,
                             "remaining_calls": remaining_calls,
                             "remaining_usd": round(remaining_usd, 8),
                             "worst_case_calls": worst_case_calls,
                             "worst_case_usd": round(worst_case_usd, 8),
                             "can_cover_worst_case": (remaining_calls >= worst_case_calls
                                                      and remaining_usd >= worst_case_usd)},
            "ready_for_live": (state.pending_id is None and
                               all(item["image_ready"] and item["source_context_ready"]
                                   for item in issues) and
                               remaining_calls >= worst_case_calls and
                               remaining_usd >= worst_case_usd),
            "api_requests_sent": 0, "image_pull_or_build": False}


def _stages(plan: Path, expected_hash: str | None = None) -> tuple[dict, dict[tuple[str, str], str]]:
    prepared = prepare_study_manifest(ROOT, plan)
    if expected_hash is not None and prepared["plan_sha256"] != expected_hash:
        raise ValueError("declared study plan changed during the batch")
    missing = {(row["instance_id"], row["arm"]): row["stage"]
               for row in prepared["missing"]}
    # A saved record-run result may be audit-valid but still lack the fixed
    # check. The study collector allows such unresolved records; this runner
    # should finish the check before calling an arm complete.
    for issue in prepared.get("selections", []):
        for arm in ("baseline", "differential"):
            selection = issue.get(arm)
            if selection is None:
                continue
            result_path = ROOT / selection["result_artifact"]
            result = json.loads(result_path.read_text(encoding="utf-8"))
            if result.get("generation_accepted") is True and \
                    result.get("fixed_verification_status") == "not_run":
                missing[(issue["instance_id"], arm)] = "finalize-one"
    if missing:
        prepared["ready"] = False
    return prepared, missing


def _bind_live_plan(plan: dict, plan_hash: str, order: list[tuple[str, str]],
                    missing: dict[tuple[str, str], str], ledger: SpendLedger) -> int:
    """Bind a fresh batch before calls; reject unbound partial reuse."""
    directory = ROOT / "runs" / "generation" / "batch_plans"
    if directory.is_symlink():
        raise ValueError("batch plan directory may not be linked")
    directory.mkdir(exist_ok=True)
    path = directory / f"{plan['study_id']}.json"
    if path.is_symlink():
        raise ValueError("batch plan binding may not be linked")
    if path.exists():
        if path.stat().st_size > 10_000:
            raise ValueError("batch plan binding is oversized")
        binding = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(binding, dict) or set(binding) != {
            "plan_sha256", "study_id", "starting_ledger_calls",
        } or binding["plan_sha256"] != plan_hash \
                or binding["study_id"] != plan["study_id"] \
                or type(binding["starting_ledger_calls"]) is not int \
                or binding["starting_ledger_calls"] < 0:
            raise ValueError("batch plan binding differs from declared plan")
        return binding["starting_ledger_calls"]
    if any(missing.get(pair) != "generation" for pair in order):
        raise ValueError("unbound partial study has saved v2 arms; finish it manually because the batch cannot safely adopt them")
    calls = ledger.state().calls
    encoded = json.dumps({"plan_sha256": plan_hash, "study_id": plan["study_id"],
                          "starting_ledger_calls": calls}, sort_keys=True, indent=2) + "\n"
    with path.open("x", encoding="utf-8") as handle:
        handle.write(encoded)
        handle.flush()
        os.fsync(handle.fileno())
    return calls


def _check_unattributed_requests(issue_ids: list[str], starting_calls: int,
                                 profile: str = "v2") -> None:
    """A settled request without a run artifact must never be sent again."""
    ledger_path = ROOT / "runs" / "generation" / "ledger.jsonl"
    if not ledger_path.exists():
        return
    if ledger_path.stat().st_size > 1_000_000:
        raise ValueError("spend ledger is oversized")
    events = [json.loads(line) for line in ledger_path.read_text(encoding="utf-8").splitlines()]
    reservations = [event for event in events if event.get("kind") == "reserve"]
    if starting_calls > len(reservations):
        raise ValueError("spend ledger predates the batch binding")
    settled = {event["request_id"]: event.get("response_id")
               for event in events if event.get("kind") == "settle"}
    attributed: set[tuple[str, str, str]] = set()
    generation = ROOT / "runs" / "generation"
    for issue_id in issue_ids:
        for path in generation.glob(f"{issue_id}-*.json"):
            if f"-{profile}-" not in path.name:
                continue
            if path.is_symlink() or path.stat().st_size > 1_000_000:
                raise ValueError("saved generation is linked or oversized")
            run = json.loads(path.read_text(encoding="utf-8"))
            if run.get("instance_id") != issue_id or run.get("validation_profile") != profile:
                raise ValueError("saved generation has a mismatched issue or profile")
            for attempt in run.get("attempts", []):
                if isinstance(attempt, dict) and isinstance(attempt.get("request_sha256"), str) \
                        and isinstance(attempt.get("analysis"), dict) \
                        and isinstance(attempt["analysis"].get("response_id"), str):
                    attributed.add((issue_id, attempt["request_sha256"],
                                    attempt["analysis"]["response_id"]))
    for reservation in reservations[starting_calls:]:
        issue_id = reservation.get("issue_id")
        if issue_id in issue_ids and (issue_id, reservation.get("request_sha256"),
                                      settled.get(reservation.get("request_id"))) not in attributed:
            raise RuntimeError("a batch API request lacks a saved generation artifact; inspect ledger before retry")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path, help="declared config/studies/*.plan.json")
    parser.add_argument("--live", action="store_true",
                        help="run missing arms with paid requests, then finalize and collect")
    parser.add_argument("--collect", action="store_true",
                        help="offline: collect and render a completed study")
    parser.add_argument("--preflight", action="store_true",
                        help="offline: smoke-check each pinned image, source context, and local budget")
    parser.add_argument("--provider-limit-confirmed", action="store_true",
                        help="confirm an active provider project hard spend limit")
    args = parser.parse_args()
    if args.provider_limit_confirmed and not args.live:
        parser.error("--provider-limit-confirmed requires --live")
    if args.live and not args.provider_limit_confirmed:
        parser.error("--live requires --provider-limit-confirmed")
    if args.live and args.collect:
        parser.error("choose --live or --collect")
    if args.preflight and (args.live or args.collect):
        parser.error("--preflight is separate from --live and --collect")
    try:
        prepared, missing = _stages(args.plan)
        raw_plan = args.plan.read_bytes()
        if sha256(raw_plan).hexdigest() != prepared["plan_sha256"]:
            raise ValueError("declared study plan changed during preview")
        plan = json.loads(raw_plan)
        if plan["validation_profile"] not in {"v2", "v3", "v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
            raise ValueError("batch runner supports v2-v31 plans only")
        if plan["validation_profile"] in {"v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} and (args.preflight or args.live):
            validate_v4_input_bundle(ROOT, plan, check_current=True)
        order = [(issue_id, arm)
                 for index, issue_id in enumerate(plan["instance_ids"])
                 for arm in (("baseline", "differential") if index % 2 == 0
                             else ("differential", "baseline"))]
        print(json.dumps({"study_id": plan["study_id"],
                          "mode": ("live" if args.live else "collect" if args.collect
                                   else "preflight" if args.preflight else "preview"),
                          "arms": [{"instance_id": issue_id, "arm": arm,
                                    "stage": missing.get((issue_id, arm), "complete")}
                                   for issue_id, arm in order],
                          "ready": prepared["ready"],
                          "api_requests_sent": 0 if not args.live else None}, indent=2), flush=True)
        if args.preflight:
            report = _preflight(plan, missing)
            print(json.dumps(report, indent=2), flush=True)
            return 0 if report["ready_for_live"] else 1
        if not args.live and not args.collect:
            return 0
        if args.live:
            with _batch_lock():
                _run_live(args.plan, plan, order, prepared, missing)
        prepared, missing = _stages(args.plan, prepared["plan_sha256"])
        if not prepared["ready"] or missing:
            raise RuntimeError("study is incomplete after processing all arms")
        _command(["-m", "differential_feedback.cli", "prepare-study",
                  str(args.plan), "--write"])
        manifest = ROOT / "config" / "studies" / f"{plan['study_id']}.json"
        _command(["-m", "differential_feedback.cli", "collect-study", str(manifest)])
        _command(["scripts/render_study_report.py", str(manifest), "--write"])
        _command(["scripts/export_study_targets.py", str(manifest), "--write"])
        print(json.dumps({"study_id": plan["study_id"], "ready": True,
                          "manifest": str(manifest),
                          "report": str(ROOT / "runs" / "comparison" / plan["study_id"]
                                        / "report-mechanical.md")}, indent=2))
        return 0
    except (OSError, UnicodeError, ValueError, TypeError, KeyError,
            RuntimeError, json.JSONDecodeError) as exc:
        parser.error(f"study stopped: {exc}")
    return 2


def _run_live(plan_path: Path, plan: dict, order: list[tuple[str, str]],
              prepared: dict, missing: dict[tuple[str, str], str]) -> None:
    ledger = SpendLedger(ROOT / "runs" / "generation" / "ledger.jsonl",
                         **project_ledger_options(plan.get('validation_profile', 'v2')))
    ledger_state = ledger.state()
    if ledger_state.pending_id is not None:
        raise RuntimeError("spend ledger has an uncertain request; reconcile before running")
    starting_calls = None
    new_arms = sum(stage == "generation" for stage in missing.values())
    if new_arms:
        if ledger.max_calls - ledger_state.calls < new_arms * 4 or \
                ledger.max_cost_usd - ledger_state.cost_usd < new_arms * 0.05:
            raise ValueError("local spend ledger cannot cover the declared worst-case arm budgets")
        starting_calls = _bind_live_plan(plan, prepared["plan_sha256"],
                                         order, missing, ledger)
    key = None
    for issue_id, arm in order:
        prepared, missing = _stages(plan_path, prepared["plan_sha256"])
        stage = missing.get((issue_id, arm))
        if stage == "generation":
            if plan["validation_profile"] in {"v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
                validate_v4_input_bundle(ROOT, plan, check_current=True)
            if starting_calls is None:
                raise ValueError("paid generation requires a bound batch plan")
            _check_unattributed_requests(plan["instance_ids"], starting_calls,
                                         plan["validation_profile"])
            if key is None:
                key = _private_key(ROOT / ".env")
            print(f"Generating {issue_id} {arm}", flush=True)
            command = ("baseline-one-" if arm == "baseline" else "run-one-") + plan["validation_profile"]
            _command(["-m", "differential_feedback.cli", command, issue_id,
                      "--send", "--execute-generated", "--confirm-provider-limit"], key=key)
            _, missing = _stages(plan_path, prepared["plan_sha256"])
            stage = missing.get((issue_id, arm))
            if stage != "finalize-one":
                raise RuntimeError("generation did not leave exactly one auditable arm to finalize")
        if plan['validation_profile'] == 'v37':
            if stage not in {None, 'finalize-one'}:
                raise RuntimeError('generation phase left an unexpected stage')
            continue  # No official fix is executed until ALL generation finishes.
        if stage == "finalize-one":
            print(f"Finalizing {issue_id} {arm}", flush=True)
            _command(["-m", "differential_feedback.cli", "finalize-one",
                      str(_first_run(issue_id, arm, plan["validation_profile"])),
                      "--execute-generated"])
            _, missing = _stages(plan_path, prepared["plan_sha256"])
            if (issue_id, arm) in missing:
                raise RuntimeError("finalization did not produce an audited result")
        elif stage is not None:
            raise RuntimeError(f"unknown stage: {stage}")
    if plan['validation_profile'] == 'v37':
        _v37_generation_barrier(plan_path, plan, order, prepared['plan_sha256'])
        for issue_id, arm in order:
            _, remaining = _stages(plan_path, prepared['plan_sha256'])
            stage = remaining.get((issue_id, arm))
            if stage == 'finalize-one':
                print(f"Finalizing {issue_id} {arm}", flush=True)
                _command(['-m', 'differential_feedback.cli', 'finalize-one',
                    str(_first_run(issue_id, arm, plan['validation_profile'])), '--execute-generated'])
                _, remaining = _stages(plan_path, prepared['plan_sha256'])
                if (issue_id, arm) in remaining:
                    raise RuntimeError('finalization did not produce an audited result')
            elif stage is not None:
                raise RuntimeError('generation cannot restart after the evaluation barrier')


def _v37_generation_barrier(plan_path, plan, order, plan_hash):
    """Bind every first generation artifact before official-fix execution.

    Resuming evaluation must see the exact same plan and generation bytes.
    Creation is exclusive; a partial/corrupt barrier never silently overwrites.
    """
    _, remaining = _stages(plan_path, plan_hash)
    if any(stage != 'finalize-one' for stage in remaining.values()):
        raise RuntimeError('official-fix evaluation requires completed generation for every arm')
    artifacts = []
    for issue_id, arm in order:
        path = _first_run(issue_id, arm, plan['validation_profile'])
        artifacts.append({'instance_id': issue_id, 'arm': arm,
            'path': path.relative_to(ROOT).as_posix(), 'sha256': sha256(path.read_bytes()).hexdigest()})
    barrier = {'version': 1, 'plan_sha256': plan_hash, 'generation_artifacts': artifacts}
    directory = ROOT / 'runs/generation/batch_plans'
    path = directory / f"{plan['study_id']}.generation_complete.json"
    if directory.is_symlink() or path.is_symlink():
        raise ValueError('generation barrier may not be linked')
    directory.mkdir(exist_ok=True)
    if path.exists():
        if path.stat().st_size > 100_000 or json.loads(path.read_text()) != barrier:
            raise RuntimeError('generation completion barrier changed')
    else:
        with path.open('x', encoding='utf-8') as handle:
            json.dump(barrier, handle, sort_keys=True, indent=2)
            handle.write('\n'); handle.flush(); os.fsync(handle.fileno())
    print(json.dumps({'generation_complete': True, 'arms': len(artifacts),
        'barrier': str(path), 'official_fix_phase': 'starting'}), flush=True)


if __name__ == "__main__":
    raise SystemExit(main())
