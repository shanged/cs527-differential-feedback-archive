"""No-API, human-written pytest-5413 issue probe on buggy and fixed code."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from differential_feedback.approved_issues import ApprovedIssue
from differential_feedback.candidate import parse_target_candidate_object, validate_target_candidate
from differential_feedback.container_executor import run_fixed_target_in_container, run_member_in_container
from differential_feedback.container_plan import ContainerPlan, inspect_local_image
from differential_feedback.fixed_verification import load_fixed_patch, verify_fixed_binding
from differential_feedback.models import Outcome


ROOT = Path(__file__).resolve().parents[1]
ISSUE_ID = "pytest-dev__pytest-5413"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true",
                        help="run two disposable containers, no model request or image pull")
    args = parser.parse_args()
    # This issue is excluded from paid runs after its fix failed the simple
    # issue-text oracle. Keep an exact offline fixture for reproducing that
    # finding without restoring it to the live approved-issue registry.
    approved = ApprovedIssue(
        ISSUE_ID, "pytest-dev/pytest",
        "450d2646233c670654744d3d24330b69895bb9d2",
        "sha256:98eafe74dbb80c8b1f92ba44d2c9fbee5c16f763167193a8af91645ea06d1d71",
        "pytest_standalone_v1",
    )
    source = (ROOT / "examples" / "pytest_5413_issue_probe.py").read_text(encoding="utf-8")
    candidate = parse_target_candidate_object({
        "target_test": source, "expected_buggy_behavior": "multiline exception text is truncated",
    })
    if not validate_target_candidate(candidate).valid:
        raise RuntimeError("human probe fails current static validation")
    patch_hash = verify_fixed_binding(approved)
    preview = {
        "instance_id": ISSUE_ID,
        "image_id": approved.image_id,
        "base_commit": approved.base_commit,
        "probe_sha256": hashlib.sha256(source.encode("utf-8")).hexdigest(),
        "fixed_patch_sha256": patch_hash,
        "will_execute": args.run,
        "human_written_probe": True,
        "provider_requests_sent": 0,
    }
    if not args.run:
        print(json.dumps(preview, indent=2))
        return 0
    if inspect_local_image(approved.image_id).get("ok") is not True:
        parser.error("pinned Linux image is unavailable")
    plan = ContainerPlan(approved.image_id)
    buggy = run_member_in_container(plan, source, approved.base_commit, "target")
    if buggy.outcome is not Outcome.FAILED or buggy.exit_code != 1:
        print(json.dumps(preview | {"buggy_outcome": buggy.outcome.value,
                                    "buggy_exit_code": buggy.exit_code}, indent=2))
        return 1
    metadata = (ROOT.parent / "research" / "issue2test" / "issue_to_test_generation"
                / "results" / "swt_lite_instances.json")
    patch = load_fixed_patch(metadata, approved)
    fixed = run_fixed_target_in_container(plan, source, approved.base_commit, patch, patch_hash)
    result = preview | {
        "buggy_outcome": buggy.outcome.value,
        "buggy_exit_code": buggy.exit_code,
        "fixed_outcome": fixed.outcome.value,
        "fixed_exit_code": fixed.exit_code,
    }
    if fixed.outcome is not Outcome.PASSED:
        result["fixed_diagnostic"] = fixed.stderr[:2000]
    print(json.dumps(result, indent=2))
    return 0 if fixed.outcome is Outcome.PASSED and fixed.exit_code == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
