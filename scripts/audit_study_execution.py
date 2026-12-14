"""Audit explicit generation/execution denominators without API or Docker calls."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from differential_feedback.execution_coverage import audit_study_execution, render_execution_coverage


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    try:
        report = audit_study_execution(ROOT, args.manifest)
        encoded = (json.dumps(report, sort_keys=True, indent=2) + "\n").encode("utf-8")
        markdown = render_execution_coverage(report).encode("utf-8")
        directory = ROOT / "runs/comparison" / report["study_id"]
        if any(path.is_symlink() or path.resolve(strict=False) != path for path in (directory, *directory.parents)) \
                or directory.exists() and not directory.is_dir():
            raise ValueError("execution coverage output directory is linked or invalid")
        stem = "execution-coverage-" + sha256(encoded).hexdigest()[:16]
        outputs = ((directory / (stem + ".json"), encoded), (directory / (stem + ".md"), markdown))
        for path, content in outputs:
            if path.is_symlink() or path.exists() and (not path.is_file()
                    or path.stat().st_size != len(content) or path.read_bytes() != content):
                raise ValueError("existing execution coverage differs; refusing to overwrite")
        if args.write:
            directory.mkdir(parents=True, exist_ok=True)
            for path, content in outputs:
                if not path.exists():
                    with path.open("xb") as handle:
                        handle.write(content)
                        handle.flush()
                        os.fsync(handle.fileno())
        print(json.dumps({"study_id": report["study_id"], "written": args.write,
            "summary": report["summary"], "report": str(outputs[1][0]),
            "api_requests_sent": 0, "docker_requests_sent": 0}, indent=2))
        return 0
    except (OSError, ValueError, TypeError, KeyError, RuntimeError) as exc:
        parser.error(f"execution coverage stopped: {exc}; no API or Docker request was made")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
