# Revision process review and improvements

Reviewed and implemented 2026-11-19, before the first v13 paid declaration.
The subsequent [development test](V13_DEVELOPMENT_RESULTS.md) froze these changes
and exercised three real revisions. V1-v12 prompts and saved results remain
unchanged. The implementation-stage checks below preserve that earlier record.

## Findings and actions

| Priority | Shortcoming | Action or remaining limit |
|---|---|---|
| High | Revision instructions repeated rules without an ordered repair process. | Rewrote both v13 revision prompts around the first unmet prerequisite, minimal coherent repair, retained fixes and a final consistency check. |
| High | Later generations lost compact context about earlier failures. | Added bounded history of generation states, static findings, target/control outcomes and review states, without duplicating full older candidates or reviewer prose. |
| High | Repeating code while changing only rationale was not explicit. | Added source-only fingerprints and repeat references. These are advisory, not automatic rejection or semantic equivalence checks. Formatting changes still produce distinct hashes. |
| High | Instructions to strengthen passing tests could encourage incorrect oracles. | Require checking the public requirement before changing an oracle. Preserve the same correct invariant and repair shared incidental logic consistently. |
| Medium | The generator did not know its remaining call allowance. | Supply remaining calls, an upper bound on generation slots retaining one review slot, and a final-opportunity flag. Token/cost/revision limits still apply. |
| Medium | Accumulated prompt rules increased instruction text. | Consolidated baseline instructions from 4,217 to 2,917 characters and paired instructions from 7,711 to 4,215 versus v12: 30.8% and 45.3% reductions. Added history has overhead; total tokens and cost depend on all input. |
| High, open | Reviewer advice and mechanical contrast do not establish semantic alignment or a meaningful control. | Preserve execution witnesses alongside fallible review guidance. Independent quality/control/viability judgments remain necessary. |
| High, open | No controlled comparison isolates better repairs from prompt/memory changes. | The subsequent v13 development cohort exercises real repair but is small and adaptive. Keep its outcomes separate; controlled broader evaluation remains necessary. |
| Medium, open | XML observations and structural argv contrast cover bounded subsets. | General XML semantic reasoning and arbitrary variable-argv edits remain unsupported by this prompt change. |

## Implementation and prior work

`revision_guidance.py` derives memory only from preceding local events. The
workflow has at most four calls and carries at most three prior generations.
Historical reviews contribute only their states. Current detailed feedback and
the immediately previous candidate remain available. Both arms use the same
mechanism; baseline has no control evidence.

Initial generation and target-only alignment review receive no new history.
Paired revision memory is never forwarded into blinded target review. Fixed
outcomes, gold tests and official patches remain excluded from generation.
The runtime and artifact auditor reconstruct the same revision context. History
tampering fails replay even after request rehashing. Original contexts/events
are not mutated. No model calls, executions or reflection budget are added.

[Self-Refine](https://arxiv.org/abs/2303.17651) motivates structured feedback
followed by refinement. [Reflexion](https://arxiv.org/abs/2303.11366) motivates
retaining feedback across attempts. This adapts those ideas using deterministic
observation summaries inside the existing loop, rather than replicating their
full algorithms. Their reported gains are not established for this project.

## Verification

All **532 offline tests** pass, including ten new revision regressions covering
static/runtime/review repair, both arms, repeated code, remaining allowance,
accepted/rejected replay, tampering, immutability and legacy behavior. Existing
CLI, frozen-input, all-call settlement, collection and blinding checks pass.
Source/scripts and the new tests pass Python 3.10 grammar checks.

All 11 archived mechanical summaries/reports and seven calibration sets replay
byte-for-byte. No adapter code changed this session; the preceding twelve-container
parser/observer checks remain separate evidence. No new Docker execution, paid
call, image download or build was needed. The journal remains 116 calls/
$0.26117725 in local debits, no pending request; final-evaluation funds are untouched.
