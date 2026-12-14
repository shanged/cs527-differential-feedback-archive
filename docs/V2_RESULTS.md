# Four-issue v2 live study: mechanical results

The eight first-run arms in `docs/V2_LIVE_RUN_PROTOCOL.md` were completed on
2026-11-10. The hash-bound manifest is `config/studies/v2_four_issue.json`;
the machine-collected result is `runs/comparison/v2_four_issue/summary.json`.
Both arms used the same buggy-source context for each issue. All eight targets
failed on the buggy revision, and seven passed after the official fix.

| Issue | Baseline buggy/fixed | Differential buggy/fixed | Baseline attempts | Differential attempts |
|---|---|---|---:|---:|
| pytest-7432 | fail / fail | fail / pass | 1 | 3 |
| pytest-7373 | fail / pass | fail / pass | 1 | 1 |
| pytest-7168 | fail / pass | fail / pass | 3 | 1 |
| pytest-5221 | fail / pass | fail / pass | 1 | 4 |

The baseline had **3/4** mechanical fail-pass successes; differential had
**4/4**. The paired table has three shared successes and one differential-only
success. The pytest-7432 baseline was accepted on the buggy revision, but its
frozen test expected line 3; the fixed output reports line 2. This is a false
acceptance for the mechanical metric, preserved in the first-run denominator.

The baseline used six model calls, 17,897 input and 4,666 output tokens, with
a local usage-estimated cost of **$0.01007345**. Differential used nine calls,
24,620 input and 10,385 output tokens, with a local estimate of **$0.018617**.
These estimates use the configured model rates; provider billing is
authoritative. The project ledger has no pending request after this study.

These are four selected, previously studied pytest issues and one model run
per arm. The observed 3/4 versus 4/4 difference is descriptive, not evidence
of a general improvement or superiority over prior systems. In particular,
mechanical fail-pass cannot establish that a generated assertion represents
the reported issue or that a passing control preserves the same oracle. Eight
target and four control packets were reviewed by a separate-context Codex AI
reviewer. The completed worksheet is `docs/V2_QUALITY_REVIEW_HANDOFF.md`, and
the preserved two-stage responses are in `docs/V2_QUALITY_REVIEW_RESPONSES.md`.

## Separate-context AI quality review

The user reports that the reviewer had no prior chat context, received the
eight target packets first, and recorded those judgments before seeing the
four control packets. The saved responses support the staged account, but the
complete external chat transcript and exact model snapshot are unavailable for
independent verification. The reviewer identified itself as GPT-6 (Codex), so
this is a separate-context **AI** assessment, not a human review or evidence
from a different model family.

The reviewer marked all eight targets issue-aligned. It judged controls for
pytest-7432, pytest-7373, and pytest-7168 applicable, but judged the
pytest-5221 control inapplicable. That control changes fixture scope from
session to function while its assertion changes meaning with the source: it
passes by checking the absence of a session-scope label rather than checking
that the declared function scope is displayed.

| Criterion | Baseline | Differential |
|---|---:|---:|
| Mechanical buggy-fail/fixed-pass | 3/4 | 4/4 |
| Issue-aligned buggy-fail/fixed-pass (AI review) | 3/4 | 4/4 |
| Issue-aligned and applicable-control buggy-fail/fixed-pass (AI review) | n/a | 3/4 |

Under the applicable-control criterion, the paired outcomes are: both succeed
on two issues, baseline only on pytest-5221, differential only on pytest-7432,
and neither on zero. The reviewed counts are descriptive and do not establish
a general advantage. The mechanical summary remains unchanged. A separate
human review can be added later without replacing this AI assessment.

The completed AI worksheet was validated with
`python scripts/record_v2_quality_review.py --review-kind ai --check` and
imported into `runs/comparison/v2_four_issue/ai_quality_review.jsonl`. The
source-bound reviewed summary is `review-e593f772d3074759.json`, with a
separate Markdown report `report-review-e593f772d3074759.md`. The mechanical
summary stays unchanged.

The offline report renderer writes the current audited mechanical report with
`python scripts/render_study_report.py config/studies/v2_four_issue.json --write`.
To reproduce the AI-reviewed report, add
`--reviews runs/comparison/v2_four_issue/ai_quality_review.jsonl --write`.
The renderer checks the saved mechanical summary against the source-bound
collector before writing.

The final-target export step is also offline:

```powershell
python scripts/export_study_targets.py config/studies/v2_four_issue.json --write
```

It writes the four mechanically successful differential targets as exact
standalone Python files under `runs/comparison/v2_four_issue/exports-mechanical/`,
with source hashes and fixed-check provenance. These exports are labeled
`mechanical_only_review_pending`. Passing the AI review JSONL with `--reviews`
and `--review-kind ai` created the explicitly labeled
`exports-ai-review-e593f772d3074759/` directory containing the three targets
whose controls this AI reviewer judged applicable. A future human review would
produce another separate set rather than overwriting these files.

## Post-study structural audit

The offline `audit-run` screen now flags a source-dependent oracle: an outer
assertion reads a generated test file whose literal content differs between
target and control. Applied to the four frozen differential candidates, this
flag appears only for pytest-5221, matching the AI review's concern. It is a
review flag, not proof of inapplicability and not a retroactive change to the
v2 generation protocol or mechanical outcome. A separate blank
`docs/V2_HUMAN_REVIEW_TEMPLATE.md` is available for later human judgments
without showing the completed AI answers.
