"""Render an audited study comparison as a reproducible Markdown report."""

from __future__ import annotations

from typing import Any

from .openai_generation import FIRST_RUN_MODEL


def _fraction(arm: dict[str, Any]) -> str:
    count = arm["issues"]
    successes = arm["fail_pass_successes"]
    if arm["outcome_resolved_issues"] != count:
        return f"{successes}/{count} confirmed; outcome pending"
    return f"{successes}/{count} ({100 * successes / count:.0f}%)"


def _outcome(value: dict[str, Any]) -> str:
    if not value["generation_accepted"]:
        return "no accepted target"
    buggy = value["buggy_outcome"]
    fixed = value["fixed_outcome"] or "pending"
    return f"{buggy} / {fixed}"


def _categories(values: dict[str, int] | None) -> str:
    if not values:
        return "none"
    return ", ".join(f"{name.replace('_', ' ')}: {count}"
                     for name, count in sorted(values.items()))


def render_study_report(collected: dict[str, Any], *, review_sha256: str | None = None,
                        review_provenance: dict[str, Any] | None = None) -> str:
    """Use only collect_study output, never raw unvalidated run files."""
    summary = collected["summary"]
    attempts = collected["attempt_analysis"]
    study_id = summary["study_id"]
    profile = summary["validation_profile"]
    baseline = summary["baseline"]
    differential = summary["differential"]
    paired = summary["paired_success_table"]
    review = summary["quality_review"]
    if (baseline["issues"] != differential["issues"]
            or baseline["issues"] != len(summary["declared_instance_ids"])
            or review_sha256 is not None and review == "not_provided"
            or review_sha256 is None and review != "not_provided"):
        raise ValueError("report input has inconsistent study or review coverage")
    if review_provenance is not None and review_sha256 is None:
        raise ValueError("review provenance requires a reviewed report")
    lines = [
        f"# Study report: {study_id}", "",
        "## Study design", "",
        f"- Protocol: {profile}; {baseline['issues']} declared issues, both arms per issue.",
        f"- Model: `{FIRST_RUN_MODEL}`. Both arms use the same approved buggy revision, "
        "issue context, four-call limit, and isolated test environment per issue.",
        "- Baseline revises one target from its buggy-run result. Differential revises "
        "a target and non-triggering control from both buggy-run results.",
        "- The first saved run per issue and arm is retained. The frozen target is "
        "checked on the fixed revision only after generation.",
    ]
    if profile in {"v2", "v3", "v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        lines.append("- Bounded buggy-revision source context is matched exactly "
                     "between the two arms for each issue.")
    if profile in {"v5", "v6"}:
        lines.append("- Both arms may revise outer pytest setup/collection errors with "
                     "matching phase and JUnit evidence. Unknown errors, timeouts and "
                     "infrastructure failures stop generation; repairs use the same four-call allowance.")
    if profile == "v6":
        lines.append("- Bounded static checks reject resolved expectation changes, "
                     "unverified assertion control flow, coincidental input-field matches, "
                     "and negative subprocess-output oracles without an explicit exit-status "
                     "precondition. These checks do not establish semantic issue alignment.")
    if profile in {"v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        review_scope = 'target/control' if profile in {'v27','v28', 'v29', 'v30', 'v31', 'v32', 'v33', 'v34', 'v35', 'v36', "v37"} else 'target-only'
        lines.append(f"- {profile.upper()} inherits v6 oracle checks. Generation and {review_scope} AI alignment review "
                     "share four total model calls. Acceptance requires a locally evidence-bound aligned "
                     "review; this same-backbone AI assessment is not independent quality review.")
    if profile in {"v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        lines.append(f"- {profile.upper()} preserves one literal trigger delta or one literal list/tuple insertion/deletion, "
                     "including recognizable embedded Python, while retaining operation and shared structure. "
                     "Reviews request short exact quotes; evidence binding is unchanged. These checks are not semantic control proof.")
    if profile == "v9":
        lines.append("- V9 includes bounded directly captured nested pytest output in the quotable failure text; "
                     "quotes still require exact source membership, including when outer pytest abbreviates an assertion value.")
    if profile in {"v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        lines.append(f"- {profile.upper()} supports one bounded direct pytest configuration option/value group, "
                     "adds buggy-only control/oracle repair hypotheses, and retains up to 1,000 characters "
                     "per captured nested run in target-only review evidence. Review explicitly checks "
                     "prerequisites and unsupported oracle assumptions. Its verdict remains fallible; "
                     "no official fix or fixed outcome enters generation or review.")
    if profile in {"v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        lines.append("- V11 treats same-key literal pytest configuration values as CLI data within "
                     "recognized direct argv, preserving embedded-Python checks elsewhere.")
    if profile in {"v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        lines.append(f"- {profile.upper()} adds source-derived oracle cues and permits one output-contract repair "
                     "for a completed invalid review of the same frozen target/evidence. The repair "
                     "shares the original four-call budget; quote checks and acceptance rules remain strict. "
                     "Transport errors, refusals, incomplete responses and unknown usage are not retried.")
    if profile in {"v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        lines.append("- V13 adds bounded candidate-call-site XML root metadata to buggy review/repair "
                     "context. Metadata is separated from failure quotations and mechanical decisions; "
                     "empty or truncated observations do not prove absence or oracle correctness.")
    if profile in {"v14", "v15"}:
        lines.append("- V14 retains source-bound execution witnesses through static repairs, "
                     "adds syntactic pair-difference cues and structural repetition memory, "
                     "and asks for issue-supported counterfactual planning. These are advisory "
                     "repair inputs, not semantic control or issue-level viability judgments.")
    if profile == "v15":
        lines.append("- V15 constrains review quotation fields to bounded exact source excerpts "
                     "in the response schema. Local checks revalidate offered choices and evidence "
                     "binding; valid quotations do not establish semantic alignment.")
    if profile in {"v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        lines.append("- V17 inherits v16 evidence-reference review and v13 revision behavior. "
                     "The paired generator emits one target plus a bounded exact trigger edit; "
                     "local code constructs the control, rechecks the proposal binding and applies "
                     "unchanged syntax, oracle and contrast gates. This does not prove control semantics.")
    if profile in {"v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        lines.append("- V19 retains v18 prompt bytes and permits target-only alignment checkpoints "
                     "for interpretable both-fail pairs. An aligned checkpoint is revision evidence, "
                     "never pair acceptance. Final acceptance still requires target fail/control pass "
                     "and a fresh source/evidence-bound aligned review within four total model calls.")
    if profile in {"v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        lines.append("- V20 supports a single-use local pytest argv binding consumed by the next "
                     "subprocess call, with unchanged oracle gates and one-trigger contrast rules. "
                     "Mutation, aliases, delayed use and reassignment receive no normalization.")
    if profile in {"v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        lines.append("- V21 retrieves bounded complete relevant functions/tests when they fit, "
                     "and ranks test context using production-call relationships and shared issue terms. "
                     "Only exact buggy Git blobs are read; both arms receive identical bounded context.")
    if profile in {"v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        lines.append("- V22 retains code-bound execution/review history across static rejections, "
                     "detects structural repetition, describes bounded embedded-program AST edits, "
                     "and supplies control repair guidance with literal child-exception cues. "
                     "These are advisory hypotheses; strict acceptance, fresh review and budgets stay unchanged.")
    if profile == "v23":
        lines.append("- V23 fixes process-dependent AST-list diagnostic text from interrupted v22. "
                     "List excerpts use bounded deterministic syntax; paid work starts under a new frozen bundle. "
                     "V22's interrupted results remain separate and are not pooled into this comparison.")
    if profile in {"v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        lines.append("- V24 constructs the control by replacing one uniquely named scalar literal binding, "
                     "including within named literal child programs. Typed values replace escaped text anchors. "
                     "Target source is unchanged; shared code and line counts are preserved. "
                     "The existing oracle/contrast gates and strict fresh-review acceptance still apply.")
    if profile == "v25":
        lines.append("- V25 asks the blinded reviewer to assess the complete public reproducer/failure "
                     "chain before treating a secondary error as incidental. Fatal reporting summaries "
                     "remain distinct from actual zero collection. Exact citations, unclear/misaligned "
                     "vetoes and mechanical guards stay unchanged; no verdict is forced or reused.")
    if profile == "v37":
        lines.append('- V37 allows full joint revision between attempts and direct pytest API tests; '
                     'the V26 mandatory-child-driver restriction does not apply. In addition to named scalar/INI '
                     'bindings, source-bound inline data and unique temporary-path filename edits are supported. '
                     'These V37 exceptions supersede the inherited construction descriptions below/above. '
                     'Both members execute before strict target-fail/control-pass and semantic review acceptance.')
    if profile in {"v26","v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36"}:
        lines.append("- V26 keeps tested pytest imports/crash-prone objects inside child test programs. "
                     "The outer paired driver captures child results; direct project imports are rejected "
                     "before execution. Existing strict acceptance and all v25 review rules remain in force.")
    if profile in {'v27', 'v28', 'v29', 'v30', 'v31', 'v32', 'v33', 'v34', 'v35', 'v36', "v37"}:
        lines.append('- V27 supplies the in-loop paired reviewer with the exact source-bound literal intervention '
                     'and bounded buggy control observations. Target alignment and semantic control validity '
                     'receive separate assessments; acceptance requires aligned target, valid control and '
                     'target fail/control pass. A passing control is not proof of validity. Baseline receives '
                     'target-only evidence. Independent post-generation target review remains separate; '
                     'all-call calibration packets disclose that paired evidence makes the method inferable.')
    if profile in {'v28', 'v29', 'v30', 'v31', 'v32', 'v33', 'v34', 'v35', 'v36', "v37"}:
        lines.append('- V28 admits an explicitly typed pytest INI input only after binding its literal to '
                     'one tmp_path/pytest.ini write and one direct pytest -c consumer. Exactly one supported '
                     'output option changes; code and unconditional oracle checks remain active. Both-fail '
                     'checkpoints run only when a review, another generation and fresh review still fit. '
                     'INI support and scheduling are functional changes, not evidence of improved performance.')
    if profile in {'v29', 'v30', 'v31', 'v32', 'v33', 'v34', 'v35', 'v36', "v37"}:
        lines.append('- V29 checks unresolved builtin-fixture globals in outer test scopes before '
                     'execution or semantic review, using compiler scope information. Arguments, locals, '
                     'closures and module bindings are distinguished; dynamic namespaces are left unknown. '
                     'Both arms receive an explicit pinned-Linux execution contract. Model, four-call '
                     'budget, context and strict paired acceptance are unchanged. This is not a general '
                     'undefined-name checker or an established effectiveness gain.')
    if profile == 'v30':
        lines.append('- V30 is an evaluation namespace for fresh runs of the unchanged V29 method '
                     'on all eight approved development issues. Generation/revision/review prompt bytes, '
                     'policies, model and per-arm budgets are identical; this is not a new algorithm '
                     'or a held-out final evaluation. Earlier V29 outcomes remain separate.')
    if profile == "v18":
        lines.append("- V18 changes only paired generation/revision instructions: choose a source-supported "
                     "control intervention while preserving the measured behavior and expected observation; "
                     "reject coincidental field matches and repair the trigger before substituting an expectation. "
                     "Static checks, exact-edit representation, review and budgets remain unchanged from v17.")
    if profile == "v16":
        lines.append("- V16 keeps v13 generation/revision behavior and the legacy string-only "
                     "review schema. Review quotation fields return evidence IDs resolved locally "
                     "to exact source excerpts; IDs and resolution are replay-validated. "
                     "This does not establish semantic alignment or control applicability.")
    lines += ["", "## Primary outcome", "",
              "Fail-pass means an accepted target fails on the buggy revision "
              "and passes on the fixed revision. Pending fixed checks are not "
              "treated as failures.", "",
              "| Arm | Fail-pass | Accepted on buggy | False acceptances | Resolved issues |",
              "|---|---:|---:|---:|---:|",
              f"| Baseline | {_fraction(baseline)} | {baseline['accepted_during_generation']} "
              f"| {baseline['false_acceptances']} | {baseline['outcome_resolved_issues']}/{baseline['issues']} |",
              f"| Differential | {_fraction(differential)} | {differential['accepted_during_generation']} "
              f"| {differential['false_acceptances']} | "
              f"{differential['outcome_resolved_issues']}/{differential['issues']} |",
              "", "Paired issue outcomes: "
              f"both succeed {paired['both_succeed']}; "
              f"baseline only {paired['baseline_only']}; "
              f"differential only {paired['differential_only']}; "
              f"neither {paired['neither_succeeds']}; "
              f"unresolved {len(paired['unverified_instance_ids'])}.", "",
              "| Issue | Baseline buggy / fixed | Differential buggy / fixed |",
              "|---|---|---|" ]
    for item in summary["issue_outcomes"]:
        lines.append(f"| {item['instance_id']} | {_outcome(item['baseline'])} "
                     f"| {_outcome(item['differential'])} |")
    lines += ["", "## Cost and execution", "",
              f"| Arm | {'Model calls (generation + review)' if profile in {'v7', 'v8', 'v9', 'v10', 'v11', 'v12', 'v13', 'v14', 'v15', 'v16', 'v17', 'v18', 'v19', 'v20', 'v21', 'v22', 'v23', 'v24', 'v25', 'v26', 'v27', 'v28', 'v29', 'v30', 'v31', 'v32', 'v33', 'v34', 'v35', 'v36', "v37"} else 'Attempts'} | Executable buggy tests | Measured test runtime (s) "
              "| Input tokens | Output tokens | Local usage estimate (USD) |",
              "|---|---:|---:|---:|---:|---:|---:|" ]
    for label, arm in (("Baseline", baseline), ("Differential", differential)):
        lines.append(f"| {label} | {arm['attempts']} | {arm['executable_tests']}/{arm['issues']} "
                     f"| {arm['runtime_seconds']:.2f} | {arm['input_tokens']} "
                     f"| {arm['output_tokens']} | ${arm['estimated_cost_usd']:.6f} |")
    lines += ["", "Runtime sums measured test executions; it does not include "
              "model request latency. Cost is a local estimate from provider-reported "
              "token usage, not a billing record.", "", "## Generation diagnostics", ""]
    if profile in {"v7", "v8", "v9", "v10", "v11", "v12", "v13", "v14", "v15", "v16", "v17", "v18", "v19", "v20", "v21", "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v35", "v36", "v37"}:
        lines.append("Model request latency is recorded separately: " + "; ".join(
            f"{arm}: {summary[arm]['model_latency_seconds']:.3f}s, "
            f"{summary[arm]['generation_calls']} generation calls (${summary[arm]['generation_estimated_cost_usd']:.6f}) "
            f"and {summary[arm]['alignment_review_calls']} review calls (${summary[arm]['alignment_review_estimated_cost_usd']:.6f})"
            for arm in ("baseline", "differential")) + ".")
    for label, key in (("Baseline", "baseline"), ("Differential", "differential")):
        item = attempts[key]
        lines.append(f"- {label}: {_categories(item['attempt_categories'])}. "
                     f"Run stops: {_categories(item['run_stop_reasons'])}.")
        if item["control_outcomes"] is not None:
            lines.append(f"  Control outcomes: {_categories(item['control_outcomes'])}.")
    lines += ["", "## Source-bound quality review", ""]
    if review == "not_provided":
        lines.append("No review supplied. Mechanical fail-pass does not establish that a target "
                     "represents the issue or that a passing control preserves its "
                     "setup, operation, and oracle. No quality-adjusted success "
                     "count is reported.")
    else:
        if review_provenance is not None:
            lines += [f"Declared reviewer type: {review_provenance['review_kind_declared']}; "
                      f"reviewer: {review_provenance['reviewer']}.",
                      "The importer does not verify review order or independence; "
                      "the type is self-declared.", ""]
        lines += [
            "The separate source-bound review gives these descriptive counts. "
            "It does not alter the mechanical outcomes. Reviewer identity and "
            "independence must be checked in the review record; these counts "
            "alone do not establish a human review.", "",
            ("| Arm | Reviewed targets | Confirmed issue-aligned fail-pass | Confirmed applicable-control fail-pass |"
             if review.get("quality_judgments_conclusive") is False else
             "| Arm | Reviewed targets | Issue-aligned fail-pass | Applicable-control fail-pass |"),
            "|---|---:|---:|---:|",
        ]
        for label, key in (("Baseline", "baseline"), ("Differential", "differential")):
            item = review[key]
            valid = item["valid_pair_fail_pass_successes"]
            lines.append(f"| {label} | {item['accepted_targets_reviewed']} "
                         f"| {item['aligned_fail_pass_successes']} "
                         f"| {valid if valid is not None else 'n/a'} |")
        lines += ["", "| Issue | Baseline target aligned | Differential target aligned "
                  "| Differential control applicable |",
                  "|---|---|---|---|" ]
        for issue in summary["issue_outcomes"]:
            issue_id = issue["instance_id"]
            def judgment(arm: str, finding: str) -> str:
                if not issue[arm]["generation_accepted"]:
                    return "n/a"
                uncertain_key = ("unclear_controls" if finding == "inapplicable_controls"
                                 else "unclear_accepted_targets")
                if issue_id in review[arm].get(uncertain_key, []):
                    return "Unclear"
                return ("No" if issue_id in review[arm][finding] else "Yes")
            lines.append(f"| {issue_id} "
                         f"| {judgment('baseline', 'misaligned_accepted_targets')} "
                         f"| {judgment('differential', 'misaligned_accepted_targets')} "
                         f"| {judgment('differential', 'inapplicable_controls')} |")
        qualified = {"both": 0, "baseline_only": 0,
                     "differential_only": 0, "neither": 0}
        unresolved = 0
        partial_baseline = partial_differential = 0
        uncertainty_mode = review.get("quality_judgments_conclusive") is False
        for issue in summary["issue_outcomes"]:
            issue_id = issue["instance_id"]
            baseline_ok = (issue["baseline"]["fail_pass_success"]
                           and issue_id not in review["baseline"]["misaligned_accepted_targets"])
            differential_ok = (issue["differential"]["fail_pass_success"]
                               and issue_id not in review["differential"]["misaligned_accepted_targets"]
                               and issue_id not in review["differential"]["inapplicable_controls"])
            if uncertainty_mode:
                def status(arm: str) -> bool | None:
                    record = issue[arm]
                    if not record["generation_accepted"] or issue_id in review[arm]["misaligned_accepted_targets"] \
                            or arm == "differential" and (issue_id in review[arm]["inapplicable_controls"]
                                or issue_id in review.get("issue_control_viability", {}).get("no", [])):
                        return False
                    if not record["outcome_resolved"]:
                        return None
                    if not record["fail_pass_success"]:
                        return False
                    if issue_id in review[arm].get("unclear_accepted_targets", []) \
                            or arm == "differential" and issue_id in review[arm].get("unclear_controls", []):
                        return None
                    return True
                baseline_ok, differential_ok = status("baseline"), status("differential")
                if baseline_ok is None or differential_ok is None:
                    unresolved += 1
                    partial_baseline += baseline_ok is True
                    partial_differential += differential_ok is True
                    continue
            category = ("both" if baseline_ok and differential_ok else
                        "baseline_only" if baseline_ok else
                        "differential_only" if differential_ok else "neither")
            qualified[category] += 1
        if qualified["baseline_only"] + qualified["both"] + partial_baseline != \
                review["baseline"]["aligned_fail_pass_successes"] or \
                qualified["differential_only"] + qualified["both"] + partial_differential != \
                review["differential"]["valid_pair_fail_pass_successes"]:
            raise ValueError("quality-adjusted paired table conflicts with reviewed counts")
        lines += ["", "Quality-adjusted paired outcomes" + (" (conclusive pairs only)" if uncertainty_mode else "") + ": "
                  f"both {qualified['both']}; "
                  f"baseline only {qualified['baseline_only']}; "
                  f"differential only {qualified['differential_only']}; "
                  f"neither {qualified['neither']}."]
        if uncertainty_mode:
            lines += ["", f"Unresolved quality-adjusted pairs: {unresolved}. They are excluded from "
                      "the conclusive paired categories above, not counted as failures. "
                      f"Confirmed successes within those unresolved pairs: baseline {partial_baseline}; "
                      f"differential {partial_differential}. Unclear judgments never qualify a reviewed export.",
                      "Counts above include only explicitly confirmed positive judgments; reference uncertainty "
                      "is reported separately from negative judgments."]
        viability = review.get("issue_control_viability")
        if viability is not None:
            lines += ["", "Issue-level meaningful-control viability: "
                      f"yes {len(viability['yes'])}; no {len(viability['no'])}; "
                      f"unclear {len(viability['unclear'])}. This judgment covers "
                      "all declared issues, including rejected generations.", "",
                      "| Issue | Meaningful control possible? |",
                      "|---|---|"]
            by_issue = {issue_id: verdict for verdict, identifiers in viability.items()
                        for issue_id in identifiers}
            for issue_id in summary["declared_instance_ids"]:
                lines.append(f"| {issue_id} | {by_issue[issue_id]} |")
            reasons = review.get("issue_control_viability_reasons", {})
            if reasons:
                lines += ["", "Issue-level reasons (verbatim from the source-bound review):", ""]
                for issue_id in summary["declared_instance_ids"]:
                    lines.append(f"- {issue_id}: {reasons[issue_id]}")
        lines += ["", "Reviewer disagreements or uncertain judgments should be "
                  "reported separately, without changing frozen run outcomes."]
    lines += ["", "## Interpretation and limits", "",
              "This is a selected, small issue set. The observed paired counts are "
              "descriptive and do not establish a general improvement or superiority "
              "over prior systems. The single-target arm is a simplified "
              "Issue2Test-style ablation, not a full reproduction of Issue2Test. "
              "Differential feedback adds a generated non-triggering control; "
              "its usefulness depends on the control remaining applicable.", "",
              "Related work: [SWT-Bench](https://arxiv.org/abs/2406.12952), "
              "[Issue2Test](https://arxiv.org/abs/2503.16320), "
              "[AEGIS](https://arxiv.org/abs/2411.18015), and "
              "[metamorphic testing](https://www.cs.hku.hk/data/techreps/document/TR-2017-04.pdf).",
              "", "## Provenance", "",
              f"- Study manifest SHA-256: `{collected['manifest_sha256']}`.",
              "- This report is rendered from a fresh source-bound `collect_study` "
              "audit of the manifest and selected artifacts."]
    if review_sha256 is not None:
        lines.append(f"- Quality-review JSONL SHA-256: `{review_sha256}`.")
    if review_provenance is not None:
        lines.append(f"- Worksheet SHA-256: `{review_provenance['worksheet_sha256']}`.")
    return "\n".join(lines) + "\n"
