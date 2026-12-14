"""Preview or run one declared v2 arm with a private local API key.

The ignored .env file is read only for --live. The key is passed as a child
process environment variable, never as a command-line argument or log field.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from differential_feedback.approved_issues import load_approved_issue  # noqa: E402


def _private_key(path: Path) -> str:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 600:
        raise ValueError("the ignored .env key file is missing, linked, or oversized")
    match = re.fullmatch(r"OPENAI_API_KEY=([^\s]+)\s*", path.read_text(encoding="ascii"))
    if match is None or len(match.group(1)) > 500:
        raise ValueError("the ignored .env file must contain one OPENAI_API_KEY=... line")
    return match.group(1)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("instance_id")
    parser.add_argument("arm", choices=("baseline", "differential"))
    parser.add_argument("--live", action="store_true",
                        help="send up to four paid requests and execute generated tests")
    parser.add_argument("--provider-limit-confirmed", action="store_true",
                        help="confirm a project hard spend limit is active")
    args = parser.parse_args()
    if args.provider_limit_confirmed and not args.live:
        parser.error("--provider-limit-confirmed is only used with --live")
    if args.live and not args.provider_limit_confirmed:
        parser.error("live mode requires --provider-limit-confirmed")
    if args.live and (ROOT / "runs" / "generation" / "batch.lock").exists():
        parser.error("another batch owns live generation; no request was sent")
    try:
        load_approved_issue(ROOT / "config" / "approved_issues.json", args.instance_id)
    except (OSError, UnicodeError, ValueError) as exc:
        parser.error(f"issue is not approved ({exc})")
    command = "baseline-one-v2" if args.arm == "baseline" else "run-one-v2"
    argv = [sys.executable, "-m", "differential_feedback.cli", command,
            args.instance_id]
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(ROOT / "src")
    if args.live:
        try:
            environment["OPENAI_API_KEY"] = _private_key(ROOT / ".env")
        except (OSError, UnicodeError, ValueError) as exc:
            parser.error(str(exc))
        argv += ["--send", "--execute-generated", "--confirm-provider-limit"]
    else:
        environment.pop("OPENAI_API_KEY", None)
    result = subprocess.run(argv, cwd=ROOT, env=environment, check=False)
    if result.returncode != 0:
        print("Arm command failed; inspect the spend ledger before any retry.", file=sys.stderr)
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
