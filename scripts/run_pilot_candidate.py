"""Execute only the saved assistant-drafted pytest-7432 pair in pinned Docker.

This is a local candidate check, not an API-generated or final benchmark result.
Run with PYTHONPATH=src from the project root; --run is required.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from differential_feedback.candidate import parse_candidate_object, validate_candidate
from differential_feedback.container_executor import run_pair_in_container
from differential_feedback.container_plan import ContainerLimits, ContainerPlan
from differential_feedback.evaluator import evaluate_pair


ROOT = Path(__file__).resolve().parents[1]
IMAGE_ID = "sha256:8c3e3a3b9bc22d51c79424211e1e4e659d753b2f5eb6e434abf1a334dd7ef252"
BASE_COMMIT = "e6e300e729dd33956e5448d8be9a0b1540b4e53a"
INSTANCE_ID = "pytest-dev__pytest-7432"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", action="store_true", help="execute this fixed candidate in Docker")
    args = parser.parse_args()
    raw = json.loads((ROOT / "examples" / "pytest_7432_initial_pair.json").read_text(encoding="utf-8"))
    candidate = parse_candidate_object(raw)
    validation = validate_candidate(candidate)
    if not validation.valid:
        raise SystemExit("Saved candidate did not pass static validation")
    if not args.run:
        print(json.dumps({"ready_to_run": True, "image_id": IMAGE_ID,
                          "candidate": "assistant-drafted", "static_valid": True,
                          "execution_performed": False}))
        return 0
    plan = ContainerPlan(IMAGE_ID, limits=ContainerLimits(timeout_seconds=45))
    observation = run_pair_in_container(plan, candidate, INSTANCE_ID, 1, BASE_COMMIT)
    feedback = evaluate_pair(observation)
    print(json.dumps({
        "instance_id": INSTANCE_ID, "image_id": IMAGE_ID,
        "candidate": "assistant-drafted, not API-generated",
        "target": {"outcome": observation.target.outcome.value,
                   "exit_code": observation.target.exit_code,
                   "failure_tail": observation.target.stderr[-1000:]},
        "control": {"outcome": observation.control.outcome.value,
                    "exit_code": observation.control.exit_code,
                    "failure_tail": observation.control.stderr[-1000:]},
        "decision": feedback.decision.value,
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
