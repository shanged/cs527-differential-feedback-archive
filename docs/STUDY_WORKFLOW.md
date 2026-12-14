# Matched study collection

`collect-study` turns individual baseline and target/control runs into one
source-bound comparison. It makes no API call and starts no container.

`python scripts/run_study.py config/studies/v2_four_issue.plan.json` previews
both arms for every declared v2 issue in a single invocation. With `--live
--provider-limit-confirmed`, it runs missing generations in balanced order
(baseline first on even-numbered plan rows, differential first on odd rows),
finalizes each first saved run, then prepares the manifest, collects the study,
renders a mechanical report, and exports mechanical target candidates. All
arms execute sequentially so the spend ledger and local Docker workload stay
bounded. Completed arms are skipped. A saved generation without a result is
finalized without another model call. An errored command stops the batch for
inspection, without automatic paid retry. This does not perform an independent
quality review; reviewed outputs remain a separate source-bound stage.
Manual paid arms acquire the batch's live lock for the entire arm, including
artifact publication, so supported commands do not run paid generations
concurrently. After a crash, inspect the lock owner, ledger, and artifacts
before removing a stale `runs/generation/batch.lock`.
Use `--collect` instead of `--live` for a completed plan to re-audit and render
all mechanical outputs without a key or container. A fresh live batch records
its plan hash and ledger position before calls, rejects unbound partial study
reuse, and stops if a paid response lacks a saved run artifact. Plans with the
same issue and protocol cannot use different study IDs, since first-run
selection would reuse the earlier artifact.
Use `--preflight` before `--live` to run each issue's trusted image smoke test
and v2 source-context preview, and to report remaining call/cost capacity. Live
mode now stops before a paid call unless the local ledger can cover the full
four-call and $0.05 allowance for every missing arm. This avoids starting a
declared study that the local cap cannot fund through its own worst case.

For a completed study, `scripts/prepare_study_review.py MANIFEST --write`
creates target-first packets and a blank worksheet. Rejected arms require no
packet or judgment. After independent judgments are filled in, use
`scripts/import_study_review.py MANIFEST WORKSHEET --review-kind human --check`
to validate, then omit `--check` to write the reviewed summary, report, and
quality-filtered exports. Use `--review-kind ai` only for an AI reviewer.
An offline structural screen can be run before reviewing controls:
`python scripts/audit_study_controls.py MANIFEST --write`. It audits every
accepted pair against the source-bound manifest and writes an advisory
`control_audit.json`. It does not determine issue alignment or applicability;
the target-first packets should still be judged without seeing the screen's
flags first.

For a completed v2/v3/v4 study, run `python scripts/finish_study.py
config/studies/STUDY.plan.json` to reproduce the mechanical collection,
per-issue diagnostics, post-run retrieval audit, structural control screen,
and blank target-first review materials. This command strips the API key from
child processes and makes no paid or Docker requests. It is safe to rerun when
the selected artifact bytes are unchanged. The retrieval audit reads the
pinned official patch **only after generation** to measure whether saved
buggy-source snippets covered changed files and old-side hunk spans; those
paths and spans must never enter generation or revision feedback.

## Declare the next issue set

`config/studies/v2_four_issue.plan.json` names four already approved pytest
issues for a separate v2 comparison. It was written before any v2 paid run.
This is a small, selected sample, not a representative benchmark estimate or
an externally time-stamped preregistration. The plan includes both baseline
and differential arms for every issue; the v1 pilot artifacts are excluded
by the v2 filename and profile checks.

Before and after new runs, inspect the no-API checklist:

```powershell
python -m differential_feedback.cli prepare-study .\config\studies\v2_four_issue.plan.json
```

It reports missing generation or `finalize-one` stages. Once all eight arms
have saved audited results, add `--write` to create the study manifest. It
selects the first saved run per issue/arm and the earliest fixed check for an
accepted run, even if that check is inconclusive. Existing differing
manifests are never overwritten. Then run `collect-study` on the emitted
manifest path. This preparation does not send API requests or start Docker.

## Declare and collect

1. Declare the issue set and protocol version before paid runs. Use the same
   approved issue/image binding and call limits for both arms. For each issue,
   use the first saved baseline run and first saved differential run for each
   issue and protocol;
   retain rejected runs in the denominator. Do not select a later successful
   retry instead. The frozen v1 pilot issue set was declared in
   `config/experiment_issues.json` before its calls.
2. After each arm runs, save its exact generation artifact and use
   `finalize-one` to preview an accepted run or record a rejected run. For an
   accepted run, repeat with `--execute-generated` to obtain the fixed-code
   result. Fill one
   manifest row per issue with both artifact paths and each file's SHA-256.
   The manifest uses project-relative paths under `runs/generation/`
   and `runs/results/`; it does not allow paths outside those directories.
3. Run the command below from the project directory with `PYTHONPATH=src`.
   Add `--reviews PATH` after completing a separate source-bound quality
   review. The command writes deterministic baseline,
   differential, summary, attempt-analysis, and manifest-hash files under
   `runs/comparison/<study_id>/`. Rerunning the same manifest is safe;
   differing existing outputs are never overwritten. A later `--reviews` run
   keeps the mechanical `summary.json` unchanged and writes the review's
   derived summary as `review-<review-file-hash>.json`. Multiple distinct
   reviews can coexist without silently replacing prior judgments.

```powershell
python -m differential_feedback.cli collect-study .\config\studies\pilot_v1.json
```

The collector rejects missing or duplicate issue/arm entries, wrong protocol
versions, altered run hashes, paths outside the artifact directories,
unsettled model calls, changed token/cost records, mismatched fixed target or
patch hashes, results inconsistent with the selected generation run, and a
later run selected when an earlier saved run artifact exists.
For v2, both arms must also contain bounded buggy-source context from the
approved base commit, and their saved context must match exactly. The
`prepare-study` manifest builder applies the same check before writing a
manifest. This protects the matched comparison if retrieval changes between
arm runs; it does not establish that the retrieved files were relevant.
`attempt_analysis.json` reports descriptive counts of static rejections,
model-output problems, buggy target outcomes, control outcomes, and run stop
reasons. Its denominator is *attempts*, distinct from the issue-level
fail-pass denominator in `summary.json`. The existing frozen pilot summary
file is unchanged; this is a separate derived analysis artifact.
Accepted runs with a pending or inconclusive fixed check remain unresolved in
the summary; they are not silently counted as failures or successes.

The local `pilot_v1.json` manifest records the **already completed** pilot's
selected first runs. Its artifact hashes were recorded after execution, so
the manifest is a reproducibility record, not a claim that those hashes were
preregistered. The collector found that the first manual comparison had
selected a later pytest-5221 baseline; the manifest and reported cost were
corrected to the first saved run. The pilot issue set and comparison rule were
documented before the model calls. Future v2 study plans should be declared before new paid
calls, and the selected artifact hashes filled in immediately afterward.

## Research interpretation

The collector preserves the original mechanical fail-pass comparison and can
add quality-adjusted counts when given a completed review JSONL. A valid
target/control conclusion needs both: a target aligned with the issue and a
control that preserves the target's setup, operation, and oracle. Two issues
are an exploratory pilot, not enough to estimate a general improvement.
For more issues, report the full paired table, unresolved counts, attempts,
runtime, token usage, local cost estimate, and control-applicability judgments.
