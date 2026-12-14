"""Source-bound post-run retrieval audit; no model or Docker requests."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from differential_feedback.retrieval_audit import (  # noqa: E402
    audit_retrieval, render_retrieval_audit,
)
from differential_feedback.study_collection import collect_study  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    try:
        collected = collect_study(ROOT, args.manifest)
        raw = args.manifest.read_bytes()
        if sha256(raw).hexdigest() != collected["manifest_sha256"]:
            raise ValueError("retrieval manifest changed after collection")
        report = audit_retrieval(ROOT, json.loads(raw), collected["manifest_sha256"])
        markdown = render_retrieval_audit(report)
        directory = ROOT / "runs" / "comparison" / collected["study_id"]
        if directory.is_symlink() or not directory.is_dir() \
                or directory.resolve(strict=True).parent != \
                (ROOT / "runs" / "comparison").resolve(strict=True):
            raise ValueError("retrieval audit output directory is invalid")
        outputs = ((directory / "retrieval_audit.json",
                    (json.dumps(report, sort_keys=True, indent=2) + "\n").encode("utf-8")),
                   (directory / "retrieval_audit.md", markdown.encode("utf-8")))
        for path, content in outputs:
            if path.is_symlink() or path.exists() and (
                    path.stat().st_size > 1_000_000 or path.read_bytes() != content):
                raise ValueError("existing retrieval audit differs")
        if args.write:
            for path, content in outputs:
                if not path.exists():
                    with path.open("xb") as handle:
                        handle.write(content)
                        handle.flush()
                        os.fsync(handle.fileno())
        print(json.dumps({"study_id": report["study_id"],
                          "totals": report["totals"], "written": args.write,
                          "api_requests_sent": 0}, indent=2))
        return 0
    except (OSError, UnicodeError, ValueError, TypeError, KeyError,
            RuntimeError, json.JSONDecodeError) as exc:
        parser.error(f"retrieval audit stopped: {exc}; no API or Docker request was made")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
