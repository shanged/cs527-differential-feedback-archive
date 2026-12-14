# V7: shared-budget issue-alignment review before acceptance

Implementation date: 2026-11-16, America/Indianapolis.

Current update (2026-11-17): paid v7-v9 development checks now exist, with
413 passing offline tests. See `V9_PROTOCOL.md` and `V8_PROTOCOL.md` for the
live-discovered fixes and retained outcomes. The older no-live-result statements
below describe their pre-paid implementation milestones.

The [all-call calibration workflow](V7_REVIEW_CALIBRATION.md), added 2026-11-17,
exposes intermediate and rejected review candidates to a separately blinded
reference assessment, preserving uncertainty and multiple-reviewer disagreement.
It does not alter generation or primary results. The current offline suite
passes 383 tests; no live v7 result or real reference judgments exist yet.

Updated 2026-11-17: [bounded content retrieval and workflow hardening](V7_RETRIEVAL.md)
fix the filename-only selection defect, add full-report identifier-aware BM25
ranking, and enforce scheduler/auditor parity. Both arms keep the same context
and resource limits. The update passed 368 offline tests and the trusted
Docker/scripted-review rehearsal. No live v7 study has run.

V7 adds a target-only generation-time AI review to both arms. An ordinary
failing target, or target-fail/control-pass pair, is now a provisional candidate.
Acceptance requires an `aligned` review bound to the exact issue, target and
observed buggy failure. A fixed outcome is still measured only afterward.

This is a fallible same-backbone AI assessment in a separate request. It is
not independent evaluation, a human judgment, or proof of semantic correctness.
No live v7 model-effectiveness result is claimed. V1-v6 remain separate.

## Relationship to prior work

[Issue2Test section 2.5](https://arxiv.org/html/2503.16320v4) checks whether
failures correspond to the issue and repairs unrelated failures.
[ReProAgent section 3.6](https://arxiv.org/html/2607.09123v1) explicitly reviews
the issue, test and execution together. V7 adapts this review principle with
bounded evidence and a shared call budget. It does not replicate either full
agent, localization pipeline, classifier performance, or reported results.

The paired intervention remains the target/control contrast: both local arms
receive the same target-alignment review policy and total resource limits.
This is a new protocol; do not pool its results with v6 or older studies.

## Acceptance and budget policy

1. Generate and statically validate using v6 oracle rules.
2. Execute only on the pinned buggy revision, with v5 candidate-error repair.
3. If mechanically eligible, submit only the public issue, target source and
   bounded buggy failure evidence to a fresh review request.
4. Validate the review structure and exact evidence quotes locally.
5. Accept only a valid `aligned` verdict. `misaligned` or `unclear` feeds revision
   if resources remain. Invalid JSON, refusal or unbound evidence stops safely.
6. Freeze the accepted target before the existing separate fixed-code stage.

Generation and review share **four total model calls**, 60,000 input tokens,
16,000 output tokens and the existing $0.05 local arm cap. There are no extra
unaccounted classifier calls. Both use the same model, rates and sender/ledger.
The provider limit remains external; estimates are not billing guarantees.

The scheduler requires two available call slots before starting a generation,
so it does not spend a final call on a target that could never be reviewed.
For example, generation → rejected review → generation → aligned review uses
all four calls. Three static rejections leave a reserved review slot unused.
Actual token/cost limits may still prevent review after generation; that target
remains unaccepted with `alignment_review_budget_exhausted`. Unknown usage or
uncertain transport is never automatically retried or treated as cost-comparable.

## Evidence and review contract

The review requires `verdict`, `issue_quote`, `test_quote`, `failure_quote`,
`reasoning` and `repair_guidance`. Verdicts are aligned/misaligned/unclear.
An aligned verdict needs nonempty exact quotes from all three correct sources.
Reasoning/guidance and quotes have local length limits. A matching quote is
evidence provenance, not proof that the model's causal judgment is correct.

An explicit allowlist excludes the control, arm identity, previous reviewer
answers, official patch, golden tests and fixed-run results from the reviewer
payload. Source, issue text, traces and review feedback remain untrusted data.
Requests have no tools, no previous response chain and `store: false`.

Public review-contract mirrors are `prompts/issue_alignment_review_v7.txt` and
`schemas/issue_alignment_review.schema.json`. Input freezing verifies that they
match the runtime contract (with Python's universal-newline interpretation for
text). V7 archives these bytes, its generation/revision prompts, implementation
hashes, model/resource settings, and the public issue/image bindings.

## Auditing and measurements

V7's `attempts` array contains **one event per model call**, including review
calls. Events distinguish `generation` and `alignment_review`; reports label
these as model calls and also show their separate counts. This differs from
older versions where every model call was a generation attempt.

Each event stores the exact public request payload, its hash, provider metadata,
reported usage, measured sender/request latency and its state. Reviews reference
the source generation and a canonical evidence hash. These payloads contain
public issue/source/output data; API credentials/HTTP authorization are not stored.

The auditor reconstructs requests and revision feedback, rechecks v6 validation,
mechanical decisions, review quotes and source hashes, replays shared budgets,
and rejects missing reviews, altered verdicts/targets, omitted fees and calls
after termination. Fixed checking/collection separately require ledger settlement
for every event. The final frozen target resolves to the reviewed generation;
review events never count as test executions or duplicate test runtime.

Study collection requires matched settings in both arms and exact agreement
with frozen prompt/issue/resource settings. It reports generation calls, review
calls and model request latency separately. Latency includes durable-sender
overhead; it is not pure model compute time or complete workflow wall-clock time.
Test/container runtime and token-derived cost retain their existing meanings.

Independent review packets omit the generation-time AI verdict and rationale
to avoid anchoring later target-first judgments. Their source binding, separate
control review, issue-level viability, and provenance-gated reviewed exports
remain in place. A generation-time aligned verdict does not auto-fill them.

## Usage

```powershell
$env:PYTHONPATH = 'src'
python -m differential_feedback.cli run-one-v7 pytest-dev__pytest-7432
python -m differential_feedback.cli baseline-one-v7 pytest-dev__pytest-7432
```

These no-model previews require local Docker for buggy-source context. Live
mode retains the same three explicit flags and ledger/provider-limit checks.
New saved filenames contain `-run-v7-` or `-baseline-v7-`. For a future cohort,
explicitly set `"validation_profile": "v7"`; the historical omitted-field
default remains v4. Use the existing onboarding, input/source freezing, verified
batch, finalization and collection commands. Reused development issues must
not be described as globally unseen.

## Validation and remaining work

Verification on 2026-11-16: **348 offline tests passed**, as did Python 3.10
syntax checks for the new modules and the trusted container rehearsal below.
Frozen v1-v4 summaries and mechanical reports reproduce unchanged.

Offline tests exercise both CLI arms; all-call cost/latency accounting; unclear,
misaligned, malformed/refused and fabricated-evidence reviews; bounded revision;
transport errors; resource limits; payload allowlists; tampering; ledger-bound
target freezing; matched study collection; and independently blinded packets.

`scripts/smoke_v7_review.py` previews without Docker. Its `--run` rehearsal
passed fixed trusted pytest fixtures in fresh pinned containers with scripted
reviewer replies: aligned allowed acceptance, unclear prevented acceptance, and
both saved traces passed audit. It made no API calls or image pulls. It does not
test a real model's review quality or count as a benchmark success.

Remaining work includes a prospectively declared live v7 evaluation, review
accuracy/false-rejection analysis, independent target/control/viability judgments,
broader semantic control validation, and the final paper/presentation.
