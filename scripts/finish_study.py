"""Finish all source-bound offline outputs for an already completed study.

This command never sends model requests or starts Docker. It resumes safely:
each child refuses to overwrite output bytes that differ from audited inputs.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
_ID = re.compile(r"[a-z][a-z0-9_]{0,39}\Z")


def _run(script: str, target: Path, *, extra_args: tuple[str, ...] = ()) -> None:
    environment = os.environ.copy()
    environment.pop("OPENAI_API_KEY", None)
    environment["PYTHONPATH"] = str(ROOT / "src")
    arguments = [sys.executable, str(ROOT / "scripts" / script), str(target),
                 "--collect" if script == "run_study.py" else "--write", *extra_args]
    result = subprocess.run(arguments, cwd=ROOT, env=environment,
                            capture_output=True, text=True, check=False,
                            timeout=300)
    if result.returncode or len(result.stdout) > 200_000:
        raise RuntimeError(f"offline {script} failed (exit {result.returncode}); "
                           "inspect its source-bound outputs before retrying")


def finish_study(plan_path: Path, *, execution_coverage: bool = False, allow_unclear: bool = False) -> dict:
    if plan_path.is_symlink() or not plan_path.is_file() \
            or plan_path.stat().st_size > 100_000:
        raise ValueError("study plan is linked, missing, or oversized")
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    study_id = plan.get("study_id") if isinstance(plan, dict) else None
    if not isinstance(study_id, str) or not _ID.fullmatch(study_id):
        raise ValueError("study plan has an invalid identifier")
    manifest = ROOT / "config" / "studies" / f"{study_id}.json"
    _run("run_study.py", plan_path)
    for script in ("render_study_diagnostics.py", "audit_study_retrieval.py",
                   "audit_study_controls.py", "prepare_study_review.py"):
        if script == "prepare_study_review.py" and allow_unclear:
            _run(script, manifest, extra_args=("--allow-unclear",))
        else:
            _run(script, manifest)
    if execution_coverage:
        _run("audit_study_execution.py", manifest)
    suffix = "review_uncertainty_template" if allow_unclear else "review_template"
    result = {"study_id": study_id,
            "manifest": str(manifest),
            "mechanical_report": str(ROOT / "runs" / "comparison" / study_id
                                     / "report-mechanical.md"),
            "diagnostic_report": str(ROOT / "runs" / "comparison" / study_id
                                     / "report-diagnostics.md"),
            "retrieval_audit": str(ROOT / "runs" / "comparison" / study_id
                                   / "retrieval_audit.md"),
            "review_template": str(ROOT / "docs" / f"{study_id}_{suffix}.md"),
            "api_requests_sent": 0}
    if execution_coverage:
        result["execution_coverage_reports"] = str(ROOT / "runs/comparison" / study_id / "execution-coverage-*.md")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path, help="completed study *.plan.json")
    parser.add_argument("--execution-coverage", action="store_true", help="add explicit generation/execution denominator reports")
    parser.add_argument("--allow-unclear", action="store_true", help="prepare a separate uncertainty-aware review worksheet")
    args = parser.parse_args()
    try:
        print(json.dumps(finish_study(args.plan, execution_coverage=args.execution_coverage,
                                      allow_unclear=args.allow_unclear), indent=2))
        return 0
    except (OSError, UnicodeError, ValueError, TypeError, KeyError,
            RuntimeError, subprocess.TimeoutExpired, json.JSONDecodeError) as exc:
        parser.error(f"offline study completion stopped: {exc}; no API request was made")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
