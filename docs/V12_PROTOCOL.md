# V12: bounded review-contract recovery and source oracle cues

Declared 2026-11-19, America/Chicago, before v12 paid calls. This improves the
existing generation/review loop rather than creating another research task.
V1-v11 outputs remain frozen and must replay unchanged.

## Completed-response contract repair

V10's representation baseline stopped because its review quoted text absent
from the supplied evidence, despite remaining resource allowance. V12 permits
one contract-repair request per mechanically qualifying candidate when a
**completed**, accounted response has locally diagnosed JSON/schema/quote
errors. It reassesses the exact same target and buggy-execution evidence.

Only fixed local validation codes are supplied as repair feedback. The invalid
review's verdict, reasoning, unbound quotations and arbitrary model text are
not passed into the repair request. Any valid verdict remains possible; a
corrected format never implies alignment. Exact quote checks and the accepted
target-fail/control-pass rule remain unchanged. Source/target/evidence hashes
and the original generation attempt bind both reviews.

The invalid response and repair each consume one of the same four total calls,
with the same input/output/cost caps. Repair never reruns the generated tests,
generates a replacement candidate, or receives official-fix information. A
second invalid review is terminal. If insufficient allowance remains, stop as
`alignment_review_budget_exhausted` before making the request. A corrected
Misaligned/Unclear verdict uses the normal generation-repair path only if
enough budget remains. Refusals, incomplete responses, model/tier errors,
transport exceptions, and unknown usage are not automatically retried.

Runtime and artifact audit reconstruct this state machine independently. An
artifact cannot fabricate a repair before a qualifying invalid review, change
its evidence, skip a required available repair, or continue beyond the one-
repair/shared-budget allowance. Accepted-target finalization requires settled
ledger entries for the initial invalid review and the repair as well as every
other request.

## Source-derived oracle cues

V10's JUnit false acceptance assumed an XML root was the requested testsuite
element because the generated variable was called `suite`. V12 adds bounded,
deterministic AST cues for recognized direct ElementTree parse/getroot
assignments. They identify the source expression/binding and ask the reviewer
to check tag/path preconditions before attributing missing attributes to a bug.

These cues are **syntactic advisory context**, not observed runtime types,
semantic facts or static rejection rules. Import aliases can be shadowed;
preconditions may be established elsewhere. No cue certifies an oracle, and an
empty list means no supported pattern was identified. Up to eight cues are
derived from at most 20,000 source characters/4,000 AST nodes, with bounded
expression and binding-name excerpts. Candidate code is never run on the host.

The cue list is recomputed from the exact target source before a request; it
cannot be inserted or edited independently. Cues and repair feedback are not
valid failure-quotation sources. No control, official fix, golden test or fixed
outcome enters alignment review. Existing v11 contrast, source retrieval and
generation/revision prompts are inherited under distinct v12 filenames.

All-call calibration exposes the same target evidence and advisory cues while
hiding machine decisions/repair metadata. Both review calls receive separate
packets; they are dependent assessments of the same candidate, not independent
issue samples. Calibration now counts distinct reviewed generations when
computing generations-without-review, preventing negative coverage counts.

## Frozen development probe

`v12_review_repair_probe.plan.json` selects pytest-7168 because its v10 baseline
actually stopped on invalid quotes. This is a reused, failure-motivated
development issue, not a new holdout or final evaluation. Test both arms with
matched source, model and execution settings, and retain every first result.
The XML cue path is regression-tested offline; this representation probe does
not establish the effectiveness of XML-specific advisory context.

Maximum: eight requests/$0.10 in local arm allowances, with four total calls,
60,000 input tokens, 16,000 output tokens and $0.05 per arm. The model remains
`gpt-5.6-luna`, with existing settings and estimated rates. Larger review
context/repairs consume the same allowance rather than increasing it.

Before this probe the append-only journal has 111 calls/$0.24976685 in local
debits and no pending request. The worst case fits the unchanged 120-call/$1
guard. Use the existing $5 development-testing authorization; the separate $5
final-evaluation allowance remains unused. Estimates are not provider billing.

Freeze exact public/code/prompt inputs before generation, run the pinned-image/
source/budget preflight, then execute sequentially and fixed-check only accepted
frozen targets. No image downloads, installs, favorable-result replacement or
uncertain-charge retry is authorized by this protocol.

## Validation and remaining limitations

Nineteen regressions cover same-evidence recovery in both arms, completed JSON/
schema/quote errors, repeated invalidity, corrected negative verdicts, call and
output-token exhaustion, last-slot recovery, refusals/incomplete/unknown usage/
transport stops, legacy behavior, request/source tampering, nonnegative review
coverage, advisory cue aliases/bounds/source binding, blinded packets, CLI,
input archives, ledger-backed collection/finalization/calibration and prospective
batch/source gates. All 489 offline tests pass before paid calls.

The mechanism does not solve semantic control viability, arbitrary XML dataflow,
variable-built argv, general oracle correctness or AI reviewer reliability.
Independent target/control/viability and calibration judgments remain pending.
Live outcomes will be appended after completion; if no invalid review occurs,
report that paid testing did not exercise recovery rather than claiming it did.

## First live development results

Both first-run arms completed on 2026-11-19. Baseline used one generation and
one valid aligned review, and its accepted frozen target passed the official
fix. Differential used two generations and one valid Misaligned review: its
first candidate changed embedded code structure and was statically rejected;
the revision achieved target fail/control pass, but did not pass alignment
review. It remains unaccepted and received no fixed check.

| Arm | Mechanical fail-pass | Calls | Local usage estimate |
|---|---|---:|---:|
| Baseline | 1/1 | 2 | $0.00399120 |
| Differential | 0/1; unaccepted | 3 | $0.00741920 |

The reviewer questioned whether the paired failure was specifically caused
by representation handling rather than attribute access. This is a retained
AI judgment, not an independently established false negative or proof of
control invalidity. No valid negative verdict was resampled to obtain a more
favorable answer. Independent target/control/viability review remains pending.

Neither live review had a JSON/schema/quotation error, so **paid testing did
not exercise contract recovery**. The recovery path is verified by scripted
regressions, including ledger-backed finalization with both review calls,
shared-budget stops and frozen-evidence replay. The representation candidates
contain no supported XML-root pattern, so XML advisory effectiveness is also
not established by this probe. No favorable runs were regenerated.

Total new usage: five calls/$0.01141040 in local usage estimates. The journal
now has 116 historical calls/$0.26117725 in local debits and no pending request.
The 120-call/$1 guards were unchanged; no final-evaluation allowance was used.
These figures are local accounting, not provider billing.

Docker was initially stopped; the first no-cost preflight failed before any
model request. Starting the installed engine and repeating image/source/budget
preflight succeeded. No image download, environment modification or package
installation was needed.

Source-bound mechanical/diagnostic reports, explicit execution coverage,
retrieval/control audits, a blank uncertainty-aware quality/viability worksheet
and two all-call calibration packets are saved under
`runs/comparison/v12_review_repair_probe/`. The differential mechanical export
correctly contains no target. Input-bundle SHA-256:
`236667ba5dd4b9d05337db562f1033583ba257aea912ee6d9a3e9f49fa007c1a`.
Manifest SHA-256:
`50ed51bd9cc7e4c37b9bd801c88a96c21b5a44d99d3e36bb3d579ab2fcd49e8c`.

The full 489-test suite and all nineteen new regressions pass. The ten earlier
studies reproduce exact mechanical summaries/reports. All six earlier saved
all-call calibration sets also reproduce their exact indices, worksheets and
packet bytes after the distinct-generation coverage fix. Older implementation
hashes remain historical; only the new v12 input lock is current.

Remaining core work includes execution-backed oracle prerequisites beyond
source cues, reviewer disagreement analysis, meaningful non-triggering controls
and bounded support for variable-built argv. The new recovery mechanism does
not solve these semantic or dataflow problems, and this one reused issue does
not establish an effectiveness improvement.
