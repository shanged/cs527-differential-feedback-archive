# V8: preserve differential feedback and support minimal list edits

Declared 2026-11-17 before v8 paid generation. V7's first live development
outcomes are retained: its baseline review failed exact quotation binding;
its pair arm exhausted useful call slots after two list-length rejections and
one nonaccepting execution. No accepted target or fixed check resulted. V7 used
five paid calls with $0.00820515 in local usage-estimated cost. It is development
evidence, not an unseen effectiveness study.

## Changes and scope

The shared controller preserves bounded target execution evidence and, in the
paired arm, control evidence when revision follows a misaligned/unclear review.
The target-only reviewer still receives no control, experimental arm or fix.
Saved-run replay reconstructs the full revision context and rejects omissions.

V7 introduced a conservative structural contrast check: one literal binding or
input change, otherwise identical AST structure. Imports, callees, helper/test
names, fixtures, control flow and oracle structure cannot silently change.
Recognizable embedded Python is parsed recursively rather than admitted as an
opaque replacement string. AST parsing never executes candidate code; size,
node-count and recursion bounds fail closed. Existing v6 oracle guards remain.

Live testing showed that removing `--runxfail` from argv is a natural minimal
trigger change that V7 rejected. V8 additionally allows insertion/deletion of
one literal list/tuple element while preserving every other element and all
surrounding structure. It rejects simultaneous extra input edits, new calls,
reordering and arbitrary embedded-program replacement. There is no need to
substitute an unrelated flag merely to preserve list length.

V8 review instructions request short, preferably single-line, verbatim quotes
from decoded evidence fields. Long reconstructed output lines and mixed newline
conventions failed V7's live quote contract. The JSON schema and exact local
quote-membership checks are unchanged: invented quotes are still invalid, and
an aligned verdict is still not proof of correctness.

These checks support a bounded subset. Dynamic operation selection, opaque
strings/constructed code, unused trigger inputs and semantic causal validity
are not proved. Multiple correlated literal edits may need a single shared
binding. Independent issue alignment, control applicability and issue-level
viability remain necessary for research claims.

## Resources, provenance and prior work

Both arms retain the same model, source context, pinned environment and shared
four-call/60,000-input/16,000-output/$0.05 local-estimate arm limits. Reviews
consume calls too. V8 has separate CLI commands, prompts, input archives and
artifacts; it is not pooled with V7. V1-v7 frozen first-run results are preserved.

The design adapts the minimal-trigger/setup/assertion separation described in
[ReProAgent section 3.5](https://arxiv.org/html/2607.09123v1) and its execution
review principle. AST contrast checking is a project-specific conservative
implementation, not a reproduction of the full agent or a new general semantic
equivalence algorithm. The research intervention remains differential feedback.

## Development test declaration

`config/studies/v8_development_smoke.plan.json` selects the previously used
pytest-7432 issue for both arms. This is explicitly development-exposed, not
held out. Maximum new requests: eight, with $0.10 combined local estimated arm
allowances and the existing project ledger unchanged. The user authorized up
to $5 total testing and a separate $5 for final evaluation; this test does not
spend from or constitute that final evaluation. Credentials stay in ignored
`.env`; the provider limit was confirmed by the user.

Freeze inputs before calls, retain first runs including failures, and fixed-check
only accepted frozen targets. Do not regenerate unfavorable arms. Prepare real
calibration/review packets afterward without automatically filling judgments.
Live outcomes will be appended after the batch, not inferred from offline tests.

## First live development outcomes

The first run completed both arms with five total paid calls and $0.00675020 in
local usage-estimated cost. Baseline used two calls and stopped at invalid review
binding. Differential used three calls (two generations and one review), accepted
target-fail/control-pass, and its exact frozen target passed the official fixed
revision. It is one mechanical fail-pass result on a development-exposed issue,
not a general effectiveness claim or independent control-applicability judgment.

Further inspection found that the baseline's rejected failure quote was present
in captured nested output but absent from the abbreviated outer-only quotable
text. This evidence-contract defect is fixed separately in V9; the V8 outcome
is preserved. See `V9_PROTOCOL.md`.
