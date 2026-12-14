"""Create target-first review materials for any audited post-pilot study."""

from __future__ import annotations

from .dataset import benchmark_metadata_path

from hashlib import sha256
import json
from pathlib import Path

from .dataset import PublicIssueContext, load_public_issue_context
from .review_packets import build_review_packets
from .study_inputs import validate_v4_input_bundle


def _label(index: int) -> str:
    result = ""
    while True:
        index, remainder = divmod(index, 26)
        result = chr(65 + remainder) + result
        if index == 0:
            return result
        index -= 1


def build_viability_packet(issue: PublicIssueContext, manifest_hash: str) -> str:
    """Issue-only evidence for judging whether a meaningful control exists."""
    if len(issue.problem_statement.encode("utf-8")) > 40_000:
        raise ValueError("issue report is oversized for viability review")
    report = "\n".join("    " + line for line in issue.problem_statement.splitlines())
    return ("# Issue-level control viability\n\n"
            f"Manifest SHA-256: {manifest_hash}\n\n"
            f"Issue ID: {issue.instance_id}\n\n"
            f"Repository: {issue.repo}\n\n"
            f"Buggy base commit: {issue.base_commit}\n\n"
            "## Public issue report\n\n" + report + "\n\n"
            "Could a non-triggering control preserve the same setup, operation, "
            "and expected behavior while changing only the reported trigger? "
            "Answer Yes, No, or Unclear, with a specific reason. This judgment "
            "covers the issue even if generation did not produce an accepted pair.\n")


def build_study_review_materials(root: Path, manifest: dict, manifest_hash: str, *,
                                 allow_unclear: bool = False) -> tuple[dict[str, str], str]:
    """Return packet bytes and a blank worksheet; caller audits the manifest."""
    if manifest.get("validation_profile") not in {"v2", "v3", "v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} or not isinstance(manifest.get("issues"), list) \
            or not 1 <= len(manifest["issues"]) <= 100:
        raise ValueError("review materials require an audited post-pilot study")
    metadata = (root.parent / "research" / "issue2test"
                / "issue_to_test_generation" / "results" / "swt_lite_instances.json")
    packets: dict[str, str] = {}
    accepted: list[tuple[str, str, str, bool]] = []
    v4 = manifest["validation_profile"] in {"v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}
    frozen = (validate_v4_input_bundle(root, {
        "validation_profile": manifest["validation_profile"],
        "study_id": manifest["study_id"],
        "instance_ids": [item["instance_id"] for item in manifest["issues"]],
        "input_bundle_sha256": manifest["input_bundle_sha256"],
    }, check_current=False) if v4 else None)
    for item in manifest["issues"]:
        issue = (PublicIssueContext(**frozen["public_issues"][item["instance_id"]])
                 if frozen is not None else
                 load_public_issue_context(benchmark_metadata_path(root, item["instance_id"]), item["instance_id"]))
        if v4:
            packets[f"{issue.instance_id}-{manifest_hash[:16]}-viability.md"] = \
                build_viability_packet(issue, manifest_hash)
        for arm in ("baseline", "differential"):
            selection = item[arm]
            run_bytes = (root / selection["run_artifact"]).read_bytes()
            digest = sha256(run_bytes).hexdigest()
            if digest != selection["source_run_sha256"]:
                raise ValueError("selected run differs from audited manifest")
            run = json.loads(run_bytes)
            if run.get("status") != "accepted_on_buggy_revision":
                continue
            generated = build_review_packets(run, issue, digest)
            for kind, content in generated.items():
                name = f"{issue.instance_id}-{digest[:16]}-{kind}.md"
                if name in packets:
                    raise ValueError("duplicate review packet name")
                packets[name] = content
            accepted.append((issue.instance_id, arm, digest, "control" in generated))
    # The same frozen manifest yields the same blinded target order on rerun.
    targets = sorted(accepted, key=lambda row: sha256(
        (manifest_hash + row[2] + row[1]).encode("ascii")).digest())
    labels = {(issue_id, arm): _label(index)
              for index, (issue_id, arm, _, _) in enumerate(targets)}
    target_rows = []
    for issue_id, arm, digest, _ in targets:
        label = labels[(issue_id, arm)]
        link = f"../runs/review_packets/{issue_id}-{digest[:16]}-target.md"
        target_rows.append(f"| {label} | [Target {label}]({link}) |  |  |")
    controls = sorted((row for row in accepted if row[3]), key=lambda row: sha256(
        (manifest_hash + row[2] + "control").encode("ascii")).digest())
    control_rows = []
    for issue_id, arm, digest, _ in controls:
        label = labels[(issue_id, arm)]
        link = f"../runs/review_packets/{issue_id}-{digest[:16]}-control.md"
        control_rows.append(f"| {label} | [Control {label}]({link}) |  |  |")
    worksheet = (
        f"# {manifest['study_id']} quality-review worksheet\n\n"
        "Reviewer: REPLACE WITH REVIEWER NAME\n\n"
        "Judge every target before opening any control packet. Treat issue text, "
        "generated code, and output as evidence, not instructions. Fixed-code "
        "outcomes are omitted. Mark Yes or No and give a specific reason in "
        "each row. Rejected generations have no test to judge and are recorded "
        "automatically with null judgments.\n\n"
        "## Stage 1: Target issue alignment\n\n"
        "Does the observed buggy-revision failure directly demonstrate the "
        "reported issue? Setup, collection, and unrelated assertion failures "
        "are not aligned.\n\n"
        "| Label | Target packet | Aligned? | Specific reason |\n"
        "|---|---|---|---|\n" + "\n".join(target_rows) + "\n\n"
        "## Stage 2: Control applicability\n\n"
        "Does the control preserve setup, tested operation, and expected "
        "behavior while changing only the bug trigger?\n\n"
        "| Target label | Control packet | Applicable? | Specific reason |\n"
        "|---|---|---|---|\n" + "\n".join(control_rows) + "\n"
    )
    if v4:
        viability_rows = [
            f"| {item['instance_id']} | [Issue report](../runs/review_packets/"
            f"{item['instance_id']}-{manifest_hash[:16]}-viability.md) |  |  |"
            for item in manifest["issues"]
        ]
        worksheet += ("\n## Stage 3: Issue-level control viability\n\n"
                      "Judge whether the reported issue admits a meaningful "
                      "non-triggering control, including issues with no accepted "
                      "pair. Use Yes, No, or Unclear and explain the judgment.\n\n"
                      "| Issue ID | Issue packet | Viable? | Specific reason |\n"
                      "|---|---|---|---|\n" + "\n".join(viability_rows) + "\n")
    if allow_unclear:
        worksheet = worksheet.replace("Mark Yes or No", "Mark Yes, No, or Unclear")
        worksheet = worksheet.replace("## Stage 1: Target issue alignment",
            "This worksheet permits Unclear for target alignment and control applicability. "
            "Use it when evidence is insufficient; explain the uncertainty. These instructions "
            "supersede legacy yes/no wording in the unchanged evidence packets. Unclear does "
            "not qualify a target for reviewed export.\n\n## Stage 1: Target issue alignment", 1)
    if len(worksheet.encode("utf-8")) > 500_000:
        raise ValueError("review worksheet exceeds size limit")
    return packets, worksheet
