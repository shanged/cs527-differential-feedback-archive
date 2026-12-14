# Fresh SWT-Bench development batch

Environment preparation completed and audited on 2026-11-29. All 20 pinned
Linux images are available. No model generation or paid evaluation has started.

Generation preparation has subsequently been frozen; use
[the manual run instructions](FRESH_SWT20_RUN.md) for the launcher and budget.

The compact cohort manifest is
`config/cohorts/fresh_swt_development20.selection.json`. Readiness, reference
evidence, source contexts, image recipes, archives and the independent audit are
under `runs/benchmark-intake/fresh_swt_20261129/development20_v2/`.

| Repository | Issues |
|---|---:|
| SymPy | 12 |
| Sphinx | 2 |
| Matplotlib | 2 |
| xarray | 1 |
| scikit-learn | 1 |
| Seaborn | 1 |
| pytest | 1 |
| Total | 20 |

This is proportional rounding of the preceding 100-issue repository mix, not
new repository support. Flask/Requests round to zero for this small batch.
Scikit-learn is version 1.3, matching all four preceding scikit-learn issues.
Individual issue difficulty is not guaranteed to match earlier cases.

## Selection and source integrity

- Seed 20261129; first setup-qualified issue in each declared repository queue.
- All 281 locally catalogued issues excluded, including the 113 previously used
  cases. No candidate success scores or control applicability guide selection.
- Membership comes from the official SWT prompt dataset at revision
  `302753f21fcdaec820f91a7846db7019a9721117` (1,978 test rows in this pinned
  snapshot). Canonical SWE-bench metadata is pinned at
  `e48e2bd1e9fecd5bbd641e9414ac59da9f2e69f6` (2,294 test rows).
- Repository and base commit must agree across sources. Canonical production
  and test patches are used: the SWT prompt dataset swaps these fields.
  Retrieved prompt text and hints are excluded from generation metadata.
- Existing repository and production-patch bounds leave 865 fresh candidates
  in the previous nine repositories. Twelve setup exclusions were encountered
  while filling the small batch: eleven unsupported legacy scikit-learn Python
  environments and one SymPy reference-applicability failure.

Every selected issue passed buggy/fixed import smoke tests, source binding,
official reference fail/pass qualification without skips or collection errors,
and bounded source-context retrieval. Hashes and the exact preparation source
are retained. Nineteen use the standard per-issue image setup; SymPy-17809 uses
an explicitly recorded cached dependency environment with identical version
and setup commit, reset to the exact new source and fully requalified.

## Implementation repairs available for the development run

The opt-in `development/implementation_repairs` profile preserves the original
workflow and completed studies. In addition to the first minimal-edit fix:

- Review citation IDs are restricted to their current evidence catalogs.
  All 13 invalid-review events in the latest three-revision study contained an
  out-of-catalog ID; the new schema disallows those outputs. Semantic judgment
  and evidence requirements are unchanged; this is not an improved-score claim.
- Phase-verified import errors name the observed missing module/symbol in repair
  feedback; unknown container errors remain terminal.
- Outer fixture/module parametrization is caught before the single-case runner.
- Git 2.34.1 reference-check ownership compatibility is corrected using the same
  exact-checkout global exception as the execution runner. A previously blocked
  Seaborn diagnostic now verifies two buggy failures and two fixed passes.

All 789 existing tests pass with the updated profile, plus 13 focused checks.
All 4,647 original experiment files and their original implementation hashes
were rechecked unchanged. No old success count was rewritten.

The first failed setup attempt, the disk-reserve stop at 16, and the failed
second cached-source build are preserved. Only eleven newly qualified-as-
unsupported image caches were removed by exact tag/ID, without force or broad
pruning, after checking protected/qualified images. Docker's pinned official
reclamation utility returned freed blocks to Windows after a delay; normal
preparation resumed under the unchanged 15 GB pull reserve.

## Next evaluation boundary

This is a development batch, not a final held-out evaluation after it informs
further tuning. The prepared run now freezes a new generation configuration
that includes the repaired profile, prompts, model, stopping policy and these
image IDs. Use identical issue/context/environment inputs for both arms, keep
gold fixes out of generation/review, and retain the all-generation-before-fixed-
evaluation barrier. Environment qualification is not generated-test success or
independent semantic quality review.

Read-only verification:

```powershell
python scripts/audit_fresh_swt_batch.py
```
