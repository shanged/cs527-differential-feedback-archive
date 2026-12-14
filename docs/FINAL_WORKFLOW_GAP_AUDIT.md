# Proposal-to-final-workflow audit

> Historical checkpoint. The current proposal/functionality review and remaining-priority table are in [IMPLEMENTATION_PROPOSAL_REVIEW_2026_11_23.md](IMPLEMENTATION_PROPOSAL_REVIEW_2026_11_23.md); latest tested fixes/results are in [V28_INI_AND_REPAIR_BUDGET.md](V28_INI_AND_REPAIR_BUDGET.md). Older results below are preserved as dated evidence.

## Implementation update (2026-11-18, measurement and uncertainty)

Closed two analysis/review functionality gaps. A separate source-bound audit now
distinguishes generation calls, parsed candidates, actually executed/executable
targets, executable pairs and executable last-generated targets, with explicit
denominators and null empty rates. The historical executable flag is preserved.
Target/control review now carries explicit Unclear judgments through import,
confirmed-only summaries, unresolved paired reporting and fail-closed reviewed
export. Separate worksheets avoid overwriting existing evidence or reviews.
Both features are available through opt-in offline completion flags.

432 tests pass. Seven saved studies and the historical v2 AI-reviewed outputs
reproduce unchanged; v9 frozen inputs remain current. No paid calls or containers
were used and no real judgments were filled. Independent review, broader
prospective evaluation and final research deliverables remain open. See
`MEASUREMENT_AND_UNCERTAINTY.md`.

## Implementation update (2026-11-17, live-tested v7-v9 fixes)

Fixed loss of paired execution observations after misaligned/unclear review.
Added bounded operation/shared-structure contrast checks and one literal trigger
delta, then V8 support for single literal list/tuple insertion/deletion after a
live V7 run exposed over-rejection of optional CLI flags. Live V8 revealed an
evidence-contract bug: a quoted diagnostic was present in nested captured output
but excluded from the outer-only quotable text. V9 binds those direct excerpts
into failure_text while preserving V7/V8 replay and exact quote checks.

All 413 offline tests pass. Three separately frozen one-issue development batches
used 15 paid calls, $0.02201540 in local usage estimates, and retained every first
result. V9 differential achieved buggy-fail/fixed-pass; its baseline remained
fail/fail. This is development-exposed mechanism evidence, not a held-out gain.
Independent target/control/viability review, broader prospective evaluation,
executable-rate definition and final research deliverables remain open. See
`V9_PROTOCOL.md` for the concrete case study and budget separation.

## Implementation update (2026-11-17, all-call review calibration)

Closed a measurement-tooling gap: final-accepted-only packets cannot expose
potential reviewer false rejections. The new offline v7 calibration path
prepares identical bounded issue/test/failure evidence for every review call,
including intermediate/rejected/invalid/budget-stopped cases. It binds and
archives independent worksheets, retains unclear judgments and multiple-reviewer
disagreements, and reports per-arm decision tables without changing primary
outcomes or qualifying exports. V7 request replay also now handles reordered
JSON keys without accepting changed JSON types or request hashes. The suite
passes 383 tests; archived v1-v4 outputs remain unchanged. See
`V7_REVIEW_CALIBRATION.md`. Real reviewer judgments, control validity and live
v7 effectiveness remain open; the tool is not itself evaluation evidence.

## Implementation update (2026-11-17, prospective v7)

Fixed the retrieval gate that excluded content-only matches in generic filenames.
V7 now uses bounded full-report lexical/BM25 ranking with explicit identifier
and definition hints, reading only exact buggy Git blobs. Both arms retain
matched context caps; v2-v6 retrieval and frozen outputs are preserved. Scheduler
and auditor review-slot checks now agree, both arms stop on skipped targets,
and source-context allowlists are checked before calls and during replay.
All 368 offline tests and the trusted Docker/scripted-review rehearsal passed.
See `V7_RETRIEVAL.md`. Retrieval coverage/effectiveness, semantic control validity
and independent review still require measurement; this is not a live v7 result.

## Implementation update (2026-11-16, v7)

V7 adds a generation-time target-only issue/test/failure AI review in both arms.
Acceptance requires an aligned verdict with locally validated exact evidence
quotes. Generation and review share four total calls; unresolved or unreviewed
candidates cannot be accepted. All-call accounting, request/evidence replay,
matched frozen settings, and separate independent review packets are wired
through. Costs and request latency are reported by role. See `V7_PROTOCOL.md`.

All 348 offline tests and the trusted Docker + scripted-review rehearsal passed;
Python 3.10 syntax checks passed. Frozen v1-v4 reports/summaries remain unchanged.
This closes the missing in-loop review implementation, not its empirical
validation: same-backbone AI judgments remain fallible, no live v7 result exists,
and independent v4 target/control/viability review is still pending.

## Implementation update (2026-11-16, v6)

V6 now screens supported conditional/aliased oracle weakening, exception/match
changes, input-field coincidence, and negative output checks without same-process
status preconditions. It also admits one narrowly verified literal actual-call
input change that v4/v5 rejected. Both arms keep v5 error repair and the same
call budget. The new rules are bounded static risk checks, not proof of semantic
alignment or control validity. See `V6_PROTOCOL.md`.

All 327 offline tests, new-module Python 3.10 syntax checks, and trusted v6
container precondition cases passed. Frozen v1-v4 reports/summaries reproduce
unchanged. V4 has a separately hash-bound retrospective oracle screen; its
independent quality judgments are still pending. V6 has no paid study result.

## Implementation update (2026-11-16)

V5 now repairs runner-observed candidate setup/collection errors in both arms,
with matching outer phase, JUnit and exit-code evidence. Unknown/infrastructure
errors and timeouts remain terminal. The four-call allowance is unchanged.
See `V5_PROTOCOL.md` for supported paths, prior-work attribution, validation,
and limits. All 289 offline tests and four trusted container phase fixtures
passed; archived v1-v4 summaries/reports reproduce unchanged. There is no live
v5 effectiveness result. The older v4 audit below remains historical evidence;
semantic control validation and independent v4 review remain open.

The frozen v4 first run is now complete. See `V4_LIVE_TEST_RESULTS.md` for
actual mechanical outcomes, cost, and observed control-quality concerns.
The table below was the pre-run gap inventory; its P0 held-out-result row is
now closed mechanically, while independent quality review remains open.

## Implementation update (2026-11-12)

- **Closed: v4 input provenance.** `config/studies/v4_holdout.inputs.json`
  freezes public issue reports, approved image/patch bindings, prompt and
  schema bytes, implementation hashes, and model settings. The plan binds its
  SHA-256. Preflight and each batch generation arm check current inputs; the
  collector checks the manifest and archive. This is not an evaluation result.
- **Closed in code, awaiting review: issue-level control viability.** The v4
  worksheet now asks Yes/No/Unclear for every issue, including rejected pairs.
  Import preserves a specific reason in source-bound JSONL, and the report
  shows the judgments and reasons. No v4 judgments exist yet.
- **Closed for future onboarding: fixed-patch smoke.** A pytest SWT issue is
  registered only after trusted buggy-image and official-patch fixed-container
  smoke tests pass. The three existing v4 issues passed manual fixed smoke.
- Before the paid batch, the full offline suite passed 238 tests. A no-API
  v4 preflight with Docker access confirmed all three pinned images and source
  contexts. A read-only onboarding smoke for 5227 passed both buggy and
  fixed-patch containers. The subsequent first v4 batch is documented above.

Initial audit reviewed 2026-11-12 (America/Chicago) against `../project_proposal.txt`, the
v4 declared plan, generation/execution/collection/review/reporting code, and
saved v1-v3 results. That initial inventory preceded the paid v4 evaluation;
the completed first-run results are documented in `V4_LIVE_TEST_RESULTS.md`.

## What works now

The approved pytest SWT-Bench Lite path reads a public benchmark issue report
and exact buggy commit, retrieves bounded buggy source/test snippets, and
generates a single-target baseline or target/control pair. Each attempt runs
in isolated pinned Docker containers, with up to four model calls per arm.
Accepted targets are frozen before an isolated official-patch fixed check.
The multi-issue collector binds first-run artifacts to a plan and produces
matched mechanical, review, report, and export outputs. V4 is separately
versioned from completed v1-v3 work. Three new issues (5227, 5495, 5692) have
passed buggy-image onboarding, fixed-patch smoke execution, and the full
no-API v4 study preflight. Before the paid run, preflight reported six missing
generation arms, 30 local call slots against a 24-call worst case, and no
pending request. Those six arms have now completed.

## Material gaps, in priority order

| Priority | Gap and evidence | Completion check |
|---|---|---|
| P0 | **Closed mechanically: the first frozen v4 outcome exists.** All six arms ran and finalized; baseline was 1/3 fail-pass and pair was 2/3. Independent quality review is pending. | Preserve the first-run denominator and obtain the source-bound target/control/viability review before a quality-adjusted claim. |
| P0 | **Target-fail/control-pass can still accept an irrelevant failure or invalid control.** `evaluator.py` accepts that outcome combination; `quality_policy.py` checks syntax and a few AST patterns, not semantic issue alignment. An offline probe with a conditional expected value (`'fixture [session scope]' if scope == 'session' else 'fixture'`) passed v4 validation with no findings even though the control's expectation weakens. | Maintain independent target-first issue/failure review and control-applicability review. Add bounded semantic checks only as a new protocol, with positive and false-positive tests. Do not treat static validation as proof. |
| P0 | **Control availability has no observed v4 judgments yet.** The issue-level worksheet, importer, and report now cover every issue, including rejected pairs; independent judgments remain pending. | Complete every v4 issue-level Yes/No/Unclear row and preserve its reason in the reviewed report. |
| P0 | **The final paper and presentation do not exist.** `study_report.py` renders a mechanical/reviewed study report, not the required final paper with methods, limitations, related work, interpretation, and conclusions. | Produce the course-required five-page final PDF and presentation after the held-out outcomes and quality judgments are frozen. |
| P1 | **The v4 set is held out from paid generation, not fully unseen to project development.** `docs/PILOT_SELECTION.md` already discusses 5227, 5495, and 5692; the original 5413 candidate was even probed and excluded earlier. The v4 plan records pre-generation replacement after a pinned-image mismatch. | Describe the set precisely as no-prior-paid-generation. For a stronger unseen claim, predeclare and run another set whose reports and oracle hypotheses were not examined during development. |
| P1 | **Closed: exact v4 generation inputs are frozen.** The plan binds a public-issue/prompt/schema/settings/implementation archive and the batch verifies current inputs before each generation arm. | Keep the archive unchanged for v4; any protocol change requires a new declaration before generation. |
| P1 | **Partly closed: retrieval coverage is now measured after the run.** The source-bound retrieval audit compares saved snippet paths and line spans with pinned official-patch file paths and old-side hunks. V4 retrieved 2/3 changed Python files, but snippets overlapped only 1/4 hunks; pytest-5495 missed `src/_pytest/assertion/util.py`, and pytest-5692 had no hunk overlap. This is a proxy, not a semantic relevance judgment. | Use the audit to explain retrieval limits. A future protocol may improve issue-only ranking, but must not tune or replace frozen v4 inputs using its gold fix. |
| P1 | **Working for selected pytest SWT issue input, with prospective gating required.** Batch onboarding now checks a list of linked issue URLs and buggy commits from pytest, discovers unique local pinned SWE-bench images or accepts full IDs, and reports per-issue source/image/buggy/fixed readiness before writing bindings. A future v4 source declaration binds those sources before generation. Completed v4 bindings remain post hoc. The generator reads the byte-identical benchmark mirror, and direct `run_study.py` does not require the optional gate. Missing Docker images, the fixed local spend ledger, and other repositories remain scaling limits. | Use the GitHub-verified wrapper for a new cohort and preserve source declarations. To scale beyond locally available images and the current budget, add an audited image acquisition path and a separately versioned paid-run budget; do not reinterpret v4. |
| P1 | **Only pytest's repository-specific runner is supported.** `approved_issues.py` accepts only `pytest-dev__pytest-*` and the standalone pytest adapter. Other GitHub repositories can be captured but not executed or fixed-checked. | Add and separately validate repository adapters only if the desired scope exceeds selected pytest SWT-Bench Lite issues. The proposal's selected-issues evaluation does not require arbitrary repositories. |
| P1 | **Human, independently staged review is pending.** The v2 review is a separate-context Codex AI review. `study_review.py` creates target-first packets, but packet order cannot prove that a reviewer did not inspect controls first; `review_import.py` accepts binary Yes/No answers and one reviewer. | Obtain and preserve a human or otherwise clearly identified independent review, with target judgments recorded before control packets. Document reviewer identity, uncertainties, and disagreements separately from mechanical outcomes. |
| P1 | **The sample is too small for a general improvement claim.** V4 has three selected issues, one run per arm, one repository and model. Even a completed 3/3 vs 2/3 result would be descriptive. Earlier runs are development evidence. | Report per-issue paired gains/losses and limitations. Expand to a separately declared set or repeated stochastic runs if budget permits; do not pool versioned development studies as one prospective sample. |
| P1 | **Partly closed: per-issue diagnostics are now source-bound.** `report-diagnostics.md` shows each arm's calls, cost, tokens, test runtime, stop reason, attempt categories, and retrieved files. It flags nested target-fail/control-pass divergence for review. Model latency was not recorded; causal quality judgments and case-study interpretation still require review. | Preserve the diagnostic report, obtain independent judgments, and write case studies that explain the paired gains/losses without treating advisory flags as verdicts. |
| P2 | **Closed for the prospective GitHub-verified wrapper: fixed-patch smoke is required before paid calls.** Its preflight and live modes repeat image, buggy, and fixed-patch smoke for every declared issue. All three v4 issues passed this no-model Docker check, but v4's paid run preceded the new wrapper. Direct `run_study.py --preflight` still does not repeat fixed smoke. | Use the verified wrapper for new cohorts, preserve onboarding evidence, and report the trusted smoke's limited scope. |
| P2 | **Partly closed: v4 review provenance is hash-bound.** Import now archives the exact filled worksheet and a metadata record binding its hash, review JSONL hash, manifest hash, reviewer name, and declared `ai`/`human` type. Reviewed reports display the declared type. The importer cannot verify actual reviewer identity, independence, or target-first order. | Preserve external stage/order evidence if available and report declared type separately from proven independence. Do not call this a cryptographic signature. |
| P2 | **Partly closed: mechanical exports are explicitly marked and reviewed v4 export is gated.** `exports-mechanical/README.md` warns that its tests are candidates. A reviewed v4 export now requires source-bound target alignment, control applicability, issue-level viability, and matching worksheet/review provenance; a contradictory applicability/viability judgment is rejected. | Obtain real independent judgments, then produce and inspect the reviewed export. Keep mechanical candidates separate from final artifacts. |
| P2 | **The baseline is a simplified Issue2Test-style ablation.** It uses iterative single-target feedback under matched resources, but it is not a complete implementation of the published agent. The related-work document recognizes this distinction. | In the final paper, compare the local baseline to the paired modification; describe prior systems as context, not a head-to-head performance result. |

## Verification and interpretation limits

- This audit's trusted fixed-patch smoke passed on pytest-5227, pytest-5495,
  and pytest-5692 with exit code 0. It used `assert True`; it verifies patch
  application and basic execution, not issue-specific fixed behavior.
- A no-API v4 validator probe demonstrated one changed-oracle pattern that
  passes static preflight. It was not submitted to the model or Docker.
- The most recent full offline suite passed 238 tests. Tests establish implementation behavior
  under their fixtures; they do not measure reproduction quality on the new
  issues.
- The local ledger is a safety estimate, not provider billing. The provider
  project limit is external and must be checked before paid execution.
