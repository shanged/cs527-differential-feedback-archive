"""Build blinded target/control packets and a blank worksheet, offline."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from differential_feedback.study_collection import collect_study  # noqa: E402
from differential_feedback.study_review import build_study_review_materials  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--allow-unclear", action="store_true",
                        help="write a separate worksheet permitting explicit uncertainty; preserve legacy materials")
    args = parser.parse_args()
    try:
        collected = collect_study(ROOT, args.manifest)
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        packets, worksheet = build_study_review_materials(
            ROOT, manifest, collected["manifest_sha256"],
            **({"allow_unclear": True} if args.allow_unclear else {}))
        packet_dir = ROOT / "runs" / "review_packets"
        suffix = "review_uncertainty_template" if args.allow_unclear else "review_template"
        worksheet_path = ROOT / "docs" / f"{collected['study_id']}_{suffix}.md"
        outputs = [(packet_dir / name, content) for name, content in packets.items()]
        outputs.append((worksheet_path, worksheet))
        for path, content in outputs:
            if path.is_symlink() or (path.exists() and
                    (path.stat().st_size > 500_000 or
                     path.read_text(encoding="utf-8") != content)):
                raise ValueError(f"existing review material differs: {path.name}")
        if args.write:
            packet_dir.mkdir(exist_ok=True)
            for path, content in outputs:
                if not path.exists():
                    with path.open("xb") as handle:
                        handle.write(content.encode("utf-8"))
                        handle.flush()
                        os.fsync(handle.fileno())
        print(json.dumps({"study_id": collected["study_id"],
                          "packet_count": len(packets),
                          "worksheet": str(worksheet_path),
                          "written": args.write, "api_requests_sent": 0}, indent=2))
        return 0
    except (OSError, UnicodeError, ValueError, TypeError, KeyError,
            RuntimeError, json.JSONDecodeError) as exc:
        parser.error(f"cannot prepare study review ({exc}); no API or Docker request was made")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
