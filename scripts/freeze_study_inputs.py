"""Archive and bind exact public v4 generation inputs before any model call."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from uuid import uuid4


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from differential_feedback.study_inputs import (  # noqa: E402
    build_v4_input_bundle, bundle_bytes, validate_v4_input_bundle,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    try:
        directory = (ROOT / "config" / "studies").resolve(strict=True)
        path = args.plan.resolve(strict=True)
        if args.plan.is_symlink() or path.parent != directory \
                or not path.name.endswith(".plan.json") or path.stat().st_size > 100_000:
            raise ValueError("plan must be a direct, small study plan")
        original = path.read_bytes()
        plan = json.loads(original)
        if not isinstance(plan, dict) or plan.get("validation_profile") not in {"v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} \
                or not isinstance(plan.get("instance_ids"), list) \
                or not 1 <= len(plan["instance_ids"]) <= 100:
            raise ValueError("input freezing currently supports v4-v31 study plans only")
        if "input_bundle_sha256" in plan:
            validate_v4_input_bundle(ROOT, plan, check_current=True)
            print(json.dumps({"study_id": plan["study_id"], "input_bundle_sha256":
                              plan["input_bundle_sha256"], "already_frozen": True,
                              "api_requests_sent": 0}, indent=2))
            return 0
        generation = ROOT / "runs" / "generation"
        if generation.is_symlink():
            raise ValueError("generation directory may not be linked")
        if generation.exists() and any(
                next(generation.glob(f"{issue_id}-*-{plan['validation_profile']}-*.json"), None) is not None
                for issue_id in plan["instance_ids"]):
            raise ValueError("v4 generation already exists; cannot freeze inputs afterward")
        if set(plan) != {"version", "study_id", "validation_profile", "instance_ids"}:
            raise ValueError("v4 plan has unexpected fields")
        bundle = build_v4_input_bundle(ROOT, plan)
        encoded = bundle_bytes(bundle)
        if len(encoded) > 1_000_000:
            raise ValueError("input bundle exceeds size limit")
        digest = sha256(encoded).hexdigest()
        bundle_path = directory / f"{plan['study_id']}.inputs.json"
        updated = json.dumps({**plan, "input_bundle_sha256": digest},
                             indent=2).encode("utf-8") + b"\n"
        if args.write:
            if bundle_path.is_symlink() or bundle_path.exists():
                raise ValueError("input bundle path already exists; refusing to overwrite")
            with bundle_path.open("xb") as handle:
                handle.write(encoded)
                handle.flush()
                os.fsync(handle.fileno())
            temporary = directory / f".{path.name}.{uuid4().hex}.pending"
            try:
                with temporary.open("xb") as handle:
                    handle.write(updated)
                    handle.flush()
                    os.fsync(handle.fileno())
                if path.read_bytes() != original:
                    raise ValueError("plan changed while freezing inputs")
                os.replace(temporary, path)
            finally:
                temporary.unlink(missing_ok=True)
        print(json.dumps({"study_id": plan["study_id"], "input_bundle_sha256": digest,
                          "written": args.write, "api_requests_sent": 0}, indent=2))
        return 0
    except (OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
        parser.error(f"input freeze stopped: {exc}; no model request was made")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
