# V31: lossless repair-context compaction

Prospective single-continuation diagnostic, 2026-11-23, before additional paid requests. The full V30 broader run is preserved at baseline 8/8, pair 3/8. No continuation result changes that score.

The saved repr arm stops after generation 1 and an unclear review. It has used 14,740 input tokens. Its next repair reserves 45,766 conservatively estimated input tokens, exceeding the remaining 45,260 by 506. The repair context contains a separate control_assessment object whose three string fields duplicate feedback.review exactly. Removing only that duplicate saves 604 serialized units: the reservation becomes 45,162 and fits the unchanged 60,000-token allowance.

V31 removes control_assessment only when its exact key set is control_verdict/control_reasoning/control_quote and all three values are strings identical to the corresponding full-review values. The complete review remains. Different, extra or nontext assessment data are preserved. No source, observation, quote, verdict, reasoning or provenance is truncated. Prompts, model, review schema/instructions, source context, constructor/oracle gates, four-call limit, output limits and dollar limits are unchanged. Runtime and artifact audit apply the same compaction before request construction.

Test one branch from the first two frozen V30 repr events. Replay their exact archived responses and original buggy observation; verify both wire hashes and preserve the prefix's original records/latencies. Only calls three and four may send new requests, with fresh buggy execution and strict fresh review. Original usage counts against the same four-call/60,000-input/16,000-output/$0.05 per-arm allowance. No resampling, review override, extra call or alternative prefix is allowed. If the continuation is accepted, freeze it and run the official fixed check afterward without model access to fixed evidence. Preserve failure, refusal, inconclusive or budget-stop outcomes as well.

The V31 plan freezes the configuration for this diagnostic, not a new matched cohort. The branch is an adaptively selected mechanism check, not an independent first-run success or aggregate improvement estimate. Its artifact and lineage are separate from the V30 manifest. Replayed calls are logical prefix calls already charged in V30; report newly paid calls and cost separately. Maximum two new requests/$0.05 reserve, within the existing 600-call/$2 local guards and user's development authorization. Final-evaluation funds remain untouched.

After the single continuation finishes, perform one separately labeled, no-API fixed-only diagnostic of the original frozen V30 generation-1 target. Generation is over; no model may receive that patch or outcome. Use the pinned patch and fixed-source guard. This retrospective check characterizes a possible review veto, never marks the original run accepted, changes its score, produces an approved export or treats fixed-pass alone as independent semantic ground truth. Keep it outside the primary results directory. Preserve a failure or inconclusive outcome as well. The rejected continuation itself is not eligible for production fixed evaluation.

## Completed diagnostic

The exact duplicate is removed and the previously blocked request is sent within the original limits. All unique context data remain, and the first two event records—including observations and latencies—match the frozen prefix exactly. The new generation narrows __getattribute__ to fail only for `attr`, otherwise returning object.__getattribute__. That removes a condition present in the public reproducer. Both target and control now pass on buggy code, so the branch is correctly rejected at three logical calls. It receives no new AI acceptance review or production fixed evaluation, and there is no retry.

One new paid call costs **$0.00339495**. This establishes a request-admission/capacity fix, **not an improved reproduction outcome**. The unsuccessful repair exposes the separate need to preserve source-supported trigger conditions and add causal observations rather than remove the part an uncertain reviewer questions.

The separately declared posthoc check of the **original** V30 generation-1 target passes the verified fixed revision (exit 0) with fixed-source safeguards active. Its original buggy target failed, its control passed, and its in-loop target review was unclear despite a valid control assessment. Thus a rejected candidate meets the mechanical contrast and held-out fail-pass conditions. This is evidence of a potentially costly review veto, not independent semantic quality ground truth, a changed original acceptance, a new primary success or an approved export. No patch/outcome is provided to a model and no new generation follows this check.

Artifacts: `runs/validation/v31-repair-continuation.json`, `v31-continuation-audit.json` and `v31-original-target-posthoc-fixed.json`. Raw analysis replay covers all three logical branch responses, including the two already charged prefix responses. Only one is newly paid. The audit confirms 45,766 versus 45,162 next-request reservations, identical prefix records and no unique evidence loss.

Final ledger: **570/$1.13514940**, no pending request, **600 calls/$2** guards. Total new usage across V29, V30 and this continuation is **62 calls/$0.12920130** local estimates. Separate final-evaluation funds remain untouched. Twenty-seven primary studies/twenty-three calibration sets reconstruct, and all 679 offline tests pass. V31 remains a diagnostic branch, not a twenty-eighth matched study.

The diagnostic branch is stored in `runs/validation/v31-branch-run.json`, outside
primary generation selection. The original location metadata and exact executed
script are archived, with a hash-bound relocation record. Source bytes, raw
requests/responses, outcomes and all primary reports are unchanged. This prevents
an adaptive continuation from being selected as a fresh primary arm later.
