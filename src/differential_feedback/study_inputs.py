"""Freeze public generation inputs for a prospective post-pilot study."""

from __future__ import annotations

from .dataset import benchmark_metadata_path

from hashlib import sha256
import json
from pathlib import Path
import re
from typing import Any

from .approved_issues import load_approved_issue
from .dataset import load_public_issue_context
from .openai_generation import (FIRST_RUN_INPUT_USD_PER_MILLION,
                                FIRST_RUN_MODEL, FIRST_RUN_OUTPUT_USD_PER_MILLION)


_SHA = re.compile(r"[0-9a-f]{64}\Z")
_INPUT_FILES = tuple(
    f"prompts/{arm}_{phase}_issue_only_v4.txt"
    for arm in ("pair", "target") for phase in ("generation", "revision")
) + ("schemas/pair_candidate.schema.json", "schemas/target_candidate.schema.json")
_CODE_FILES = (
    "src/differential_feedback/dataset.py",
    "src/differential_feedback/fixed_source_guard.py",
    "src/differential_feedback/api_journal.py",
    "src/differential_feedback/source_context.py",
    "src/differential_feedback/candidate.py",
    "src/differential_feedback/candidate_audit.py",
    "src/differential_feedback/quality_policy.py",
    "src/differential_feedback/runtime_diagnosis.py",
    "src/differential_feedback/evaluator.py",
    "src/differential_feedback/openai_generation.py",
    "src/differential_feedback/workflow.py",
    "src/differential_feedback/baseline.py",
    "src/differential_feedback/container_executor.py",
    "src/differential_feedback/container_plan.py",
    "src/differential_feedback/container_transport.py",
    "src/differential_feedback/cli.py",
    "src/differential_feedback/budget.py",
    "src/differential_feedback/spend_ledger.py",
    "src/differential_feedback/study_inputs.py",
    "scripts/run_study.py",
)


def _direct_bytes(root: Path, relative: str, limit: int) -> bytes:
    path = root / relative
    if path.is_symlink() or not path.is_file() or path.stat().st_size > limit \
            or path.resolve(strict=True).parent != (root / relative).parent.resolve(strict=True):
        raise ValueError(f"study input is linked, missing, or oversized: {relative}")
    return path.read_bytes()


def build_v4_input_bundle(root: Path, plan: dict[str, Any]) -> dict[str, Any]:
    """Project only public issue fields; never archive gold patches or secrets."""
    if plan.get("validation_profile") not in {"v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} or not isinstance(plan.get("study_id"), str) \
            or not isinstance(plan.get("instance_ids"), list) \
            or not plan["instance_ids"]:
        raise ValueError("v4 input bundle needs a declared issue set")
    root = root.resolve(strict=True)
    metadata = (root.parent / "research" / "issue2test" /
                "issue_to_test_generation" / "results" / "swt_lite_instances.json")
    if metadata.is_symlink() or metadata.stat().st_size > 10_000_000:
        raise ValueError("benchmark metadata is linked or oversized")
    issues = {}
    bindings = {}
    for issue_id in plan["instance_ids"]:
        approved = load_approved_issue(root / "config/approved_issues.json", issue_id)
        public = load_public_issue_context(benchmark_metadata_path(root, issue_id), issue_id)
        if public.repo != approved.repo or public.base_commit != approved.base_commit:
            raise ValueError("public issue conflicts with approved image binding")
        issues[issue_id] = public.to_dict()
        bindings[issue_id] = {
            "base_commit": approved.base_commit,
            "image_id": approved.image_id,
            "fixed_patch_sha256": approved.fixed_patch_sha256,
        }
    profile = plan["validation_profile"]
    request_files = (tuple(name.replace("_v4.txt", f"_{profile}.txt") for name in _INPUT_FILES)
                     if profile in {"v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} else _INPUT_FILES)
    if profile in {"v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        request_files = tuple(name.replace("schemas/pair_candidate.schema.json", "schemas/pair_edit_candidate.schema.json") for name in request_files)
    if profile in {"v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        request_files = tuple(name.replace("schemas/pair_edit_candidate.schema.json", "schemas/pair_binding_candidate.schema.json") for name in request_files)
    if profile in {'v28', 'v29', 'v30', 'v31', 'v32', 'v33', 'v34', 'v35', 'v36', "v37"}:
        request_files = tuple(name.replace('schemas/pair_binding_candidate.schema.json',
            'schemas/pair_binding_ini_candidate.schema.json') for name in request_files)
    if profile == "v37":
        request_files = tuple(name.replace('schemas/pair_binding_ini_candidate.schema.json',
            'schemas/pair_joint_candidate.schema.json') for name in request_files)
    code_files = _CODE_FILES
    if profile in {"v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        code_files += ("src/differential_feedback/models.py", "src/differential_feedback/run_records.py")
    if profile in {"v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        code_files += ("src/differential_feedback/semantic_checks.py",)
    if profile in {"v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        from .alignment_review import ALIGNMENT_INSTRUCTIONS, ALIGNMENT_INSTRUCTIONS_V8, ALIGNMENT_INSTRUCTIONS_V9, ALIGNMENT_INSTRUCTIONS_V10, ALIGNMENT_INSTRUCTIONS_V12, ALIGNMENT_INSTRUCTIONS_V13, ALIGNMENT_INSTRUCTIONS_V14, ALIGNMENT_INSTRUCTIONS_V15, ALIGNMENT_INSTRUCTIONS_V16, ALIGNMENT_INSTRUCTIONS_V25, ALIGNMENT_INSTRUCTIONS_V27, ALIGNMENT_SCHEMA, ALIGNMENT_SCHEMA_V27
        instructions = (ALIGNMENT_INSTRUCTIONS_V27 if profile in {"v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} else ALIGNMENT_INSTRUCTIONS_V25 if profile in {"v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} else ALIGNMENT_INSTRUCTIONS_V16 if profile in {"v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} else
                        ALIGNMENT_INSTRUCTIONS_V15 if profile == "v15" else
                        ALIGNMENT_INSTRUCTIONS_V14 if profile == "v14" else
                        ALIGNMENT_INSTRUCTIONS_V13 if profile == "v13" else
                        ALIGNMENT_INSTRUCTIONS_V12 if profile == "v12" else
                        ALIGNMENT_INSTRUCTIONS_V10 if profile in {"v10", "v11"} else
                        ALIGNMENT_INSTRUCTIONS_V9 if profile == "v9" else
                        ALIGNMENT_INSTRUCTIONS_V8 if profile == "v8" else ALIGNMENT_INSTRUCTIONS)
        if profile in {"v35", "v36", "v37"}:
            from .compact_review import COMPACT_REVIEW_INSTRUCTIONS
            instructions = COMPACT_REVIEW_INSTRUCTIONS
        request_files += (f"prompts/issue_alignment_review_{profile}.txt", ("schemas/issue_alignment_review_v27.schema.json" if profile in {"v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} else "schemas/issue_alignment_review.schema.json"))
        runtime_review_text = _direct_bytes(root, request_files[-2], 50_000).decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
        if runtime_review_text != instructions \
                or json.loads(_direct_bytes(root, request_files[-1], 50_000)) != (ALIGNMENT_SCHEMA_V27 if profile in {"v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} else ALIGNMENT_SCHEMA):
            raise ValueError("v7 review contract files differ from the runtime contract")
        code_files += ("src/differential_feedback/alignment_review.py", "src/differential_feedback/reviewed_workflow.py",
                       "src/differential_feedback/source_ranking.py")
        code_files += ("src/differential_feedback/control_contrast.py",)
    if profile in {"v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        code_files += ("src/differential_feedback/contrast_repair.py",)
    if profile in {"v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        code_files += ("src/differential_feedback/oracle_cues.py",)
    if profile in {"v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        code_files += ("src/differential_feedback/xml_runtime.py",
                       "src/differential_feedback/revision_guidance.py",
                       "src/differential_feedback/junit.py",
                       "src/differential_feedback/bounded_process.py")
    if profile in {"v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        code_files += ("src/differential_feedback/contrast_evidence.py",
                       "src/differential_feedback/counterfactual_revision.py")
    if profile == "v15":
        code_files += ("src/differential_feedback/quote_options.py",)
    if profile in {"v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        code_files += ("src/differential_feedback/review_references.py", "src/differential_feedback/quote_options.py")
    if profile in {"v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        code_files += ("src/differential_feedback/pair_construction.py",)
    if profile in {"v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        code_files += ("src/differential_feedback/target_checkpoint.py",)
    if profile in {"v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        code_files += ("src/differential_feedback/argv_bindings.py",)
    if profile in {"v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        code_files += ("src/differential_feedback/context_grounding.py",)
    if profile in {"v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        code_files += ("src/differential_feedback/control_repair_memory.py",)
    if profile in {"v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        code_files += ("src/differential_feedback/binding_control.py",)
    if profile in {"v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        code_files += ("src/differential_feedback/contrast_review.py",)
    if profile in {'v28', 'v29', 'v30', 'v31', 'v32', 'v33', 'v34', 'v35', 'v36', "v37"}:
        code_files += ('src/differential_feedback/ini_control.py',)
    if profile in {'v29', 'v30', 'v31', 'v32', 'v33', 'v34', 'v35', 'v36', "v37"}:
        code_files += ("src/differential_feedback/fixture_bindings.py",)
    if profile in {"v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        code_files += ("src/differential_feedback/repair_compaction.py",)
    if profile in {"v32", "v33", "v34", "v35", "v36", "v37"}:
        code_files += ("src/differential_feedback/grounded_revision.py",)
    if profile in {"v33", "v34", "v35", "v36", "v37"}:
        code_files += ("src/differential_feedback/intervention_effects.py",)
    if profile in {"v34", "v35", "v36", "v37"}:
        code_files += ("src/differential_feedback/compact_review.py",)
    if profile in {"v35", "v36", "v37"}:
        code_files += ("src/differential_feedback/budget_experiment.py",)
        from .budget_experiment import BUDGET_TIERS, experiment_limits
        allowed_budget_tiers = {name: vars(experiment_limits(name)) for name in BUDGET_TIERS}
    if profile in {"v36", "v37"}:
        code_files += ("src/differential_feedback/binding_use.py",)
    if profile == "v37":
        code_files += ("src/differential_feedback/joint_revision.py", "src/differential_feedback/control_sites.py")
    return {
        "version": 1, "study_id": plan["study_id"], "validation_profile": plan["validation_profile"],
        "instance_ids": plan["instance_ids"], "public_issues": issues,
        "approved_bindings": bindings,
        "request_files": {name: _direct_bytes(root, name, 50_000).decode("utf-8")
                          for name in request_files},
        "implementation_sha256": {name: sha256(_direct_bytes(root, name, 200_000)).hexdigest()
                                  for name in code_files},
        "model_settings": {
            "model": FIRST_RUN_MODEL, "reasoning_effort": "low",
            "service_tier": "default", "max_output_tokens_per_call": 4_000,
            "max_calls_per_arm": 4, "max_input_tokens_per_arm": 60_000,
            "max_output_tokens_per_arm": 16_000,
            "local_cost_cap_per_arm_usd": 0.05,
            **({"allowed_budget_tiers": allowed_budget_tiers,
                "max_generation_revisions_supported": 7} if profile in {"v35", "v36", "v37"} else {}),
            "input_usd_per_million": FIRST_RUN_INPUT_USD_PER_MILLION,
            "output_usd_per_million": FIRST_RUN_OUTPUT_USD_PER_MILLION,
            **({"local_cost_cap_per_call_usd": .025, "max_generation_revisions": 3,
                "review_budget": "shared_with_generation"} if profile in {"v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"} else {}),
        },
    }


def bundle_bytes(bundle: dict[str, Any]) -> bytes:
    return (json.dumps(bundle, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def validate_v4_input_bundle(root: Path, plan: dict[str, Any], *,
                             check_current: bool) -> dict[str, Any]:
    digest = plan.get("input_bundle_sha256")
    if not isinstance(digest, str) or not _SHA.fullmatch(digest):
        raise ValueError("v4 plan has no frozen input bundle hash")
    path = root / "config" / "studies" / f"{plan['study_id']}.inputs.json"
    raw = _direct_bytes(root, f"config/studies/{path.name}", 1_000_000)
    if sha256(raw).hexdigest() != digest:
        raise ValueError("frozen study input bundle differs from plan")
    bundle = json.loads(raw)
    if not isinstance(bundle, dict) or bundle.get("study_id") != plan["study_id"] \
            or bundle.get("validation_profile") != plan.get("validation_profile", "v4") \
            or bundle.get("instance_ids") != plan["instance_ids"]:
        raise ValueError("frozen study input bundle conflicts with plan")
    if check_current and bundle != build_v4_input_bundle(root, plan):
        raise ValueError("current generation inputs differ from frozen study bundle")
    return bundle
