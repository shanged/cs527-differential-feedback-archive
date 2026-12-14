# V19: target-quality checkpoints during unresolved control repair

Declared 2026-11-22 before any v19 paid requests. This is a change to execution/
review scheduling, not another prompt-only variant. It addresses the observed
v17/v18 JUnit pattern: three both-fail generations, no target review and one
repeated pair AST. It does not assume a meaningful control exists for every bug.

## Method change

V19 retains v18 generation, revision and reviewer prompt bytes, model/settings,
exact-edit construction, retrieval, static/oracle checks and four-call/token/
dollar limits per arm. The baseline is unchanged. Both tests still run in fresh
buggy-revision containers during every executed generation.

For a statically valid pair whose target and control both produce interpretable
failures (outer exit code 1), a target-quality checkpoint now runs. Strong evidence
of zero nested test collection excludes it; infrastructure errors, unknown
execution, timeouts, skips, both-pass and inverted pairs retain existing behavior.
The reviewer sees only the same target/issue/failure evidence as ordinary review,
not the control, arm, checkpoint status or any fixed outcome.

A negative or unclear checkpoint guides target/requirement repair. An aligned
checkpoint guides preservation of the useful target while reconsidering the
control intervention using actual control output. It is explicitly not pair
acceptance, control applicability proof or fixed-code success. Target preservation
is guidance rather than an enforced immutable-target scheduler.

Final acceptance remains target-fail/control-pass and a valid aligned review
bound to that final generation's source and execution evidence. No old verdict
is reused, even if source is unchanged. Both-fail pairs with two aligned target
reviews remain unaccepted. Contract repair shares the same four calls. A new
generation reserves a review slot; early review can reduce available generations
and therefore can hurt performance. This tradeoff is the experiment's question.

The artifact auditor reconstructs checkpoint eligibility, review requests,
source/evidence binding, post-review guidance, budgets and final acceptance.
Final fixed-code evaluation requires settled ledger entries for every request,
including the early checkpoint and final review. Missing, forged or stale reviews
fail closed. Official fixes remain isolated until accepted-target evaluation.

The design adapts failure-alignment refinement from
[Issue2Test](https://arxiv.org/html/2503.16320v4) and target/issue/failure assessment
from [ReProAgent](https://arxiv.org/html/2607.09123v1) to the proposal's strict
paired loop. It does not implement those complete systems or add agents.

## Declared broader development comparison

Run all eight installed approved pytest cases in numeric order: 5221, 5227,
5495, 5692, 7168, 7373, 7432, 8365. Both arms run fresh, alternating order by
issue. Retain every first result and all 16 arms, without replacement. These
are development-exposed issues, not a new holdout. Historical overlapping v18
results may be compared descriptively; do not pool adaptive cohorts or infer
causality from one sample per issue. Explicit replicate namespaces remain future
work and are not represented as implemented here.

Primary outcome: fail-pass reproduction across all eight issues. Secondary:
false acceptance, executed/static-rejected generations, early checkpoint count/
verdicts, reviewer/edit validity, repaired both-fail transitions, calls, tokens,
local cost and measured model/test runtime. Report unresolved controls and all
budget stops. Independent target/control/viability/calibration judgments stay
blank; no target-only fallback counts as a paired success.

Maximum 64 calls/$0.80 at existing per-arm limits. Starting journal:
225 calls/$0.47870150 local debits, no pending request. Raise only the cumulative
call guard from 240 to 300 to cover all 64; keep the cumulative $1.50 guard.
This remains within the authorized $5 development allowance. Separate $5 final
evaluation allowance is untouched. Use installed immutable images; no pulls or
builds. Pass full offline tests and no-cost preflight, and freeze inputs before
any paid call.

## Validation before paid requests

Full offline suite: 593 tests pass. Ten new checkpoint regressions cover aligned
checkpoint without pair acceptance, negative checkpoint target repair, fresh
final review, stale/missing/forged review rejection, finalization settlement of
both checkpoint and final review, contract-repair budget exhaustion, eligibility
boundaries, review blinding, legacy scheduling and CLI/archive/collection/
calibration/batch/public-source integration. All sixteen completed study reports
and twelve calibration sets replay unchanged. Python 3.10 grammar passes.

Frozen input SHA-256:
`9764f538c41829e34579efc6f01183b624581fc5ae81f73a9d8019db1647107d`.
No-cost preflight verified all eight installed image/source contexts and the
entire 64-call/$0.80 maximum. No image was pulled or built.

## Completed generation and first fixed checks

All sixteen first-run arms completed and were retained. Baseline produced six
confirmed fail-pass targets; paired produced three confirmed fail-pass targets.
The original fixed check labeled the fourth accepted pair (8365) a false
acceptance, but the source-binding investigation below invalidates that fixed
failure as evidence about the patched revision. It is now an inconclusive
supplemental result, not an additional success or confirmed false acceptance.
The original manifest, report and result bytes remain unchanged.

| pytest issue | Baseline | Paired, with guarded fixed audit |
|---|---|---|
| 5221 | Unaccepted | Unaccepted |
| 5227 | Fail-pass | Fail-pass |
| 5495 | Fail-pass | Unaccepted; final target checkpoint aligned, control failed |
| 5692 | Fail-pass | Unaccepted; three static contrast rejections |
| 7168 | Unaccepted | Unaccepted; target checkpoint aligned, no accepted pair |
| 7373 | Fail-pass | Fail-pass |
| 7432 | Fail-pass | Fail-pass |
| 8365 | Fail-pass | Accepted on buggy code; fixed check inconclusive due lost source binding |

| Measure | Baseline | Paired |
|---|---:|---:|
| Confirmed fail-pass / all issues | 6/8 | 3/8 |
| Accepted during buggy-only generation | 6 | 4 |
| Guarded accepted-target fixed checks passed | 6 | 3 |
| Guarded accepted-target fixed checks inconclusive | 0 | 1 |
| Model calls: generation + review | 12 + 10 | 15 + 8 |
| Static rejections / generations | 1/12 | 4/15 |
| Executable last-generated candidate | 8/8 | 7/8 |
| Local estimated cost | $0.03618635 | $0.04323015 |
| Input / output tokens | 81,923 / 13,088 | 95,223 / 16,187 |
| Summed model latency | 145.252 s | 180.876 s |
| Original recorded test runtime | 25.234 s | 35.357 s |

The paired outcome range is 3/8 to 4/8 pending a valid resolution of the one
inconclusive fixed check. It must not be reported as four successes or a resolved
false acceptance. Original runtime excludes supplemental checks and orchestration.

Four early target checkpoints ran on three issues: 5221 Misaligned; 5495
Misaligned then Aligned; 7168 Aligned. None of these issues reached pair
acceptance. The checkpoint feature worked as implemented but did not demonstrate
an increase in primary reproduction success. On the three cases overlapping
v18, paired remains 2/3; stochastic behavior and development exposure prevent a
causal comparison. The eight-issue result remains worse than baseline.

JUnit's three static rejections used a list-valued argv variable with a changed
pytest option group. The bounded contrast analyzer currently recognizes that
option-group change only in a direct subprocess call. This is an unsupported
representation to investigate with alias/mutation-aware checks, rather than
permission to ignore structural differences. Other remaining priorities are
richer buggy-source/test context and explicit replicate identities.

All 18 reviewer contracts and 27 generation response parses were auditable;
all 45 raw analyses match saved events in
`runs/comparison/v19_target_checkpoint/api-journal-audit.json` (90 request/response
files). Reports, execution coverage, control/retrieval audits, mechanical exports,
blank independent worksheets and eighteen calibration packets are saved.
Independent quality/applicability judgments remain unfilled.

Usage: 45 calls/$0.07941650 local estimate. Cumulative journal: 270 calls/
$0.55811800 local debits, no pending request; cumulative guards 300 calls/$1.50.
No final-evaluation funds, image pulls or builds were used. Resuming on 2026-11-23
added no paid requests.

## Post-run fixed-source defect and correction

The accepted paired 8365 target replaced the child environment with only LOGNAME,
discarding PYTHONPATH. A trusted probe confirmed the outer fixed test imported
pytest from the temporary patched checkout while its child imported
`/testbed/src/pytest`, the original buggy installation. The stored fixed failure
therefore did not establish failure on fixed code. No accepted target source
was changed to improve its score.

Added a fixed-only guard for recognized direct Python/pytest launches. It checks
required import-path inheritance, environment-isolation flags and use of the
original checkout as working directory. Unbound launches are blocked and make
fixed verification inconclusive even if the candidate catches the exception.
It does not add environment variables to the candidate's child call or modify
its arguments. Buggy generation/execution and archived bootstrap bytes remain
unchanged. See `FIXED_SOURCE_BINDING.md` for scope and evidence.

A separate source-bound guarded audit rechecked all ten accepted targets with
unchanged source: nine fixed passes and one inconclusive (paired 8365). The first
four checks were preserved when an audit script encountered a legacy registry
entry with an optional patch hash; resumption used verify_fixed_binding and
reused those checks. No paid request or first-result replacement occurred.
Evidence: `runs/validation/v19-fixed-source-recheck-34dee1aa20d80c40`.

The guard was implemented after generation and the study's original fixed
checks. Frozen v19 inputs remain the historical pre-guard bundle; current inputs
differ because of the subsequent harness fix. There were no further paid calls
under that old bundle. Future input freezes include fixed_source_guard.py.

Final validation: 599 offline tests pass, including ten checkpoint and six source
guard tests. Seventeen saved study summaries/reports and thirteen calibration
sets replay unchanged. Six final trusted Docker checks cover inheritance in
both evidence modes, stripping in both modes, original-checkout cwd and isolated
Python. Evidence: `runs/validation/fixed-source-guard-final-2abce3c7769a1330.json`.

Plan SHA-256: `59d5b419e27031642dff6fec30e506eb467e17c29015d4e401391ac7e6867eda`.

Original manifest SHA-256: `1e9961ed91b78b2e5c6c4e87e5b729ee4d5d9689d4acec2baaed98dde471bfbd`.
