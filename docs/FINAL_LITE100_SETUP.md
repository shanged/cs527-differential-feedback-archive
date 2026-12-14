# Expanded final evaluation: 100 held-out Lite issues

**Post-run update, November 27:** the frozen experiment is complete and audited:
baseline 65/100, paired 36/100; 537 API calls, estimated cost $1.00286705, no
pending charge. See `runs/final-evaluation/lite_mixed_100/summary.json` and
`postrun-verification.json`. Independent semantic quality review remains
pending. The sections below preserve the preparation-time state and budget
boundary; the zero-call/$5-authorization statements describe that earlier stage.

Preparation is **complete and verified: 100 held-out issues / 200 matched runs**.
All selected buggy/fixed environment checks and official reference tests pass.
The previous fifty SymPy cases are retained. **No paid final model generation
has started.** The default paid-launch guard remains blocked at the existing $5
allowance; the expanded design has a $10 worst-case ceiling.

| Repository | Selected issues |
| --- | ---: |
| SymPy | 62 |
| Sphinx | 10 |
| Matplotlib | 9 |
| xarray | 5 |
| scikit-learn | 4 |
| Seaborn | 4 |
| pytest | 3 |
| Flask | 2 |
| Requests | 1 |
| **Total** | **100** |

Verification authenticates all 100 local immutable images, 300 shared source
snippets and 99 archived implementation/schema files, with zero development
overlap. All **767 offline tests pass**. The frozen input SHA-256 is
`2f84007eed68591c2fd5721945e7f8d7a43551e779dc93cc06e2f1936417b52b`.
See `runs/final-evaluation/lite_mixed_100/setup-verification.json`.

Forty-one candidates were excluded before the selected hundred: 19 old-Python
environments, eight image-pull timeouts, six environment/fixed-import check
failures, and eight reference-applicability failures. Exact IDs, execution
records and reasons are preserved. These are setup exclusions, not model
failures. One additional concurrently prepared SymPy reserve (16503) is qualified
but is outside the frozen hundred.

Selection is declared in `config/cohorts/final_lite_mixed_100.selection.json`,
seed **20261126**, with the exact metadata and retained-cohort hashes. Every
development issue is excluded. Additional candidates are shuffled within
repository and visited in round-robin tier order:

1. Requests, Flask, xarray, Seaborn, Pylint, Sphinx and unused pytest cases.
2. Matplotlib and scikit-learn using their existing prebuilt native artifacts.
3. Remaining unused SymPy cases.

Django's separate database/settings harness and Astropy's additional compiled
plugin support are outside this bounded adapter expansion. They are recorded
as unattempted repository exclusions. Candidate exclusions never depend on
generated baseline/paired success or whether a control can be found.

## Skip expensive setup

The preparer uses official Linux/amd64 images, immutable image/manifest IDs,
an existing compatible pytest installation (or the pinned pytest framework
layer when needed), and no project compilation or
issue-specific dependency repairs. Pull/build limits are 240/180 seconds.
Sphinx images receive a small offline layer restoring the exact public base
commit because their official installation modifies tracked test configuration.
This preserves dependencies and the original image provenance; all strict source
and reference checks still apply.
Source and reference execution remain bounded. A candidate needs all of:

- Exact clean buggy source and a passing import/environment smoke test.
- A supported Python production fix of at most 20,000 UTF-8 bytes.
- Fixed-checkout import probes for every patched module.
- Official reference tests failing buggy code and passing fixed code, without
  collection errors or skips.
- Bounded source retrieval producing the same context for both approaches.

Official environments older than Python 3.7 are skipped because the execution
adapter requires modern subprocess support. Their Python environments are not
upgraded or rebuilt merely to admit an issue.

Native-library adapters may link bounded, byte-verified compiled runtime
artifacts from the same pinned, read-only base image into a disposable fixed
checkout. They reuse the small generated version file when absent from the
archive. Matplotlib's same-directory SVG aliases are materialized as regular
files after validation; archive links are never created.
They do not rebuild C/C++ code. If required artifacts or dependencies are
missing, the case is skipped and the reason is retained. Temporary registry
authentication, Docker-engine failures and low disk reserves stop preparation
rather than being mislabeled as failures of the model or benchmark issue.

All retained SymPy reference evidence and contexts are hash-bound to the previous
prepared cohort. Context uses at most three 1,800-byte buggy-only snippets per
issue. Once a hundred eligible cases are found, the exact list, images, contexts,
prompts, schemas, and code are frozen before any generation. All generation
must finish and pass paid-receipt/raw-response audit before generated targets
are evaluated on the official fixes.

## Budget boundary

The experiment keeps the existing model and per-arm limits: four total calls
including reviews, 60,000 input tokens, 16,000 output tokens, and $0.05 per run.
Thus 100 issues Ãƒâ€” two arms has a **planned maximum of $10 / 800 calls**.

The currently authorized final allowance is still **$5**. Preparation makes
zero model calls and does not increase that allowance. The new paid-launch
command refuses its default $5 ceiling. A later explicitly authorized $10
ceiling and provider-limit confirmation are required before launching this
unchanged-budget 100-issue design. No earlier development or final ledger is
reset, combined, or reused.

## Tools and artifacts

```powershell
$env:PYTHONPATH='src'
python scripts/prepare_final_lite100.py --provision
python scripts/run_final_lite100.py freeze
python scripts/run_final_lite100.py preview
```

Artifacts are under `runs/final-evaluation/lite_mixed_100`. Preview distinguishes
prepared environments/inputs from authorization for paid generation. The older
fifty-issue snapshot remains preserved as preparation evidence; the expanded
cohort uses its own declaration, frozen inputs, code archive, and ledger.

This remains the main joint-revision paired workflow versus the iterative
single-target baseline. It is a selected-repository standalone-test study on
SWT-Bench Lite, not an official whole-benchmark leaderboard score. Independent
semantic quality review is separate from mechanical fail/pass scoring.

Both arms share repository/API guidance and Python 3.7-compatible test syntax.
CLI/INI/JUnit instructions are conditional on issue relevance. The expanded
runner removes one contradictory legacy paired-revision sentence requiring a
child process for every issue; V37's documented direct-API option remains valid.
Archived prompts stay unchanged. Final results also include repository-level
counts and matched comparisons, retaining unsuccessful issues in denominators.


## Revision-limited follow-up

**Completed and audited:** baseline 59/100, paired 50/100. All 200 generation and
evaluation records and 684 raw API responses verify; estimated follow-up cost
$1.35371580 and combined final-study cost $2.35658285, no pending charge. Neither
arm has a budget-related stop. Eight successful paired runs and two successful
baseline runs used more than four calls. The original 2,419 files are unchanged.
See the follow-up `summary.json` and `postrun-verification.json`. Independent
semantic quality review remains pending. This was a fresh-generation post-hoc
follow-up; the improvement over the original run is not solely attributable to
budget. The following details document its frozen preparation and policy.


A separate frozen configuration now allows **the initial candidate plus up to
three candidate revisions per arm**. Reviews and their single bounded format
repair do not consume candidate revision attempts. No independent aggregate
per-issue call, dollar or token budget stops this engine. Per-request model
context/output bounds, strict acceptance and terminal infrastructure/transport
handling remain. Early acceptance can end an arm before four candidates.

The original `lite_mixed_100` directory, four-call runner and 65/100 versus
36/100 results are unchanged; verification authenticates all 2,419 original
files. The follow-up reuses all hundred issues, exact source contexts, images,
model and quality/contrast rules, with fresh generation for both arms. It is
explicitly a **post-hoc follow-up on the same cohort**, not a new unseen holdout
or selective continuation of paired failures. Actual costs/calls may differ
between arms; the matched allowance is now candidate-generation attempts.

New code: `scripts/run_revision_limited_lite100.py`,
`scripts/revision_limited_workflow.py`, `scripts/revision_study_ledger.py`.
The isolated fork preserves original source hashes and saved-run audits. Shared
semantic and feedback helpers are tested for AST equality with the original.
The study journal extends structural capacity while inheriting the original
money, locking, settlement and uncertain-charge guards.

The serialized `limits` field is a **derived accounting envelope**, not an
independent per-issue spending policy. Four candidates, each with one generation,
one review and at most one review-format repair, imply at most twelve API calls.
Accumulated per-issue dollars/tokens do not stop the loop at that field. Bounded
review-format repair and terminal response/transport errors still apply.

The **$10 combined final-testing ceiling** remains. Original estimated spending
was $1.00286705, leaving a conservative **$8.99 global follow-up ceiling**.
Before each arm, the controller checks whether the remaining overall allowance
can cover its complete mathematical maximum, stopping between arms if not.
There is no automatic funding increase or silent paid-request retry.
The all-requests-at-maximum-token upper bound is $47.52 for 200 arms; this is
not an expected charge or authorized spending. The global $8.99 safeguard may
stop before all 200 arms complete. Incomplete generation cannot produce a
complete hundred-issue summary.

The follow-up has 102 archived implementation/schema files and all 100 pinned
images local. Full regression suite: 779 passed. Focused revision checks: 13
passed, including a supplementary durable mock API archive/replay integration
check for both arms. Tests cover four generations/eight calls, twelve-call
review repair, fourth-candidate acceptance, tamper rejection and retained global
spending/uncertain-charge protections. No paid follow-up calls were sent during preparation.

Use the new command from the project directory for generation, audit and fixed
evaluation sequentially:

```powershell
python scripts/run_revision_limited_lite100.py preview
python scripts/run_revision_limited_lite100.py run --provider-limit-confirmed
```

The old `run_final_lite100.py` intentionally retains the four-call protocol.
Separate follow-up outputs are under
`runs/final-evaluation/lite_mixed_100_revision_limited`: frozen inputs,
setup-verification.json, request/response archives, per-arm generation/results,
target exports and summary.json. The all-generation barrier remains mandatory.
