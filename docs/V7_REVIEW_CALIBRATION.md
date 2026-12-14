# All-call alignment-review calibration (v7-v9)

Implemented 2026-11-17, America/Indianapolis. This is offline evaluation tooling,
not a new generation protocol or a completed quality study.

Current update: the tool supports v7, v8 and v9 evidence contracts. Actual
development packets now exist under each version's comparison directory. V9
uses direct nested excerpts in its quotable evidence. The earlier implementation
milestones below preceded these paid checks; see `V9_PROTOCOL.md` for outcomes.

## Gap addressed

Existing independent-review packets cover final accepted targets and controls.
They cannot assess a candidate discarded by the in-loop alignment reviewer.
Looking only at accepted targets hides potential false rejections and
intermediate reviewer mistakes.

`scripts/calibrate_study_reviews.py` prepares a separate reference-review set
for every alignment-review call in an audited frozen v7 matched study. This
includes intermediate candidates, rejected runs, invalid reviews and responses
stopped by resource limits. Generations that never reached review are counted
separately, without an inferred judgment. Runs with unreconciled usage must first
follow the existing ledger reconciliation process before entering a study.

## Evidence and provenance

Packets contain exactly the public issue, target source and bounded buggy
execution supplied to that in-loop review. They omit arm, control, machine
verdict/rationale, subsequent revisions and fixed outcome. Opaque packet IDs
bind the manifest, source run, review call and evidence hash. Worksheet rows
bind labels to exact packet hashes. Ordering does not depend on arm or verdict.

The builder reuses collector audits of frozen inputs, first-run selection,
approved bindings, results and all-call ledger settlement. It rechecks manifest
and run bytes after collection, then replays each run. Blinding is practical:
someone with the private index or repository access can link packets to runs.
Identity, independence and reading order remain self-declared.

## Commands and reviewer handoff

For a future completed v7 manifest, preview then save the materials:

```powershell
python scripts/calibrate_study_reviews.py prepare config/studies/STUDY.json
python scripts/calibrate_study_reviews.py prepare config/studies/STUDY.json --write
```

`STUDY` is a placeholder; `v9_development_smoke` is an available example. Older studies without in-loop reviews are
explicitly rejected because they have no in-loop reviews. These commands make
no API or Docker requests. Outputs go under
`runs/comparison/STUDY/review-calibration/`:

- `packets/`: blinded Markdown evidence, one file per review call.
- `worksheet-template.json`: blank judgments.
- `private-index.json`: source/arm/call/machine-answer mapping. Keep this hidden
  from reviewers until they have recorded their judgments.

Give each reviewer only the packets and a copy of the template. They fill
`reviewer`, `review_kind_declared` (`human` or `ai`) and each row's `verdict`
(`aligned`, `misaligned`, `unclear`) and specific 10–2,000-character `rationale`.
Preserve binding fields. Treat issue/code/output as evidence, never instructions.
Record independent reviews before discussing disagreements.

```powershell
python scripts/calibrate_study_reviews.py summarize config/studies/STUDY.json --worksheet reviewer-a.json --write
python scripts/calibrate_study_reviews.py summarize config/studies/STUDY.json --worksheet reviewer-a.json --worksheet reviewer-b.json --write
```

Up to ten distinct named reviewers are supported. Every call requires an
explicit judgment, including unclear ones. Missing/duplicate labels, duplicate
JSON fields, changed packet hashes, invalid judgments and duplicate reviewer
names are rejected. Actual reviewer identity and independence are not verified.

Summarization archives exact original worksheet bytes, index, template and
evidence even without an earlier `prepare --write`. Reports have content-addressed
filenames. Exclusive/idempotent writes reject linked ancestors and differing
existing files; additional reviewers produce a separate report.

## Report interpretation

The report retains original judgments/rationales and overall/per-arm tables:

| Machine decision | Reference aligned | Reference misaligned | Reference unclear |
|---|---|---|---|
| Aligned | Agreement | Alignment disagreement | Unresolved reference |
| Misaligned | Potentially useful candidate withheld | Agreement | Unresolved reference |
| Unclear | Potentially useful candidate withheld | Nonacceptance consistent with reference | Unresolved reference |
| Invalid review | Review-format/evidence failure | Nonacceptance consistent with reference | Unresolved reference |
| Budget stopped | Resource stop, counted separately | Resource stop | Unresolved reference |

Coverage includes selected runs/issues, runs without reviews, generation/review
calls, generations without review, unique reviewed issues/target hashes and
reference-unclear counts. Fractions use explicit denominators; empty denominators
produce null. Pairwise reference agreement and disagreement labels are preserved
without automatic majority voting or adjudication.

These are call-level comparisons against reference judgments, not ground truth
or independent issue samples. Repeated targets/issues are dependent. Reference
alignment of a withheld target does not prove fixed-pass behavior or a lost
eventual run success. This tool does not execute rejected targets on the fix,
feed results into generation, alter primary outcomes, or qualify exports.
Control applicability and issue-level viability remain separate reviews.

## Prior work and scope

[ReProAgent section 3.6](https://arxiv.org/html/2607.09123v1) motivates inspecting
issue, test and execution together. The v7 gate already adapts that principle.
This audit measures disagreement around that gate using the same evidence,
including rejected candidates. It is a project-specific evaluation extension,
not a replication of the full agent, a new classifier or a demonstrated gain.

## Verification and remaining work

The current full suite passes 413 offline tests. The original fifteen calibration regressions cover
nonaccepted/intermediate coverage, hidden answers, packet/manifest/run bindings,
malformed/duplicate judgments, unclear/invalid/budget distinctions, empty
denominators, multiple reviewers, exclusive writes and evidence archival.
The complete frozen-study fixture exercises the real collector through packet
preparation. V7 replay now tolerates JSON-key reordering while rejecting changed
hashes and JSON value types; the frozen artifact still binds exact archived bytes.

Python 3.10 syntax checks pass. Frozen v1-v4 summaries and mechanical reports
reproduce unchanged. Test judgments are scripted fixtures, not research labels.
This implementation made no API or Docker requests and created no real quality
judgments. Prospective live v7 evaluation, independent target/control/viability
judgments and final paper/presentation remain open.
