# V4 live workflow test: first frozen run

Run date: 2026-11-12 America/Chicago (artifacts use UTC 2026-11-13).

The declared `v4_holdout` plan ran once across three selected pytest SWT-Bench
Lite issues and both matched arms. The frozen input bundle verified before
generation. Each arm used the pinned Docker image, saved its first generation
artifact, and completed its fixed-code finalization or rejected-run record.
The manifest is `config/studies/v4_holdout.json`; the source-bound mechanical
report is `runs/comparison/v4_holdout/report-mechanical.md`. Review packets
and a blank worksheet are in `runs/review_packets/` and
`docs/v4_holdout_review_template.md`.
The separate source-bound `runs/comparison/v4_holdout/report-diagnostics.md`
details each issue's attempts, tokens, cost, measured test runtime, retrieved
files, and advisory nested-test signals.
The post-run `runs/comparison/v4_holdout/retrieval_audit.md` compares retrieved
files and snippet lines with the official patch locations: 2/3 changed Python
files retrieved and 1/4 changed hunks overlapped. This is a diagnostic proxy,
not an input to generation or an issue-relevance verdict.
After the paid run, live GitHub issue and commit responses were used to create
immutable source bindings for the actual issue reports: SWT PR 5227→issue
5214, PR 5495→issue 5260, and PR 5692→issue 5471. Each issue's public text
matched the benchmark `problem_statement` exactly. These later checks do not
mean the v4 generator read a GitHub snapshot; it read the frozen benchmark
copy. See `docs/GITHUB_ONBOARDING.md`.

| Issue | Baseline calls | Baseline buggy/fixed | Pair calls | Pair buggy/fixed | Mechanical comparison |
|---|---:|---|---:|---|---|
| pytest-5227 | 1 | fail/pass | 1 | target fail, control pass / fixed target pass | Both succeed |
| pytest-5495 | 1 | fail/fail | 2 | target fail, control pass / fixed target pass | Pair only |
| pytest-5692 | 1 | fail/fail | 4 | no accepted pair / fixed check not run | Neither succeeds |

The first-run mechanical outcome is baseline 1/3 and pair 2/3. There were
10 paid model calls and $0.02162725 in local usage-estimated cost (baseline
$0.00385225; pair $0.017775). This is not a provider billing record. No
retry or post-outcome replacement was made. The three-issue sample supports
descriptive comparison only.

## What the actual tests revealed

- **pytest-5227:** Both targets exercise the requested logger-name change.
  The pair target formats a record named `pkg.module` and confirms that the
  default output lacks that name on the buggy revision. The pair control
  changes the record name to `module.py`, equal to its filename, and passes
  the same containment assertion. This may be a weak control: a default
  format that never uses the logger name can still pass through filename
  coincidence. An independent applicability judgment is needed.
- **pytest-5495:** The pair target reproduces the reported confusing byte
  assertion message: `first extra item: 52` appears for `b'' == b'42'`, and
  the frozen target passes after the fix. Its control changes the inner
  comparison to `b'' == b''`; that inner test passes, so there is no failure
  message to examine. The outer absence assertion then passes trivially.
  This is a concrete control-applicability concern despite the mechanical
  target fail-pass result. The structural control audit reported zero flags,
  demonstrating that static checks do not establish semantic validity.
- **pytest-5692:** The baseline parsed the root `testsuites` XML element as
  though it were a `testsuite`, so it failed on both buggy and fixed code.
  Pair attempts 1 and 2 made the same wrapper mistake; attempt 3 selected the
  inner `testsuite`, but both target and control still failed. Attempt 4
  changed the control oracle and was rejected locally with
  `oracle_structure_differs`. The four-call limit ended the arm without an
  accepted pair. This is useful negative evidence about generation and
  feedback, not a fail-pass reproduction.

These are investigator observations from the generated code and saved
execution traces, **not** independent quality-review judgments. The formal
target-first worksheet is blank. Quality-adjusted success counts must wait
for its completed, source-bound review, including issue-level control
viability for all three issues.

## Reproduction and next check

Offline collection: `python scripts/run_study.py
config/studies/v4_holdout.plan.json --collect`. Review-material generation:
`python scripts/prepare_study_review.py config/studies/v4_holdout.json --write`.
Per-issue diagnostics: `python scripts/render_study_diagnostics.py
config/studies/v4_holdout.json --write`.
Run `python scripts/finish_study.py config/studies/v4_holdout.plan.json` to
recreate all source-bound offline outputs and blank review materials in one
idempotent invocation. It sends no model or Docker requests.
The `--collect` command must not send an API request or regenerate an arm.
After independent review, import the completed worksheet and render the
reviewed report. Keep these first-run outcomes fixed; protocol improvements
belong to a new version or separately declared study.
