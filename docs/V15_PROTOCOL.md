# V15: source-constrained reviewer quotations

Declared before v15 paid calls, after retaining the complete unfavorable v14
study. This addresses its concrete review-contract failure, not a semantic
alignment judgment: the username pair repaired its runtime/static problems and
reached a mechanical contrast, but the last aligned review dropped an issue
backtick. Strict evidence checks rejected it with no remaining repair slot.

## Change and research basis

V15 derives up to 24 nonempty exact excerpts per quote field, plus an empty
option. Each excerpt is at most 80 characters, taken from a contiguous actual
issue/source/failure line or its suffix. Beginning context and deterministic
keyword-ranked lines are included. Input scanning is bounded to 40,000
characters. No punctuation, whitespace, case or backticks are reconstructed.

The review response schema constrains issue_quote, test_quote and failure_quote
to those enum values. Verdict is also an enum. This uses the documented
[OpenAI Structured Outputs enum support](https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=responses).
It prevents supported schema-constrained generation from rewriting offered
citations; it does not establish semantic correctness. Full original evidence
remains available for reasoning. The reviewer may return unclear if the bounded
options do not support its conclusion.

Local validation independently checks both original substring binding and
membership in the offered choices, including mocked/nonconforming providers.
Empty quotations cannot qualify an aligned verdict. Existing reasoning checks,
target-only blinding, invalid-contract recovery and four-call allowance remain.
No fuzzy matching, automatic verdict correction, extra model call or fixed-code
feedback is introduced. Enums are generated from exact evidence and reconstructed
by the artifact auditor. Request hashes bind their values; future input archives
bind quote_options.py. V1-v14 schemas and saved requests remain unchanged.

The generic API schema adapter admits only bounded unique string enums (at most
32 values, 1,000 characters per value and 8,000 total characters per enum).
V15 stays well inside those bounds. The base shared schema is deep-copied rather
than mutated. Schema constraints add input overhead; cost savings are not assumed.

## Validation and declared development check

Ten new regressions cover exact Unicode/backtick/whitespace preservation,
deterministic bounds, enum validation and immutability, retained full evidence,
empty/aligned and source-bound-but-unoffered quotes, changed-source hashing,
both-arm contract-repair replay, legacy v14, CLI, collection, input archives and
batch/source gates. Before v15 calls, all 13 mechanical studies and nine
calibration sets replay byte-for-byte, including the v14 rejected review.

Declare a matched baseline/paired v15 development check on pytest-8365, selected
because of the observed v14 quote-contract failure. Retain both first results.
This is failure-motivated adaptive testing, not a holdout or an isolated ablation.
Maximum eight calls/$0.10 in local arm caps. Extend only the cumulative call cap
from 144 to 160 to cover the declared worst case; retain the $1 project dollar
guard, four-call per-arm protocol and separate untouched final-evaluation funds.
Journal at declaration: 140 calls/$0.30819315, no pending request.

This finishes a mechanical citation improvement. Independent semantic review,
control applicability and reviewer-accuracy calibration remain open; a valid
enum choice is never treated as proof that a test demonstrates the issue.

## Interrupted live test: experimental, not ready for live use

The baseline made two completed generation calls costing $0.00395555 in local
usage estimates. Its subsequent review request was rejected with HTTP 400 /
`invalid_json_schema`. No complete arm artifact was saved and the paired arm
never started. This is an incomplete cohort, not a 0/1 or successful performance
result. No request was automatically retried and no failed arm was replaced.

The exact schema incompatibility is unresolved: the then-current HTTP adapter
discarded the detailed provider error. Official enum support does not establish
that this particular submitted schema is accepted by the configured endpoint.
Keep v15 experimental until compatibility can be diagnosed and verified.

The pending request is `bd3b1176337a47a2b3f471ada6796b59`, reserved estimate
$0.010462. That is not a known provider charge. The local ledger has 143 requests,
$0.31214870 in settled local debits and that one pending request. Its guard
blocks further paid testing. `SpendLedger.reconcile_pending` requires independent
account-usage review; no reconciliation, zero-charge assumption or guard bypass
was performed. The final-evaluation allowance remains untouched.

An immutable diagnostic binds the original plan, input hash, ledger snapshot,
settled requests, pending request and observed rejection:
`runs/validation/v15-quote-contract-interruption.json`.
Original inputs SHA-256:
`b65eba83794e3fcdb04deca4a53415db5ba0a2babc8c9c1d8e34fed5c99768af`.
The archive is preserved, not refreshed after subsequent journaling fixes.

The interruption exposed a separate infrastructure defect: prior paid response
bodies were only preserved when a whole arm finished. Subsequent per-request
journaling fixes protect future calls; they cannot recover those two historical
response bodies. See `API_REQUEST_JOURNAL.md`. No further live schema experiment
was attempted after the rejection.

## 2026-11-22 update: usage check and subsequent validation

The user independently checked provider usage and reported $0.25 total. The
old uncertain request was conservatively reconciled with its full $0.010462
reservation as a manual budget debit; its individual provider charge remains
unknown. No prior debit was reduced and no zero-charge assumption was made.
The earlier pending/stopped statements above describe the historical state.
V15 remains an interrupted, incomplete experiment; no arm was resampled.

The separate frozen v16 eight-issue cohort completed 16 first-run arms and 45
paid calls. All 45 request/response journals replay against saved event payloads
and response IDs, and all 11 reviews replay against original evidence. See
`V16_BROADER_DEVELOPMENT.md` and the immutable
`runs/comparison/v16_broader_development/api-journal-audit.json`.
Current ledger: 188 requests/$0.41249785 local debits, no pending request;
cumulative guards 240 calls/$1.50, within the authorized $5 development budget.
The separate final-evaluation allowance is untouched. This live validation
supersedes the earlier statement that journaling had only offline validation.
