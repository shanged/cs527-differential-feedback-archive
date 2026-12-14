"""Post-run retrieval coverage against pinned SWT-Bench fix locations.

Gold patch paths and hunk locations are used only after generation has ended.
This module never supplies patch text to a model or revision feedback.
"""

from __future__ import annotations

from .dataset import benchmark_metadata_path

from hashlib import sha256
import json
from pathlib import Path
import re
from typing import Any

from .approved_issues import load_approved_issue
from .fixed_verification import load_fixed_patch
from .study_collection import _member_path


_DIFF = re.compile(r"diff --git a/([A-Za-z0-9_./-]+) b/([A-Za-z0-9_./-]+)\Z")
_HUNK = re.compile(r"@@ -(\d+)(?:,(\d+))? \+\d+(?:,\d+)? @@(?:.*)\Z")
_LINE = re.compile(r"(\d+): ")


def parse_python_fix_hunks(patch: str) -> dict[str, list[tuple[int, int]]]:
    """Return old-side hunk spans for changed Python paths, never patch text."""
    if not isinstance(patch, str) or len(patch.encode("utf-8")) > 20_000:
        raise ValueError("official patch is invalid or oversized")
    spans: dict[str, list[tuple[int, int]]] = {}
    current: str | None = None
    for line in patch.splitlines():
        if line.startswith("diff --git "):
            match = _DIFF.fullmatch(line)
            if match is None or any(".." in path.split("/") for path in match.groups()):
                raise ValueError("official patch has an unsafe diff path")
            old, new = match.groups()
            current = old if old.endswith(".py") and new.endswith(".py") else None
            if current is not None:
                spans.setdefault(current, [])
        elif line.startswith("@@ "):
            match = _HUNK.fullmatch(line)
            if match is None:
                raise ValueError("official patch has a malformed hunk header")
            if current is not None:
                start = int(match.group(1))
                count = int(match.group(2) or "1")
                if start > 1_000_000 or count > 100_000 or len(spans[current]) >= 1000:
                    raise ValueError("official patch hunk is out of bounds")
                # Zero-line insertions are anchored to the preceding old line.
                end = start + max(count, 1) - 1
                spans[current].append((start, end))
    if len(spans) > 100 or not any(spans.values()):
        raise ValueError("official patch has no bounded Python fix hunks")
    return spans


def _snippet_lines(snippet: str) -> set[int]:
    return {int(match.group(1)) for line in snippet.splitlines()
            if (match := _LINE.match(line)) is not None}


def audit_retrieval(root: Path, manifest: dict[str, Any],
                    manifest_sha256: str) -> dict[str, Any]:
    """Audit saved matched contexts and fixed-patch locations by exact hashes."""
    metadata = (root.parent / "research" / "issue2test"
                / "issue_to_test_generation" / "results" / "swt_lite_instances.json")
    if manifest.get("validation_profile") not in {"v2", "v3", "v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} \
            or not isinstance(manifest.get("issues"), list) \
            or not 1 <= len(manifest["issues"]) <= 100:
        raise ValueError("retrieval audit needs a declared source-context study")
    records = []
    for issue in manifest["issues"]:
        issue_id = issue["instance_id"]
        contexts = []
        for arm in ("baseline", "differential"):
            selection = issue[arm]
            path = _member_path(root, selection["run_artifact"], "generation", ".json")
            raw = path.read_bytes()
            if len(raw) > 1_000_000 or sha256(raw).hexdigest() != selection["source_run_sha256"]:
                raise ValueError("retrieval audit run differs from manifest")
            run = json.loads(raw)
            if run.get("instance_id") != issue_id:
                raise ValueError("retrieval audit run has wrong issue")
            contexts.append(run["buggy_source_context"])
        if contexts[0] != contexts[1]:
            raise ValueError("matched arms had different retrieved contexts")
        approved = load_approved_issue(root / "config" / "approved_issues.json", issue_id)
        spans = parse_python_fix_hunks(load_fixed_patch(benchmark_metadata_path(root, issue_id), approved))
        selected = {item["path"]: _snippet_lines(item["snippet"])
                    for item in contexts[0]["files"]}
        hits = sorted(path for path in spans if path in selected)
        overlapping = []
        total_hunks = sum(len(hunks) for hunks in spans.values())
        for path, hunks in spans.items():
            for index, (start, end) in enumerate(hunks, 1):
                if any(start <= line <= end for line in selected.get(path, ())):
                    overlapping.append({"path": path, "hunk": index})
        records.append({
            "instance_id": issue_id,
            "selected_paths": sorted(selected),
            "fix_python_paths": sorted(spans),
            "fix_path_hits": hits,
            "fix_path_misses": sorted(set(spans) - set(hits)),
            "fix_hunks": total_hunks,
            "snippet_hunk_overlaps": overlapping,
        })
    return {"study_id": manifest["study_id"],
            "manifest_sha256": manifest_sha256,
            "issues": records,
            "totals": {
                "issues": len(records),
                "fix_python_paths": sum(len(row["fix_python_paths"]) for row in records),
                "fix_path_hits": sum(len(row["fix_path_hits"]) for row in records),
                "fix_hunks": sum(row["fix_hunks"] for row in records),
                "snippet_hunk_overlaps": sum(len(row["snippet_hunk_overlaps"])
                                               for row in records),
            },
            "interpretation": (
                "Post-run file and line-span coverage proxies only. Exact fix-path presence "
                "does not prove issue relevance; missing coverage does not prove generation "
                "could not infer a test. Patch contents were not used for generation."),
            }


def render_retrieval_audit(report: dict[str, Any]) -> str:
    lines = [f"# Retrieval audit: {report['study_id']}", "",
             "Post-run comparison of saved buggy-source snippets with official patch paths and old-side hunk spans.",
             "Patch content was never supplied to generation or revision feedback.", "",
             "| Issue | Fix Python paths retrieved | Fix hunks overlapped by snippets | Missed fix paths |",
             "|---|---:|---:|---|"]
    for row in report["issues"]:
        misses = ", ".join(f"`{path}`" for path in row["fix_path_misses"]) or "none"
        lines.append(f"| {row['instance_id']} | {len(row['fix_path_hits'])}/{len(row['fix_python_paths'])} "
                     f"| {len(row['snippet_hunk_overlaps'])}/{row['fix_hunks']} | {misses} |")
    total = report["totals"]
    lines += [f"| **Total** | **{total['fix_path_hits']}/{total['fix_python_paths']}** "
              f"| **{total['snippet_hunk_overlaps']}/{total['fix_hunks']}** | |", "",
              "Path coverage and hunk overlap are retrieval diagnostics, not semantic relevance judgments.",
              "A snippet can overlap a changed region yet be unhelpful, and an issue may be testable without it.",
              "", f"Manifest SHA-256: `{report['manifest_sha256']}`.", ""]
    return "\n".join(lines)
