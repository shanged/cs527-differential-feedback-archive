# V16: evidence IDs and eight-issue development evaluation

Declared 2026-11-22 before any v16 paid calls. All eight currently approved pytest
instances are included in numeric order: 5221, 5227, 5495, 5692, 7168, 7373, 7432,
8365. This is the complete installed approved registry, not selection by favorable
outcome. These issues are development-exposed; this is not held-out evaluation.
Baseline and paired arms alternate order by issue. Retain every first result.

## One method change from v13

Generation and revision prompts are byte-identical to v13. The generation loop,
quality policy, retrieval, four-call allowance, v13 revision memory and XML
observations are inherited unchanged. V14's extra planning/contrast instructions
and witness memory are not selected. Transport journaling remains an infrastructure
fix. V15's enum response schema remains a failed experiment and is not reused.

V16 changes citation handling only. The target-only review receives a bounded
catalog of exact issue/test/failure excerpts, labeled I01/T01/F01 and so forth.
Its existing six string fields use the same response schema as v13. For quote
fields the model returns IDs; local code resolves them into exact substrings.
Both IDs and resolved quotations are saved and replay-validated. A cross-field,
unknown or tampered ID is invalid. The explicit 'none' reference resolves to an
empty quote and cannot qualify an aligned verdict. Invalid contracts may use
the existing one-repair allowance within the same four calls.

No fuzzy matching, semantic auto-correction, new agent, extra review call or
official-fix feedback is introduced. Catalog entries are citation aids, not
verified facts. Full target evidence remains available for reasoning. Pair
feedback and control source remain hidden from alignment review. The catalog
adds bounded input overhead; savings or better reproduction are not assumed.

## Review of pipeline parts

| Part | Finding and action |
|---|---|
| Budget/transport | The user independently checked provider usage on 2026-11-22 and reported $0.25 total. The old failed request was conservatively reconciled at its full $0.010462 reserved estimate, retaining unknown charge status. No old debit was reduced. |
| Generation/revision | Revert the experimental method choices to v13 for this comparison instead of stacking further prompt changes. |
| Contrast/static validation | Keep the existing unchanged bounded checks; they reject oracle weakening but do not prove semantic control validity. |
| Execution | Use the same approved immutable Docker images, buggy revision, isolation and v13 evidence adapter. |
| Alignment review | Replace error-prone copied quotations with source-bound reference IDs; retain semantic assessment and strict validation. |
| Fixed evaluation | Freeze accepted targets first; no unaccepted target or fixed outcome enters revision feedback. |
| Persistence | Preserve request/response/failure journals and first-run artifacts. Do not retry an uncertain call. |
| Collection/review | Reconstruct request catalogs and quotation resolution; produce mechanical metrics, explicit execution coverage, calibration packets and blank independent worksheets. |

## Budget and predeclared measures

Maximum 64 new calls and $0.80 in existing local per-arm caps. Starting journal:
143 calls/$0.32261070 local debits, no pending request; this includes conservative
manual allowances and is not the provider's reported $0.25 total. The cumulative
local guard becomes 240 calls/$1.50 to cover the cohort, within the authorized
$5 development budget. Separate final-evaluation funds remain untouched.

The current [official model page](https://developers.openai.com/api/docs/models/gpt-5.6-luna)
was checked on 2026-11-22: $0.20/M uncached input and $1.20/M output, with cache
writes at 1.25 times input. Existing conservative $0.25/$1.20 accounting is retained.

Primary measure: fail-pass reproduction for each complete first-run arm.
Secondary measures: false acceptances, executable targets/pairs, static rejections,
revision and review calls, invalid citation contracts, outcomes lost to budget,
tokens, local cost and recorded model/test latency. Report all eight issues and
unresolved outcomes explicitly. Independent semantic/control judgments stay blank.
No causal gain or statistical advantage will be inferred merely from this larger
adaptive cohort or comparisons against differently exposed historical versions.

## Completed first-run results

All 16 declared arms completed. Every first result is retained; none was
regenerated. Accepted targets were frozen before separate fixed-code checks.

| pytest issue | Baseline outcome | Paired outcome |
|---|---|---|
| 5221 | Unaccepted | Unaccepted |
| 5227 | Buggy fail / fixed pass | Buggy target fail / control pass; fixed target pass |
| 5495 | Unaccepted | Unaccepted |
| 5692 | Buggy fail / fixed pass | Unaccepted |
| 7168 | Unaccepted | Unaccepted |
| 7373 | Buggy fail / fixed pass | Unaccepted |
| 7432 | False acceptance: buggy fail / fixed fail | Unaccepted |
| 8365 | Buggy fail / fixed pass | Unaccepted |

| Measure | Baseline | Paired |
|---|---:|---:|
| Mechanical fail-pass / all issues | 4/8 (50%) | 1/8 (12.5%) |
| Accepted during buggy-only generation | 5/8 | 1/8 |
| Accepted but failed fixed check | 1 | 0 |
| Total model calls | 22 | 23 |
| Generation / review calls | 12 / 10 | 22 / 1 |
| Statically rejected generations | 0/12 | 16/22 |
| Executed generations | 12/12 | 6/22 |
| Executable last-generated candidate | 8/8 | 2/8 |
| Local estimated cost | $0.03531845 | $0.05456870 |
| Input / output tokens | 81,749 / 12,401 | 85,718 / 27,616 |
| Summed model latency | 147.141 s | 285.608 s |
| Recorded test runtime | 26.906 s | 18.781 s |

Both methods succeeded on one issue, baseline alone on three, paired alone on
none, and neither on four. Paired cost was about 54.5% higher and summed model
latency about 94% higher. Test runtime excludes orchestration and is not wall
clock. A lower runtime caused by rejecting candidates is not an efficiency gain.

Total usage: 45 calls, $0.08988715 local estimate, 167,467 input / 40,017 output
tokens. Current cumulative journal: 188 calls/$0.41249785 local debits, no pending
request. No final-evaluation funds, image pulls or builds were used.

## What improved, and what did not

All 11 live reviews had valid reference contracts with zero quote/contract
errors or provider schema rejections. This establishes successful citation
transport for these calls, not correct semantic judgments or general reliability.
Ten reviews were baseline and only one paired: most paired candidates never
reached review. Baseline verdicts were five Aligned, three Unclear and two
Misaligned; the sole paired review was Aligned. Independent calibration remains
blank. All unaccepted arms are conclusive generation nonacceptances; fixed
checks for accepted targets are complete.

The main bottleneck is control construction before execution. Sixteen of 22
paired generations were rejected by unchanged conservative static checks:
seven oracle_structure_differs, three oracle_control_flow_unverified, three
control_shared_structure_changed, two control_multiple_trigger_changes and one
control_embedded_program_changed. Counts are unique per code per rejected
generation. All six executed pairs were executable. Historical-ever-executable
coverage (5/8 issues) differs from last-generated-executable coverage (2/8).

Three control-flow rejections involved TemporaryDirectory context managers
around assertions. The analyzer conservatively cannot certify their exit
behavior; these are potential unsupported safe constructs, not independently
confirmed bad controls. Blanket approval or removing the check would weaken the
oracle gate. A narrowly justified supported-context rule needs separate work.

The next method priority is construction of a consistent pair, for example a
single target/template plus an explicit bounded control edit, rather than two
independently generated code bodies. That redesign is not implemented here and
has no measured gain yet. Semantic control applicability and oracle correctness
still require independent assessment. Repeated bad controls do not prove that
an issue has no meaningful control.

Initial request hashes for both arms on the overlapping 5692 and 8365 issues
exactly match their v13 initial requests. Their outcomes nevertheless varied.
One sample per issue, adaptive development exposure and stochastic generation
prevent causal attribution or pooling with older cohorts. V16 underperformed
baseline; improved citation reliability must not be presented as strategy gains.

## Persistence and separate benchmark validation

The immutable `runs/comparison/v16_broader_development/api-journal-audit.json`
binds all 45 request/response pairs (90 files) to request payloads, response IDs
and saved events. Every raw review was reconstructed against original evidence
and matched the saved analysis, including IDs and resolved excerpts. This audit
uses no new paid requests. Mechanical/diagnostic reports, control/retrieval
audits, exports, explicit execution coverage, blank independent worksheets and
11 all-call calibration packets are saved beside the report. No judgments were
filled automatically.

Separate reference validation found a real Git ownership compatibility issue in
7432's image. The runner now creates a temporary Git configuration, disables
inherited system/command configuration and trusts only exact `/testbed` before
revision probing and source archiving. It changes neither host config nor image.
The original inconclusive evidence remains under its earlier implementation
hash. Under the corrected runner, all eight issues reproduce: 13 declared
fail-to-pass transitions and 35 sampled pass-to-pass transitions verify.
Ten pytest-7168 nodes labeled fail-to-pass instead pass both revisions. That
known dataset discrepancy remains a mismatch; nodes are neither relabeled nor
dropped. At least one real failing-to-passing node verifies issue reproduction.
This is a bounded reference check, not a full benchmark-suite run or semantic
proof that generated tests match the report.

Reference evidence:
`runs/reference_validation/v16_broader_development-848316998466cfc5`.
Declaration SHA-256:
`848316998466cfc57fe24dadfb687e9f96108a8af16fa7b5dc04313b23d71943`.
Reference implementation is separately bound and is not a generation input.

## Reproducibility and validation

- Plan SHA-256: `4acd7d78d9388f667346b7013533e6d9c8fb13666a9cdaf74418081934d49638`.
- Frozen input SHA-256: `dfb203117f005117ec1e59521592e895240099980b15a36c4997b88d576c0f39`.
- Manifest SHA-256: `16a3b31969783b089da8789aa8ee215ad49be5c13be949969c641dd004b8b83b`.
- Full offline suite: 569 tests pass, including eight evidence-reference regressions.
- Fourteen completed study summaries/reports and ten calibration sets replay unchanged; interrupted v15 is excluded.
- Python 3.10 grammar and frozen v16 current-input checks pass.

The inherited Git fixture also needed isolation from host-injected Git command
configuration. Only its disposable test environment was changed; source ranking
and generation behavior were preserved.
