# V24: paired control construction from one typed trigger binding

Declared 2026-11-23 before paid v24 requests. This change directly targets pair
construction rather than adding more generic feedback. V23's skip/cache pair
lost three generations to escaped anchors; repr/control repairs can change whole
method bodies, and bytes/text repairs can accidentally change multiple inputs.

The paired generator returns one target and a control_edit with binding,
literal_type and value. Local code resolves one unique scalar assignment and
changes its value. A qualified name such as source/condition selects a binding
inside a named literal child program. Unqualified names must be globally unique
across supported programs. No arbitrary source anchor, method-body replacement,
expression evaluation or silent escape guessing is allowed. Typed values are
bounded strings, hexadecimal bytes, integers, finite floats, Booleans or None.

The target remains byte-identical. UTF-8 source spans change only the input
literal and containing literal program encodings; physical line counts are
preserved. Embedded programs must be complete literals assigned to names; depth,
AST size, binding count and output size are bounded. Ambiguity, unsupported
syntax, unchanged values or missing bindings fail closed without execution.
Oracle bindings still fail the existing semantic checks. Constructing one
literal change does not prove that the control removes the issue trigger.

Revision feedback now retains the failed typed edit and a bounded source-hash-
bound binding catalogue, instead of showing only an identical materialized pair.
Target/control execution, strict target-fail/control-pass acceptance and fresh
target-only review remain required. Baseline prompts/model/budget/retrieval are
unchanged from v23; paired prompts change to explain this construction grammar.
The earlier repair memory stays constant. No fix/gold evidence enters generation.

Focused development cohort, selected before calls for observed paired failures:
5495 bytes/text, 5692 JUnit control, 7168 repr control, 7373 escaped skip/cache edit.
Run numeric order with alternating arms, retaining eight first arms. This is
four development-exposed cases, not a new all-eight result or independent
replications. Report confirmed fail-pass/all four, fixed inconclusive/false
acceptance separately, constructor/static rejections and executed contrasts.
Compare the same subset of v23 and the fresh baseline; do not pool cohorts or
claim causal superiority. Independent quality/control applicability stays blank.

Starting ledger: **406 calls/$0.79394810**, no pending request. Maximum **32 calls/
$0.40** gives **438 calls/$1.19394810**, inside unchanged **450-call/$2** local
guards and the authorized $5 development allowance. Per-arm four-call/token/cost
caps and model/low reasoning remain unchanged; final-evaluation funds untouched.
No image pulls/builds. Finish tests, archived-study replay, frozen inputs and
no-cost preflight before paid requests. Keep live calls sequential with ledger
audits. Older profile request/analysis reconstruction remains unchanged.

## Observed paired functionality

All eight first arms completed: baseline **4/4**, pair **1/4** confirmed
fail-pass, zero accepted fixed failures/inconclusive checks. On these same four
issues v23 was baseline 3/4, pair 1/4; this is not an aggregate performance gain.

The construction bottleneck does improve: v23 executed five of nine paired
generations, rejecting four statically. V24 executes seven of eight, with one
missing binding selector repaired using the source-bound catalogue. There are
no escaped-anchor failures, method-body edits or multiple-trigger changes.
The target source stays byte-identical to the returned target in every
construction. The remaining controls expose actual execution/oracle problems.

| Issue | Baseline | Pair | Paired result |
|---|---|---|---|
| 5495 | Fail-pass | Not accepted | Both controls fail: mixed operand types, then a string diagnostic without the assumed byte-specific marker. |
| 5692 | Fail-pass | Not accepted | Two both-fail pairs; target review becomes aligned but control never passes. |
| 7168 | Fail-pass | Not accepted | A target-fail/control-pass pair is vetoed on a condition included in the public reproducer; revision loses the target failure. Separate v25 tests review grounding. |
| 7373 | Fail-pass | Fail-pass | Wrong qualifier module2/module2_condition repairs to source2/module2_condition; the control value is the actual string "skip ". Fresh review and fixed check pass. |

7373 recovers from v23's three escaped missing anchors to a confirmed strict
pair. Conversely, v23's bytes success does not repeat. This is a focused
development comparison, not held-out effectiveness or a causal gain claim.

Usage: **24 calls/$0.04519140**, 13 generations/11 reviews. All raw analyses
and full requests replay. Fourteen new binding-construction regressions bring
the pre-run full suite to **641 tests**. Twenty-one completed studies/seventeen
calibration sets replay unchanged. Eleven new calibration packets and independent
control-quality worksheets remain blank. Ledger after v24: **430 calls/
$0.83913950**, no pending request; unchanged 450/$2 guards, final funds untouched.

Reports: runs/comparison/v24_paired_bindings. The next paired limitation is
semantic control planning and the reviewer veto, rather than free-text edit
materialization. A constructed one-input delta is not semantic control proof.
