# Implementation and environment repair profile

Status: development diagnostic, 2026-11-29. No paid calls or new experiment scores.

The original frozen workflow stays in `src/differential_feedback`. This opt-in
overlay replaces `candidate`, `joint_revision`, `container_executor`,
`alignment_review`, `runtime_diagnosis`, and `sympy_reference`;
all other package modules resolve from the original source directory. It runs
in a separate Python process, without global monkey patches. Do not start an
old study runner with this overlay: a future scored study must explicitly freeze
the overlay, base-source hashes, prompts, stopping rules, and repaired image IDs.
The old studies remain byte-identical and use their original package and images.

## Repairs

- Count an exact, non-overlapping common prefix/suffix when assessing source
  similarity. This prevents popular-character matching heuristics from rejecting
  tiny literal edits. It retains the existing threshold, independent structural
  contrast/oracle checks, source bounds, and heuristic fallback for scattered
  changes. It avoids an unrestricted quadratic comparison without autojunk.
- Reject outer test parametrization during static validation. The standalone
  runner requires one collected case; the feedback asks for one supported input.
  This is a bounded syntactic check, not complete detection of all dynamic pytest
  collection behavior or fixture-generated parameter sets.
- Supply the concrete construction failure in the next revision request, alongside
  the existing source-bound menu. Invalid selectors and changed expectations
  remain rejections. No gold fix or fixed execution enters generation feedback.
- Preserve the bounded parser/validation exception for invalid container reports.
  Multi-case XML still fails closed rather than becoming a successful test.
- Constrain V37 review citation fields to IDs from the current evidence catalog.
  Unknown IDs cannot satisfy the requested output schema. Nonempty evidence,
  exact local resolution, semantic acceptance and control validity are still
  checked; this does not guarantee a correct review or prevent every format error.
- Include the observed missing module/symbol in revision guidance for a
  phase-verified collection/setup error. Do not classify an unknown container
  error as repairable merely because its text mentions an import.
- Reject fixture parameter sets and module-level parametrize calls as well as
  decorators, while leaving embedded child-program strings uninterpreted.
- Configure the exact `/testbed` Git ownership exception in the disposable
  reference container's writable HOME. Git 2.34.1 rejects the former command-line
  exception in some official images. All original source-content, patch and
  reference fail/pass checks remain in force; no wildcard or host Git setting is
  changed. This matches the generated-test runner's existing ownership handling.

## Offline verification

From the repository root in PowerShell:

```powershell
$env:PYTHONPATH='development/implementation_repairs/src;src;tests'
python -m unittest discover -s development/implementation_repairs/tests -v
python -m unittest discover -s tests
Remove-Item Env:PYTHONPATH
```

The original and development profiles each passed the 789-test existing suite;
the updated development profile again passed all 789 tests, plus thirteen focused
checks (including intake/selection checks). The initial failed
suite log is retained: it exposed the original-source binding requirement and
motivated isolating this profile rather than editing the frozen implementation.

`manifest.json` binds the base implementation and overlay. It is development
provenance, not a new study's execution authorization or completed trial record.

## Archived-candidate diagnostic

The diagnostic replays 13 previously rejected paired candidates across five
issues from the latest revision-limited study. All 13 now pass construction.
Using the first recorded candidate per issue, without choosing a best result:

| Issue | Buggy target | Buggy control | Fixed target |
|---|---|---|---|
| scikit-learn-25638 | fail | pass | pass |
| sympy-13043 | pass | pass | fail |
| sympy-15678 | fail | pass | fail |
| sympy-16106 | pass | pass | pass |
| sympy-18532 | collection error | collection error | collection error |

This recovers one mechanical fail/pass/pass example. No semantic review was
performed; no full-workflow success is awarded and no old score is revised.
Four examples retain substantive target or import problems. The diagnostic's
fixed runs are post-hoc analysis and must never become revision feedback.

Results: `runs/analysis/implementation-repair-replay-results.json`.
To repeat explicitly without API calls:

```powershell
python scripts/diagnose_implementation_repairs.py --execute
```

## Separate environment repairs

`scripts/repair_optional_environments.py` builds new images using archived,
hashed dependency wheels; image installation itself has no network. It never
modifies the original images, cohorts, results or environment reports.

- sympy-16792: NumPy 1.26.4, CPython 3.9 Linux wheel.
- sympy-21612: ANTLR Python runtime 4.7.2.

Both new images passed buggy/fixed dependency smoke tests, source-binding checks,
and official reference fail/pass qualification. Receipts, exact qualification
script bytes, Dockerfiles, wheel hashes and build logs are in
`runs/environment-repairs/optional-dependencies-v1/`.

Before a scored rerun, assign the same repaired image to both arms, freeze new
inputs, and apply a declared environment policy consistently across the cohort.
These two validated repairs do not certify every optional dependency or every
generated import. No new paid benchmark has started.

## Fresh development batch preparation

`scripts/prepare_fresh_swt_pool.py` pins the official published SWT prompt dataset
at revision `302753f21fcdaec820f91a7846db7019a9721117` and canonical SWE-bench
metadata at `e48e2bd1e9fecd5bbd641e9414ac59da9f2e69f6`.
The pinned SWT snapshot has 1,978 test rows, not the 2,294 rows in the canonical
SWE dataset. SWT membership, repository and base commit must match canonical
rows. Canonical production/reference patches are used because the SWT prompt
dataset swaps those fields. BM25 prompt text and hints are never imported as
generation context.

All 281 locally catalogued issue IDs are excluded, covering the 113 used cases
and the unused cases already inspected locally. Existing production-patch
adapter bounds leave 865 fresh candidates in the same nine repositories.
Selection uses seed 20261129 and no generated outcomes or control applicability.

The user requested 20 development issues. Hamilton allocation of the previous
100-issue repository distribution requests 12 SymPy, two Sphinx, two Matplotlib,
one xarray, one scikit-learn, one Seaborn and one pytest issue. Flask/Requests
receive zero under proportional rounding for this small batch; no new library
or task type is introduced. Candidates remain subject to environment qualification.

`scripts/qualify_fresh_swt_pool.py` freezes preparation source and qualifies the
first eligible issue in each declared repository queue, using the existing
bounded image, buggy/fixed reference, source-binding and context gates. It writes
only under `runs/benchmark-intake/fresh_swt_20261129/`, never the old studies.
The default is a no-provisioning preview:

```powershell
python scripts/qualify_fresh_swt_pool.py
python scripts/qualify_fresh_swt_pool.py --provision
```

The first setup attempt is preserved under `development20/`: it was stopped
after diagnosing the Git compatibility failure. Uniform qualification restarted
under `development20_v2/` with the repaired reference checker. A direct Seaborn
2996 diagnostic now verifies both official references (two buggy failures and two
fixed passes); old setup failures are not erased.

Read `development20_v2/readiness.json` in that intake directory for the observed
qualified count and exclusions. A declared queue is not a qualified batch, and
environment readiness does not authorize or start model evaluation. This cohort
is for development, not a final held-out set after it informs further tuning.
`python scripts/audit_fresh_swt_batch.py` independently checks current qualified
records, metadata/source/context hashes, unused IDs, and repository allocation
without Docker or model calls. It reports readiness false until all 20 qualify.

Preparation hit the existing 15 GB host-disk pull reserve at 16 qualified cases.
Only the eleven fresh Python-3.6 image caches that failed qualification were
removed: exact image IDs/tags were checked against 192 protected experiment
image IDs, and qualified cases were excluded. No force removal or broad prune
was used. Plans/results are retained in the new intake directory. Docker's
pinned official `desktop-reclaim-space` utility trimmed already-freed blocks;
Windows reclaimed the space after a delay, allowing normal preparation to resume
without changing the pull reserve. No original study image was selected.

One case, SymPy-17809, additionally qualified through a small offline source
checkout layer built by `scripts/finish_fresh_cached_sympy.py`. Its donor has
the same SymPy version and `environment_setup_commit`; the target's exact base
commit, buggy/fixed references and source bindings were rechecked. The donor
image remains immutable, and the derived image uses a project tag, not an
official tag. The Dockerfile, exact producer script and provenance hashes are
archived and checked by the readiness audit. A subsequent cached-source attempt
stopped because its donor lacked the requested commit; that failed build is
preserved, and the regular preparer resumed after host space returned. Cached
source reuse is a bounded fallback, not a guarantee that every donor has all Git
objects or that an arbitrary version can share an environment.
