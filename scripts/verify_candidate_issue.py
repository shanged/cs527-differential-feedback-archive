"""No-API target/control/fixed probe for approved candidate pytest issues.

Sources are human-written harness checks. They are never used as model replies
or counted as model-generated research results. Preview is the default.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from differential_feedback.approved_issues import load_approved_issue
from differential_feedback.candidate import parse_candidate_object, validate_candidate
from differential_feedback.container_executor import run_fixed_target_in_container, run_member_in_container
from differential_feedback.container_plan import ContainerPlan, inspect_local_image
from differential_feedback.fixed_verification import load_fixed_patch, verify_fixed_binding
from differential_feedback.models import Outcome


ROOT = Path(__file__).resolve().parents[1]
PROBES = {
    "pytest-dev__pytest-7168": ("pytest_7168_issue_probe.py", "pytest_7168_control_probe.py"),
    "pytest-dev__pytest-5221": ("pytest_5221_issue_probe.py", "pytest_5221_control_probe.py"),
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("instance_id", choices=sorted(PROBES))
    parser.add_argument("--run", action="store_true",
                        help="run three disposable containers; no API call or image pull")
    args = parser.parse_args()
    approved = load_approved_issue(ROOT / "config" / "approved_issues.json", args.instance_id)
    target_name, control_name = PROBES[args.instance_id]
    target = (ROOT / "examples" / target_name).read_text(encoding="utf-8")
    control = (ROOT / "examples" / control_name).read_text(encoding="utf-8")
    pair = parse_candidate_object({
        "target_test": target, "control_test": control,
        "intended_delta": "The control changes only the reported trigger condition.",
        "expected_buggy_behavior": {"target": "fails for the reported issue",
                                    "control": "passes without that trigger"},
    })
    if not validate_candidate(pair).valid:
        raise RuntimeError("human probe pair fails current static validation")
    patch_hash = verify_fixed_binding(approved)
    preview = {
        "instance_id": args.instance_id,
        "image_id": approved.image_id,
        "base_commit": approved.base_commit,
        "target_sha256": hashlib.sha256(target.encode("utf-8")).hexdigest(),
        "control_sha256": hashlib.sha256(control.encode("utf-8")).hexdigest(),
        "fixed_patch_sha256": patch_hash,
        "will_execute": args.run,
        "human_written_probe": True,
        "provider_requests_sent": 0,
    }
    if not args.run:
        print(json.dumps(preview, indent=2))
        return 0
    if inspect_local_image(approved.image_id).get("ok") is not True:
        parser.error("pinned local Linux image is unavailable")
    plan = ContainerPlan(approved.image_id)
    target_buggy = run_member_in_container(plan, target, approved.base_commit, "target")
    control_buggy = run_member_in_container(plan, control, approved.base_commit, "control")
    result = preview | {
        "buggy_target_outcome": target_buggy.outcome.value,
        "buggy_target_exit_code": target_buggy.exit_code,
        "buggy_control_outcome": control_buggy.outcome.value,
        "buggy_control_exit_code": control_buggy.exit_code,
    }
    if target_buggy.outcome is not Outcome.FAILED or target_buggy.exit_code != 1 \
            or control_buggy.outcome is not Outcome.PASSED or control_buggy.exit_code != 0:
        result["target_diagnostic"] = target_buggy.stderr[:1200]
        result["control_diagnostic"] = control_buggy.stderr[:1200]
        print(json.dumps(result, indent=2))
        return 1
    metadata = (ROOT.parent / "research" / "issue2test" / "issue_to_test_generation"
                / "results" / "swt_lite_instances.json")
    patch = load_fixed_patch(metadata, approved)
    target_fixed = run_fixed_target_in_container(plan, target, approved.base_commit, patch, patch_hash)
    result["fixed_target_outcome"] = target_fixed.outcome.value
    result["fixed_target_exit_code"] = target_fixed.exit_code
    if target_fixed.outcome is not Outcome.PASSED:
        result["fixed_diagnostic"] = target_fixed.stderr[:2000]
    print(json.dumps(result, indent=2))
    return 0 if target_fixed.outcome is Outcome.PASSED and target_fixed.exit_code == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
