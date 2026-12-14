# Prospective v3 control-oracle safeguard

V3 produced one paid, one-issue method-development probe on 2026-11-12
Chicago time (2026-11-13 UTC).
Its result and newly identified control flaw are recorded in
`docs/V3_ORACLE_PROBE_RESULTS.md`. Further v3 runs should be interpreted with
that limitation. The completed v1 and v2 studies keep
their original prompts, decisions, artifacts, and denominators.

## Change from v2

V3 keeps the same model, four-call per-arm limit, bounded buggy-revision source
context, isolated target/control execution, nested-pytest evidence, fixed-code
finalization, and source-bound review workflow as v2. Pair prompts now state
that expected behavior must be specified independently of a temporary test
file's source text. Static preflight rejects
`source_dependent_oracle_changed` before executing a pair and sends that
finding as revision feedback. The saved-run auditor applies the same rule, so
a v2 accepted artifact cannot be relabeled as v3.
For accepted v3 runs, it also rechecks every earlier attempt: a structural
rejection must have no execution, each executed revision must have the
recorded outcome-based decision, and only the final attempt may be accepted.
This guards the study collector against a saved history that differs from the
generation controller's rules.

The rule detects a direct `read_text()` in an assertion or a single local
assignment of `read_text()` whose value the assertion uses, when the target
and control write different literal text to that file. It is intentionally
conservative and incomplete. Other data flows may evade it, and a valid pair
could be rejected if the changed source text legitimately determines the
expected behavior. It does not prove issue alignment or control applicability;
independent quality review remains required.

## Workflow

Use `run-one-v3` and `baseline-one-v3` for individual offline previews or
explicit live arms. A future study plan may use `"validation_profile": "v3"`.
`scripts/run_study.py PLAN` previews all declared arms; `--preflight` checks
the pinned images, source context, and worst-case local budget without sending
model requests. Explicit `--live --provider-limit-confirmed` then runs the
declared arms sequentially. `--collect` re-audits a completed study offline.
Saved v3 generation filenames contain `-v3-`; first-run selection, manifests,
collector, target-first review packets, reports, and exports accept the new
profile without mixing it with v2 artifacts.
An offline mocked CLI run verifies the full v3 send/execution/artifact path,
including use of the existing v2 nested-pytest evidence adapter and removal
of the live lock after publication. It uses no provider or Docker service.

A one-issue method-development probe was declared in
`config/studies/v3_oracle_probe.plan.json` for pytest-5221, the previously
studied case that exposed the source-dependent oracle problem. This is a
regression probe, not an unseen-issue evaluation. Verify the pinned image,
source context, local ledger, and provider limit before any live run. The
four-issue v2 result and this probe cannot establish v3's general benefit or
false-positive rate; those need a separately declared unseen-issue study.
