# V14: evidence-preserving counterfactual repair

Declared before v14 paid calls. This version stays within the proposal's
target/control generation, differential execution feedback and separate frozen
target evaluation. It adds no agents, model calls, tools for the generator,
fixed-revision feedback or automatic independent quality judgments.

## Root causes identified in retained v13 traces

| Cause | Evidence | Change |
|---|---|---|
| Small code differences were confused with trigger removal. | The JUnit pair repeatedly changed filenames while both members exercised the missing metadata. Its own rationale described a second witness rather than a non-triggering control. | Ask for the public requirement, exact target condition, absent control condition and shared invariant in existing rationale fields. Supply bounded source-derived difference cues during repair. |
| A static rejection replaced the detailed execution context. | V13's second JUnit pair candidate had a multiple-trigger static error. Its next request carried those findings and historical outcome labels, but not the original both-failed diagnostics. | Carry the latest executed generation's bounded failure/output excerpts through subsequent static repair, explicitly bound to that generation and its code hash. |
| Rationale or formatting edits obscured repetition. | V13 source-only fingerprints excluded rationale but still changed with comments/formatting. | Add bounded AST fingerprints for repetition cues without blocking candidates or claiming semantic equivalence. |
| Review may attribute an incidental failure to the issue. | The historical JUnit false acceptance confused the wrapper root with its child. | Strengthen the matched target-only review prompt to check operation execution, first unmet prerequisites, observed object/process and alternative causes before attribution. |

## Implementation and boundaries

`contrast_evidence.py` describes at most four syntactic edits after bounded
AST parsing (20,000 characters, 4,000 nodes, bounded traversal depth). Excerpts
are at most 160 characters; serialized contrast context has an 8 KB ASCII JSON
limit. Direct subprocess argv patterns can identify a binding referenced by
`--junitxml=`. This is a syntactic cue, not taint analysis or proof that a path
is irrelevant: filenames can be legitimate triggers. Unequal sequences are
reported as length changes rather than spuriously aligned token substitutions.
Unsupported parsing remains unknown, never semantic rejection.

`counterfactual_revision.py` retains the most recent actual execution through
static rejection. Each member has at most 600 failure characters, 400 output
characters, eight nested return codes and four XML root tags. The original
source-generation number and source-only code hash identify whose execution
this is. New source is never presented as executed based on an older witness.
When current detailed runtime/review feedback already includes that execution,
the added witness omits duplicate failure/output text. Baseline gets only its
target witness. Neither memory nor paired differences enter target-only review.

Both-failed status means no passing control was demonstrated for that attempt;
it does not determine issue-level applicability. A mechanical contrast is still
only a witness. Prompt instructions explicitly permit uncertainty about control
availability instead of asserting that any one-literal change is non-triggering.
The output schema and acceptance rule remain unchanged.

CLI, batch/source declaration, provenance, collection, exports, reporting,
calibration and replay support opt-in v14. V14 reuses the v13 container evidence
adapter unchanged. V1-v13 execution/revision request behavior remains separate.
Future v14 archives bind the new modules and prompts. Saved historical input
archives retain their original code hashes and are not rewritten.

## Research basis

[Issue2Test section 2.5](https://arxiv.org/html/2503.16320v4#S2.SS5)
uses execution feedback to distinguish reproduction from unrelated failures.
V14 repairs the local loss of that evidence rather than adding another pipeline.

[ReProAgent section 3.5](https://arxiv.org/html/2607.09123v1#S3.SS5)
separates trigger conditions, setup and assertion derivation. V14 adapts that
separation in the existing generation/revision prompts; it does not replicate
the paper's multi-agent architecture or claim its published gains.

[NIST's metamorphic-testing discussion](https://www.nist.gov/publications/metamorphic-testing-cybersecurity)
motivates relating transformed inputs to expected behavior when complete oracles
are difficult. Here the changed input must preserve the same intended invariant.
A syntactic change alone is not a validated relation or semantic oracle.

## Validation and prospective development check

Thirteen new offline regressions cover retained evidence through static repair,
source binding and tampering, matched baseline/blinded review, legacy v13
behavior, output-path caveats, structural repetition, bounded/unsupported AST
patterns, CLI/collection/input locks and batch/source declaration gates.
Before any v14 calls, all 12 archived mechanical studies and eight calibration
sets reproduce byte-for-byte, including the real v13 revised requests.

Declare `v14_counterfactual_development` on the same development-exposed issues
pytest-5692 and pytest-8365, retaining every first arm result and alternating arm
order. This is an adaptive mechanism check, not a holdout, prompt-only ablation
or independent control-applicability judgment. Both arms keep four total calls,
the same model/context bounds, token limits and $0.05 local arm allowance.
Maximum 16 calls/$0.20 fits the remaining 17 slots and $0.71965675 under the
existing 144-call/$1 project guard. No cap change or final-evaluation allocation.

At declaration the journal has 127 calls/$0.28034325, no pending request.
Record all outcomes, whether retained witnesses or contrast cues were used,
revision traces, role-level costs/latency and accepted-target fixed checks.
Broad semantic correctness, independent reviewer reliability and issue-level
viability remain limitations even if this development check succeeds.

## Completed development result

All four first runs were retained: baseline **2/2** mechanical fail-pass, paired
**0/2**. Thirteen calls cost $0.02784990 in local estimates. Baseline used six
calls/$0.00820470; paired used seven/$0.01964520. Summed model-request latency
was 132.127 seconds; recorded test runtime was 26.046 seconds. This cohort did
not improve on v13's paired 1/2 and was more expensive. There is no effectiveness
or efficiency gain claim.

The JUnit pair used configuration values instead of cosmetic filenames, but
both members still failed. Its last candidate weakened the control's oracle;
preflight rejected it before execution. Missing a non-triggering control may
be an applicability limitation here, but these trials do not establish that
no valid control exists.

The username pair initially bypassed the user-derived path using --basetemp,
so both members failed an incidental path assertion. A static oracle-structure
rejection followed. The next revision received the retained original execution
witness, removed the bypass and reached target fail/control pass with the same
oracle. Its final review said aligned but altered a backtick in issue_quote.
Exact quotation validation correctly rejected the response; four calls had
been used, leaving no contract-repair allowance. The arm remained unaccepted
and received no fixed check. This mechanical citation failure motivates the
separate v15 protocol; the v14 result was not replaced or reinterpreted as success.

The real retained v13 both-failed/static-rejection trace also replays through
the new context builder without API or Docker calls. Source/implementation
hashes and the evidence-retention check are saved in
`runs/validation/v14-context-replay-709d63e2803faca3.json`.

All 545 tests passed before freezing inputs. Input SHA-256:
`cb3488274d176a040e0409038a863485224c0a75fc63ff286ba7550410ff4259`.
Manifest SHA-256:
`83ee8bb73f50744fa6ba50e29f57ffcc844d40c0577641388d3c7e88d2578bd3`.
Source-bound reports, blank quality/viability worksheets and four calibration
packets are under `runs/comparison/v14_counterfactual_development/`. No independent
judgments were filled. Journal after this cohort: 140 calls/$0.30819315,
no pending request; no final-evaluation funds used.
