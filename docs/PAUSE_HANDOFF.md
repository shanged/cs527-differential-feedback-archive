# Project handoff — two complete fail-pass issue demonstrations

## What is verified

- `pytest-dev__pytest-7432`: two separate GPT-5.6 Luna runs each produced a
  target-fail/control-pass pair on buggy code; both frozen targets passed on
  the pinned fix. These are two runs of **one** benchmark issue.
- `pytest-dev__pytest-7373`: the user ran a gated two-call GPT-5.6 Luna trial.
  The first pair had two failing members; one revision produced target failure
  and control pass on buggy code. The target's inner pytest run showed `2
  skipped` due to the reported string-`skipif` cache problem. The frozen
  target passed after the exact benchmark fix was applied in a disposable
  container. The local usage-based estimate for the two calls was
  `$0.00312925`; actual provider billing is authoritative.
- The project uses approved immutable Docker images, separate disposable
  containers, a public-only generation prompt, a four-call/$0.05 local
  per-issue budget, and a shared $1/40-call ledger. The provider project hard
  spend limit is an independent backstop, not an exact billing guarantee.
  The fixed-code checks sent no API requests and needed no key.
- The second issue's model run and fixed result are detailed in
  `SECOND_MODEL_RUN.md`. The full offline suite now passes 108 tests; both
  images previously passed issue-specific source/environment checks.
- The baseline now has a single-target generation/revision controller, the
  same frozen-target fixed checker, audited success/failure result export,
  and a strict matched-sample comparison command with optional human quality
  review. A scripted no-API baseline ran three revisions on buggy code and
  one fixed-code check in Docker on 2026-11-07. It is not a paid baseline
  result; see `BASELINE_SMOKE.md`.
- The primary matched pilot is frozen to pytest-7168 and pytest-5221 before
  model calls. Both new images passed source preflight and human-written
  target-fail/control-pass/fixed-target-pass probes. See
  `FINAL_EXPERIMENT_PLAN.md` and `CANDIDATE_ISSUES_VERIFICATION.md`.

## Evidence

- First issue records: `../runs/generation/pytest-dev__pytest-7432-run-20261021T015330Z-cdc6b31a.json`
  and `../runs/generation/pytest-dev__pytest-7432-run-20261024T063521Z-ecc6dc2c.json`.
- Second issue run: `../runs/generation/pytest-dev__pytest-7373-run-20261024T081021Z-78bc56b9.json`.
- Second issue conclusive result: `../runs/results/pytest-dev__pytest-7373-fixed-20261024T081116Z-5ef4c2ca.jsonl`.
- Living log: `../PROGRESS.md`; midterm narrative: `MIDTERM_OUTLINE.md`;
  requirements checklist: `RUBRIC_TRACEABILITY.md`.

## Not yet done

- No live matched single-target baseline, representative issue sample,
  measured comparative analysis, or final-report claim of improvement exists. Two
  successful issue demonstrations are not a success-rate estimate.
- The generated controls still need a documented manual semantic-minimality
  and issue-applicability audit. Source retrieval and broader repository
  support are not implemented.

## Safest next session

1. Review the three accepted pair sources and their saved failure evidence;
   do not repeat paid calls merely to resume work.
2. Document a manual minimality/applicability judgment for each distinct
   issue, especially the trailing-space control in pytest-7373.
3. Use the already frozen 7168/5221 issue set and arm order in
   `FINAL_EXPERIMENT_PLAN.md`. The `compare-results` command checks exact
   issue coverage and pending fixed outcomes; see `EXPERIMENT_PROTOCOL.md`.
4. Docker Desktop's Linux engine was accessible through the approved Docker
   check on 2026-11-07. Verify it again before future runs. Keep new
   project-related Docker storage under the user's **60 GB incremental cap**.
   Docker image storage was 56.77 GB after the new issue checks. No API
   request is required for further offline checks.
