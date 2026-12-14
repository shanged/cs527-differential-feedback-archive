# Protected-target control repair

This opt-in stage repairs controls without allowing the model to rewrite an
existing target. It is a paired-workflow component, not a target-only fallback or
a change to the historical V36 policy. Public entry points are
`control_repair_workflow.run_control_repair` and `scripts/repair_controls.py`.

Observed development failures motivated the changes: Python `"False"` rejected by
the lowercase boolean wire contract, invented/missing selectors, whole-program
replacement attempts and repeated failed repairs that damaged useful targets.

## Implemented behavior

- Freeze target source bytes and SHA. The model response has no target field;
  local construction supplies the unchanged target. Target rewrites are rejected.
- Provide an exact menu of named bindings and inline data literals, with bounded
  source context and types. Inline IDs bind the complete outer target, including
  nested child sites. The response schema enumerates actual IDs.
- Allow one data-literal intervention. Inline filenames can be edited without
  refactoring target code. Assertions, docstrings and complete child programs are
  excluded from inline menus; existing oracle, structure and fixture checks still
  run. Passing syntax is not proof of a meaningful semantic control.
- Normalize only explicitly supported Python boolean/None spellings to canonical
  wire values in this new stage. Record canonical edits. Legacy constructors retain
  their old behavior; no archived result is silently accepted through normalization.
- Reuse the existing source-bound pytest INI contract; no aliases, code injection,
  unsupported settings or additional INI interventions are admitted.
- Include failed-edit history and fresh buggy execution feedback. Stop a repeated
  canonical failed edit instead of executing it repeatedly or spending every slot.
- Permit explicit `no_supported_control` or `target_refactor_required`, with a null
  edit. Abstention is unresolved and does not prove no meaningful control exists.
- Accept only fresh target-fail/control-pass execution plus evidence-bound V36
  target-and-control review with aligned target and valid control. Never export a
  target-only fallback as paired success. Reviews remain fallible model assessments.
- Reconstruct all requests, edits, observations and decisions from raw responses
  with `replay_control_repair`. Callers authenticate receipts and settled costs.

The finite selector menu and nullable abstention follow the provider's
[Structured Outputs schema interface](https://developers.openai.com/api/docs/guides/structured-outputs).
Schema constraints improve output structure; semantic validity is still checked
separately, and independent quality labels are not inferred.

## Usage

Preview, with no model request:

```powershell
python scripts/repair_controls.py pytest-dev__pytest-6197 --target target.py
```

Paid execution requires `--live --provider-limit-confirmed`. The default stage
budget is four total calls, including review, 120k cumulative input/16k output
tokens and $0.05. Explicit shared development ledger guards are 1,000 calls/$5.
The target must first show an ordinary buggy failure. Existing output directories
cannot be reused for a new sample. Only strict acceptance exports `target.py`.
No fixed patch or fixed result is sent to the model.

## Frozen development trial

`scripts/test_control_repairs.py` freezes and tests all thirteen prior target-only
final drafts, regardless of their fixed outcomes. Every target remains byte-identical.
Maximum new usage: 52 calls/$0.65, within the existing development authorization.
No unseen cases or final-evaluation funds are used. All repairs finish before raw
replay and official fixed checks; only strictly accepted targets receive fixed checks.

The original preflight freeze is preserved under `runs/validation/control-repair-v1/`.
Before any model calls, the r2 freeze strengthens nested site IDs to bind the full
outer source, preventing cross-target reuse of otherwise identical inner snippets.
Trial records are under `runs/validation/control-repair-v1-r2/`.

This is functionality testing of a new component with additional repair resources,
not a matched baseline comparison or evidence of unseen performance gains. Old
diagnostics and workflow scores remain unchanged. No outcome-driven prompt changes
or replacement cases are permitted during this trial.

## Validation and interrupted live trial

All **733 offline tests pass**, including 15 checks of the new constructor/stage.
The 27 historical reports and 23 calibration sets reconstruct unchanged. Legacy
boolean parsing and historical profile decisions are preserved.

The trial completes two cases with explicit unresolved decisions: 5221 requests
target refactoring and 5227 reports no supported control for the frozen target.
The third response, for 5262, constructs a valid control and preserves the exact
target, but Docker fails before an execution observation is committed. It is not
accepted or scored as successful. No coverage or performance improvement is claimed.

Three API responses are settled, with no pending charge. Ledger: 888 calls/
$1.76093720 local estimate, up $0.00342195 from this trial. All remaining cases are
pending, not counted as failed benchmark outcomes. No unseen evaluation cases or
final-evaluation funds are used.

Docker logs show WSL `HCS_E_CONNECTION_TIMEOUT` and then a socket-forwarder handshake
failure. Docker-only restart, Docker-distribution termination, the user-approved
full WSL shutdown and a bounded elevated WslService stop cannot recover it. The
service remains `STOP_PENDING`; no process was forcibly killed, images/volumes
deleted, factory reset performed or diagnostic data uploaded. WSL version is
2.5.7, above Docker's documented minimum. A Windows restart is the next recovery
step; this environment failure does not establish a control-quality result.

After saving work and restarting Windows, open Docker Desktop and confirm
`docker info --format '{{.OSType}}'` returns `linux` without an error. Verify the
pinned image and original timed-out container ID, then run:

```powershell
python runs/validation/resume-control-repairs.py --live --provider-limit-confirmed
python scripts/test_control_repairs.py audit
python scripts/test_control_repairs.py fixed
```

Do **not** rerun the original `run` phase to obtain a new sample. Recovery preserves
both completed cases and requires the exact archived 5262 request hash before
replaying its already-paid response. A recovery-started marker prevents silently
repeating interrupted recovery. All generation must finish and raw replay pass
before the separate fixed phase. `interruption.json`, `interrupted-response-audit.json`
and the original failure log preserve the infrastructure evidence.

Recovery scope follows [Microsoft's WSL command definitions](https://learn.microsoft.com/en-us/windows/wsl/basic-commands):
distribution termination is targeted, whereas shutdown stops every distribution.
Docker's [troubleshooting guide](https://docs.docker.com/desktop/troubleshoot-and-support/troubleshoot/)
distinguishes restarting from destructive data cleanup/reset; only restart/recovery
was attempted here.

## Completed recovery and results

After the user restarted Windows, Docker returned a healthy Linux engine. The exact
cached 5262 candidate executed normally. Recovery preserved both earlier case files
and replayed the settled response under an exact request-hash assertion. No duplicate
paid draft was requested. The complete trial has 22 distinct paid replies, all replayed
and settled, costing $0.03384920 locally estimated. Cumulative ledger: 907 calls/
$1.79136445, no pending request. Final-evaluation funds and unseen cases are untouched.

| Frozen v1 outcome | Cases |
| --- | ---: |
| Strict pair acceptance and official fixed pass | 2/13 (5262, 7432) |
| Target refactoring requested | 5 |
| No supported control proposed | 5 |
| Control remains unresolved | 1 (6197) |
| Targets preserved byte-for-byte | 13/13 |

This does not demonstrate improved coverage or superiority over baseline. The trial
uses frozen baseline targets and extra control-repair resources, so comparisons to
prior jointly generated pairs are not matched. Abstentions are not evidence that
controls are impossible. Original trial outputs and scores remain immutable.

### Versioned corrections after observing the trial

The public stage now defaults to v1.2; old records explicitly replay their original
policy. Original source files are archived under the trial's frozen-source directory.

- v1.1 repairs one malformed review response against the SAME pair, observation and
  evidence, within the shared budget. It does not generate another control merely
  because citation formatting failed, and does not retry valid negative verdicts.
- v1.2 adds explicit `path_component` for single filenames in tmp_path-derived
  creation calls. It rejects traversal, arbitrary receivers and oracle edits. A
  bound-input AST projection is used only for structural validation; actual executed
  target/control source retains the original operation with one filename change.
  Old `str` interventions retain their prior validation behavior.
- A zero-API supplemental check on the frozen 6197 target now observes target fail/
  control pass for __init__.py -> module.py, with identical target bytes. It is NOT
  an accepted pair: semantic review is not performed, and the original trial stays 2/13.

All 18 focused constructor/workflow tests pass, including legacy isolation, frozen
source IDs, target preservation, strict review, one-shot review-format repair,
path validation, abstention and raw-response replay. All **736 tests pass** in the full final regression run, recorded in
runs/control-repair-v12-suite.json. No additional paid trial of v1.2
was run. Archive-aware verification is available with:

```powershell
python runs/validation/verify-control-repair-trial.py
```

It checks that only the declared versioned helpers differ, verifies original helper
snapshots and replays all 22 responses under the old policy. Original results.json
is preserved; verification-v12.json records the current verification separately.

Remaining limitation: controls requiring shared target refactoring are not solved
by freezing the target. The stage reports those cases rather than manufacturing
contrasts. Independent semantic quality and unseen generalization remain unverified.
