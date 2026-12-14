"""Import a completed, target-first review worksheet without model I/O."""

from __future__ import annotations

from .dataset import benchmark_metadata_path

from hashlib import sha256
import json
import os
from pathlib import Path
import re

from .dataset import PublicIssueContext, load_public_issue_context
from .review_packets import build_review_packets
from .study_inputs import validate_v4_input_bundle
from .study_review import build_viability_packet


_LABEL = re.compile(r"[A-Z]{1,2}\Z")
_REVIEWER = re.compile(r"(?m)^Reviewer: ([^\r\n]+)$")


def _table(text: str, heading: str, next_heading: str | None) -> dict[str, list[str]]:
    if text.count(heading) != 1:
        raise ValueError(f"worksheet needs exactly one {heading} section")
    section = text.split(heading, 1)[1]
    if next_heading is not None:
        if section.count(next_heading) != 1:
            raise ValueError(f"worksheet needs exactly one {next_heading} section")
        section = section.split(next_heading, 1)[0]
    rows: dict[str, list[str]] = {}
    for line in section.splitlines():
        if not line.startswith("| "):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if not cells or not _LABEL.fullmatch(cells[0]):
            continue
        if cells[0] in rows:
            raise ValueError(f"duplicate worksheet label {cells[0]}")
        rows[cells[0]] = cells
    return rows


def _answer(value: str, rationale: str, label: str) -> bool | str:
    if value not in {"Yes", "No", "Unclear"} or not 10 <= len(rationale) <= 900 \
            or "\n" in rationale or "\r" in rationale:
        raise ValueError(f"{label} needs Yes/No/Unclear and a 10-900 character reason")
    return "unclear" if value == "Unclear" else value == "Yes"


def import_review_worksheet(root: Path, manifest: dict, worksheet: str, *,
                            manifest_sha256: str | None = None) -> str:
    """Verify packet provenance and render complete source-bound review JSONL.

    The caller should separately audit the manifest with collect_study before
    writing this output. This function never guesses or fills a judgment.
    """
    if len(worksheet.encode("utf-8")) > 500_000:
        raise ValueError("review worksheet is too large")
    reviewers = _REVIEWER.findall(worksheet)
    if len(reviewers) != 1 or not 1 <= len(reviewers[0].strip()) <= 100:
        raise ValueError("worksheet needs one Reviewer: name line")
    reviewer = reviewers[0].strip()
    if reviewer == "REPLACE WITH REVIEWER NAME":
        raise ValueError("worksheet reviewer name is still a placeholder")
    targets = _table(worksheet, "## Stage 1: Target issue alignment",
                     "## Stage 2: Control applicability")
    controls = _table(worksheet, "## Stage 2: Control applicability", None)
    issues = manifest.get("issues")
    if not isinstance(issues, list) or not 1 <= len(issues) <= 100:
        raise ValueError("invalid review study issue list")
    v4 = manifest.get("validation_profile") in {"v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}
    if v4 and (not isinstance(manifest_sha256, str)
               or not re.fullmatch(r"[0-9a-f]{64}", manifest_sha256)):
        raise ValueError("v4 review requires audited manifest hash")
    frozen = (validate_v4_input_bundle(root, {
        "validation_profile": manifest["validation_profile"],
        "study_id": manifest["study_id"],
        "instance_ids": [item["instance_id"] for item in issues],
        "input_bundle_sha256": manifest["input_bundle_sha256"],
    }, check_current=False) if v4 else None)
    all_selected = {(item["instance_id"], arm): item[arm]
                    for item in issues for arm in ("baseline", "differential")}
    if len(all_selected) != 2 * len(issues):
        raise ValueError("worksheet manifest has duplicate issue/arm selections")
    selected = {}
    rows = {}
    for key, entry in all_selected.items():
        run_bytes = (root / entry["run_artifact"]).read_bytes()
        digest = sha256(run_bytes).hexdigest()
        if digest != entry["source_run_sha256"]:
            raise ValueError("selected run differs from manifest")
        run = json.loads(run_bytes)
        if run.get("status") == "accepted_on_buggy_revision":
            selected[key] = entry
        else:
            rows[key] = {"instance_id": key[0], "configuration": key[1],
                         "source_run_sha256": digest, "reviewer": reviewer,
                         "target_issue_aligned": None, "control_applicable": None,
                         "rationale": "Generation ended without an accepted test to review."}
    if len(targets) != len(selected) or len(controls) != sum(
            arm == "differential" for _, arm in selected):
        raise ValueError("worksheet does not cover every selected arm and control")
    metadata = (root.parent / "research" / "issue2test"
                / "issue_to_test_generation" / "results" / "swt_lite_instances.json")
    packet_dir = (root / "runs" / "review_packets").resolve(strict=True)
    target_by_label = {}
    for label, cells in targets.items():
        if len(cells) != 4:
            raise ValueError(f"target {label} has malformed columns")
        verdict = _answer(cells[2], cells[3], f"target {label}")
        match = re.fullmatch(
            rf"\[Target {label}\]\(\.\./runs/review_packets/"
            rf"([A-Za-z0-9_-]+-[0-9a-f]{{16}}-target\.md)\)", cells[1])
        if match is None:
            raise ValueError(f"target {label} has an invalid packet link")
        packet_name = match.group(1)
        hits = [(key, entry) for key, entry in selected.items()
                if packet_name == f"{key[0]}-{entry['source_run_sha256'][:16]}-target.md"]
        if len(hits) != 1:
            raise ValueError(f"target {label} does not identify one selected run")
        key, entry = hits[0]
        if key in rows:
            raise ValueError("two labels point to the same selected run")
        run_path = root / entry["run_artifact"]
        run_bytes = run_path.read_bytes()
        digest = sha256(run_bytes).hexdigest()
        if digest != entry["source_run_sha256"]:
            raise ValueError("selected run differs from manifest")
        run = json.loads(run_bytes)
        if run.get("status") != "accepted_on_buggy_revision":
            raise ValueError("worksheet requires accepted candidate packets")
        issue = (PublicIssueContext(**frozen["public_issues"][key[0]])
                 if frozen is not None else load_public_issue_context(benchmark_metadata_path(root, key[0]), key[0]))
        expected_packet = build_review_packets(run, issue, digest)["target"]
        packet_path = packet_dir / packet_name
        if packet_path.is_symlink() or packet_path.resolve(strict=True).parent != packet_dir \
                or packet_path.stat().st_size > 100_000 \
                or packet_path.read_text(encoding="utf-8") != expected_packet:
            raise ValueError(f"target {label} packet differs from frozen run")
        rows[key] = {"instance_id": key[0], "configuration": key[1],
                     "source_run_sha256": digest, "reviewer": reviewer,
                     "target_issue_aligned": verdict, "control_applicable": None,
                     "rationale": cells[3]}
        target_by_label[label] = (key, run, issue, digest)
    if set(rows) != set(all_selected):
        raise ValueError("target labels do not cover all selected runs")
    for label, cells in controls.items():
        if len(cells) != 4 or label not in target_by_label:
            raise ValueError(f"control {label} has malformed columns or no target")
        verdict = _answer(cells[2], cells[3], f"control {label}")
        key, run, issue, digest = target_by_label[label]
        if key[1] != "differential":
            raise ValueError(f"control {label} points to a baseline target")
        expected_link = (f"[Control {label}](../runs/review_packets/"
                         f"{key[0]}-{digest[:16]}-control.md)")
        if cells[1] != expected_link:
            raise ValueError(f"control {label} has a mismatched packet link")
        packet_path = packet_dir / f"{key[0]}-{digest[:16]}-control.md"
        expected_packet = build_review_packets(run, issue, digest)["control"]
        if packet_path.is_symlink() or packet_path.resolve(strict=True).parent != packet_dir \
                or packet_path.stat().st_size > 100_000 \
                or packet_path.read_text(encoding="utf-8") != expected_packet:
            raise ValueError(f"control {label} packet differs from frozen run")
        rows[key]["control_applicable"] = verdict
        rows[key]["rationale"] += " Control: " + cells[3]
    if any(rows[key]["control_applicable"] is None
           for key in selected if key[1] == "differential"):
        raise ValueError("worksheet is missing a differential control judgment")
    if v4:
        heading = "## Stage 3: Issue-level control viability"
        if worksheet.count(heading) != 1:
            raise ValueError("v4 worksheet needs one issue-level viability section")
        section = worksheet.split(heading, 1)[1]
        viability = {}
        for line in section.splitlines():
            if not line.startswith("| pytest-dev__pytest-"):
                continue
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if len(cells) != 4 or cells[0] in viability:
                raise ValueError("duplicate or malformed issue viability row")
            issue_id = cells[0]
            if issue_id not in {item["instance_id"] for item in issues}:
                raise ValueError("viability row names an undeclared issue")
            expected_link = (f"[Issue report](../runs/review_packets/"
                             f"{issue_id}-{manifest_sha256[:16]}-viability.md)")
            if cells[1] != expected_link or cells[2] not in {"Yes", "No", "Unclear"} \
                    or not 10 <= len(cells[3]) <= 900:
                raise ValueError("issue viability needs matching packet, verdict, and reason")
            issue = PublicIssueContext(**frozen["public_issues"][issue_id])
            packet_path = packet_dir / f"{issue_id}-{manifest_sha256[:16]}-viability.md"
            if packet_path.is_symlink() or packet_path.resolve(strict=True).parent != packet_dir \
                    or packet_path.stat().st_size > 100_000 \
                    or packet_path.read_text(encoding="utf-8") != \
                    build_viability_packet(issue, manifest_sha256):
                raise ValueError("issue viability packet differs from frozen issue")
            viability[issue_id] = (cells[2].lower(), cells[3])
        if set(viability) != {item["instance_id"] for item in issues}:
            raise ValueError("issue viability does not cover the study")
        for (issue_id, _arm), row in rows.items():
            row["issue_control_viability"] = viability[issue_id][0]
            row["issue_control_viability_reason"] = viability[issue_id][1]
    return "".join(json.dumps(rows[key], sort_keys=True) + "\n" for key in sorted(rows))


def write_review_outputs(outputs: tuple[tuple[Path, str], ...], *, write: bool) -> None:
    """Preflight all outputs and preserve exact UTF-8 bytes on Windows."""
    for path, content in outputs:
        if path.is_symlink() or (path.exists() and
                (path.stat().st_size > 5_000_000
                 or path.read_bytes() != content.encode("utf-8"))):
            raise ValueError(f"existing output differs: {path.name}")
    if write:
        for path, content in outputs:
            if not path.exists():
                with path.open("xb") as handle:
                    handle.write(content.encode("utf-8"))
                    handle.flush()
                    os.fsync(handle.fileno())
