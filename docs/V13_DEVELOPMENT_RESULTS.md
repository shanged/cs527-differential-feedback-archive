# V13 revision development test

Declared 2026-11-19 before any paid v13 calls. This is adaptive development
testing, separate from final evaluation. Run baseline and differential on:

- pytest-5692: previously development-exposed JUnit issue, chosen to inspect
  execution-backed XML prerequisite feedback and the consolidated revision loop.
- pytest-8365: first listed unused pytest instance in the local SWT Lite mirror,
  chosen without examining its gold test or patch content. Its public report
  concerns temporary-directory creation with unusual Windows usernames; the
  pinned runner is Linux, so portability/control viability are explicit risks.

The first four arm results will be retained, including static rejection,
negative review, false acceptance and non-reproduction. No arm will be replaced
to improve the result. Alternate arm order by issue as the batch runner does.
Baseline and paired arms share the same model, context bounds, four-call budget
including review, and token/cost limits. Accept targets using buggy execution
and issue alignment before a separate frozen-target official-fix evaluation.

Maximum new allowance: 16 requests/$0.20 in local per-arm caps, not provider
billing. At declaration the journal contains 116 requests/$0.26117725 in local
debits with no pending request. Increase only the cumulative call cap from
120 to 144 to cover this cohort; retain the $1 local cap and the user's separate
$5 final-evaluation allowance. No final-evaluation funds are allocated here.

The new pytest-8365 image is acquired explicitly from the published linux/amd64
manifest digest `sha256:5696e17525585b697622d1106c6d08d5293fa0fd102205a88b74bce0e8831ef2`.
Registration requires exact buggy-source and official-fix environment smoke
checks. The executor itself continues to use only immutable local image IDs
and never pulls images. Onboarding does not establish semantic reproducibility.

Measure mechanical fail-pass, false acceptance, executed/accepted targets,
generations/reviews/revisions, revision guidance and XML observations actually
used, role-level latency, tokens and local cost. Compare exposed pytest-5692
historically only as descriptive context, not a controlled prompt-only ablation.
The new issue has no previous local paid comparator. Independent quality,
control applicability and viability judgments remain blank for the user's review.

## Completed first-run results

All four first-run arms completed on 2026-11-19 (artifact timestamps use UTC).

| Issue | Arm | Mechanical result | Calls (generation/review) | Model latency | Local usage estimate |
|---|---|---|---:|---:|---:|
| pytest-5692, JUnit metadata | Baseline | Buggy fail / fixed pass after revision | 4 (2/2) | 20.766 s | $0.00528315 |
| pytest-5692, JUnit metadata | Differential | Unaccepted; both members fail | 3 (3/0) | 39.172 s | $0.00764405 |
| pytest-8365, unusual username | Baseline | Buggy fail / fixed pass | 2 (1/1) | 13.391 s | $0.00280460 |
| pytest-8365, unusual username | Differential | Target fail/control pass; fixed target pass | 2 (1/1) | 17.047 s | $0.00343420 |

Baseline mechanical fail-pass is **2/2**, differential **1/2**, with no accepted
target failing its fixed check. Baseline used six calls/$0.00808775; differential
used five calls/$0.01107825. Total: **11 calls/$0.01916600**, 35,912 input tokens,
8,490 output tokens and 90.376 seconds of summed recorded model-request latency.
Recorded test execution time totals 18.530 seconds; this excludes some Docker
and host orchestration overhead and is not wall-clock batch duration. Accounting
is local, not provider billing. Journal: **127 calls/$0.28034325**, no pending
request. Default guards are now 144 calls/$1. No final-evaluation allowance used.

## What the new functionality actually exercised

The JUnit baseline initially asserted hostname/timestamp on the plural
`testsuites` document root. Its valid negative review identified this mismatch.
The revision received runtime root observations, the original failure, review
guidance and new bounded history/final-generation guidance. It selected the
`testsuite` child and obtained buggy-fail/fixed-pass after an aligned review.
This is a real successful repair; there is no ablation establishing which
feedback component caused it. The failure output itself also exposed the root.

The JUnit pair first changed only the report filename, so both inputs exercised
the missing-metadata behavior. The next candidate corrected traversal but
introduced two literal differences and was statically rejected. The final
candidate repaired that structural issue but still used filenames as its
contrast: both members failed. Its own intended-delta text acknowledged that
the control was a second input witness rather than non-triggering. It was not
accepted, and the remaining single call could not cover generation plus review.
No official-fix check was run for this rejected arm. Runtime and static repair
both received the new history; prompt polish did not solve control selection.

Three paid revision requests exercised the guidance: one negative-review repair,
one runtime repair and one static repair. No invalid review contract occurred,
so the review-contract correction path was not exercised by this cohort.

For pytest-8365, neither arm needed revision. The pair changed a mocked username
from `contoso/john_doe` to a separator-free version. Both invoked inner pytest
with the same tmpdir-creation oracle, `returncode == 0`. The slash reproduces the
path-separator problem on Linux without requiring Windows. The target failed
during inner fixture setup, the control passed and the frozen target passed
the fix. This is consistent mechanical evidence, while independent judgment
about its relationship to the Windows report remains pending.

## Ground truth and independent review

After generation and target freezing, the separate benchmark reference validator
verified both issues using all declared FAIL_TO_PASS tests and five sampled
PASS_TO_PASS tests per issue. The two JUnit reference tests and the new tmpdir
reference test failed on buggy code and passed the official fix; all ten sampled
stability tests passed on both revisions. Results are saved under
`runs/reference_validation/v13_revision_development-d716bc5812afeb0a/`.
This is not a full-suite result, and gold tests/patches were not generation data.

Source-bound reports, explicit execution coverage, retrieval/control audits,
mechanical exports, a blank uncertainty-aware quality/viability worksheet and
four all-call calibration packets are under
`runs/comparison/v13_revision_development/`. The static audit flags dynamic inner
source construction in the accepted pair; it is advisory. Actual nested runs
are recorded. Independent judgments remain blank; this session does not fill
them from model verdicts or reference-test success.

Inputs SHA-256: `7d8ef224939eadb3fbd1ac8d7c399df99862534888087c2e3aac9108e9e9a720`.
Manifest SHA-256: `2a836cddf1cfff6d18bfde329e3eaa32fed1a42dfb6cae8f33f7f8a2e521baea`.
Pytest-8365 was registered only after buggy/fixed environment smoke checks passed.
One image was explicitly downloaded; execution adapters themselves never pull.

## Interpretation and next priorities

This small adaptive cohort does **not** show a paired-workflow advantage. On the
previously exposed JUnit issue, v10 baseline had a false acceptance; v13 repaired
its mismatch and passed the fix, while the paired arm remained unaccepted in
both versions. This is descriptive context, not a controlled prompt-only gain.
The new issue supplies useful additional evidence, not an effectiveness rate
for unseen pytest bugs. The main next priorities remain meaningful non-triggering
control selection, explicit issue-level control viability, and independent
target/control review before larger prospective evaluation.
