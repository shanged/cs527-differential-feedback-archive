# Explicit execution measurements and uncertain quality judgments

Implemented 2026-11-18, America/Indianapolis. These are offline analysis/review
changes. They do not change the generation protocol, frozen primary outcomes,
historical binary judgments or the v9 generation-input archive.

## Execution denominators

The historical `IssueResult.executable` flag means that the stored last-executed
buggy target outcome is pass/fail. It can remain true when a later generated
candidate is rejected before execution. Retaining that field preserves old
result files and reports; it must not be described as final-candidate execution.

The separate execution audit distinguishes:

| Measurement | Numerator | Denominator |
|---|---|---|
| Executable targets per generation call | Targets observed passing/exit 0 or failing/exit 1 | All generation calls, including unusable/static-rejected responses |
| Executable targets per execution | Same observed executable targets | Actually executed buggy targets |
| Executable targets per parsed candidate | Same observed executable targets | Responses containing a parsed candidate object, including static rejections |
| Issues with any executable target | Issues with at least one observed executable target | All declared issues in that arm |
| Issues with executable last-generated target | Issues whose last generation was executed and executable | All declared issues in that arm |
| Executable pairs per generation call | Pairs where both members have consistent pass/fail exit evidence | Differential generation calls |

Every rate stores explicit numerator/denominator values. Empty denominators are
null, not zero. Review calls are counted separately and never inflate generation
or execution denominators. Errors, timeouts, skips and inconsistent exits are
not executable. Fixed runs are excluded. An executable pair need not have a
passing control and does not imply acceptance or semantic validity. Calls are
dependent observations and must not be treated as independent issue samples.

Each source-bound row also shows whether the last generation was executed,
whether it was executable, the last executed outcome, and the historical flag.
No-generation runs have no last candidate; their per-generation rates are null.

```powershell
python scripts/audit_study_execution.py config/studies/v9_development_smoke.json --write
```

JSON and Markdown outputs are content-addressed `execution-coverage-*.json/md`
under the study comparison directory. The command reuses full collection audits,
rechecks source/manifest hashes, rejects conflicting files and makes no API or
Docker calls. It does not overwrite primary summaries or mechanical reports.

A concrete retained v4 example: the differential historical executable flag is
3/3 issues, while executable last-generated targets are 2/3. The rejected final
candidate for pytest-5692 explains the difference. These are different measures,
not competing reconstructions of the same metric.

## Explicit quality uncertainty

Accepted-target alignment and differential control applicability now accept
three judgments. In JSONL, existing Yes/No remain true/false; an explicit Unclear
is the string `"unclear"`. Null remains reserved for no accepted target or no
baseline control. Blank or malformed answers are not converted to abstentions.
Every judgment still needs its source-bound packet and a specific rationale.

- Unclear is neither positive nor negative and is listed separately in summaries.
- Confirmed success counts require literal true. A nonempty string cannot count
  as approval. Reviewed export requires positive alignment, control applicability
  and the existing positive issue-viability judgment.
- An unresolved quality-adjusted pair is reported separately, not as a failure.
  Confirmed arm successes within unresolved pairs remain visible. A known negative
  criterion can resolve nonqualification even when another criterion is unclear.
- Mechanical fail-pass outcomes and denominators are unchanged. Reference
  uncertainty is not a reason to erase a run or regenerate a favorable result.
- Issue-level viability remains yes/no/unclear. An explicitly applicable control
  still requires viability yes; unclear does not override a contradictory answer.

Historical binary summary/report shapes are preserved. Extra uncertainty fields
and conclusive-pair reporting appear only when a review actually contains an
unclear target/control judgment. Reviewer identity and independence remain
self-declared; no software-generated labels substitute for your review.

## Worksheets and workflow

Prepare a separate uncertainty-aware worksheet without changing old packets:

```powershell
python scripts/prepare_study_review.py config/studies/v9_development_smoke.json --allow-unclear --write
```

The new file ends in `_review_uncertainty_template.md`; existing worksheets stay
unchanged. Its explicit three-way instructions supersede legacy yes/no wording
in the unchanged source-bound evidence packets. Fill targets first, then controls,
and retain a specific single-line reason for every answer. The ordinary importer
accepts Yes, No or Unclear and archives the original worksheet/provenance:

```powershell
python scripts/import_study_review.py config/studies/v9_development_smoke.json docs/v9_development_smoke_review_uncertainty_template.md --review-kind human --check
```

The blank template will fail validation until actually completed. Remove `--check`
only when importing real judgments to produce reviewed outputs. Unclear tests
are excluded from reviewed exports, with an explicit uncertainty decision.

Both additions are available through the offline completion command:

```powershell
python scripts/finish_study.py config/studies/v9_development_smoke.plan.json --execution-coverage --allow-unclear
```

Defaults preserve the original completion workflow. These flags create separate
outputs and require no API key, model request, container or paid testing.

## Validation and remaining work

432 offline tests pass, including 19 added regressions for stale final-candidate
flags, role separation, error/skip/timeout/exit handling, empty denominators,
unclear import/report/export paths, viability consistency, real collector
integration and idempotent completion. Test labels are synthetic and temporary.

Audits were prepared for all seven saved studies. Historical mechanical outputs
and the frozen v2 AI-reviewed summary/report reproduce unchanged. V9's frozen
generation inputs remain current. Separate blank uncertainty worksheets are
prepared for v4 and v9; no real review judgments were filled. Broader prospective
evaluation, independent quality/calibration review, control-review disagreement
analysis and final research reporting remain open.
