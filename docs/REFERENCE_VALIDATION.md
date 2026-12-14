# Reference-test validation (2026-11-18)

All six broader-development issues reproduce through benchmark reference tests
in the pinned environments. Exact transition labels match for five issues;
7168 has ten listed FAIL_TO_PASS tests that already pass on buggy code. The
validator preserves that discrepancy instead of silently changing labels.

| Issue | Listed FAIL_TO_PASS | Observed fail/pass | Sampled PASS_TO_PASS preserved | Issue reproduced | Exact labels |
|---|---:|---:|---:|---|---|
| 5221, fixture scope | 2 | 2 | 5/5 | Yes | Match |
| 5227, logging | 3 | 3 | 5/5 | Yes | Match |
| 5495, byte diagnostics | 2 | 2 | 5/5 | Yes | Match |
| 5692, JUnit attributes | 2 | 2 | 5/5 | Yes | Match |
| 7168, exception representation | 11 | 1 | No listed passing tests | Yes | 10 mismatches |
| 7373, warnings | 1 | 1 | 5/5 | Yes | Match |

The final run executes 46 selected reference tests on each revision in twelve
containers: 11 fail and 35 pass before the fix; all 46 pass afterward. This is
a bounded reference check, not execution of each repository's complete suite.
These are already exposed development issues, not additional held-out samples.
Reference patches and transition lists come from the existing local SWT-Bench
metadata snapshot; the declaration binds their exact bytes. This run does not
claim a new remote verification of that snapshot against upstream repositories.

## Command and result meanings

```powershell
# Preview: no containers, writes or model requests
python scripts/validate_study_references.py config/studies/v9_broader_development.plan.json

# Run reference tests in existing pinned images and save immutable evidence
python scripts/validate_study_references.py config/studies/v9_broader_development.plan.json --execute
```

Every listed FAIL_TO_PASS ID is selected, plus the lexicographically first five
valid PASS_TO_PASS IDs. `--pass-sample` accepts 0–25; selection is frozen before
execution, with at most 100 total IDs per issue. A changed sample or runner
implementation gets a distinct declaration and output directory.

The current command intentionally exits **1**, because exact listed transitions
do not all match. Its summary separately records `all_issues_reproduced: true`
and `all_selected_transitions_verified: false`. An issue reproduces only when
at least one designated failing test transitions, every selected fixed test
passes, and the sampled passing tests remain passing on both revisions.

Missing/duplicate tests, collection failures, setup/teardown failures, skips,
inconsistent exits, timeouts and invalid reports are **inconclusive**, never
successful reproductions. Unexpected ordinary transitions are **mismatch**.
Exact parameterized node IDs and all outer test phases are recorded; identities
are not approximated from JUnit class names.

## Benchmark and runner problems found

The logging instance's PASS_TO_PASS metadata contains `[100%]`, `[` and
`[100%]------------------------------`. These known progress-output artifacts
are explicitly retained as exclusions. Other malformed IDs are rejected. No
FAIL_TO_PASS entry is discarded or repaired. The metadata file is unchanged.

The initial runner had an overbroad string replacement that broke a plugin
environment-variable name. Complete assembled-script compilation now runs
before a container starts, with a regression for the actual mistake. The
failed setup attempts remain saved separately.

For 7168, normal outer traceback formatting crashes pytest's own reporter on
the buggy `__getattribute__`/representation path. That attempt remains
inconclusive. The final runner uses `--tb=no` consistently for all issues and
revisions, avoiding recursive formatting while preserving test-call outcomes.
Only `testing/io/test_saferepr.py::test_broken_getattribute` then fails before
the fix; the other ten listed tests already pass. All eleven pass after the
fix. The original abort affects reported results; this is a local observed
discrepancy, not a claim that the full upstream harness must behave identically.

## Isolation, provenance and performance

This explicit evaluation command is separate from generation. Gold tests and
fixes never enter model prompts, retrieval or revision feedback, and no frozen
generated test is changed. Source and test patches are applied only inside
fresh disposable containers using already-approved immutable images. There
are no host mounts, network, image downloads, package installs or root access.

The exact approved commit is archived into bounded temporary storage. Both
revisions receive the same reference test patch; only fixed code receives the
hash-verified official source fix. Imports of pytest and changed modules must
resolve to that exact temporary tree. Unrelated plugin autoload is disabled;
repository conftest and explicitly required plugins remain available.

The pytest deadline is 90 seconds and the container deadline 180 seconds, with
existing CPU/memory/PID/output limits and exact-container cleanup. Inputs,
selected IDs, patch bytes, image/base bindings, plan hash, implementation hashes
and runner policy are frozen before execution. Mid-run implementation/plan
changes stop validation; a lock prevents duplicate schedulers.

Each revision is saved before proceeding. Repeating the identical command
replays and validates the saved phase evidence without starting containers.
Conflicting outputs are rejected, reducing repeated execution while preserving
first-run evidence. This implementation used **zero model calls**; the paid
journal and separate final-evaluation allowance are unchanged.

Final declaration SHA-256:
`ac72ce0413fb13e7472609defc47475721f04d01ca5f1c11a1012cbffa0265a7`.
Local inputs, twelve per-revision reports, result hashes and summary:
`runs/reference_validation/v9_broader_development-ac72ce0413fb13e7/`.
Earlier directories preserve runner setup failures and the INTERNALERROR
investigation; they are development attempts on the same cohort.

Eighteen new regressions cover metadata contamination, identity/patch/source
validation, phase errors and missing tests, strict transition distinctions,
transport failures, trusted-script assembly, no-cost previews, immutable
persistence, cached replay, evidence tampering and mid-run code changes. The
full offline suite passes 451 tests.

## Prior work and remaining priorities

[SWT-Bench](https://github.com/logic-star-ai/swt-bench) provides gold evaluation
and buggy/fixed execution. This validator adapts that foundation to the narrow
project executor; it is not a replication of the complete upstream harness.

[Issue2Test](https://arxiv.org/html/2503.16320v1) separates execution problems
from aligned failures and reports aligned targets that still fail after the
fix. That supports preserving reference evaluation independently of AI review.
[AssertFlip](https://arxiv.org/html/2507.17542v1) verifies passing behavior before
inversion and validates failures against issue descriptions. It motivates
checking prerequisites, but this pass does not invert the paired oracle or
replace the project's intervention with AssertFlip.

The recent [failure taxonomy](https://arxiv.org/html/2611.13395v1) distinguishes
mechanical failures, misimplementations and requirement errors; its environment
and output-format categories fit current failure investigations. The
[oracle-problem audit](https://arxiv.org/abs/2608.19626) motivates keeping
execution evidence separate from semantic judgments. These preprints are
additional design context; their experiments have not been replicated here.

| Priority | Remaining gap |
|---|---|
| High | Control construction and unsupported oracle assumptions: this validation does not fix the four rejected pairs or three baseline false acceptances. Future generation changes need a separately frozen protocol. |
| High | Independent target/control/viability and reviewer calibration: reference success does not establish generated-control semantics. |
| Medium | Compare the 7168 label discrepancy with the complete upstream harness; retain the mismatch in reporting. |
| Medium | Admit bounded CLI option/value trigger groups without arbitrary operation, structure or oracle edits. |
| Medium | Improve retrieval using public issue and buggy-source information; gold paths/tests remain excluded from generation inputs. |
