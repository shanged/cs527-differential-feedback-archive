# Experiment Protocol (Draft Before Running)

Status update (2026-11-07): two earlier differential-arm issues have live
accepted pairs and conclusive fixed-code passes. A separate primary pilot of
pytest-7168 and pytest-5221 is frozen in `config/experiment_issues.json`
before model calls. Both new issues passed no-API target/control/fixed harness
probes. The single-target baseline and source-bound matched analysis are
implemented; a scripted baseline smoke passed in Docker. No paid baseline
run or measured prospective comparison has been completed. See
`FINAL_EXPERIMENT_PLAN.md` for the exact scope and order.

## Unit of analysis

One SWT-Bench Lite issue at its specified buggy and fixed revisions.

## Pilot sampling

The early proposal suggested 3-5 Python issues from one repository. The
current **primary prospective pilot has two issues** because of the course
budget and disk limit. Treat it as exploratory, not representative. Prefer
issues that:

- have a deterministic test command;
- complete within the available time budget;
- describe an input/condition that plausibly admits a non-triggering control;
- do not require external network services.

Record all attempted issue IDs and exclusion reasons. Do not silently replace hard failures.
Freeze the issue-ID list before looking at either arm's outcomes. Include a
nonaccepted result for every attempted arm; `record-run` can audit those
artifacts when provider usage and ledger settlement are known. A transport
failure or unknown-usage response requires separate reconciliation and cannot
be silently scored as a normal zero-cost attempt.

## Configurations

| Name | Candidate generated per iteration | Buggy-revision feedback |
|---|---:|---|
| baseline | one target | target result only |
| differential | target + control | both results and differential decision |

Use the same model, temperature, context, total call/token/cost ceilings, and execution timeout. Pair generation may spend more tokens per call; report actual usage and compare under equal total budgets.

## Primary metric

**Fail-pass reproduction rate:** proportion of issues whose final target fails on the buggy revision and passes on the fixed revision.
The overall rate is reported only when every accepted candidate in that arm
has a conclusive fixed-revision pass or assertion failure; until then it is
`null`/pending, not zero. Fixed collection errors, timeouts, and skips remain
inconclusive, not false acceptances.
Rejected generations already have a resolved non-success outcome. The paired
2x2 comparison excludes any shared issue whose accepted result remains
unverified in either arm and lists those issue IDs separately.

## Secondary metrics

- executable-test rate;
- generation-time acceptance rate;
- false-acceptance rate: accepted on buggy but assertion-fails on fixed;
- LLM calls and input/output tokens;
- wall-clock runtime;
- number of iterations;
- control-applicability rate;
- failure category counts.

## Required record per iteration

- run ID, instance ID, configuration, model/settings, and seed;
- prompt hash and response hash (plus full artifacts in a private run directory);
- target and control code paths;
- buggy revision identifiers;
- stdout, stderr, exit code, duration, and normalized signature for each test;
- evaluator decision and next action;
- token usage and estimated cost.

## Validity checks

- Run target and control independently.
- Start from the same buggy state for both.
- Confirm the test runner can execute the repository's existing tests.
- Keep fixed-revision results hidden until generation ends.
- Manually audit control minimality in the pilot.
- Blind the target issue-alignment reviewer to the arm and fixed outcome where
  practical; show the issue report, generated test, and buggy failure trace.
  Review control applicability separately against the same issue and target.
- Treat collection errors, timeouts, and environment errors separately from assertion failures.
- Require one collected test per execution and review whether the failure matches the issue.

## Analysis

For the small course-project sample, emphasize paired issue-level outcomes and raw counts. Report the 2x2 table of baseline/treatment success, not only percentages. If the sample is large enough, use McNemar's exact test and a paired bootstrap confidence interval; otherwise label statistical conclusions exploratory.

For the final comparison, create an issue-set JSON array and one JSONL file per
arm containing exactly one audited final result for every declared issue.
Use each accepted run's **conclusive** `fixed-one` result, or its fixed-pending
record while still awaiting evaluation. Use the `record-run` result for a
nonaccepted generation. Never place an earlier fixed-pending and later fixed
record for the same issue in the same arm file.

```powershell
python -m differential_feedback.cli compare-results .\config\experiment_issues.json .\runs\comparison\baseline.jsonl .\runs\comparison\differential.jsonl
```

The command rejects duplicate, missing, extra, or wrong-arm issue records. It
reports unresolved fixed checks separately and leaves the arm's overall
fail-pass rate null until all accepted candidates have conclusive fixed checks.
This is an analysis guard, not proof that the selected issue sample is
representative or that each generated failure matches the issue report.

For a human quality audit, add `--reviews .\runs\comparison\reviews.jsonl`.
Each JSONL line must contain exactly `instance_id`, `configuration`,
`source_run_sha256`, `reviewer`, `target_issue_aligned`,
`control_applicable`, and `rationale`. The digest must match the selected
result's source run. Accepted targets require a true/false alignment judgment;
accepted differential pairs also require a true/false control judgment.
Rejected generations use `null` for both judgments. The reviewer should cite
the reported behavior and observed failure in the rationale. The comparison
reports raw fail-pass results separately from alignment and valid-pair counts.
Keep these judgments as a separate immutable review file so revising a review
does not silently rewrite execution evidence.

