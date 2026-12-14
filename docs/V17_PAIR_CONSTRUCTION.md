# V17: one target and a bounded control edit

Declared 2026-11-22 before paid v17 calls. This experiment addresses the measured
v16 bottleneck: 16/22 paired generations were statically rejected. It does not
relax acceptance or claim that a minimal edit establishes semantic applicability.

The generator emits one target plus `control_edit.before` and `control_edit.after`
instead of two full test bodies. Local code requires one unique exact anchor
(including overlapping matches), bounds each edit string to 2,000 characters
and both resulting files to 20,000 characters, and constructs the control.
Missing, ambiguous, oversized and unchanged edits fail closed and enter bounded
static-repair feedback. Malformed protocol objects remain unusable responses.
Existing syntax, oracle, expectation and trigger-contrast checks apply unchanged.
The raw proposal and materialized pair are retained and reconstructed during
artifact audit; changing either invalidates acceptance. Construction executes
no generated code.

V16 evidence-ID review, v13 revision context, buggy-source retrieval, model,
four-call/token/cost limits and isolated execution are retained. Baseline prompt
bytes are identical to v16. The paired prompt changes only to describe the new
output representation and its use during revision. There is no new agent,
automatic baseline fallback, context-manager exemption or fixed-code feedback.
Target preservation during control repair is encouraged, not enforced as a
separate scheduling mechanism. That remains a subsequent possible change.

The representation takes inspiration from parameterized related-test construction
in [MR-Scout](https://arxiv.org/abs/2304.07548), without implementing its relation
mining or asserting equivalence to metamorphic testing. An issue-supported
non-triggering edit is still a hypothesis to test and independently review.

## Declared development comparison

Use all three v16 baseline-only successes (5692, 7373, 8365), plus the sole shared
success (5227) as a regression check, sorted numerically. This selects four
development-exposed issues using known outcomes, so it is a focused adaptive
diagnostic, not holdout evidence or an unbiased population estimate. No outcome
may replace an issue or first-run arm. Both arms run anew with alternating order;
the official fix is used only after acceptance of the frozen target.

Primary outcome is fail-pass reproduction across all four issues. Also report
static rejection / generated pairs, edit-contract errors, executable generations,
review outcomes, false acceptance, model calls, tokens, cost and model/test time.
Compare against saved v16 on these same issues descriptively; stochastic runs
and adaptive selection prevent attributing every outcome difference to the edit
representation. Independent semantic/calibration worksheets remain blank.

Maximum 32 new calls/$0.40 under existing per-arm guards. Starting local ledger:
188 calls/$0.41249785, no pending request. Cumulative 240-call/$1.50 guards cover
the entire worst case without an increase. Authorized development allowance is
$5; the separate final-evaluation allowance remains unused. No image pull/build
is needed. Freeze inputs and pass offline tests/no-cost Docker preflight before
any paid request.

## Offline validation before paid calls

All 578 offline tests passed. Nine new tests cover exact construction, overlapping ambiguous anchors, missing anchors, unchanged/oversized edits, malformed objects,
result size limits, embedded Python, literal list deletion, forbidden oracle and
operation changes, bounded revision without execution of rejected edits, proposal/
control tampering, review blinding, unchanged baseline prompts, CLI persistence,
collection/calibration, frozen inputs, batch and public-source gates. The focused
nine tests passed again after adding public-source gate coverage.

Posthoc representation replay re-encoded all 22 archived v16 pairs as single
bounded exact edits and recovered every original pair and validation result.
This verifies representation compatibility and preservation of rejection; it
cannot show that the model will generate better edits. Source-bound evidence is
`runs/validation/v17-archived-pair-roundtrip.json`.

All fourteen completed study summaries/reports and ten calibration sets replay
unchanged. Python 3.10 grammar checks pass. Frozen input SHA-256:
`b13135903607e730186d263f377ee4e691e4bc57f40817c3fbe6407317b2eea3`.
No-cost preflight verified all four local images/source contexts, no pending
request and budget coverage for 32 calls/$0.40. No image was pulled or built.

## Completed results

All eight first-run arms completed; none was replaced. Five accepted targets
received conclusive isolated fixed checks, all passed. No final-evaluation
funds, image pulls or builds were used.

| pytest issue | Previous v16 pair | New v17 pair | Fresh v17 baseline |
|---|---|---|---|
| 5227 | Fail-pass | Unaccepted | Unaccepted |
| 5692 | Unaccepted | Unaccepted | Fail-pass |
| 7373 | Unaccepted | Fail-pass | Fail-pass |
| 8365 | Unaccepted | Fail-pass | Fail-pass |

| Measure on these same four issues | v16 pair | v17 pair | v17 baseline |
|---|---:|---:|---:|
| Fail-pass / all issues | 1/4 | 2/4 | 3/4 |
| Accepted but failed fixed check | 0 | 0 | 0 |
| Statically rejected / generated candidates | 8/10 | 2/8 | 0/6 |
| Executed generations | 2/10 | 6/8 | 6/6 |
| Model calls (generation + review) | 11 | 10 | 12 |
| Local estimated API cost | $0.02563375 | $0.02295040 | $0.01778455 |

The representation change coincides with fewer static rejections (80% to 25%),
two new paired successes (7373 and 8365), one lost paired success (5227), and
about 10.5% lower paired API cost on the selected issues. The fresh baseline
also lost 5227 despite byte-identical prompts, moving from 4/4 in v16 to 3/4.
This illustrates sampling variation. These are encouraging development
observations, not proof of a causal improvement or superiority: v17 paired still
trails the fresh baseline and costs about 29% more. Independent target/control
judgments and calibration remain blank. No fallback was counted as paired success.

All eight model reviews had valid evidence-reference contracts. All eight paired
generation proposals had valid exact-edit contracts; both static rejections were
oracle_resolved_expectation_changed, not malformed edits or structural drift.
All six executed pairs were executable. The final-generated pair was executable
on 3/4 issues; historical-ever-executable coverage is 4/4 and is not the same
measure. JUnit target failed and control failed on all three generations; no
review call was spent because it never reached target-fail/control-pass.

Baseline: 6 generation + 6 review calls, 42,415 input / 5,984 output tokens,
68.561 s summed model latency and 17.077 s recorded test runtime. Paired:
8 generation + 2 review calls, 41,920 input / 10,392 output tokens, 116.033 s
model latency and 26.376 s recorded test runtime. Recorded runtime includes
fixed checks and excludes orchestration; neither figure is total wall time.

Total new usage: 22 calls/$0.04073495 local estimate. Current cumulative journal:
210 calls/$0.45323280, no pending request, unchanged 240-call/$1.50 guards.
The separate final-evaluation allowance remains unused.

All 22 raw generation/review responses were reconstructed and matched saved
analysis, including raw edit proposals, materialized controls, full validation
findings and evidence-ID resolution. All 44 request/response files are bound in
`runs/comparison/v17_pair_construction/api-journal-audit.json`. Mechanical and
diagnostic reports, execution coverage, control/retrieval audits, exports, blank
independent worksheets and eight calibration packets are saved. Fifteen completed
study summaries/reports and eleven calibration sets replay unchanged; v15 is
still excluded as incomplete.

## Next remaining priorities

1. Distinguish a legitimately input-dependent oracle from an independently
   changed expected value. The logging pair used the same predicate, checking
   the emitted logger-name input in output; the current resolver rejected its
   different resolved string. This is a candidate false rejection, not an
   established valid semantic control. The subsequent literal-assertion repair
   made both tests fail, illustrating the danger of forcing a constant expected
   value. Investigate a narrow input/observation dependency rule with adversarial
   expectation-only, tautology and source-echo examples; do not exempt arbitrary
   changed expectations or weaken the oracle globally.
2. Preserve verified target progress while repairing a failing control. JUnit
   still needs a meaningful non-triggering input under its intended invariant.
   This experiment changes representation, not revision scheduling or semantic
   applicability. More control templates alone cannot establish that a control
   removes the actual trigger.
3. Independently assess quality/control applicability and reviewer calibration,
   then evaluate repeated matched runs and new held-out issues. The selected
   four-issue improvement must not be promoted as a general performance claim.

Plan SHA-256: `c45943a34d1decce13b211320264988bdd0f0d1efea27362b1fc27ca9d8e2a84`.

Manifest SHA-256: `e09f2154cb09003a7b43f6e3b535c764704e6d584acef341a21a3b8f06106cc1`.
