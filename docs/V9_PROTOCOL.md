# V9: bind review quotations to direct nested execution evidence

Declared 2026-11-17 before paid v9 generation. V9 inherits V8's bounded control
contrast, short-quote instructions and shared four-call budget. It fixes a
specific evidence-contract defect discovered by actual v8 testing.

## Observed defect and fix

The v8 baseline reviewer quoted `skipping.py:239: unconditional skip`. This
substring was present verbatim in the supplied captured nested pytest output.
However, local validation permitted failure quotes only from failure_text,
which previously contained outer failure excerpts. Outer pytest abbreviated
the long subprocess-output assertion to `py...kipping.py:239`, so the observed
nested quotation was rejected. This was a contract mismatch, not proof that
the reviewer fabricated the diagnostic. Its first-run nonacceptance is retained.

V9 appends the same directly observed bounded nested excerpts to failure_text:
up to eight excerpts of 160 characters each, in recorded order. The complete
quotable text has a 6,500-character limit (at most 6,290 with current assembly).
The original outer excerpts are preserved. The evidence hash, exact request,
quote-membership validation, replay and calibration all bind this expanded
evidence. Invented quotes still fail; no missing characters are reconstructed.
Nested observations remain target-only and do not establish semantic causality.

V7/V8 retain their original 5,002-character outer-only evidence assembly and
instructions when replaying frozen runs. V9 has distinct commands, prompts,
archives and artifacts; it does not rewrite earlier outcomes. All inherited
fixed-revision separation, ledger settlement and independent-review requirements
remain unchanged. Both arms use the same evidence policy and resource limits.

## Development declaration

`v9_development_smoke.plan.json` selects pytest-7432 for both arms. It is a
previously studied development issue, not an unseen or final evaluation.
Maximum new calls: eight; combined local estimated arm allowance: $0.10. The
existing project journal cap remains unchanged and must cover the full worst
case before calls. The user's $5 testing budget and separate $5 final-evaluation
budget are distinct; these development calls do not constitute the final study.

Freeze inputs before generation. Keep every first-run failure and accepted
target; fixed-check only accepted frozen targets. Generate independent review
and calibration packets without automatically filling research judgments.

Regression cases reproduce the actual abbreviated-outer/direct-nested mismatch,
reject invented quotations, preserve byte-identical v7/v8 evidence, and exercise
both arms, CLI, archives, study collection and calibration. No general reviewer
accuracy or reproduction improvement follows from this one-issue development
test. Live results will be appended after completion.

## First live development outcomes

Both arms completed with five paid calls and $0.00706005 in local token-based
estimated cost. Baseline used one generation and one aligned review, then its
frozen target failed on the fixed revision: one retained false acceptance.
Differential used two generations and one aligned review; its target failed
while its control passed, and the exact frozen target passed on the official
fixed revision. Independent quality and issue-level viability judgments remain
pending. Mechanical export is explicitly labeled as such.

The saved traces illustrate the proposed mechanism. Both first-generation pair
members expected `test_inner.py:3`, and both failed. The non-triggering control
reported `test_inner.py:2`; that buggy-revision observation was supplied in the
revision request. The second pair preserved its operation and changed only
`--runxfail` between members while using the corrected shared expectation `:2`.
The separate fixed check then passed. The baseline retained the analogous `:3`
expectation and failed after the fix, whose output reported `:2`. These are
investigator observations from the frozen traces, not independent review or
proof of a general improvement. No fixed output was sent back to generation.

Across V7, V8 and V9 development runs in this session: 15 paid calls,
$0.02201540 total local usage-estimated cost, with no pending ledger request.
Do not pool three adaptive versions of one previously studied issue as three
independent benchmark samples. The user's separate final-evaluation allowance
was not used for these development checks.
