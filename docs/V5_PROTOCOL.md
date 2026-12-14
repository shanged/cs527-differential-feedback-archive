# V5: bounded repair of candidate setup and collection errors

Implementation date: 2026-11-16, America/Indianapolis.

V5 addresses review items I1 and I2: both the single-target baseline and the
target/control arm can revise observed candidate setup or collection errors.
V1-v4 decisions, prompts, saved studies, and results remain historical evidence.
No live v5 effectiveness result is claimed.

## Method and prior work

[Issue2Test, section 2.5](https://arxiv.org/html/2503.16320v4) distinguishes
unrelated compilation/runtime errors from issue-relevant failures and uses
targeted repair. V5 adopts the narrower principle of returning candidate
execution errors for repair, using deterministic runner evidence. It does not
implement Issue2Test's full context search, semantic classifier, or ranking.

[Pytest exit codes](https://docs.pytest.org/en/stable/reference/exit-codes.html)
do not by themselves identify a repairable error: code 2 can mean interruption.
V5 therefore combines a bounded outer pytest hook record, a consistent
single-case JUnit error, and the process exit code. Error text alone never
authorizes another model call. Phase observations are execution evidence, not
proof of issue relevance or authenticated evidence against a malicious test.

## Decision policy

| Observed result | V5 action |
|---|---|
| Outer setup error, one JUnit error, exit 1 | Revise candidate setup/imports/fixture requests |
| Outer collection error, one JUnit error, exit 2 | Revise candidate imports/collection setup |
| Both pair members have eligible errors | Repair shared setup |
| Only target has an eligible error | Repair target; preserve the meaningful pair distinction |
| Only control has an eligible error | Repair control; preserve the meaningful pair distinction |
| Any unknown error, interruption, teardown error, timeout, skipped pair member, malformed evidence, inconsistent exit/report, or infrastructure failure | Stop the arm |
| Target fails, control passes | Existing v4 acceptance and incidental-failure rules |
| Other interpreted pass/fail combinations | Existing v4 revision rules |

An infrastructure failure in one member takes precedence over a repairable
error in the other. Missing/oversized reports and zero-case JUnit remain
terminal: the code does not guess a phase from output. A dependency that is
actually unavailable may still exhaust the repair allowance; the model may
choose supported self-contained setup but may not install packages or change
the execution environment.

Both arms keep the same model, buggy context, four-call total allowance,
token/cost limits, and isolated execution. Repairs count against that allowance;
there are no automatic transport retries or extra classifier calls. The
official fix remains outside generation. Prompts require repair without
skipping the test, swallowing errors, or weakening the intended oracle.

Saved-run auditing replays the v5 policy for accepted and rejected histories.
An earlier unknown/terminal error cannot be relabeled as a valid continuation.
Legacy records default to an unknown error phase. V5 inherits v4 structural
validation and its known semantic limitations.

## Usage

From the project directory with `PYTHONPATH=src`, the new commands are:

```powershell
python -m differential_feedback.cli run-one-v5 pytest-dev__pytest-7432
python -m differential_feedback.cli baseline-one-v5 pytest-dev__pytest-7432
```

These previews perform local context retrieval and need the pinned Docker
image, but send no model request. Live mode uses the same three explicit flags
as earlier versions. Saved filenames contain `-run-v5-` or `-baseline-v5-`.
Existing `finalize-one`, `record-run`, and fixed checking audit v5 records.

For a prospective cohort, set `"validation_profile": "v5"` in a new cohort
request (the historical default remains v4). Use the existing bulk onboarding
and declaration tools. Freeze inputs with `scripts/freeze_study_inputs.py`,
then freeze GitHub sources with `scripts/freeze_github_study_sources.py`, before
generation. `scripts/run_github_verified_study.py` supports the v5 plan through
preview, preflight, live execution, and collection. A source declaration rejects
issues with previous v4/v5 generation; do not reuse a studied issue as unseen.

The v5 input archive binds its own prompts, execution/controller code, execution
record model and saved-run auditor. Batch preflight and each missing arm check
current inputs. Collection checks the archived bundle, exact first-run
selection and matched source context. Review still requires issue-level
control viability, and reviewed exports still require review provenance.
The helper names `build_v4_input_bundle` and `validate_v4_input_bundle` remain
backward compatible; they now also accept an explicit v5 profile.

## Validation and remaining work

Offline tests cover both CLI arms recovering after setup errors, collection
repair, four-call exhaustion, budget exhaustion, mixed infrastructure errors,
terminal unknown evidence, inconsistent phase/exit/JUnit data, tampered saved
histories, version separation, batch routing, input archives, collection, and
review-material generation. The full suite also checks the historical paths.
No API calls or Docker runs are needed for these tests.

Verification on 2026-11-16: all 289 offline tests passed. The trusted
`python scripts/smoke_v5_repair.py --run` check also passed all four cases on
the approved pytest-7432 image
`sha256:8c3e3a3b9bc22d51c79424211e1e4e659d753b2f5eb6e434abf1a334dd7ef252`:
setup error (exit 1, setup phase), collection error (exit 2, collection phase),
ordinary pass, and assertion failure. It used fresh isolated containers with
no model calls or image pulls. Without `--run`, that script previews the
fixed fixtures and binding without Docker execution.

Live-model effectiveness still needs prospective evaluation. This change does
not solve semantic target alignment, control
minimality, conditional oracle weakening, or vacuous controls. Those remain
the next high-priority work. Independent review of frozen v4 outcomes remains
separate and must not be replaced with a v5 result.
