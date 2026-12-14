"""Probe nested Popen or simple shell pytest evidence without model calls."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from differential_feedback.approved_issues import load_approved_issue
from differential_feedback.container_executor import run_member_in_container
from differential_feedback.container_plan import ContainerPlan
from differential_feedback.runtime_diagnosis import diagnosis


ROOT = Path(__file__).resolve().parents[1]
ISSUE_ID = "pytest-dev__pytest-7168"
SOURCE = '''
import subprocess
import sys

def test_nested_popen_zero_collection(tmp_path):
    inner = tmp_path / "test_empty.py"
    inner.write_text("def case():\\n    pass\\n")
    child = subprocess.Popen(
        [sys.executable, "-m", "pytest", "-q", str(inner)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    stdout, stderr = child.communicate(timeout=20)
    assert child.returncode == 0, stdout + stderr
'''

SHELL_SOURCE = '''
import shlex
import subprocess
import sys

def test_nested_shell_zero_collection(tmp_path):
    inner = tmp_path / "test_empty.py"
    inner.write_text("def case():\\n    pass\\n")
    command = (shlex.quote(sys.executable) + " -m pytest -q "
               + shlex.quote(str(inner)))
    result = subprocess.run(command, shell=True, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
'''


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true",
                        help="execute in the pinned network-isolated image; no API call")
    parser.add_argument("--shell", action="store_true",
                        help="probe a simple shell command string instead of direct Popen")
    args = parser.parse_args()
    if not args.run:
        print(json.dumps({"will_execute": False, "api_requests_sent": 0,
                          "image_pull_or_build": False}, indent=2))
        return 0
    approved = load_approved_issue(ROOT / "config/approved_issues.json", ISSUE_ID)
    execution = run_member_in_container(
        ContainerPlan(approved.image_id), SHELL_SOURCE if args.shell else SOURCE,
        approved.base_commit, "target",
        evidence_profile="v2",
    )
    finding = diagnosis(execution)
    result = {"outer_outcome": execution.outcome.value,
              "nested_pytest_runs": execution.nested_pytest_runs,
              "diagnosis": finding, "api_requests_sent": 0,
              "image_pull_or_build": False}
    print(json.dumps(result, indent=2))
    return 0 if finding["category"] == "nested_no_tests_collected" \
        and len(execution.nested_pytest_runs) == 1 \
        and execution.nested_pytest_runs[0]["returncode"] == 5 else 1


if __name__ == "__main__":
    raise SystemExit(main())
