# V9 broader development declaration

Declared 2026-11-18, America/Indianapolis, before model calls for this cohort.
This is development testing within the user's authorized $5 testing allowance;
the separate $5 final-evaluation allowance is not used.

## Selection and resources

Select all six currently approved pytest SWT-Bench issues other than 7432,
ordered by numeric instance ID: 5221, 5227, 5495, 5692, 7168, 7373. This rule
avoids choosing cases after seeing current-version outcomes. These issues were
used or discussed during prior development and are not unseen/held-out. Cover
both arms for each issue under the unchanged v9 generation/review protocol.
Do not pool results with earlier versions or the repeated 7432 smoke runs.

Twelve arms have a worst-case allowance of 48 total model calls and $0.60 in
local usage-estimated arm caps. Each arm retains four generation-plus-review
calls, 60,000 input tokens, 16,000 output tokens and $0.05. The model, rates,
exact public issue and buggy-source context are matched across arms. Order is
the existing alternating baseline/pair-first batch schedule. Keep every first
saved run, including rejections and failures; do not regenerate unfavorable arms.

The existing journal has 55 historical calls and $0.14693270 in conservative
local budget debits, with no pending request. Raise only its default call ceiling
from 60 to 120 before freezing this cohort, retaining the stricter $1 overall
local cost ceiling and full append-only history. The worst case fits both
remaining allowances. The user previously confirmed the provider's $5 limit;
local estimates are not provider billing. No retry follows an uncertain charge.

## Preflight and provenance

Before paid calls, repeat pinned-image buggy and official-patch fixed smoke
checks for every selected issue using trusted assert-True fixtures. These verify
environment/source/patch readiness, not issue-specific reproduction. Do not
download images or modify the approved registry. A failed preflight blocks the
batch; it is recorded rather than replaced based on generated outcomes.

The generator uses the approved local benchmark public-field projection. This
development cohort does not claim a new prospective GitHub-source declaration
or cold issue exposure. Freeze exact public issue, prompt/schema, implementation
hashes and settings before generation, then run the existing full preflight.

## Evaluation and reporting

Only accepted frozen targets are evaluated on the official fix. The fix and
fixed outcomes must never enter prompts or revision feedback. Preserve pending
or inconclusive results explicitly. Collect per-issue/arm outcomes, costs,
generation/review counts, stop categories, exact execution denominators,
retrieval and structural-control diagnostics. Prepare target-first quality,
control viability and all-call calibration packets without filling judgments.

Independent review remains pending. Mechanical successes are not automatically
valid issue reproductions or controls. Describe failure mechanisms from the
retained traces without changing frozen results. Findings may inform a future
separately versioned method; do not change v9 midway through this cohort.

Live first-run outcomes and validation will be appended after completion.

## Completed first-run results

All twelve arms completed on 2026-11-18. Both trusted environment smokes passed
for each issue, the full six-issue image/context/budget preflight passed, and
all eight accepted targets received conclusive official-fix checks. No arm was
regenerated, no image was pulled or built, and no fixed output entered generation.

| Issue | Behavior | Baseline | Differential |
|---|---|---|---|
| 5221 | Fixture scope display | False acceptance: fail/fail | No accepted target |
| 5227 | Default logging format | Fail/pass | No accepted target |
| 5495 | Byte assertion diagnostics | False acceptance: fail/fail | Fail/pass |
| 5692 | JUnit hostname/timestamp | False acceptance: fail/fail | No accepted target |
| 7168 | Exceptions in representation | Fail/pass | No accepted target |
| 7373 | Warning behavior | Fail/pass | Fail/pass |

Baseline: 3/6 fail-pass, six accepted, three false acceptances, twelve model calls
(six generation/six review), $0.01494995 local usage estimate. Differential:
2/6 fail-pass, two accepted, no accepted target failing the fix, seventeen calls
(thirteen generation/four review), $0.03580935. Paired counts: both succeed one,
baseline only two, differential only one, neither two. There are no pending fixed
checks. Four differential runs stopped with `alignment_review_budget_exhausted`:
the workflow preserves a slot for mandatory review rather than buying a generation
that cannot be reviewed within four total calls. This status does not mean a review
was attempted in every stopped run, or that all four slots were spent.

Total new usage: 29 calls and $0.05075930 local estimate. The append-only journal
now has 84 historical calls, $0.19769200 in local budget debits, and no pending
request; the separate final-evaluation allowance remains unused. These figures
are local accounting, not a provider billing statement.

Execution coverage is explicit: baseline six executable targets/six generations;
differential ten/thirteen (three static rejections), with all ten executed targets
and controls executable. The last generated differential candidate was executable
on five of six issues, whereas the historical last-executed flag is six of six.
Neither denominator establishes issue relevance or a passing control.

## Findings and next implementation priorities

These are investigator observations, not completed independent quality labels.
Do not alter the frozen v9 results to resolve them.

| Priority | Observed gap | Evidence and required follow-up |
|---|---|---|
| High | Control construction and limited repair remain a bottleneck | Four of six paired runs were not accepted; six executed controls failed. Diagnose issue-level control viability separately from generator failure. Future changes need a separately frozen protocol with the same baseline resources. |
| High | A target-only aligned verdict does not validate the expected oracle | All six baselines were judged aligned, but three failed on the fix. The fixture test assumes a specific scope-header layout; the byte test assumes `first extra item: b'4'`; the JUnit test treats the XML root as the suite. Review assumptions using only public issue/buggy evidence for future generation. Keep official-fix evaluation separate. |
| High | Gate decisions may withhold useful targets | The logging pair received Unclear because no log line was observed. The representation pair received Misaligned even after target fail/control pass. Ten blinded all-review-call packets are prepared; neither verdict is an independent ground-truth judgment. Establish disagreement patterns before changing the gate. |
| Medium | The one-element guard rejects natural option/value groups | The first JUnit pair inserts both `-o` and `junit_family=xunit2` and is rejected; a one-token equivalent passes static checks. A future bounded CLI-aware rule needs regression tests for preserved operation/oracle and unsafe extra changes. It must not simply permit arbitrary multiple edits. |
| Medium | Retrieval still misses relevant files or spans | Five of six official-fix Python paths were retrieved, but snippets overlap only three of eight old-side fix hunks. The representation case misses `src/_pytest/_io/saferepr.py`. These post-run coverage proxies cannot be used as generation context; assess any ranking change prospectively. |

The two accepted pairs have advisory dynamic-inner-source flags, so their
mechanical successes are not quality-adjusted successes. Independent target,
control and issue-viability worksheets remain blank. No superiority claim or
held-out estimate is supported by this selected, development-exposed cohort.

## Artifacts and verification

- Frozen plan and exact public/code/prompt inputs: `config/studies/v9_broader_development.plan.json`
  and its `.inputs.json`; input-bundle SHA-256
  `6f5f53ab4de6166b8a76e08a952ef7495c5e1db34097083c9c6ed8449d1257a4`.
- First-run manifest: `config/studies/v9_broader_development.json`, SHA-256
  `8ba03560e92b78ed2fd27cc9679527c649ec1d82d196b3091aa5859a2f73742e`.
- Ignored local evidence: `runs/comparison/v9_broader_development/`, including
  trusted environment checks, mechanical/diagnostic reports, retrieval/control/
  oracle audits, content-addressed execution coverage, mechanical exports, and
  ten all-call calibration packets. Share calibration packets and the blank
  worksheet alone before judgments; keep its private index hidden.
- Blank quality worksheet: `docs/v9_broader_development_review_uncertainty_template.md`.
- Offline suite: 433 tests passed. The new ledger regression retains sixty
  historical calls, tests continued accounting and dollar enforcement, and checks
  that explicitly retaining the old sixty-call cap still blocks new requests.
  An extended check also exercises the exact default 120-call boundary.
- All seven earlier studies reproduce their mechanical summaries and reports
  byte-for-byte. Historical input bundles remain archived; their current-code
  freshness checks need not pass after the global call allowance changed. Their
  generation protocol and saved results have not been rewritten.
