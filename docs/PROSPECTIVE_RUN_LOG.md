# Prospective pilot run log

The issue set and arm order were frozen in `FINAL_EXPERIMENT_PLAN.md` before
these model calls. Record every first completed run, including failures.
Times below use local America/Chicago dates; artifact filenames use UTC.

## 2026-11-08 — pytest-7168 baseline

- First and only completed baseline run for this issue:
  `runs/generation/pytest-dev__pytest-7168-baseline-20261109T043509Z-74b372d1.json`.
  Source artifact SHA-256:
  `eae6dcab8a5766e09a2f9f24a123b8823d056820232445729cdcd9bb4eff24f3`.
- One GPT-5.6 Luna call; 2,970 input and 834 output tokens. The project's
  usage-based estimate was **$0.0017433**; actual provider billing is
  authoritative. The model produced one target and the buggy-run controller
  returned `accepted_on_buggy_revision` after its first attempt.
- Preliminary source/trace inspection found that the generated inner pytest
  file defined `case()` rather than a collected `test_` function. Inner pytest
  reported `no tests ran` and returned exit 5. The outer test's assertion
  then failed, causing a provisional buggy-code acceptance for an unrelated
  reason. This is **not** an issue-aligned bug reproduction.
- `fixed-one` ran only the frozen target on the pinned fix, with zero API
  requests. It assertion-failed again. Conclusive result:
  `runs/results/pytest-dev__pytest-7168-fixed-20261109T043550Z-42634dc6.jsonl`.
  The result is `fail_pass_success=false` and counts as **one false
  acceptance**, not a reproduction success.
- The original result remains the baseline outcome for this issue. Do not
  regenerate a more favorable candidate for the primary comparison. The
  zero-collected-inner-test weakness should be addressed in a separately
  versioned, post-pilot improvement; changing the acceptance rules now would
  break the matched protocol.

## 2026-11-08 — pytest-7168 differential

- First and only completed differential run for this issue:
  `runs/generation/pytest-dev__pytest-7168-run-20261109T043832Z-367179e2.json`.
  Source artifact SHA-256:
  `c6e7c90fd68f17164fb1c65d5889e2c8dd4303f5a89780494c057ebff51b99fb`.
- One GPT-5.6 Luna call, one attempt, 3,155 input and 1,160 output tokens.
  The project's usage-based estimate was **$0.00218075**; provider billing is
  authoritative.
- The generated inner pytest file defined a collected `test_case()`. Both
  candidates triggered a failing attribute access. Only the target's
  `__repr__` raised; the control's returned a safe string. The buggy target's
  nested pytest exited 3 with `INTERNALERROR`, causing the outer target to
  fail. The control passed on buggy code. This is aligned with the reported
  trigger on preliminary inspection, subject to the planned human review.
- `fixed-one` ran the frozen target on the pinned fix with zero API requests.
  It passed conclusively:
  `runs/results/pytest-dev__pytest-7168-fixed-20261109T043858Z-3d64cfa0.jsonl`.
  Frozen target SHA-256:
  `43dfc0ef3bd42dc856609bd9e23cf2e5389cf382c620663ffac677483a995a93`.
  Result: `fail_pass_success=true`. Count this as **one differential success**
  for pytest-7168, separate from its false-acceptance baseline result.

## 2026-11-08 — pytest-5221 differential

- First and only completed differential run for this issue:
  `runs/generation/pytest-dev__pytest-5221-run-20261109T044254Z-23764679.json`.
  Source artifact SHA-256:
  `5ebff486c0de0f148d5f318ae33460de9f491c97d42a32789193d85e81241f87`.
- Two GPT-5.6 Luna calls and two attempts, 2,789 input and 2,901 output
  tokens total. The project's usage-based estimate was **$0.00417845**;
  provider billing is authoritative.
- On attempt 1, both the session-scope target and function-scope control
  failed because the generated assertions expected scope labels for both.
  The controller requested a revision. On attempt 2, the target asserted that
  `pytest --fixtures` labels the session-scoped fixture and failed on buggy
  code because `[session scope]` was absent. The function-scope control
  asserted ordinary fixture listing/docstring behavior and passed. The
  difference and trace are preliminarily issue-aligned, pending human review.
- `fixed-one` ran only the frozen target on the pinned fix, with zero API
  requests. It passed conclusively:
  `runs/results/pytest-dev__pytest-5221-fixed-20261109T044353Z-e3e5c8da.jsonl`.
  Frozen target SHA-256:
  `fcd5eb733a4ee7da9bc085c74bc3802a4f68342f6b9ea9e8a00ea3eeb97a2b48`.
  Result: `fail_pass_success=true`. Count this as **one differential success**
  for pytest-5221.

## 2026-11-09 — pytest-5221 baseline

- First completed baseline run for this issue:
  `runs/generation/pytest-dev__pytest-5221-baseline-20261109T044810Z-77bdbcda.json`.
  Source artifact SHA-256:
  `21f281f8d44b9c2c16058cde21c66604a58a302699b1605427440cba81d781ed`.
- One GPT-5.6 Luna call and one attempt, 344 input and 792 output tokens.
  The project's usage-based estimate was **$0.0010364**; provider billing is
  authoritative.
- The generated test declared a module-scoped fixture and asserted that
  `pytest --fixtures` reported `module_resource [module scope]`. On buggy
  code, pytest exited 0 and listed the fixture without the scope label, so
  the outer assertion failed. This is preliminarily issue-aligned, pending
  the planned separate quality review.
- `fixed-one` ran the frozen target on the pinned fix, with zero API
  requests. It passed conclusively:
  `runs/results/pytest-dev__pytest-5221-fixed-20261109T101920Z-c4bd77ad.jsonl`.
  Frozen target SHA-256:
  `745e6ffcd8c043aca9ec8114551295a63252b285a27408a83414ab17e328d398`.
  Result: `fail_pass_success=true`. Count this as **one baseline success**
  for pytest-5221.
- A later accepted baseline run at `20261109T082053Z` was mistakenly used in
  the initial comparison. The artifact collector exposed this selection error
  on 2026-11-09. It is a duplicate exploratory run, not the primary pilot
  baseline; its result remains on disk but is excluded from the corrected
  first-run comparison. Its additional one-call local estimate was $0.0020936.

## Frozen pilot comparison

All four declared first runs now have conclusive fixed-code outcomes. The
selected per-arm JSONL files and machine-readable comparison are in
`runs/comparison/pilot_v1/` (ignored local artifacts). `collect-study` reports:

| Issue | Single-target baseline | Target/control differential |
|---|---|---|
| pytest-7168 | False acceptance: fails on buggy and fixed | Fail-pass success |
| pytest-5221 | Fail-pass success | Fail-pass success after one revision |

The baseline has 1/2 fail-pass successes and one false acceptance. The
differential arm has 2/2 fail-pass successes and no fixed-side false
acceptances. This is one discordant issue in a two-issue exploratory sample;
it does not estimate general superiority. Both arms used the same issue set,
model, image per issue, and local call limits. The differential arm used three
model calls and an estimated $0.0063592 versus two calls and an estimated
$0.0027797 for the baseline; combined local estimate **$0.0091389**. It also
used more execution time. These are local usage-based estimates, not bills.
The selected-study cost excludes the extra later pytest-5221 baseline call;
including that duplicate makes the local estimate for all six calls on these
pilot arms $0.0112325. Provider billing is authoritative.

The comparison's `quality_review` is `not_provided`. A separate reviewer
should assess target/issue alignment and control applicability against the
frozen source hashes. In particular, the pytest-7168 baseline failure was
unrelated to the issue. The pytest-5221 differential control changed its
oracle alongside its trigger, so a preliminary assistant audit does **not**
count it as a clearly valid minimal control. See `POST_PILOT_QUALITY_AUDIT.md`.
Do not present the raw 2/2 figure as independently verified test quality.
