# Final workflow status (2026-11-10)

> Historical checkpoint. The current proposal/functionality review and remaining-priority table are in [IMPLEMENTATION_PROPOSAL_REVIEW_2026_11_23.md](IMPLEMENTATION_PROPOSAL_REVIEW_2026_11_23.md); latest tested fixes/results are in [V28_INI_AND_REPAIR_BUDGET.md](V28_INI_AND_REPAIR_BUDGET.md). Older results below are preserved as dated evidence.

The frozen two-issue pilot is complete and must remain reproducible as v1.
The steps below define a separately versioned improvement track. Current
post-pilot code includes offline `audit-run`, v2 structural preflight, and
bounded buggy-source retrieval in `run-one-v2` and `baseline-one-v2`;
both commands have now completed the declared four-issue v2 study.

| Stage | Current state | Completion check |
|---|---|---|
| Candidate audit | `audit-run` flags a statically visible nested pytest file with no collectable test function, changed target/control oracle structure, obvious top-level always-fail assertions, and now a source-dependent oracle whose generated file changes between target and control. The last is post-study review evidence only; it flagged pytest-5221 in the frozen v2 sample. | Preserve frozen v2 decisions. Consider this warning as a preflight rule only in a separately versioned future study after assessing false positives. |
| Execution evidence | V2 preserves a bounded outer pytest output tail and up to eight nested pytest outcomes from `subprocess.run`, direct `subprocess.Popen`, or simple shell-command strings. It now records pytest's reported collection count when explicit in captured output. The zero-collection decision still requires related outer failure text. No-API pinned-image probes verified direct `Popen` and simple `shell=True` commands; v1 is unchanged. | Quiet or uncaptured output may omit counts; complex shell commands and other launch APIs remain untraced. A completed nested run still does not prove semantic issue relevance. |
| Versioned revision feedback | V2 sends static findings and a bounded runtime diagnosis with a specific action for nested zero collection. V1 still sends prior source, both outcomes, exit codes, error tails, and a generic action. Offline tests cover both arms, four-call exhaustion, and v1 behavior. | Add reliable setup, oracle, and trigger diagnoses; prove issue relevance with separate review. Partially done. |
| Issue alignment and control validity | The separate-context Codex AI review judged all eight targets aligned but the pytest-5221 differential control inapplicable. The completed worksheet, two-stage responses, and source-bound AI JSONL are retained separately from mechanical results. A separate blank human worksheet uses the same frozen packets without revealing AI answers. | Obtain a human review if required; do not present the AI judgment as human or as model-family diversity. |
| Relevant source context | V1 uses public issue fields only. V2 retrieves up to two buggy source files and one existing test from the exact pinned base commit, and all eight live arms used matched snippets across configurations. | Evaluate retrieval relevance on unseen issues and measure whether it changes outcomes/cost; the four selected live issues cannot isolate retrieval's effect. |
| Post-generation finalization | All eight accepted v2 runs were finalized on the fixed revision. Seven targets passed; the pytest-7432 baseline target failed on both revisions. | Preserve these first-run artifacts and include the false acceptance in reporting. |
| Broader evaluation | The declared four-issue v2 plan has eight live arms, a hash-bound first-run manifest, matched source-context checks, and collected mechanical and AI-reviewed summaries. Baseline was 3/4 and differential 4/4 mechanically; the AI review found only 3/4 applicable differential pairs. | Interpret the matched gains and losses in the final paper. Generalization needs a separate unseen-issue study. |
| Multi-issue execution | `scripts/run_study.py` previews a declared issue set and, in explicit live mode, processes both arms for every issue sequentially, resumes saved first runs, finalizes each arm, and writes mechanical outputs. The plan schema accepts up to 100 approved issue IDs; the local ledger caps the project at 60 calls and $1. Three previously unused pytest SWT-Bench Lite issues are registered for a v4 held-out study. | Run the declared v4 study only after the provider limit and full preflight are confirmed. Independent quality review and final interpretation remain separate. |
| Multi-issue review | `scripts/prepare_study_review.py` creates blinded target-first packets and a blank worksheet from an audited manifest. `scripts/import_study_review.py` imports accepted-arm judgments, assigns nulls to rejected arms, and writes separate reviewed outputs. | The frozen v2 AI review is not a human judgment. Obtain an independent human review if the final paper needs stronger control-applicability evidence. |
| Study report | `scripts/render_study_report.py` regenerates mechanical and separately AI-reviewed Markdown reports from fresh manifest audits, including issue-level quality judgments and paired counts. | Add a future human review separately if required and discuss issue-specific failure mechanisms in the final paper. |
| Final target output | `scripts/export_study_targets.py` extracted four mechanically successful frozen differential targets and, separately, three passing this AI review's control-applicability criterion. Exact file bytes match fixed-target hashes. | Keep AI-reviewed exports labeled as such; a human review may change the qualified set. |

The current pilot's 2/2 differential and 1/2 baseline mechanical outcomes are
exploratory. The pytest-5221 differential control changes its assertion in
addition to fixture scope, so its pair quality remains disputed. Report both
the raw benchmark result and the quality review separately. Do not reuse the
v1 pilot outcomes as if they were generated by a strengthened v2 workflow.

## Prospective v3 extension (2026-11-12)

The advisory source-dependent-oracle warning is now an opt-in v3 pair
preflight rejection, with matching prompts, saved-run audit, versioned
filenames, multi-issue planning, batch execution, collection, and review
support. V2 remains frozen. A one-issue v3 method-development probe revealed
a different changed-oracle pattern. V4 blocks that pattern; three previously
unused pytest issues are declared and locally onboarded for a held-out batch.
See `docs/V3_ORACLE_PROBE_RESULTS.md` and `docs/V4_HOLDOUT_PROTOCOL.md`.

## GitHub URL intake and issue onboarding (2026-11-12)

The input stage now accepts any well-formed public GitHub issue URL plus an
exact buggy commit and freezes a bounded public issue snapshot. Existing
approved pytest issue URLs resolve directly to their ID in the live CLI.
The pytest SWT-Bench onboarding command can add a new approved binding only
after pinned image/source smoke checks and an official patch hash check.
Other repositories remain intake-only until a repository-specific executor
and fixed-check method are reviewed. See `docs/GITHUB_ONBOARDING.md`.
