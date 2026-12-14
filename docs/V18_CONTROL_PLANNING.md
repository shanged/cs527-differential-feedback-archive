# V18: preserve the invariant when selecting and repairing a control

Declared 2026-11-22 before paid v18 requests. The two v17 logging rejections
were investigated rather than automatically exempted. Their control expectation
coincided with a filename, so merely permitting that data flow would not establish
a meaningful control. No oracle gate is relaxed and no new input-relative
subprocess exemption is implemented.

V18 changes only paired generation/revision instructions from v17. The generator
first identifies the invariant, then chooses an issue/source-supported condition
or setting that removes the trigger while preserving what is measured. For a
faulty default, an explicit supported configuration may provide a control without
changing semantic test data. Coincidental matches in another field are explicitly
discouraged. Repair instructions explain why replacing an input-dependent
assertion with a fixed literal while retaining the input change can make both
tests fail; they ask the model to reconsider the intervention rather than force
an assertion to pass. Target preservation is guidance, not an enforced scheduler.

The exact-edit wire schema/construction, static gates, reviewer and evidence IDs,
revision context, model/settings, execution and four-call/token/cost budgets are
unchanged. Baseline prompt bytes are identical to v17. Historical artifacts and
rejections remain unchanged. This is a prompt-only method experiment; no claimed
semantic validity, stronger model, extra agent or hidden fallback is introduced.

## Sources and limits

[GenMorph](https://arxiv.org/abs/2312.15302) treats relation quality in terms of
both false alarms and missed faults. The applicable lesson is to examine whether
the relation is justified, rather than maximize acceptance by removing checks.
Its genetic search is not implemented. The official
[pytest logging documentation](https://docs.pytest.org/en/4.6.x/reference.html)
documents separate logging configuration controls; generation must still use
interfaces supported by its exact buggy-source/public context. No benchmark fix,
gold test, generated replacement control or issue-specific option is injected
into the new prompts.

## Declared diagnostic cohort and measures

Use both remaining unaccepted v17 paired cases (5227 and 5692), plus the first
numerically sorted v17 paired success (7373) as a regression case. Both arms run
anew, in numeric issue order and alternating arm order. All six first-run arms
are retained. This is adaptive development selection, not held-out evidence.
No unfavorable outcome may cause replacement of an issue or arm.

Primary outcome: fail-pass across all three cases. Also measure false acceptance,
static rejection / generated candidates, both-fail controls, review/edit-contract
errors, calls, tokens, local cost and model/test time. Compare v17 on these same
cases descriptively; one stochastic run and outcome-based development selection
cannot establish a causal/general improvement. Fixed-code evaluation occurs only
after the selected target is frozen. Independent quality/control/calibration
worksheets remain blank.

Maximum 24 calls/$0.30 using existing per-arm limits. Starting cumulative ledger:
210 calls/$0.45323280, no pending request. Existing 240-call/$1.50 guards cover
the entire maximum with no increase. Authorized development allowance remains
$5; separate final-evaluation funds are untouched. Use installed pinned images,
with no pulls/builds, and pass offline tests and no-cost preflight before calls.

## Validation before paid requests

All 583 offline tests pass. Five new tests cover bounded/versioned prompts,
unchanged baseline/reviewer bytes, retention of archived logging rejection,
unchanged wire schema/code/settings, review blinding and full CLI/archive/
collection/calibration/batch/public-source integration. Fifteen completed study
summaries/reports and eleven calibration sets replay unchanged. Python 3.10
syntax checks pass. The .env remains ignored.

Frozen input SHA-256:
`4b1d040e97bfedb6ebdb76b2490c82c577ee273d4c0b904257251e48ffd6afb1`.
No-cost Docker/source preflight verified all three existing image contexts and
full 24-call/$0.30 budget coverage, without an API request, pull or build.

## Completed first-run results

All six declared arms completed and were retained. Five accepted targets passed
conclusive isolated fixed checks. There were no false acceptances, unresolved
fixed checks, invalid edit contracts, invalid review contracts or provider errors.

| pytest issue | Previous v17 pair | New v18 pair | Fresh v18 baseline |
|---|---|---|---|
| 5227 | Unaccepted | Fail-pass | Fail-pass |
| 5692 | Unaccepted | Unaccepted | Fail-pass |
| 7373 | Fail-pass | Fail-pass | Fail-pass |

| Measure on these same three issues | v17 pair | v18 pair | v18 baseline |
|---|---:|---:|---:|
| Fail-pass / all issues | 1/3 | 2/3 | 3/3 |
| Statically rejected / generated candidates | 2/7 | 0/5 | 0/4 |
| Executed generations | 5/7 | 5/5 | 4/4 |
| Model calls | 8 | 7 | 8 |
| Local estimated cost | $0.01939995 | $0.01393465 | $0.01153405 |

The logging pair succeeded on its first generation plus review. Its control
kept the logger data and expected output fixed and added one supported explicit
log_format option group. The target exercised default formatting, while the
control exercised explicit formatting under the same operation and assertion.
The frozen target passed with the official fix. This avoids the previous
filename-coincidence route; independent semantic applicability remains unjudged.

The regression case 7373 also succeeded in one generation plus review. JUnit
still used three both-fail pairs. Its first pair had an incidental writable-path
problem, which the model repaired. Later pairs reached the metadata assertion
but changed junit_family; both settings lacked hostname/timestamp. That setting
was not observed to remove the trigger. Repeating an ineffective configuration
change did not yield a passing control. These failures do not independently
prove that no valid control exists.

Paired cost fell about 28.2% on these cases, with fewer generations and no static
rejections. Paired still costs about 20.8% more than the fresh baseline and
trails its reproduction count. The unchanged baseline also improved from 2/3 in
v17 to 3/3 in v18, and all three baseline initial request hashes are exactly
equal to v17. Sampling variation is real: a single adaptively selected run
cannot establish how much improvement comes from the instructions. These
results support further evaluation, not a causal or general superiority claim.

Baseline: 4 generation + 4 review calls; 27,445 input / 3,894 output tokens;
44.187 seconds summed model latency and 11.453 seconds recorded test runtime.
Paired: 5 generation + 2 review calls; 29,497 input / 5,467 output tokens;
58.971 seconds model latency and 15.016 seconds recorded test runtime. All three
last-generated pairs were executable. Runtime includes fixed checks, excludes
orchestration and is not wall time.

Total new usage: 15 calls/$0.02546870 local estimate. Cumulative journal:
225 calls/$0.47870150 local debits, no pending request. Cumulative guards remain
240 calls/$1.50. No final-evaluation funds, image pulls or builds were used.

All 15 raw generation/review analyses replay exactly, including edit materialization,
static findings and evidence-ID resolution. The 30 request/response files are
hash-bound in `runs/comparison/v18_control_planning/api-journal-audit.json`.
Mechanical/diagnostic reports, execution coverage, control/retrieval audits,
exports, blank independent worksheets and six calibration packets are saved.
Sixteen completed study summaries/reports and twelve calibration sets replay
unchanged; interrupted v15 remains excluded. Frozen current inputs are verified.

## Remaining priority

Investigate target progress and control progress separately within the existing
loop. The current target-only review is gated on an already passing control, so
it cannot guide target/requirement repair during persistent both-fail attempts.
An early target review and reuse of a source-bound judgment while the target is
unchanged are possible next changes, but are not implemented by v18. They must
share the call budget, invalidate judgments on target/evidence changes, preserve
strict pair acceptance and never count target-only fallback as paired success.
Control viability for missing global behavior remains an independent question;
more arbitrary input changes must not be treated as evidence of applicability.

Plan SHA-256: `a078d4003a0fa0306ad9a5a696660b14381f4fec703fa53370d2a00a3930f0e1`.

Manifest SHA-256: `85005ef662d684a8abb97f36d541a92da4983f3c805af8a264a19c636534e08d`.
