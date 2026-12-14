"""Print or archive a separate retrospective v6 oracle screen without API/Docker."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from differential_feedback.semantic_study_audit import audit_study_oracles  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--write", action="store_true", help="archive separately from original reports")
    args = parser.parse_args()
    try:
        report = audit_study_oracles(ROOT, args.manifest)
        encoded = (json.dumps(report, sort_keys=True, indent=2) + "\n").encode("utf-8")
        if args.write:
            directory = ROOT / "runs/comparison" / report["study_id"]
            if directory.is_symlink() or not directory.is_dir() \
                    or directory.resolve(strict=True).parent != (ROOT / "runs/comparison").resolve(strict=True):
                raise ValueError("study output directory is invalid")
            path = directory / f"oracle-screen-v6-{sha256(encoded).hexdigest()[:16]}.json"
            if path.is_symlink():
                raise ValueError("oracle screen path is linked")
            if path.exists():
                if path.stat().st_size > 2_000_000 or path.read_bytes() != encoded:
                    raise ValueError("existing oracle screen differs")
            else:
                with path.open("xb") as handle:
                    handle.write(encoded)
                    handle.flush()
                    os.fsync(handle.fileno())
            print(json.dumps({"artifact": str(path), "api_requests_sent": 0}, indent=2))
        else:
            sys.stdout.write(encoded.decode("utf-8"))
        return 0
    except (OSError, ValueError, TypeError, KeyError, RuntimeError) as exc:
        parser.error(f"oracle screen stopped: {exc}; no API or Docker request was made")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
