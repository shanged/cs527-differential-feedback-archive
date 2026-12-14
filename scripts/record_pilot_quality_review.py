"""Bind the pilot review Markdown to frozen runs and derive a separate summary.

This imports an AI review as an explicitly labeled secondary analysis. It
never changes the original mechanical pilot summary or generation artifacts.
"""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re

from differential_feedback.study_collection import collect_study


ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "docs" / "PILOT_QUALITY_REVIEW_RESULTS.md"
MANIFEST = ROOT / "config" / "studies" / "pilot_v1.json"
OUTPUT = ROOT / "runs" / "comparison" / "pilot_v1"


def _table(text: str, heading: str) -> dict[str, list[str]]:
    section = text.split(heading, 1)[1].split("\n## ", 1)[0]
    rows: dict[str, list[str]] = {}
    for line in section.splitlines():
        parts = [part.strip() for part in line.strip().split("|")[1:-1]]
        if parts and re.fullmatch(r"[A-D]", parts[0]):
            if parts[0] in rows:
                raise ValueError("duplicate review label")
            rows[parts[0]] = parts
    return rows


def main() -> None:
    text = REVIEW.read_text(encoding="utf-8")
    reviewer = re.search(r"(?m)^Reviewer: (.+)$", text)
    if reviewer is None or not reviewer.group(1).strip():
        raise ValueError("reviewer identity is missing")
    targets = _table(text, "## Stage 1: Target issue alignment")
    controls = _table(text, "## Stage 2: Control applicability")
    if set(targets) != set("ABCD") or set(controls) != {"B", "D"}:
        raise ValueError("review does not cover exactly four targets and two controls")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    selected = {(item["instance_id"], arm): item[arm]
                for item in manifest["issues"]
                for arm in ("baseline", "differential")}
    by_hash = {entry["source_run_sha256"]: (issue_id, arm)
               for (issue_id, arm), entry in selected.items()}
    if len(by_hash) != 4:
        raise ValueError("pilot manifest has duplicate run hashes")
    rows = {}
    for label, parts in targets.items():
        if len(parts) != 4 or parts[2] not in {"Yes", "No"} \
                or not 10 <= len(parts[3]) <= 2000:
            raise ValueError(f"target {label} lacks a valid judgment or rationale")
        digest = parts[1].strip("`")
        if digest not in by_hash:
            raise ValueError(f"target {label} has an unselected run hash")
        key = by_hash[digest]
        run_file = ROOT / selected[key]["run_artifact"]
        if sha256(run_file.read_bytes()).hexdigest() != digest:
            raise ValueError(f"target {label} run artifact changed")
        rows[key] = {
            "instance_id": key[0], "configuration": key[1],
            "source_run_sha256": digest, "reviewer": reviewer.group(1).strip(),
            "target_issue_aligned": parts[2] == "Yes",
            "control_applicable": None, "rationale": parts[3],
        }
    if set(rows) != set(selected):
        raise ValueError("review target coverage differs from pilot manifest")
    for label, parts in controls.items():
        if len(parts) != 3 or parts[1] not in {"Yes", "No"} \
                or not 10 <= len(parts[2]) <= 2000:
            raise ValueError(f"control {label} lacks a valid judgment or rationale")
        digest = targets[label][1].strip("`")
        key = by_hash[digest]
        if key[1] != "differential":
            raise ValueError(f"control {label} belongs to a baseline run")
        rows[key]["control_applicable"] = parts[1] == "Yes"
        rows[key]["rationale"] += " Control: " + parts[2]
    rendered = "".join(json.dumps(rows[key], sort_keys=True) + "\n"
                       for key in sorted(rows))
    OUTPUT.mkdir(parents=True, exist_ok=True)
    review_file = OUTPUT / "ai_quality_review.jsonl"
    if review_file.exists() and review_file.read_text(encoding="utf-8") != rendered:
        raise ValueError("existing source-bound review differs")
    if not review_file.exists():
        review_file.write_text(rendered, encoding="utf-8")
    result = collect_study(ROOT, MANIFEST, review_file)
    summary_file = OUTPUT / "summary_with_ai_review.json"
    summary = result["summary_json"]
    if summary_file.exists() and summary_file.read_text(encoding="utf-8") != summary:
        raise ValueError("existing quality-adjusted summary differs")
    if not summary_file.exists():
        summary_file.write_text(summary, encoding="utf-8")
    print(json.dumps({"review_file": str(review_file),
                      "summary_file": str(summary_file),
                      "quality_review": result["summary"]["quality_review"]}, indent=2))


if __name__ == "__main__":
    main()
