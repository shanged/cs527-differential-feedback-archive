# Prospective matched pilot plan — frozen before model calls

Status: prepared 2026-11-07. No model call has been made for either issue in
this plan. The two earlier successful model-generated issues, pytest-7432 and
pytest-7373, are descriptive demonstrations and **not** part of the primary
prospective comparison. This pilot is intentionally small; report raw paired
counts and individual failures rather than claiming a population effect.

## Declared issues and order

The exact primary issue set is `config/experiment_issues.json`:

| Issue | Publicly described trigger | Planned arm order | No-API harness evidence |
|---|---|---|---|
| `pytest-dev__pytest-7168` | a failing attribute access whose object's `__repr__` also raises | baseline, then differential | human target failed on buggy; safe-`__repr__` control passed; target passed with pinned fix |
| `pytest-dev__pytest-5221` | a non-function-scoped fixture is not labeled in `pytest --fixtures` | differential, then baseline | human module-scope target failed on buggy; function-scope control passed; target passed with pinned fix |

The arm order is balanced across the two issues. Each arm gets its **first
completed run** for an issue; do not silently replace a failed generation
with a later run. If a transport charge is uncertain, stop and reconcile it
before further calls. All attempts and exclusions must remain visible.

Pytest-5413 was in the original pilot shortlist but was excluded **before any
model call**: a probe based on the report's full-message request failed on
both buggy and fixed code. The official fix removes `ExceptionInfo.__str__`
and yields a representation rather than the requested full multiline message.
This makes the direct oracle and a minimal non-triggering control ambiguous.
The issue is absent from the paid-run allowlist; the no-API finding is kept in
`THIRD_ISSUE_EXCLUSION.md`.

## Controlled comparison

- Both arms use the same public issue fields, approved base revision, pinned
  Docker image, model, low reasoning effort, default service tier, no tools,
  and no response storage. The official patch and golden tests are kept out
  of prompts and revision feedback.
- Both allow one initial request plus up to three revisions, 4,000 output
  tokens per request, and the same local issue budgets: 60,000 input tokens,
  16,000 output tokens, and $0.05 estimated spend. The shared ledger remains
  capped at $1 and 40 requests. Provider billing and the provider hard spend
  limit are authoritative; local dollar calculations are estimates.
- Both run each generated target on the buggy image. The differential arm
  additionally runs its control in a fresh container and uses both outcomes
  for revision. The baseline sees only its target outcome. Fixed-code
  evaluation occurs after the candidate has been frozen.
- The primary outcome is issue-level target fail on buggy and pass on fixed.
  Record generation rejection as failure; leave accepted targets with a
  timeout/collection error on fixed as unresolved until diagnosed.
- Report raw paired outcomes, token/call/runtime/cost totals, and the
  source-hash-bound issue-alignment/control review. The pair arm uses more
  execution per attempt; report that overhead rather than hiding it.

The exact prompt/schema SHA-256 values at preparation time are:

| File | SHA-256 |
|---|---|
| `prompts/target_generation_issue_only_v1.txt` | `47d5a79c516b3988554467ec2675f5acc7557cc78d4eb370ffe79459dab65afc` |
| `prompts/target_revision_issue_only_v1.txt` | `e3ab58beb43394a5a0d55dfb6456de31412b8016247dcbfadb681e8c91b0b2de` |
| `schemas/target_candidate.schema.json` | `33847dd3eb0fd4bdd11df958b26b7150fea1d2d6ee13e3cf2a9d3f8d205109c9` |
| `prompts/pair_generation_issue_only_v1.txt` | `1632bffa7e503b2a2fc972c4b8df1b7ba22a93d98a2715924556d6e1b7266c76` |
| `prompts/pair_revision_issue_only_v1.txt` | `47e5f7c5eea86698a8bbdca3fb8fbb9c47eed683cc1a38dd1829ea1f77400ce2` |
| `schemas/pair_candidate.schema.json` | `7468e316f2115d115a3ee1cd36b8550c295678f42959d0cec8f4e1355b62975d` |

Any prompt/schema change after the first paid run should be versioned and
reported as a protocol deviation. Human-written probes in `examples/` are
environment checks only; they are neither model context nor model outcomes.

## Execution and analysis handoff

1. Recheck both `verify-issue` commands and the no-cost `run-one` and
   `baseline-one` previews. Confirm the provider project hard limit and
   current model/pricing before opting into paid calls.
2. Run the arms in the declared order, with the private key set locally and
   all three explicit live flags. Save every returned run artifact. No batch
   command is used.
3. For each accepted run, use `fixed-one` preview, inspect the generated
   target/control, then run its no-API `--execute-generated` fixed check.
   For a rejected run, use `record-run`. Do not count a pending and conclusive
   record twice.
4. Assemble exactly one final JSONL record per issue/arm and compare using
   `compare-results config/experiment_issues.json ...`. Add a separate review
   JSONL after reading the issue and buggy trace; see `EXPERIMENT_PROTOCOL.md`.

The existing two-issue differential demonstration may be discussed as prior
implementation evidence, but combining its favorable outcomes with the
prospective pilot as if all four issues were sampled before results would
overstate the comparison.
