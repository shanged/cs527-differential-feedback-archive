"""Run only project-authored smoke tests on the pinned pytest pilot image.

No model output is accepted here. Requires Docker Desktop Linux containers.
Run with PYTHONPATH=src from the project root.
"""

from __future__ import annotations

import argparse
import json

from differential_feedback.container_executor import run_member_in_container
from differential_feedback.container_plan import ContainerLimits, ContainerPlan
from differential_feedback.models import Outcome


IMAGE_ID = "sha256:8c3e3a3b9bc22d51c79424211e1e4e659d753b2f5eb6e434abf1a334dd7ef252"
BASE_COMMIT = "e6e300e729dd33956e5448d8be9a0b1540b4e53a"

CASES = {
    "pass": ("def test_smoke():\n    assert True\n", Outcome.PASSED),
    "fail": ("def test_smoke():\n    assert False, 'intentional smoke failure'\n", Outcome.FAILED),
    "collection_error": ("raise RuntimeError('intentional collection error')\n", Outcome.ERROR),
    "skip": ("import pytest\ndef test_smoke():\n    pytest.skip('intentional smoke skip')\n", Outcome.SKIPPED),
    "timeout": ("import time\ndef test_smoke():\n    time.sleep(60)\n", Outcome.TIMEOUT),
    "readonly": (
        "from pathlib import Path\nimport pytest\n"
        "def test_smoke():\n"
        "    with pytest.raises(OSError):\n"
        "        Path('/testbed/.diff_feedback_write_probe').write_text('x')\n",
        Outcome.PASSED,
    ),
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("case", choices=(*CASES, "all"))
    args = parser.parse_args()
    names = list(CASES) if args.case == "all" else [args.case]
    all_ok = True
    for name in names:
        source, expected = CASES[name]
        plan = ContainerPlan(
            IMAGE_ID,
            limits=ContainerLimits(timeout_seconds=18 if name == "timeout" else 45),
        )
        actual = run_member_in_container(plan, source, BASE_COMMIT, "target")
        ok = actual.outcome is expected
        print(json.dumps({
            "case": name, "expected": expected.value, "actual": actual.outcome.value,
            "ok": ok, "duration_seconds": round(actual.duration_seconds, 2),
            "diagnostic_tail": actual.stderr[-500:],
        }))
        all_ok = all_ok and ok
        if name == "pass" and not ok:
            break
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
