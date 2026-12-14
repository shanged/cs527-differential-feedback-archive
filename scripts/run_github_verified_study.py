"""Gate a v4 batch on prospectively frozen GitHub report bindings."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from differential_feedback.github_source_cohort import validate_github_source_cohort  # noqa: E402
from differential_feedback.github_study_preflight import smoke_github_source_cohort  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--preflight", action="store_true")
    mode.add_argument("--collect", action="store_true")
    parser.add_argument("--provider-limit-confirmed", action="store_true")
    args = parser.parse_args()
    if args.live != args.provider_limit_confirmed:
        parser.error("--live requires --provider-limit-confirmed, which requires --live")
    try:
        declaration = validate_github_source_cohort(ROOT, args.plan)
        smoke = (smoke_github_source_cohort(ROOT, declaration)
                 if args.preflight or args.live else None)
    except (OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
        parser.error(f"GitHub source gate stopped before the batch: {exc}")
    print(json.dumps({"study_id": declaration["study_id"],
                      "source_kind": declaration["source_kind"],
                      "verified_issue_urls": [entry["issue_url"] for entry in declaration["sources"]],
                      "docker_smoke": smoke,
                      "api_requests_sent": 0}, indent=2), flush=True)
    command = [sys.executable, str(ROOT / "scripts" / "run_study.py"), str(args.plan)]
    if args.live:
        command += ["--live", "--provider-limit-confirmed"]
    elif args.preflight:
        command += ["--preflight"]
    elif args.collect:
        command += ["--collect"]
    result = subprocess.run(command, cwd=ROOT, check=False)
    if result.returncode == 0:
        try:
            validate_github_source_cohort(ROOT, args.plan)
        except (OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
            parser.error(f"GitHub source changed during batch: {exc}")
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
