# V36: reject unsupported control read paths

2026-11-24. Implements the highest-priority inactive-input finding from V35.
This is an opt-in validation/repair-feedback change, not a claim that syntax
proves semantic control validity. Earlier profiles and outcomes remain intact.

## Implementation

The new binding_use module resolves the same exact scalar selector as the typed
constructor and inspects its selected Python program, including named literal
child programs. It classifies the supported evidence:

- **read:** a direct Name Load is present. This does not establish that the read
  affects the tested operation, nor resolve shadowed names or control feasibility.
- **unknown:** dynamic namespace access, string conditions, special framework
  names, class/attribute access, unknown imports or enclosing source consumers
  could observe the value. These cases are not rejected as unused.
- **unread:** no supported read path exists in the bounded subset. V36 rejects
  the pair before execution with control_binding_no_supported_use and gives
  source-bound repair guidance to select an actually consumed input.

For embedded programs, a direct write_text/write_bytes argument is recognized
as transport. Other enclosing reads remain unknown: the valid summary pattern
that computes an outer flag with `"runxfail = True" in child_program` is preserved.
Scalar literals in class/framework namespaces and pytest string conditions also
remain unknown. INI keeps its separate existing assignment/file/CLI path checks.
Candidate code is parsed, never executed for this analysis. Existing source,
AST-node, binding-count and nesting bounds apply; malformed UTF-8 is handled as
unsupported rather than raising from digest construction.

The repair context now lists read/unknown/unread facts for available selectors
and the rejected selector. It distinguishes outer-driver settings from inactive
child duplicates. Read facts are advisory; all common-oracle, contrast and fresh
review requirements remain. Runtime and raw-record audits use the same gate.
V36 retains V35's explicit budget tiers and concise review, with no resource or
model increase. Earlier profiles do not receive the new gate.

This conservative design follows the distinctions in [Python's AST
documentation](https://docs.python.org/3.12/library/ast.html) and preserves the
module-global string evaluation documented by [pytest](https://docs.pytest.org/en/stable/historical-notes.html).
It is independently implemented, not a resolved interprocedural data-flow engine
or a new research method. Unknown flow is not treated as proof of no effect.

## Offline regression evidence

Source-only replay covers 51 previously locally valid scalar-control generations
from V35's shared conditions: 34 read, two unknown source-text consumers and 15
unread. These are repeated trajectory events, not independent issues. Unread
cases occur in scope (4), JUnit (7) and summary (4). None of the previously
accepted final pairs would be rejected by this check, including the effective
source-text summary variant. No old outcome or analysis is overwritten.

Seven focused tests cover inactive child/outer duplicates, source-text consumers,
aliases, dynamic/string evaluation, framework names, attributes/classes, unknown
imports, ambiguous/oversized/invalid sources, Unicode errors, INI exemptions,
profile isolation, source-bound repair feedback, tamper rejection, expanded trace
reconstruction and CLI/collection integration. The complete suite is **703 tests**.

## Three frozen live diagnostics

One paired branch per scope/JUnit/summary issue reuses the original V30 initial
request and provider response, but recomputes its validation under V36. The old
observation is reused only if the new gate admits execution. All three initial
candidates are now statically rejected; their obsolete observations are not
attached to the new records. Original source records remain unchanged.

The protocol uses the unchanged eight-call/120,000 cumulative-input tier, the
same model/low effort, initial/revision prompts, source and pinned images.
Repair-context facts and the new gate are the interventions. This is an adaptive
diagnostic, not a fresh matched cohort or independent replication. V35's expanded
paired runs are the saved comparison, not newly sampled baseline arms.

| Case | V35 expanded result / logical calls | V36 result / logical calls | Observation |
|---|---|---|---|
| Scope 5221 | Rejected / 7 | Rejected / 7 | Initial inactive scope is rejected before running. Later repairs repeatedly attempt unsupported whole-program edits instead of factoring a scalar inside the child. All seven new-branch candidates are static rejections. |
| JUnit 5692 | Rejected / 7 | Rejected / 7 | Initial unused child/family is rejected. The model later selects the actually consumed outer family and repairs XML-root handling, but both report formats still fail the property; no passing control. |
| Summary 7432 | Accepted, fixed-pass / 6 | Accepted, fixed-pass / 3 | Rejects unused child flag immediately; next generation edits a consumed outer argv input, obtains target-fail/control-pass, and passes fresh review. |

The confirmed success count remains **1/3**. The summary recovery uses half as
many logical calls in this trajectory; total calls are 17 versus the saved 20.
Reconstructed logical model cost is $0.03651055 versus $0.04582140. These are
conditional observations, not an established population efficiency gain.

The summary control substitutes --tb=short for --runxfail. It removes the public
trigger and preserves the observed skip operation and common assertions, but
also changes an unrelated traceback option. Its exact minimality/semantic
validity is not independently adjudicated. A fresh valid AI verdict and a fixed
pass are not independent control-quality proof.

Scope exposes the next repair weakness: repeated whole-child-source strings in
control_edit.value are incompatible with the scalar-binding contract. The check
correctly rejects those edits, but the model does not recover. JUnit now reaches
the intended configuration input, yet changing report family does not produce a
working negative control. The new gate does not solve control feasibility,
unsupported representation repair, known-buggy public controls or repr review.

## Infrastructure interruption and exact recovery

After scope finished, Docker's Linux engine stopped. The transport's generic
message reported the pinned image unavailable, but inspection showed the daemon
pipe was absent. Docker Desktop was restarted in the background; the exact pinned
JUnit image was verified unchanged. No image pull, rebuild or new binding occurred.

At interruption, all eight newly charged responses were settled, including two
JUnit replies before its first admitted execution. Their request/response archives
and hashes were frozen in interruption.json. Recovery skips completed scope and
requires both JUnit wire hashes/replies to match before allowing another send.
It reuses those replies without charge and executes the already-generated
candidate. Original producer, recovery script, completed run and both start
records remain hash-bound. There is no repeated initial draft, favorable
resampling or uncertain-charge override.

The initial input freeze had one preflight UTF-8 handling correction before any
paid request. Both zero-API declarations remain; the executed bundle is
v36_binding_use_diagnostic_r2. It matches current implementation.

## Final verification and usage

- Full suite: **703 tests pass**, including the final UTF-8 case; Python 3.10
  syntax and the current frozen inputs are checked.
- Independent raw replay covers all **17 logical events / 17 distinct raw
  responses**: three historical initial replies and **14 newly paid responses**.
  The two recovered replies are included in those 14, not charged again.
- After every generation ended and raw/settlement audit passed, the single
  accepted target was hash-frozen and passed the official fix once, exit 0, with
  fixed-source guards. No fixed data enter model requests; no rejected candidate
  gains acceptance/export credit.
- New local cost estimate: **14 calls/$0.02962790**. Cumulative ledger:
  **662 calls/$1.34308685**, no pending request, explicit experiment guards
  **1,000 calls/$5**. Final-evaluation funds are untouched.
- Existing primary reports, V35 results and independent quality labels are
  preserved. The eight-issue V35 mechanical 5/8 and its bytes/cache quality flags
  remain unchanged; this three-case diagnostic is not pooled into that score.

Evidence: runs/validation/v36-binding-use-offline.json and
runs/validation/v36-binding-use/{generation-summary,raw-audit,fixed-summary}.json.
Recovery evidence is in interruption.json and recovery-started.json in the same
directory. Source/frozen settings are in
config/studies/v36_binding_use_diagnostic_r2.{plan,protocol,inputs}.json.
The completed live producers have one-shot sentinels; do not rerun them to
replace unfavorable outcomes.
