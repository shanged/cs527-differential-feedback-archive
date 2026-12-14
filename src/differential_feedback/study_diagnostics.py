"""Per-issue diagnostics from an already audited, frozen study manifest."""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
from typing import Any

from .study_analysis import summarize_attempt_categories
from .study_collection import _member_path


def _selected(root: Path, selection: dict[str, Any]) -> tuple[dict, dict]:
    run_path = _member_path(root, selection["run_artifact"], "generation", ".json")
    result_path = _member_path(root, selection["result_artifact"], "results", ".jsonl")
    raw_run = run_path.read_bytes()
    raw_result = result_path.read_bytes()
    if len(raw_run) > 1_000_000 or len(raw_result) > 100_000 \
            or sha256(raw_run).hexdigest() != selection["source_run_sha256"] \
            or sha256(raw_result).hexdigest() != selection["result_sha256"]:
        raise ValueError("diagnostic source differs from audited manifest")
    lines = raw_result.decode("utf-8").splitlines()
    if len(lines) != 1:
        raise ValueError("diagnostic result needs one source-bound row")
    return json.loads(raw_run), json.loads(lines[0])


def _nested_exit_divergence(run: dict) -> int:
    """Count executed attempts where the target's inner pytest fails but control's passes."""
    count = 0
    for attempt in run["attempts"]:
        observation = attempt.get("observation")
        if not isinstance(observation, dict):
            continue
        target = observation.get("target", {})
        control = observation.get("control", {})
        target_runs = target.get("nested_pytest_runs", [])
        control_runs = control.get("nested_pytest_runs", [])
        if (len(target_runs) == len(control_runs) == 1
                and target_runs[0].get("returncode") == 1
                and control_runs[0].get("returncode") == 0):
            count += 1
    return count


def render_study_diagnostics(root: Path, manifest: dict, collected: dict) -> str:
    """Render descriptive issue details; never infer independent quality judgments."""
    if collected["manifest_sha256"] != sha256(
            (root / "config" / "studies" / f"{manifest['study_id']}.json").read_bytes()
    ).hexdigest():
        raise ValueError("diagnostic manifest differs from collected study")
    lines = [f"# Study diagnostics: {manifest['study_id']}", "",
             "This report describes the first saved runs audited by the study collector.",
             "It does not provide independent issue-alignment or control-applicability judgments.",
             "", "## Per-issue resource and outcome table", "",
             "| Issue | Arm | Calls | Buggy / fixed | Test runtime (s) | Input tokens | Output tokens | Local cost (USD) |",
             "|---|---|---:|---|---:|---:|---:|---:|"]
    details = []
    for item in manifest["issues"]:
        issue_id = item["instance_id"]
        records = {}
        for arm in ("baseline", "differential"):
            run, result = _selected(root, item[arm])
            if (run.get("instance_id") != issue_id
                    or result.get("instance_id") != issue_id
                    or result.get("configuration") != arm):
                raise ValueError("diagnostic issue or arm differs from manifest")
            records[arm] = (run, result)
            fixed = result["fixed_outcome"] or "not run"
            lines.append(
                f"| {issue_id} | {arm} | {result['attempts']} | "
                f"{result['buggy_outcome']} / {fixed} | {result['runtime_seconds']:.2f} "
                f"| {result['input_tokens']} | {result['output_tokens']} "
                f"| ${result['estimated_cost_usd']:.6f} |")
        details.append((issue_id, records))
    lines += ["", "Runtime is the sum of recorded test executions, including the fixed check when run.",
              ("Model request latency is recorded per v7 model-call event and reported separately from test runtime. "
               "Cost includes both generation and review calls; it is not billing."
               if manifest.get("validation_profile") in {"v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} else
               "Model request latency was not recorded. Cost uses provider-reported tokens and local rates; it is not billing."),
              "", "## Attempt traces and retrieved context", ""]
    for issue_id, records in details:
        baseline, _ = records["baseline"]
        pair, _ = records["differential"]
        context = baseline.get("buggy_source_context", {})
        if context != pair.get("buggy_source_context"):
            raise ValueError("diagnostic arms have different retrieved contexts")
        paths = [item["path"] for item in context.get("files", [])]
        lines += [f"### {issue_id}", "",
                  "Retrieved buggy files: " + (", ".join(f"`{path}`" for path in paths)
                                                if paths else "none") + ".", ""]
        for arm, run in (("Baseline", baseline), ("Pair", pair)):
            analysis = summarize_attempt_categories({"baseline": [run] if arm == "Baseline" else [],
                                                     "differential": [run] if arm == "Pair" else []})
            key = "baseline" if arm == "Baseline" else "differential"
            categories = analysis[key]["attempt_categories"]
            formatted = ", ".join(f"{name.replace('_', ' ')} {count}"
                                  for name, count in categories.items()) or "none"
            lines.append(f"- {arm}: stopped at `{run['status']}`; {formatted}.")
        divergent = _nested_exit_divergence(pair)
        if divergent:
            lines.append(
                f"- **Review cue:** {divergent} pair attempt(s) had an inner pytest failure "
                "for the target and an inner pytest pass for the control. If the target "
                "checks a failure message, the control's passing outer assertion may be "
                "vacuous. This signal is advisory, not a quality verdict.")
        lines.append("")
    lines += ["## Provenance", "",
              f"- Manifest SHA-256: `{collected['manifest_sha256']}`.",
              "- Every run and result byte hash was rechecked against that manifest.",
              "- The study collector separately checked first-run selection, spend-ledger settlement, pinned images, and fixed-target binding.", ""]
    return "\n".join(lines)
