# V26: stable outer driver for pytest-under-test pairs

Declared 2026-11-23 before paid v26 requests. V25's fresh paired target directly
imports saferepr and keeps a deliberately broken object in the outer pytest
test. Its target returns 'invalid container result', while its control passes;
the run correctly stops without review or acceptance. Reproducing a reporting
bug in the outer reporting framework can destroy the observation needed by the
pair workflow. The old outcome remains preserved as an error, not reclassified.

V26 adds a paired construction rule: tested pytest imports/objects belong inside
a named literal child program; the outer test uses stdlib subprocess helpers
and a common oracle on child exit/output. A static guard rejects direct pytest/
_pytest imports and literal dynamic imports outside those child strings. This
is a bounded driver rule, not a security proof covering all possible dynamic
calls. The existing syntax/oracle/contrast checks still run. Raw fatal outer
results are not silently accepted or converted to assertion failures.

Typed input binding construction and full-reproducer review stay unchanged
from v25. Baseline generation/revision and review prompts are byte-identical;
only paired driver instructions and the paired direct-import preflight change.
Per-arm four-call budgets, model, low reasoning, retrieval and strict fresh-review
target-fail/control-pass acceptance remain unchanged. Child imports use the
normal buggy source binding and guarded fixed binding when evaluated.

One fresh baseline/one fresh pair on the implicated development case, 7168;
retain both first arms. This is a focused functional check, not a broader
effectiveness result. Independent quality labels remain blank. No posthoc fixed
test of the unaccepted v25 target or change to its study results.

Starting ledger **437 calls/$0.85524300**, all settled. Maximum **8 calls/$0.10**
gives **445/$0.95524300**, within unchanged **450-call/$2** guards and $5 authorized
development allowance. Final-evaluation funds untouched, no image pulls/builds.
Complete tests, old-study replay, frozen inputs and no-cost preflight first.

## Observed functional result

The fresh pair now returns a normal target failure and passing control from the
outer runner, with no invalid-container error. It executes the tested object in
a child program, so the reporting crash is observable through the common driver
oracle. The existing reviewer still calls the secondary attribute exception a
different trigger despite the public reproducer including that condition. The
subsequent revision becomes target-pass/control-fail. Final paired result remains
**0/1**; the fresh baseline is also **0/1**. No accepted target or fixed check is
invented. This validates the targeted execution repair, not strategy effectiveness.

V25's four frozen-evidence reviews (old misaligned twice, new aligned twice)
therefore do not establish reliable review improvement on fresh candidates.
The current in-loop reviewer sees only the target, not the experimentally
observed control contrast. Contrast-aware causal verification is a substantive
paired-functionality hypothesis to evaluate separately, with control validity
checks and independent quality review, rather than simply dropping the veto.

Usage **6 calls/$0.01562575**, four generations/two reviews. All raw analyses
and full trace reconstruction replay. All **647 offline tests pass**. Twenty-three
completed studies/nineteen calibration sets replay unchanged; two new calibration
packets remain blank. Source and original failed v25 results are preserved.

Across v24, the frozen review probe, v25 and v26: **37 new calls/$0.07692065**.
Cumulative **443 calls/$0.87086875**, no pending request, unchanged **450 calls/$2**
guards within the $5 development allowance. No final-evaluation spending or
image pulls/builds. These focused experiments are separate, never pooled into
an all-eight success rate. Latest broader eight-issue evidence remains v23.

Reports: runs/comparison/v26_paired_driver; paired construction evidence is in
docs/V24_PAIRED_BINDINGS.md and the fixed-evidence review probe is in
runs/validation/v25-reproducer-review-probe.json.
