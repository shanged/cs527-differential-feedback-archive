# Differential Execution Feedback

For the latest verified result and a safe place to resume, see the
[pause handoff](docs/PAUSE_HANDOFF.md) and [progress log](PROGRESS.md).

Course-project prototype for generating a pair of reproduction tests from a bug report:

- **target**: contains the hypothesized bug-triggering condition;
- **control**: changes only that condition and should not reproduce the bug.

During generation, both tests run on the buggy revision. The pair is accepted only when the target fails and the control passes. In the final protocol, the accepted target will then be evaluated on the fixed revision; the fixed revision must never be used as generation feedback.

## Current milestone

The current prototype implements the decision and analysis layers, a gated one-issue-at-a-time model/revision/Docker workflow, and a Docker executor checked on two pinned SWT-Bench issues. Model-generated target/control pairs for both issues produced target failure/control pass on buggy code; each frozen target then **passed** with its exact benchmark fix applied to a temporary source tree. These are two distinct issue-level demonstrations, not a comparative effectiveness result.

A separate `baseline-one` path now generates and revises one target using only
that target's buggy-revision result. It shares the model, issue context,
four-call/usage limits, spend ledger, image checks, and isolated executor with
`run-one`. Its default invocation is a no-cost preview. The baseline has been
tested with mocked responses and execution; no paid baseline run or fixed-code
baseline evaluation has occurred. `fixed-one` currently accepts paired-run
artifacts only, so a baseline buggy-code acceptance is not yet a final
fail-pass result.

Implemented:

- typed execution records;
- target/control decision table;
- conservative failure-signature comparison;
- JSON CLI for inspecting one pair of results;
- subprocess adapter that runs target and control in separate processes;
- structured JUnit parsing, pair validation, budget checks, and experiment summaries;
- an allowlisted public-issue loader that excludes gold patches and tests;
- a fail-closed Docker execution plan (immutable local image ID, no pull/network/host mounts, resource limits);
- a Docker adapter with bounded process I/O, targeted container cleanup, in-container commit/tree verification, and one-test JUnit parsing; six trusted smoke cases passed on the pinned pilot image;
- unit tests for the decision paths.
- a mock-tested controller for one initial pair plus at most three revisions, stopping on acceptance, infrastructure errors, invalid provider usage, or an issue-level budget.
- an append-only cross-run spend ledger and a `run-one` CLI bound to exact issue/image records in `config/approved_issues.json`, with explicit paid/execution/provider-limit gates and a no-cost trusted container smoke check before each live run.
- a no-API/no-Docker `record-run` command that audits an accepted buggy-only artifact and records its fixed outcome as unknown.
- a no-API `fixed-one` stage that pins the exact accepted run and benchmark fix by SHA-256, re-audits its ledger entries, applies the fix only to a temporary source copy inside the existing image, and runs only the frozen target. It creates no new image and cannot send a model request.

Planned next:

1. Manually audit the accepted pair's control minimality and document limitations of this one issue.
2. Add audited fixed-code verification and result records for the single-target baseline.
3. Complete a small declared pilot. Other issues/images require their own environment checks.

## Run the prototype

From this directory:

```powershell
$env:PYTHONPATH = "src"
python -m differential_feedback.cli classify examples/pair_results.json
python -m unittest discover -s tests -v
python -m differential_feedback.cli doctor
```

The expected example decision is `accept_pair`.

Preview the single-target baseline without an API key, Docker execution, or
provider charge:

```powershell
python -m differential_feedback.cli baseline-one pytest-dev__pytest-7432
```

Like `run-one`, a live baseline requires all three explicit flags and a
private `OPENAI_API_KEY`. Do not run it as a final comparison yet: the matched
issue set, manual review protocol, and baseline fixed-code stage remain open.

Run the bundled executable demonstration:

```powershell
python -m differential_feedback.cli demo-pair
```

`demo-pair` executes only the bundled trusted examples. The subprocess adapter has no container or repository isolation and must never run model-generated tests. A real issue run requires the container harness and structured result parser.

The revision controller in `workflow.py` accepts injected callbacks. The narrow `run-one` CLI connects it to the paid sender and pinned Docker adapter. The one-issue live path has now produced an accepted buggy-revision pair. You do not need an API key for offline preview, tests, or result recording.

`container_executor.py` is an internal adapter smoke-tested on both pinned pytest images. Only the allowlisted `run-one`, `baseline-one`, and `fixed-one` workflows can use it from the CLI; there is no arbitrary generated-code command. Two live model-generated pairs for pytest-7432 and one revised model pair for pytest-7373 produced target fail/control pass on buggy code and target pass on fixed code. See the [second model run record](docs/SECOND_MODEL_RUN.md).

The local pilot Dockerfile depends on a missing environment image, so the project used an official digest-pinned prebuilt image instead. [Pilot image preparation](docs/PILOT_IMAGE_PLAN.md) records that choice. The image added about 3.60 GB of Docker-reported storage and can be removed precisely with `scripts/remove_pilot_image.ps1 -Remove` after previewing the script without `-Remove`.

For the midterm, `issue-prompt pytest-dev__pytest-7432` prints an issue-only prompt from allowlisted SWT-Bench Lite fields. An [assistant-drafted initial pair](examples/pytest_7432_initial_pair.json) was statically validated and then produced target fail/control pass on the pinned buggy image. It was not generated by the program's API path and has not been checked on the fixed revision. See [the real-issue example record](docs/MIDTERM_REAL_ISSUE_EXAMPLE.md).

### Automated one-shot generation

`generate-one` can make a single OpenAI Responses API request for the real issue, with structured JSON output and local validation. Without `--send`, it is a no-cost preview and needs no key:

```powershell
python -m differential_feedback.cli generate-one pytest-dev__pytest-7432
```

The paid command is locked to `gpt-5.6-luna`, with a built-in conservative cache-write input rate and a $0.01 default per-call estimate threshold. It does not accept user-entered price rates. **Check current model prices before a paid run.** To actually send one request, set `OPENAI_API_KEY` privately, configure a small project-level hard spend limit in the API dashboard, then add `--send`. Never paste the key into chat or source control. The command makes no automatic retries, saves an artifact under ignored `runs/generation/`, and never executes generated code. A shared append-only ledger has a local $1/40-call cap across invocations; a timeout or unknown usage leaves it blocked for manual reconciliation. This is not a provider billing guarantee.

### Gated model and Docker pilot

```powershell
python -m differential_feedback.cli run-one pytest-dev__pytest-7432
```

This no-cost preview reports the pinned image, first-call estimate, and limits. The live command requires `--send --execute-generated --confirm-provider-limit` together plus `OPENAI_API_KEY` and the pinned Linux image. It permits at most one initial call and three revisions, with a $0.05 local per-issue budget and the shared $1 ledger. `--resume-artifact` can reuse a settled, invalid first candidate and permit at most three new revisions. A generation run establishes only buggy-revision behavior; fixed-code success requires a separate check.

The approved-issue registry now supports additional `pytest-dev/pytest` issues
without changing CLI code. For each new immutable local image, run the no-API
`verify-issue INSTANCE_ID` command before a paid run. Live `run-one`
repeats that trusted source/environment check before its first API request;
it never pulls or builds an image. See the
[second-issue onboarding checklist](docs/SECOND_ISSUE_ONBOARDING.md) and
[verified second issue record](docs/SECOND_ISSUE_VERIFICATION.md). The
fixed-code `fixed-one` stage now accepts either pinned issue after an accepted
`run-one` artifact has been frozen. The second issue has passed this complete
path; its candidate still needs a deeper human minimality audit before a final
experimental claim.

The request format follows [OpenAI's Structured Outputs guide](https://developers.openai.com/api/docs/guides/structured-outputs), and the example rates should be checked against [current model pricing](https://developers.openai.com/api/docs/models/gpt-5.6-luna). [Project hard spend limits](https://developers.openai.com/api/docs/guides/spend-limits) are the independent billing backstop; the local pre-call estimate cannot guarantee the final charge. See the [full project cost estimate](docs/COST_ESTIMATE.md) for pilot, revisions, and final-run scenarios.

To demonstrate the **full three-revision control flow without a paid call**,
run `python scripts/smoke_revision_loop.py` for a preview, then
`python scripts/smoke_revision_loop.py --run` with Docker Desktop's Linux
engine and the pinned image available. The script uses four explicitly
*scripted* model replies (three reversed, non-accepted pairs followed by the
real saved accepted pair), and executes each pair in fresh buggy-image
containers. It is an orchestration/isolation smoke test, **not** a new live
model-generation result. The actual paid pilot accepted after one revision.

For step-by-step key setup and the first live call, see [first model run](docs/FIRST_MODEL_RUN.md).
`api-doctor` checks only whether the key is present in this process; it never
prints the key or sends a request and cannot verify billing or model access.

Summarize final issue-level results:

```powershell
python -m differential_feedback.cli summarize examples/demo_experiment.jsonl
```

The example data is synthetic and exists only to exercise the metric pipeline; it is not project evidence. To convert the real accepted run into a fixed-pending issue record without sending an API request or running Docker:

```powershell
python -m differential_feedback.cli record-run runs/generation/pytest-dev__pytest-7432-run-20261021T015330Z-cdc6b31a.json
python -m differential_feedback.cli summarize runs/results/pytest-dev__pytest-7432-06796c6ed787d0b0.jsonl
```

This original result intentionally remains a fixed-pending historical record.
The later fixed-code result is a separate JSONL artifact; do not combine both
as two issues. The paired comparison still has no baseline arm.

The single-target `baseline-one` arm follows the same approved-image and
spend gates as `run-one`. Accepted baseline artifacts can also be passed to
`fixed-one`; it freezes and runs only their target. `record-run` records an
audited accepted run as fixed-pending, or an auditable rejected run as a
generation failure. Neither command sends an API request. A run with unknown
usage remains outside cost-comparable results until reconciled.

After both arms have one result per declared issue, use
`compare-results <issue-set.json> <baseline.jsonl> <differential.jsonl>`.
The issue set is a JSON array of IDs fixed before outcome inspection, and
each arm file contains exactly one final JSONL result per ID. The command
rejects missing, extra, duplicate, and wrong-arm records and marks unresolved
fixed checks as pending. An optional `--reviews` JSONL binds human judgments
about issue alignment and control applicability to exact source-run hashes.
See [experiment protocol](docs/EXPERIMENT_PROTOCOL.md) and the
[no-API baseline smoke record](docs/BASELINE_SMOKE.md).

The primary prospective pilot is frozen to pytest-7168 and pytest-5221 in
`config/experiment_issues.json`. Both have no-API, human-written
target-fail/control-pass/fixed-target-pass harness probes; see
[pilot plan](docs/FINAL_EXPERIMENT_PLAN.md) and
[verification record](docs/CANDIDATE_ISSUES_VERIFICATION.md). These probes
are not model results. The earlier model successes on pytest-7432/7373 are
reported separately to avoid selecting the primary comparison on known
outcomes. Pytest-5413 was excluded before model testing for an ambiguous
official-fix oracle; see [exclusion record](docs/THIRD_ISSUE_EXCLUSION.md).
The two new image references can later be removed with the dry-run-first
`scripts/remove_prospective_images.ps1` helper after their experiments finish.

### Fixed-code check for the accepted model pair (no API key)

`fixed-one` previews the frozen target and exact gold-fix hash without Docker:

```powershell
python -m differential_feedback.cli fixed-one .\runs\generation\pytest-dev__pytest-7432-run-20261021T015330Z-cdc6b31a.json
```

After Docker Desktop reports Linux containers and the pinned pilot image is still present, opt in to one isolated execution:

```powershell
python -m differential_feedback.cli fixed-one .\runs\generation\pytest-dev__pytest-7432-run-20261021T015330Z-cdc6b31a.json --execute-generated
```

This reuses the existing image, applies the pinned benchmark fix in a disposable container's `/tmp`, and saves a new result under `runs/results/`. It needs **no API key, network access, image pull, or build**; it does not feed fixed-code results back to the model. A timeout, error, or skip remains inconclusive. The live run succeeded on 2026-10-24 after two recorded infrastructure-only attempts were diagnosed and repaired. Summarize the confirmed one-issue result with:

```powershell
python -m differential_feedback.cli summarize .\runs\results\pytest-dev__pytest-7432-fixed-20261024T060741Z-e1121357.jsonl
```

That output reports one fail-pass success out of one evaluated issue; it does not establish an improvement over a baseline.

For another attempt, use `run-one` only when ready to pay for up to four calls.
If it returns `accepted_on_buggy_revision`, pass its reported artifact path
to `fixed-one` first without flags for a no-cost preview, then to
`fixed-one ... --execute-generated` for the no-API fixed check. New accepted
runs carry an exact `.sha256` sidecar written by `run-one`; do not edit or
delete either file. This local digest detects accidental artifact changes but
is not a signature against someone able to edit both files. The fixed stage
also checks the settled ledger, image/base binding, and pinned patch hash.

A second live pair for the **same** issue was accepted on its first attempt and
also passed the separate fixed-code check. Its audited run is
`runs/generation/pytest-dev__pytest-7432-run-20261024T063521Z-ecc6dc2c.json`,
and its conclusive result is
`runs/results/pytest-dev__pytest-7432-fixed-20261024T064311Z-c9575c54.jsonl`.
Do not count these two runs as two independent benchmark issues. Fixed execution
requires the saved run digest, approved issue/source/image binding, settled
spend evidence, and a pinned gold-patch hash. A new issue needs its own
audited image and patch binding before this fixed stage can run.

Validate an LLM-generated target/control pair before executing it:

```powershell
python -m differential_feedback.cli validate-candidate examples/pair_candidate.json
```

The static validator checks syntax, similarity, non-identity, the declared delta, and whether both tests retain an oracle. Its similarity threshold is a screening heuristic, not proof that the control is semantically valid.

The project directory has a local Git repository. Generated run records, virtual environments, and `.env` files are ignored; make a baseline commit before changing the execution harness.

See [test readiness](docs/TEST_READINESS.md) before running any generated code and [related work](docs/RELATED_WORK.md) for the contribution boundary.

## Repository map

```text
docs/                       planning, rubric traceability, experiment protocol
examples/                   sample input for the decision CLI
prompts/                    versioned LLM instructions
schemas/                    generated-pair and run-record contracts
src/differential_feedback/  prototype implementation
tests/                      unit tests
```

## Research boundary

The checkouts under `../research/` are references and possible execution backends. Do not copy or modify their code until licensing and attribution are confirmed. The initial prototype is independently implemented.

