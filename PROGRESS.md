# Project Progress Log

This is the living record of work completed for the CS527 project. Update it after every meaningful implementation, experiment, or reporting session. Planned work is kept separate from completed work.

The **Current status** block and newest entries are authoritative. Older dated
entries preserve what was true *at that time*; their "still required" and
"next" notes may have been completed by later entries.

## Current status

- Fresh 20-issue matched run completed and independently re-audited: baseline 15/20 (75%), paired 9/20 (45%); both nine, baseline-only six, paired-only zero, neither five. All 40 generation/evaluation records and 123 paid responses replay; no pending charge or execution lock. Local estimated cost $0.2504881 (baseline $0.0726011, paired $0.177887). No budget/infrastructure stop or invalid-review event. One paired xarray-5455 arm stopped on an incomplete model response. Independent semantic review remains pending; this development cohort is separate from the earlier 100-issue experiments.

- Fresh 20-issue matched study has now been started at the user's request and left running as hidden background Python (PID recorded in the study's `background-launch.json`). Verified healthy start: first arm generation completed, three requests settled, Docker execution and new constrained review schema working; local cost at that snapshot $0.0056526. Global $3 cap unchanged. Live log: `runs/fresh-swt20-live.txt`. Windows PowerShell's script policy blocked the first launcher before any requests; switched to the documented Python entry point without changing policy. The failed launch evidence is retained. Current progress is in the live log/status/ledger, not this startup snapshot.

- Fresh 20-issue matched run is frozen and ready for manual launch; no paid calls or background execution. Separate outputs: `runs/development-evaluation/fresh_swt20_20261129_v1`. Repaired imports, all 40 fresh initial requests, all 20 images and financial headroom verified. Initial plus three revisions; reviews separate; no per-issue spending cutoff. Global $3 safety ceiling with full-arm reservation and uncertainty/no-resampling guards. All 789 existing and 22 focused checks pass. Launch: `docs/FRESH_SWT20_RUN.md`.

- Fresh 20-issue SWT development batch is environment-qualified and independently audited: 12 SymPy, two Sphinx, two Matplotlib, one each xarray/scikit-learn/Seaborn/pytest; all 20 pinned images available. Same repository mix by proportional rounding; all 281 previously catalogued IDs excluded. Official SWT membership and canonical SWE metadata are pinned/joined by repo/commit, avoiding SWT's swapped patch fields. Updated repair profile adds constrained review IDs, specific import feedback, fixture/module parametrization checks and Git 2.34.1 reference compatibility. All 789 existing plus 13 focused tests pass. Original 4,647 files/source hashes unchanged; zero new paid calls and no new performance claim. See `docs/FRESH_SWT_DEVELOPMENT20.md`; the later frozen-run entry above supersedes the initial generation-freeze requirement.

- Implementation/environment repairs are isolated in the opt-in `development/implementation_repairs` profile; completed studies and original source hashes are unchanged. All 13 saved minimal-edit rejections replay as constructible. First-candidate container diagnostics on five issues recover one mechanical target-fail/control-pass/fixed-pass example; four retain substantive problems, and no semantic review or score changes are claimed. Two separate SymPy dependency images (NumPy 1.26.4 and ANTLR 4.7.2) passed buggy/fixed smoke, source-binding and official reference checks. Existing 789-test suite passes under both original and repaired profiles; six focused regressions pass. Zero paid calls; future scored integration/cohort freezing remains required. See `development/implementation_repairs/README.md`.

- Both R2 repeats completed and independently re-audited: limited baseline 61/100, paired 41/100; three-revision baseline 62/100, paired 49/100. All 400 generation/evaluation records and 1,159 returned API responses verify. All 400 initial model requests have no history; no provider responses reused across batches; earlier experiment files and 306 pre-interruption records unchanged. Conservative R2 budget consumed $2.22673115, including $0.01222025 held for the unknown HTTP503 charge; all four final studies consume $4.583314 conservatively. Process finished, no active execution lock. Independent semantic quality review remains pending. Two-repetition means: limited B/P 63%/38.5%, three-revision B/P 60.5%/49.5%; same hundred issues, not two hundred independent cases.








- Revision-limited follow-up is complete and post-run audited: baseline 59/100, paired 50/100; both 39, baseline-only 20, paired-only 11, neither 30. All 200 generation/evaluation records and 684 raw responses verify. No budget-related stops; eight successful paired runs and two successful baseline runs used more than four calls. Estimated follow-up $1.35371580; both final studies $2.35658285; no pending charge. Original 2,419 files unchanged. Independent semantic quality review pending. This is a fresh-generation, post-hoc follow-up on the same cohort, so differences from the original run are not a pure causal budget estimate.


- Original four-call 100-issue/200-arm experiment is complete and post-run audited: baseline 65/100, paired 36/100; both 29, baseline-only 36, paired-only 7, neither 28. Full-workflow scores include strict acceptance and review gates. Independent semantic quality review remains pending.
- All 200 saved generation/result bindings and 537 raw paid responses verify against frozen code, inputs, request archives and receipts. Estimated final cost $1.00286705 (baseline $0.33898035, paired $0.66388670), no pending charge. One issue, sympy__sympy-21612, has skipped execution/infrastructure stops in both arms and remains in the original denominator. The post-run check sent zero API requests. All 767 offline tests passed before final execution.


- V37 matched main-workflow development comparison is complete: all 26 fresh runs on thirteen familiar issues, identical context per issue, one run per arm, standard four-call tier. Full workflow baseline 10/13 vs paired 7/13; final-target-only mechanical diagnostic 10/13 each. Paired has one exclusive workflow win, baseline four. Two failed controls and one semantic-alignment veto exclude three mechanically successful paired final targets; their original outcomes/verdicts remain unchanged. See docs/V37_MATCHED_DEVELOPMENT_RESULTS.md.
- Paid run: 73 calls/$0.13759550 local ledger increment; cumulative 980/$1.92895995, no pending request. Final-evaluation allowance untouched. All 746 offline tests passed before live execution; 73 raw responses replay and all 26 run/result bindings audit. All generation finished before any official-fix evaluation; generation code/policies remained fixed. No unseen or independent human-quality claim.
- Main proposal workflow now has V37 joint revision: both tests may change between attempts; direct pytest imports no longer require a nested driver. Source-bound inline edits, explicit filename aliases, canonical booleans and shared-repair feedback are integrated into generation, execution, semantic review, audit, CLI and study collection. Seven focused tests pass. The completed V37 benchmark is summarized above; no paired superiority is claimed. See docs/V37_JOINT_REVISION.md.
- Earlier optional-stage checkpoint: protected-target control repair is available through control_repair_workflow and scripts/repair_controls.py. Exact source-bound menus, inline data selectors, canonical wire values, strict oracle/contrast checks, abstention and repeated-edit stopping preserve target bytes. It is opt-in; legacy V36 generation and historical scores are unchanged. The following component-trial figures predate the completed V37 comparison.
- The frozen thirteen-target v1 trial is complete: 2/13 strict pairs accepted and both pass their official fixes, ten cases abstain/request refactoring, and one remains unresolved. All thirteen targets remain byte-identical. No baseline superiority or coverage-improvement claim follows from this component trial.
- Windows reboot restored Docker after WSL service recovery failed. Exact cached-response replay preserved the two completed cases, with no duplicate request. All 22 distinct paid replies reconstruct and settle. New cost $0.03384920; cumulative 907/$1.79136445, no pending request. Unseen cases and final funds untouched.
- Current v1.2 fixes two observed engineering problems, separately from the immutable v1 trial: same-pair review-format repair and explicit tmp_path creation filename inputs. A supplemental zero-API 6197 execution reaches target fail/control pass but is unreviewed and receives no trial success credit. Old source helpers and scores are preserved; archive-aware verifier replays the old policy exactly.
- All 736 offline tests pass, including 18 focused checks; result: runs/control-repair-v12-suite.json. Historical 27 reports/23 calibration sets reconstruct unchanged. Main limits remain shared target refactoring, semantic reviewer fallibility and unseen generalization. See docs/CONTROL_REPAIR_STAGE.md.

## 2026-11-29 - Completed and checked fresh 20-issue study

- Controller finished generation, fixed evaluation and final audit; independently reran the read-only audit successfully. All 40 result bindings, exports and 123 raw provider responses reconstruct, fresh initial-request hashes match and provider response IDs are not reused across studies. No pending charge or active execution lock.
- Baseline 15/20, paired 9/20. Both nine, baseline-only six, paired-only zero, neither five. Baseline accepted 17 with two fixed failures; paired accepted 11 with two fixed failures. No unresolved accepted fixed execution. Baseline/paired calls 48/75; local cost estimates $0.0726011/$0.177887, total $0.2504881. These are conservative estimates, not dashboard billing.
- No spending/call-budget stop, infrastructure stop, collection error/timeout/skip event or invalid-review event in the saved metrics. Paired xarray-5455 stopped on an incomplete model response; eight other paired arms reached the revision limit. The incomplete case remains in the denominator; no retry or outcome rewrite. Tests/controls can still fail for substantive reasons. No paired-superiority or independent semantic-quality claim.
- No new calls were sent during this completion check. This is a fresh development batch with the recorded repository mix, not a causal comparison with the earlier hundred and not a new final held-out result after tuning.

## 2026-11-29 - Started fresh 20-issue study in the background

- User explicitly requested background execution. Windows PowerShell rejected the script launcher under its local execution policy before the study started. Preserved that error/launch record and launched the frozen Python entry point directly with a hidden window, unbuffered UTF-8 output, confirmed-provider flag and persistent stdout/stderr logs; no execution-policy change or code/input change.
- Verified first arm generation saved, three paid requests settled, buggy target execution completed and the live alignment-review schema accepted. At that healthy-start snapshot the local ledger consumed $0.0056526. The next paired arm was executing; no stderr errors. The $3 study ceiling and all original guards remain active. Background Python/controller PID is recorded under the study directory. No automation or separate monitor was installed; the user requested leaving the run active.

## 2026-11-29 - Frozen fresh 20-issue matched run, not started

- Added an isolated run controller/PowerShell launcher using the existing revision-limited engine, generation/audit helpers and scoring rules. Original entry points/studies unchanged. Generation/evaluation denominators are 40 arms/20 issues. Working/archived code, effective repaired imports, prompts, public contexts, cohort/image/reference bindings and prior ledger hashes are verified.
- Initial plus three revisions, separate reviews/one format repair; derived maximum 12 calls per arm is algorithm accounting, not an arbitrary cutoff. Global $3 fits prior development $1.92895995/$5 and total local $6.51227395/$10 authorizations, including the old conservative HTTP503 allowance. Full algorithm token envelope is $9.504, so worst-case completion is not promised; full-arm reservation stops between arms if necessary.
- Froze all 20 issues/40 initial request hashes. Intercepted all 40 actual engine requests before dispatch and verified exact hashes/public-issue/buggy-source-only inputs. Added cross-study response reuse checks and retained raw-response/ledger reconstruction. All generations finish before fixed scoring; rejected arms stay in the denominator.
- All 789 existing and 22 focused checks pass. Synthetic 40-arm evaluation checks the denominator, rejects a 39-generation barrier and executes only an accepted target. Idempotent/no-credential freeze, tampering, money/uncertainty and progress-only transport checks pass. All 20 images available. Preview/audit report zero calls; no paid ledger, generated/evaluated records or execution lock.
- Manual launcher streams request/execution progress and appends `runs/fresh-swt20-live.txt`. Completed arms are skipped on normal resumption; uncertain charges/unattributed replies stop without automatic retries. No paid/background run started. See `docs/FRESH_SWT20_RUN.md`.

## 2026-11-29 - Additional repairs and fresh 20-issue development preparation

- Kept the original source/studies intact and extended only the opt-in repair profile. V37 review schemas enumerate the actual I/T/F/C evidence IDs; all 13 invalid events in the latest three-revision run violate this new constraint. Import feedback identifies observed missing modules/symbols only for proven collection/setup errors. Fixture/module parameter sets are rejected before execution. All semantic acceptance, source/oracle and control requirements remain strict.
- Diagnosed an actual Git 2.34.1 adapter failure: command-line safe.directory was ignored in some images, while the generated-test runner's global exact-path exception works. Applied the same disposable-container configuration to reference checks. Seaborn-2996's two official cases now fail buggy code and pass fixed code. Original setup failures and source snapshots are retained.
- Imported pinned SWT membership (1,978 rows) and canonical SWE metadata (2,294 rows). SWT's published prompt format swaps test/production patch fields, so canonical records are joined by issue/repository/base commit. Excluding all 281 local IDs leaves 865 candidates within the previous nine repositories and existing patch bounds.
- User selected a 20-issue development batch. Seed 20261129 and Hamilton proportional quotas were declared before model generation. Qualified 20: SymPy 12, Sphinx/Matplotlib two each, xarray/scikit-learn/Seaborn/pytest one each. Eleven legacy scikit-learn runtime exclusions and one SymPy reference exclusion remain documented. All 20 pass source/import/reference gates and context checks; all 20 images are locally available. Independent record/hash/provenance audit passes.
- The 15 GB pull reserve stopped preparation at 16. Removed exactly eleven fresh unsupported image caches, without force/pruning and excluding 192 protected IDs and all qualified images. Preserved removal receipts. Docker's pinned official reclamation utility returned space after a delay. One extra SymPy case qualified using an offline equal-version/equal-setup-commit donor with exact new source and full reference/source verification; a second cached build failed closed on a missing Git object. With disk space restored, the original preparer completed the final three cases. No reserve reduction or original experiment rewrite.
- All 789 existing tests pass after the final Git repair; 13 focused regression/intake checks pass. Rechecked all 4,647 old experiment files and original source hashes unchanged. No new paid/model requests; the new batch has setup/reference evidence, not generated performance. Compact cohort manifest: `config/cohorts/fresh_swt_development20.selection.json`. A separate scored generation freeze remains required.

## 2026-11-29 - Isolated implementation fixes and qualified optional dependencies

- Preserved the original workflow byte-for-byte after the source-hash regression caught attempted in-place changes. The new overlay corrects heuristic similarity false rejections using exact unchanged edges, rejects outer parametrization early, adds specific construction repair feedback, and retains bounded invalid-report reasons. Original and overlay each pass 789 existing tests; six new regression checks cover the known failures and next-request feedback integration.
- Replayed 13 archived rejected attempts from five issues; all construct. The first saved candidate per issue was executed on buggy/control/fixed revisions: scikit-learn-25638 fail/pass/pass, SymPy-13043 pass/pass/fail, SymPy-15678 fail/pass/fail, SymPy-16106 pass/pass/pass, SymPy-18532 error/error/error. This is post-hoc mechanical diagnosis without semantic acceptance, new model calls, or revised scores.
- Built separate NumPy 1.26.4 and ANTLR 4.7.2 repair images. Both pass dependency smoke and source-binding checks on buggy/fixed code, plus official reference qualification. Archived exact wheels/hashes, build instructions/logs, immutable image IDs and the exact qualification script. The initial BuildKit attempt misinterpreted a bare local image ID; corrected by verifying an existing local tag's immutable ID before/after an offline build. Failed-build evidence retained.
- No paid evaluation launched; a new trial must freeze the repair profile and assign repaired environments consistently to both arms. Current receipts are setup/diagnostic evidence, not proof of improved overall performance.

## 2026-11-29 - Completed and re-audited both R2 repeats

- Confirmed all 400 generation and 400 evaluation records, complete campaign generation barrier and successful process exit. Independently reran the recovery-aware audit with zero API calls. Reconstructed 509 limited and 650 three-revision returned responses; checked all run/result/export bindings, code archives and original-source preservation. Verified 400 fresh initial requests and zero response reuse. Earlier results and all 306 records saved before interruption are unchanged.
- R2 limited B/P full-workflow success 61/41, both 37, baseline-only 24, paired-only four, neither 35. Limited B/P accepted 86/47, accepted-but-fixed-fail 25/six, calls 238/271. R2 three-revision B/P success 62/49, both 40, baseline-only 22, paired-only nine, neither 29. Three-revision B/P accepted 89/60, accepted-but-fixed-fail 27/11, calls 269/381. No spending-limit stop in the three-revision repeat; terminal infrastructure and invalid-review outcomes remain in original denominators.
- R2 model-response cost estimate $2.21451090; conservative failed-transport debit $0.01222025; total local budget consumed $2.22673115. All four final-study model-response estimates sum to $4.57109375, or $4.583314 with the conservative unknown-charge debit. Do not describe that debit as a confirmed provider charge or these estimates as actual account-wide spend.
- Across two repetitions on the same hundred issues, mean B/P success is 63%/38.5% for four calls and 60.5%/49.5% for three revisions. Saved repeated-results-comparison.json. These are repeated observations, not a new 200-issue benchmark; report individual runs and means, not best-of selection. Semantic quality review is still pending.

## 2026-11-28 - Explicit no-output HTTP503 recovery

- Reviewed user-provided provider dashboards independently. Aggregates show $5.19 November spend against $10 and $2.59 in the selected date range; they do not establish the failed request's exact charge. Preserved screenshots and hashes in recovery-503/provider-evidence. Appended existing manual reconciliation with the entire $0.01222025 reserved estimate and charge_status unknown; no prior ledger events deleted, edited or fabricated as successful responses.
- Added scripts/recover_matched_repeats.py and tests/test_repeat_503_recovery.py outside all original frozen source manifests. Root recovery manifest binds adapter code, actual failed-request/failure archives, original ledger prefix, both provider images and all 306 completed generation records. Accounting-only adapter exposes a read-only response-audit projection for the one no-output HTTP503 transport while retaining its conservative debit in the real financial ledger. Unrelated missing replies/uncertain charges still block. No prompts, source contexts, model settings, generation/review rules, per-issue limits or completed outcomes changed.
- All 789 regression tests pass. Four recovery tests cover real-journal charge retention, read-only audit views, rejection of mismatched retry payloads before paid sends and shared-budget/pending-charge enforcement. Replayed all 509 limited and 341 received revision-limited responses before continuation; no completed replies were orphaned.
- Initial recovery launch reconciled bookkeeping then failed Docker preflight without new API calls because Docker Desktop was closed. Started Docker Desktop without WSL/data resets and repeated preflight. Resumed one explicit retry of the initial paired Seaborn request; byte-for-byte request hash matches the failed request, no prior answers supplied. The two Seaborn arms then completed; campaign continued to Sphinx. Fixed evaluation remains behind the original all-400-generation barrier.
- Future estimated-spend ceiling is $4.79, conservatively below displayed remaining provider headroom after reserving the uncertain charge and display rounding. This is study-wide, not a reintroduced per-issue cutoff. Any further uncertain request stops and requires a separate review; there is no automatic provider-error retry loop. Final reporting separately identifies model-response cost and the conservative unknown-charge debit.

## 2026-11-28 - Started fresh matched r2 repeats

- User requested another full run of the limited and revision-limited methods. Added scripts/run_matched_repeats.py and tests/test_matched_repeats.py; left both original runners, workflow engines and method prompts unchanged. Reused exact frozen cases/context/images/model/limits per source configuration, with new generation histories and separate outputs. Frozen field-by-field comparison passes for both policies. Five new controller tests cover shared-budget enforcement, uncertain-charge blocking, whole-arm budget checks, frozen metadata binding and fresh-request/raw-archive replay for all four conditions. All 785 regression tests pass.
- Froze the repeat protocol, copied source inputs/code and recorded preservation hashes of earlier experiment files. An unpaid preparation revision is retained separately. All 100 Docker images preflight. Source studies have 537 and 684 settled calls, costing $1.00286705 and $1.35371580. Repeats share $7.64 of the remaining combined $10 final-testing allowance; no new funding is assumed.
- Started the automatic generation -> all-generation barrier -> fixed evaluation -> audit runner. User clarified they could launch manually, then authorized keeping the already-started process going. Confirmed initial completed arms and an active run. Live console log: runs/matched-repeat-r2-live.txt. Status command: python scripts/run_matched_repeats.py status. Scores are not yet available; do not treat the in-progress repeats as complete or tune methods after seeing partial output.

## 2026-11-27 - Compared final configurations and indexed development history

- Compared original B/P four-call arms (65/36 successes) with revision-limited B/P follow-up (59/50), preserving the same 100-issue denominator. Latest accepted-target fixed-pass fractions are 59/88 (67.0%) baseline and 50/59 (84.7%) paired; these are mechanical conditional rates, not independent semantic precision. Latest paired cost is $0.94174275 versus baseline $0.41197305, with 402 versus 282 calls.
- Latest paired failures: 41 never accepted, nine accepted targets still failing fixed code. Among the 41 nonacceptances, final observations are 13 static-invalid/unexecuted candidates, 16 both-fail, five both-pass, two target-pass/control-fail and five target-fail/control-pass that do not clear review. Rejected final targets were not uniformly fixed-evaluated; do not report a mechanical final-target score for them.
- Cross-run transitions: baseline retains 55 successes, loses ten and gains four; paired retains 31, loses five and gains 19. Fresh generations and changed budget instructions prevent interpreting the net changes as a pure budget effect. Saved derived metrics, repository outcomes, matched overlaps and archived-development-summary index to runs/analysis/final-method-comparison.json. Development/diagnostic protocols remain separate and are not pooled with final results. No API calls, retesting or outcome changes.

## 2026-11-27 - Completed revision-limited follow-up

- User ran the frozen revision-limited workflow manually. Confirmed 200 generation records, 200 evaluation records, complete generation barrier, unlocked execution and summary. Audited 684 raw API replies and all arm/result bindings, exported targets, archived implementation hashes and repository totals. Rechecked preservation hashes for all 2,419 original files. Saved follow-up postrun-verification.json. The audit sent zero new API calls.
- Full-workflow fail/pass success: baseline 59/100, paired 50/100. Both 39, baseline-only 20, paired-only 11, neither 30. Baseline accepted 88 with 29 targets still failing fixed code; paired accepted 59 with nine still failing fixed. Fixed unresolved count zero in each arm. Independent semantic quality review remains pending.
- Usage: baseline 282 calls/$0.41197305; paired 402 calls/$0.94174275; total 684/$1.35371580. Combined original and follow-up final-study estimated cost $2.35658285, no pending charge. Maximum observed calls: baseline seven, paired eight. Candidate generations: 159 versus 253. Neither arm records a budget stop. Eight successful paired runs and two successful baseline runs used more than four total calls.
- Baseline stops: 88 accepted, 11 revision limit, one infrastructure stop (sympy__sympy-21612). Paired stops: 59 accepted, 40 revision limit, one invalid alignment review. All original denominators and unsuccessful outcomes remain intact. Paired improved 36 to 50 while baseline changed 65 to 59, but fresh samples and changed budget instructions prevent attributing the entire difference to budget alone. No tests, source or scores were changed after viewing results.

## 2026-11-27 - Separate three-revision workflow

- Preserved original source, runner, four-call study and every result artifact. Added isolated revision-limited engine/runner and study-sized ledger subclass. Shared semantic/feedback helpers are AST-identical; the change removes aggregate per-issue resource cutoffs and the reserve-two-calls stop. Initial candidate plus three revisions are allowed; reviews do not consume candidate revision attempts. Twelve API calls is the algorithm's derived envelope, not an independent cutoff.
- Reused exact original hundred-case cohort/context with fresh generation for both arms; labeled post-hoc follow-up because original outcomes are known. Froze 102 code/schema files and verified 100 local pinned images. All 2,419 original files remain unchanged.
- Combined final allowance remains $10. Original $1.00286705 is deducted, rounding down to $8.99 globally for the follow-up. Local whole-arm checks stop the study between arms if remaining allowance is insufficient. Maximum-token theoretical cost is $47.52; the global safeguard can therefore stop before all 200 arms complete. No spending increase is implied or authorized.
- Full suite: 779 tests pass. Focused tests: 13 pass, including supplementary mock request/response replay for both arms. Verified four candidates/eight calls, twelve-call review-format repairs, fourth-candidate acceptance, tamper rejection, larger journal capacity and preserved global spend/pending-charge protections. No new paid calls or performance claims.

## 2026-11-27 - Completed and independently replayed final run

- User ran the frozen generation and evaluation commands manually. Confirmed 200 generation records, 200 evaluation records, complete all-generation barrier and summary. Replayed all 537 raw API responses, audited every saved arm/result and successful target export, verified all archived implementation hashes and repository totals. No code, generated candidates, scores or frozen inputs were changed. Saved postrun-verification.json; no new paid calls.
- Baseline full-workflow fail/pass 65/100 versus paired 36/100. Both succeed 29; baseline-only 36; paired-only 7; neither 28. Accepted buggy-stage candidates: 87 versus 46; accepted targets still failing fixed code: 22 versus 10. Fixed-evaluation unresolved count is zero in each arm. Independent semantic quality review is not yet supplied.
- Final usage: baseline 236 calls/$0.33898035; paired 301 calls/$0.66388670; total 537/$1.00286705, no pending receipt. Paired has 39 alignment-review-budget stops and five before-request-budget stops; baseline has eight alignment-review-budget stops. These are pressure signals, not evidence that additional calls would recover the missing successes. Preserve the matched primary run; any larger-budget experiment is separate.
- sympy__sympy-21612 has skipped executions recorded as infrastructure_stop in both arms. Preserve both unsuccessful primary outcomes and disclose the issue rather than silently retrying or removing it.

## 2026-11-26 - Expanded held-out final preparation to 100 issues

- Preserved the original fifty-case SymPy frozen snapshot. Declared deterministic model-blind multi-repository eligibility; retained all thirteen development exclusions. Qualified 100 selected cases, recorded 41 setup exclusions and one additional unselected reserve. No final model outputs were used for selection.
- Added bounded repository adapters, prebuilt native artifact reuse from immutable read-only images, safe SVG alias materialization and exact offline Sphinx base-source restoration. No compilation or issue-specific dependency repairs. Recorded old-Python, timeout, import/source and official reference failures rather than weakening guards.
- Added a separate final runner with strict V37 joint revision, equal arm resources, API-appropriate conditional execution guidance, raw paid-response audit, all-generation barrier, source-bound fixed evaluation and repository result summaries. The existing $5 allowance cannot silently become the planned $10 worst-case ceiling.
- All 767 offline tests pass. Froze 100 issues, 300 shared source snippets, prompts, schemas and 99 implementation files; verified all local pinned images, no development overlap and unchanged zero-dollar final usage. No final generation or independent quality review has taken place.

## 2026-11-24 - Main joint workflow, V37

- Returned development to the proposal's full joint revision loop. The optional frozen-target stage is not invoked by V37. Within-pair trigger edits remain constrained, while shared target/control setup and logic can change between attempts.
- Removed the paired-only mandatory pytest subprocess restriction for this version; retained common oracle, contrast, fixture, issue-anchor and branch-marker validation. Constructor failures are repairable static rejections. Added exact unique temporary-path aliases, canonical literals and source-bound revision menus without weakening semantic acceptance.
- Added paired and baseline CLI commands, frozen study-input binding and deterministic replay/collection support. Focused tests exercise both-fail joint repair, unsupported-edit recovery, control review, replay tampering, both CLI arms and full study collection. Historical profiles/results are preserved. No paid calls were made for this change.
- Complete offline regression suite: 743 tests pass (runs/v37-suite-final.txt); seven focused V37 tests also pass separately after the final alias ambiguity guard. Two unsupported-version tests now use V38 because V37 is implemented. This is implementation evidence, not a measured paired-performance gain.

## 2026-11-24 - Protected-target control repair and WSL interruption

- Implemented control_sites.py, control_repair_workflow.py, reusable repair_controls.py and a frozen thirteen-case development validation. Exact response-schema selector enums prevent invented IDs. Inline paths can be controlled without rewriting target source; safe syntax normalization is opt-in and recorded. Existing oracle/contrast/fixture/INI gates and strict pair review remain mandatory.
- Added explicit abstention and source-bound failure history. Target replacement attempts are rejected; repeated failed edits stop; no-target-site cases return refactor-required without paying. Raw-response replay reconstructs requests and acceptance. New source IDs are strengthened before any paid call to bind complete nested targets; initial preflight freeze preserved.
- 733 offline tests and historical 27/23 reconstruction pass. The first two development cases explicitly remain unresolved. The third paid reply constructs a control but Docker execution and cleanup time out. All three requests settle normally; no provider-usage ambiguity.
- Preserved original failure log, exact request/response hash, completed records and interruption metadata. Bounded Docker restart, Docker-only WSL termination, user-approved WSL shutdown and elevated service stop reveal stuck WslService STOP_PENDING. No data reset, unrelated process kill or diagnostic upload. Recovery remains pending a healthy engine, likely after a Windows restart. No coverage improvement is claimed from this partial run.

## 2026-11-24 - Final matched-feedback diagnostic and evaluation correction

- Added pure feedback-masking/endpoint helpers, a hash-bound resumable diagnostic runner, common target/pair prompts and seven offline checks for masking, identical pair starts, target/control separation, full mock generation/resume and settled-reply recovery. The zero-API initial freeze is preserved; corrected r2 shares any identical pair request at the same round before paid calls begin.
- All 39 branches complete four revisions. Paid generation is 135 distinct responses for 169 logical appearances, followed by 37 arm-blind target reviews. No fixed outcome enters generation/review. Endpoint selection is final-only and includes all cases.
- A wrong evidence-builder keyword stops the first review launch before payment. A recorded adapter translates only that keyword; 37 payloads are validated offline before continuing. Original candidate/prompt/policy artifacts remain immutable.
- Original endpoint counts are 8/9/9 with binding errors recorded. Investigation proves safe patched-root prepends are falsely rejected. Added two guard regressions; all 718 tests pass. Archived the original guard, froze a uniform correction plan, and processed all 52 endpoints without new model calls. Corrected scores are 11/11/11; all previously resolved outcomes remain unchanged.
- Control feedback yields zero target-success changes versus hidden feedback. Both pair tasks complete five mechanical contrasts with correct targets. Pair tasks preserve the username seed that target-only loses, but lose exception serialization; those differences also occur with feedback hidden. The skip-condition model rejection contradicts source/docs and is flagged, not silently replaced.
- Archive-aware verification authenticates original raw audits and every corrected target/source/patch binding. Historical 27/23 replay remains exact. New paid total $0.29656715; cumulative $1.75751525, no pending request. Close development without outcome-driven tuning; retain independent quality/generalization limitations.

## 2026-11-24 - Five fresh development issues and matched comparisons

- Selected and onboarded five genuinely new benchmark issues. Preserved public issue snapshots, live-link provenance, pinned images, original official patch hashes and bounded buggy contexts. Corrected the dataset export mapping/truncation before any API call, without changing existing Lite metadata.
- Froze fresh_five_v36 plan, implementation bundle and expanded-tier protocol before paid generation. Ran one new trajectory per issue/arm with alternating arm order and no historical response reuse. Every generation finished before held-out checks.
- Baseline 4/5 accepted, paired 0/5. Initial fixed phase has three passes and one infrastructure timeout; exact frozen-source/fix recovery passes separately in 3.609 seconds. No resampling, additional model call or overwrite of the 43,515.781-second timeout. The precise interruption cause is unestablished.
- 51 raw replies replay exactly and settlements match. 709 tests, 218-file Python 3.10 syntax, and 27 historical reports/23 calibration sets pass. New cost $0.11786125; cumulative $1.46094810. Detailed results and prioritized weaknesses: docs/FRESH_FIVE_V36.md.

## 2026-11-24 - Conservative binding-use validation and exact infrastructure recovery

- Added binding_use.py and opt-in V36 live/audit/CLI/batch/freeze integration. Enclosing file writes are distinguished from source-text consumers; namespace/string evaluation, special names, class/attribute paths and unknown imports are preserved as unknown. No general Python equivalence or semantic control proof is claimed.
- Seven tests cover inactive duplicates, actual outer consumers, source-text reads, namespace/pytest-string conditions, aliases/attributes/classes/framework names, unsupported/oversized/Unicode input, INI exemption, old-profile isolation, repair context, tamper rejection and expanded/CLI/collection traces. Full suite 703 passes.
- Source replay rejects 15 previously locally valid generations and preserves every previously accepted final pair. Froze one branch per scope/JUnit/summary initial reply under eight-call settings. Initial validations are recomputed and obsolete executions discarded when statically rejected. Summary reaches contrast/review on calls 2/3 and passes fixed code. Scope/JUnit still fail; same 1/3 success as the saved comparison, total 17 versus 20 logical calls.
- An infrastructure stop was reconciled from settled receipts, not retried blindly. Restored the Docker engine, skipped completed scope, enforced both saved JUnit hashes before any new send, completed all branches and audited all 14 newly paid replies. The original zero-API preflight freeze and corrected r2 freeze are retained.
- V36 is a diagnostic continuation, not a 28th primary cohort. New measured efficiency is one conditional trajectory, not a general performance gain. See docs/V36_BINDING_USE.md; all prior raw records, fixed results and V35 quality concerns remain preserved.

## 2026-11-23 - Controlled budget ablation and exhaustive candidate diagnostics

- Froze three matched-arm tiers and shared original first drafts for all eight issues. One run per issue/arm/tier; no favorable resampling. Actual usage 69 new calls, far below 208-call/$3.20 worst-case reserve. Same review wording across all conditions avoids budget-triggered prompt wording as a confound.
- Input allowance alone recovers no additional accepted pair. Eight calls recover bytes/cache/username mechanically, for 5/8 versus 2/8 under four calls; baseline stays 8/8. Expanded paired uses 32 generations + 19 reviews = 51 logical calls, versus baseline 9 + 11 = 20. Logical model cost is approximately 4.16 times baseline.
- After ALL generation, authenticated raw responses and settled usage before any fixed execution. All 33 accepted appearances pass; 15 unique accepted targets execute once. An exhaustive supplement, declared after 13 sealed runs while generation was ongoing, tests all eligible failing targets: 68 appearances/34 distinct targets, using 19 additional fixed runs and preserving negative results. No fixed result enters model feedback or grants rejected-run acceptance/export.
- Source inspection finds accepted bytes control remains a public bug example and cache control changes the public skip pattern. Zero-direct-read analysis flags 17 warnings across shared conditions. Scope/JUnit sources corroborate inactivity; two summary warnings instead have an effective enclosing source-text consumer, showing why a blanket unused-name gate would regress valid flow. Quality flags are assistant evidence inspection, not independent labels. Original outcomes are retained.
- Added four tests for exact tiers, eight-call acceptance/audit, tampered and historical budgets, independent token/call constraints and CLI/collection integration. Full suite 696 passes. Raw/fixed audits and 27 historical primary reports/23 calibration sets reproduce. See docs/V35_BUDGET_ABLATION.md and runs/validation/v35-budget/analysis-v2.json.

## 2026-11-23 - Source-grounded paired repairs and affordable fresh review

- Implemented V32/V33 source anchors, direct consumer/comparison evidence, binding-path/inline-program explanations and conditional synthetic-marker validation; consolidated paired revision guidance. Corrected inherited blanket single-input advice that conflicted with relational triggers.
- Three frozen-prefix diagnostics per version preserve original V30 events and all negative results. V33 repr preserves its public failure condition and adds common observations, producing target-fail/control-pass. Cache still edits both collision sites; bytes repairs setup/type coupling but inverts the diagnostic oracle.
- Diagnosed a concrete final-review reservation defect: 37,561 reserved exceeds 36,242 remaining. V34 consolidates the review contract, including six/nine-field and quote/reference contradictions, reducing reservation to 33,683 with identical evidence/schema. Exactly one fresh review accepts the frozen candidate on logical call four; the guarded fixed check passes.
- Added thirteen tests; full suite 692 pass. Current profiles integrate CLI/batch/collection/frozen input/review/raw reconstruction. Independent audit verifies all nine new provider responses and seven diagnostic branch lineages; 27 primary reports/23 calibration sets remain exact.
- Details, complete failures, cost and remaining gaps: docs/V32_V34_PAIRED_REPAIR_DIAGNOSTICS.md. No primary manifest or score was modified, and no final-evaluation funds used.

## 2026-11-23 - Paired setup, broader replication and lossless repair compaction

- Implemented bounded compiler-scope preflight for unresolved builtin-fixture names in outer tests, respecting local/closure/module bindings and skipping dynamic namespaces. No candidate code executes or gets rewritten by this checker. Added explicit Linux runtime facts in both arms' generation/revision prompts; model/review/context/call limits remain matched.
- V29 freezes four known paired weaknesses and preserves eight first arms: baseline 3/4, pair 3/4, no false accepts/inconclusive checks. Logging, repr and username pass fixed code. Username uses an inherited environment with LOGNAME contoso/john_doe and plain john_doe control. Scope remains unsuccessful. Eighteen responses/$0.03830865; seven blank calibration packets.
- V30 uses identical V29 prompt bytes and unchanged policies under a fresh evaluation namespace. Verified all eight initial requests and complete in-memory policy traces before calls, then confirmed overlapping fresh initial hashes. All eight development issues finish baseline 8/8/pair 3/8. Forty-three responses/$0.08749770; eighteen blank calibration packets. Null aggregate gain is retained; no favorable targeted result replaces it.
- Diagnosed repr's blocked repair: duplicated control assessment costs 604 serialized units, causing the conservative cumulative token reservation to exceed remaining allowance by 506. V31 removes only the exact duplicate. Five tests cover losslessness/no mutation, differing/extra/nontext data, unchanged budgets, four-call replay and CLI/batch/calibration integration.
- The one V31 continuation preserves the original two events, sends one new generation ($0.00339495), executes fresh target/control, and fails because revision removes the public trigger. It is rejected. Posthoc fixed-only execution of the original frozen target passes; source guard and pinned patch binding stay active. No further model request follows. Branch source, raw receipts, original script and location metadata are archived separately from primary artifacts; full raw/admission audit passes.
- Added fourteen tests across fixture setup, unchanged-method evaluation alias and lossless compaction; final 679 pass. Completed all primary diagnostics, coverage, exports and blank independent packets. Replayed 27 completed primary reports/23 calibration sets and all new raw responses; latest input freeze verified. See docs/V29_PAIRED_SETUP_PERFORMANCE.md, docs/V30_V29_BROADER_DEVELOPMENT.md and docs/V31_REPAIR_CONTEXT_COMPACTION.md.

## 2026-11-23 - Proposal review, INI controls and repair-budget fixes

- Reviewed proposal commitments against the entire registered workflow, explicitly separating implemented runtime functionality from incomplete quality/applicability/effectiveness evidence. Preserved historical protocols and results; added V28 opt-in plumbing through generation, review, CLI/batch, audit, collection and frozen inputs.
- Added strict explicit INI data handling with percent interpolation disabled, one-setting policy, local assignment/file/consumer binding and no code-body replacement. Original oracle checks run before narrow structural normalization. Tests reject duplicate/default sections, executable/unsupported data, multiple settings, aliases, rebinding, helper mutation, wrong files/consumers and changed assertions. Typed repair feedback exposes admitted INI bindings.
- Fixed both-fail checkpoint scheduling when a static repair already consumed a call: direct differential revision retains the two remaining slots. A scripted counterexample accepts on call four with fresh execution/review; the old policy cannot complete that repair. Early useful checkpoints and all strict acceptance conditions remain active. Live scope executes another repair but still does not find a passing control.
- Froze two affected development issues before calls. Preserved four first arms and eleven paid responses; logging pair is confirmed fail-pass, scope is rejected, and a guessed baseline scope oracle is caught by fixed validation. Completed mechanical exports, retrieval/control/execution audits and blank independent review/calibration materials. No fixed outcome is generation feedback.
- Fixed an analysis-only V28 calibration-index metadata omission, archived the original four-entry index and hash-bound correction, and verified packets/worksheets/labels/outcomes unchanged. Full suite 665, 25 completed report/21 calibration reconstructions, raw journal audits and latest input freeze verified. See docs/V28_INI_AND_REPAIR_BUDGET.md for exact costs and limitations.

## 2026-11-23 - Contrast-aware paired verification and broader evaluation

- Implemented V27 source-bound control evidence, bounded output/nested observations, separate control validity/citation/reasoning, contract repairs and targeted control repair. Reconstructed control source/hash and typed intervention must match; both-fail checkpoints cannot accept. Dynamic C citations preserve legacy I/T/F bytes; baseline explicitly has no control assessment. All-request replay, frozen input binding, CLI/batch/export/collection and calibration integrate the new profile.
- Added eight tests covering tampered source/control observations, rehashed request substitution, baseline isolation, fresh review after invalid control, passing/quote requirements, both-fail nonacceptance and full CLI/study integration. Full suite 655.
- Froze all eight installed approved issues, ran sixteen first arms/44 requests ($0.09266770), retained all outcomes and completed fixed checks, exports, diagnostics, retrieval/control/execution audits and blank independent worksheets. Paired 3/8 versus baseline 7/8; pair remains experimental.
- Declared and archived six matched V27 reviews with/without contrast ($0.01187615) and four adaptive low/medium effort reviews ($0.00951060). The synthetic canned control is executed only on buggy code before review and is never a benchmark/quality label. All ten raw analyses replay. Identical low-effort repr wire input changes verdict across requests; no resampling or outcome override.
- The new control gate changes the skip/cache revision path despite no aggregate success gain. Other failures expose unsupported INI construction, invalid controls on scope/JUnit, and revisions losing a target after reviewer rejection. Detailed per-case evidence and remaining implementation priorities are in docs/V27_CONTRAST_VERIFICATION.md and runs/comparison/v27_contrast_verification/paired-mechanism-analysis.json. Rechecked official reasoning/model documentation; single-case effort probes do not justify a production effort change.

## 2026-11-23 - Direct paired construction, review grounding and child drivers

- Replaced escaped before/after anchors in opt-in v24 with a typed binding selector and scalar control value. The constructor resolves named assignments through bounded literal child programs, changes one value locally with UTF-8 source spans, preserves target bytes/line counts, rejects ambiguous/no-op/unsupported edits and retains failed edit metadata plus available binding names during revision. Fourteen new tests cover nested/bytes programs, Unicode/universal line endings, oracle edits, malformed/oversized inputs, cross-process determinism and complete workflow replay. Full suite before v24: 641.
- Froze four known paired construction failures and retained eight first arms. Baseline 4/4, pair 1/4; on the same v23 subset pair was also 1/4. Executed paired generations rise from 5/9 to 7/8; old escaped-anchor failures disappear. One incorrect qualifier repairs through the catalogue, producing a confirmed skip/cache fail-pass. Bytes controls assume an unavailable diagnostic marker; JUnit controls still both fail. All 24 raw analyses replay; reports, audits, exports and eleven blank calibration packets saved.
- Found a paired review veto on a condition explicitly included in the public repr reproducer. V25 changes only full-reproducer causal review instructions. Four source-bound out-of-loop reviews on identical v24 evidence/schema retain old misaligned/new aligned/old misaligned/new aligned, without altering original acceptance. Three new tests preserve blinded evidence/schema and negative/unclear vetoes; full suite 644. Fresh v25 baseline 1/1, pair 0/1: direct buggy saferepr code makes outer reporting invalid, so the pair never reaches review.
- V26 isolates tested pytest code in named literal child programs and statically rejects direct project imports in the outer paired driver. Three new tests reject the actual failed v25 case while allowing the earlier child form; full suite 647. Fresh pair now returns a structured target failure/control pass and reaches review. It is still vetoed on the reported secondary exception, then revises to an inverted contrast; final pair 0/1, baseline 0/1. The target-only gate's lack of the paired causal witness is a next experimental hypothesis, not an excuse to waive it.
- All focused outcomes remain separate: no selected positive replay replaces a failed first arm, no original v24 decision changes, no fixed evaluation of unaccepted targets and no aggregate gain claim. Twenty-three studies/nineteen calibration sets replay unchanged. All 33 workflow analyses plus four probe reviews reanalyze exactly; latest frozen inputs remain current. Fourteen new calibration packets and quality/applicability worksheets stay blank.
- Usage across these paired changes: 37 calls/$0.07692065; cumulative 443/$0.87086875, no pending request. Unchanged 450/$2 safeguards, final-evaluation funds untouched, no image pulls/builds. The work improves control construction and observation fidelity; semantic control planning and reliable contrast-aware verification remain unresolved.

## 2026-11-23 - Repair memory, deterministic replay correction and eight-issue test

- Re-read AssertFlip's primary account of failed-refinement replanning and inspected the existing v14/v15 implementation. Added opt-in v22/v23 repair context that reuses historical execution witnesses, adds embedded-program AST diagnostics and source-bound target review metadata, warns on recurring static support limits and preserves actual child exception cues. No acceptance relaxation, extra model call or fixed/gold generation context. Eleven focused regressions initially passed; full pre-v22 suite 624.
- V22 saved fourteen first arms before a new diagnostic serialization defect stopped 7432 paired finalization: repr(list_of_AST_nodes) contains memory addresses. Preserved original code/input bundle, raw requests/responses and all arms. Interruption audit verifies 38 calls/$0.06509480 settled, thirteen replayable/finalized arms, one unauditable arm and two unstarted arms. The successful broken-repr repair and false-accepted direct-helper bytes test remain case observations, not a complete comparison.
- Fixed list diagnostics with bounded deterministic syntax. Added three regressions including two fresh Python processes on the actual failed candidate and complete checkpoint/repair artifact replay; full suite 627 passes. Extended guards to 450/$2 within the authorized $5 development allowance for a new frozen v23 all-eight comparison; original v22 paid work never resumed after correction.
- V23 retained all sixteen first arms: baseline 5/8, pair 3/8 confirmed fail-pass, zero accepted fixed failures/inconclusive checks. Bytes repairs from two literal edits to one common value binding with a public pytest subprocess oracle and conclusive fixed pass. V21's skip/cache and skip-location successes are lost; repr recovery does not repeat. Paired static rejections are 5/16, including three double-escaped missing anchors. This is no aggregate performance win.
- Audited all 47 new raw analyses (29 generations, 18 reviews). Verified exact v21/v23 context and initial request equality on all sixteen arms. Eight paired revision calls receive new repair context; one produces confirmed success. Completed reports, execution/retrieval/control audits, exports, blank independent worksheets and eighteen calibration packets. Twenty completed studies/sixteen calibration sets replay unchanged; both interrupted studies stay excluded.
- New use totals 85 calls/$0.14765015; cumulative 406/$0.79394810, no pending request. No image pulls/builds or final-evaluation spending. Next priority is robust source-bound edit construction and failed-proposal retention, then explicit replication, rather than additional generic repair prose.

## 2026-11-23 - Bounded argv support and grounded-context comparison

- Added v20 safe single-use local argv normalization with adversarial/archived-candidate/workflow coverage. All three previously rejected JUnit option edits now pass static replay, without weakening oracles. Froze a one-issue/two-arm probe: baseline 1/1, pair 0/1; both generated pairs execute but controls fail. Eight calls/$0.01378205. This is an admission fix, not a measured effectiveness gain.
- Added v21 differentiated deterministic source/test retrieval inspired by iCoRe, retaining exact buggy-only corpus, 1800-byte snippets, at most three files, prompt bytes and model/four-call budgets. Complete functions, local fixtures and imports are bounded; malformed/oversized source falls back. Fourteen new regression methods bring the full suite to 613. Real-image no-cost retrieval checks pass on all eight issues before paid generation.
- Froze and retained all sixteen v21 first arms: baseline 6/8, pair 4/8 confirmed fail-pass; baseline one false acceptance, pair zero, neither inconclusive. The pair accepts the same four issues as v19, whose old 8365 fixed result was inconclusive. Six early checkpoints yield two aligned, two misaligned, two unclear; logging repairs to strict acceptance after a misaligned early review. No overall or causal retrieval gain is claimed.
- Paired failures remain concrete: guessed fixture-scope formatting; bytes-to-string repair retaining bytes construction followed by a multi-trigger rejection; JUnit both-fail pairs; three repeated unsupported raise-to-return changes. Four of fourteen paired generations reject statically. Complete-function retrieval preserves production file selection but reduces posthoc hunk overlap from 3/10 to 2/10. Keep v21 experimental rather than promote it based on richer-looking context.
- Completed mechanical/diagnostic reports, fixed checks, execution/control/retrieval audits, exports, blank worksheets and all-call calibration packets. All 43 v21 raw analyses and eight v20 analyses replay. Nineteen studies/fifteen calibration sets replay unchanged; both new frozen bundles match current code. Original results remain untouched.
- A concurrent archive audit briefly locked the ledger during the first v20 response settlement. Preserved request/response/failure archives enabled exact wire-hash/payload/response-bound recovery, ordinary settlement of known usage and zero replacement calls. Recovery evidence is source-bound in runs/validation/v20-exact-response-recovery.json; the recovered first-call latency is unavailable. Live generation and ledger audits remain sequential afterward.
- Total new use: 51 calls/$0.08817995; cumulative 321/$0.64629795, no pending request. Call guard grows 300 to 400 for the predeclared combined 72-call maximum; dollar guard stays $1.50. Final-evaluation budget untouched. Detailed protocols, results and remaining priorities are in docs/V20_BOUND_ARGV.md and docs/V21_GROUNDED_CONTEXT.md.

## 2026-11-23 - Completed interrupted source-binding audit and checkpoint evaluation

- Implemented v19 target-quality scheduling, blinded early review, bounded repair guidance, independent artifact replay and fresh final review requirements. Ten new checkpoint tests cover acceptance attacks, stale/missing evidence, negative/positive guidance, budgets and ledger settlement. Pre-run full suite 593 passes; all sixteen earlier studies/twelve calibration sets replay unchanged.
- Froze all eight installed approved cases before calls. Retained sixteen first-run arms. Baseline 6/8 confirmed success; paired 3/8 confirmed and one subsequently inconclusive fixed result. Four early checkpoints on three cases exposed negative/positive target evidence but led to no accepted pair. JUnit had three variable-built argv rejections before execution. Same-three-issue paired count remains 2/3 versus v18; no isolated effectiveness gain demonstrated.
- Audited 45 raw responses/requests, 27 generations and 18 reviews, including checkpoint bindings. Prepared reports, execution/control/retrieval audits, mechanical exports, blank independent worksheets and eighteen calibration packets. No judgments auto-filled.
- Investigated paired 8365's apparent false acceptance and reproduced an evaluation defect: outer fixed imports used patched temporary source, but a child env containing only LOGNAME imported the installed buggy tree. Added fixed-only Popen import-environment/cwd/isolated-flag checks with an independent bootstrap marker, no environment repair or source rewriting. Six new guard tests; final full suite 599 passes.
- Resumed after automatic approval review was interrupted by the app usage limit. Completed all ten guarded fixed rechecks, reusing four preserved results and obtaining patch hashes through verify_fixed_binding for legacy registry entries. Nine targets pass; paired 8365 is inconclusive. Original manifest and fixed records remain unchanged; supplemental evidence is source-bound. Six final trusted Docker probes cover expected pass/inconclusive paths and trace/XML compatibility.
- Usage remains 270 calls/$0.55811800 local debits, no pending request; no paid requests after resumption. Cumulative guards 300 calls/$1.50, final-evaluation funds untouched. No image pull/build. Code/provenance and experiment limitations are documented in docs/V19_TARGET_CHECKPOINT.md and docs/FIXED_SOURCE_BINDING.md.

## 2026-11-22 - Broader research and architecture diagnosis

- Re-read the proposal and traced current review scheduling, retrieval, revision memory and first-run selection. Rechecked Issue2Test, ReProAgent, iCoRe, LIBRO, AssertFlip, DPIAgent, CoHarden, Google BRT Agent, a recent failure taxonomy and oracle-feedback audit against primary sources; consulted local replication code. Research findings are appended to docs/RELATED_WORK.md.
- Confirmed three JUnit failing targets without alignment review and one repeated pair AST in each of v17 and v18. Review is gated on control success, limiting semantic feedback while control construction is unresolved. No posthoc fixed evaluation of unaccepted targets or independent applicability label was fabricated.
- Identified an experiment-design gap: issue/arm/profile first-run identity prohibits repeated overlapping studies without new versions. Explicit predeclared replicate IDs are needed to measure stochastic performance without resampling favorable runs.
- Priorities: replicate-aware immutable identity and target-quality checkpoint under the same four calls; then evidence-triggered buggy-only context retrieval and distinct control-hypothesis search. Larger matched budget/backbone changes need separate ablations. Keep strict paired acceptance, all-issue denominators and frozen official-fix separation.
- This turn performed research/read-only trace analysis and documentation. No new paid calls or architecture implementation; ledger remains 225 calls/$0.47870150 local debits, no pending request, final-evaluation funds untouched. Latest implementation remains v18 with 583 passing offline tests.

## 2026-11-22 - Invariant-first control planning and repair

- Investigated the rejected logging input-dependent oracle. The control expected value coincided with a filename, so an exemption would not establish a meaningful control. Kept every oracle gate unchanged and corrected the plan toward source-supported causal interventions.
- Implemented opt-in v18 prompt-only paired changes: identify the invariant and its observation, choose an issue/source-supported non-triggering condition/configuration, avoid accidental matches and reconsider a bad intervention rather than fix assertion text around an incompatible input. Baseline/reviewer prompts, exact-edit schema, construction, settings and budgets are unchanged from v17.
- Added five integration/protocol regressions; full suite 583 passes. Declared both remaining v17 paired failures plus the first numeric success as a regression case before calls. Frozen six first-run arms all retained. Logging and 7373 pairs succeed in one generation/review each; JUnit remains both-fail. Paired 2/3 versus baseline 3/3, no false acceptance. Previous same-issue v17 pair was 1/3; unchanged baseline also improves 2/3 to 3/3 despite identical initial request hashes, illustrating stochastic variation.
- Paired static rejections fall 2/7 to 0/5; local paired cost falls $0.01939995 to $0.01393465 (about 28.2%). This is development evidence, not causal proof or superiority. All five accepted targets pass isolated fixed checks. No fallback is scored as paired success.
- Audited all 15 raw generation/review analyses and 30 API archive files. Prepared reports, execution/control/retrieval audits, exports, blank independent worksheets and six calibration packets. Sixteen completed studies/twelve calibration sets replay unchanged. No research judgments auto-filled.
- Usage 15 calls/$0.02546870; cumulative 225/$0.47870150 local debits, no pending request. No cap increase, image pull/build or final-evaluation spending. Target-only review while control is unresolved remains the next architectural hypothesis; it is not implemented here.

## 2026-11-22 - Single-target plus exact control-edit construction

- Implemented opt-in v17 pair representation, bounds, unique-anchor checks including overlaps, deterministic materialization and replay binding. Existing oracle/contrast validation, v13 revision context and v16 reference-ID review remain. Invalid edit anchors enter bounded revision; malformed protocol objects stop. No control is executed before validation.
- Nine new regression tests cover edits, boundaries, malformed objects, unchanged gates, embedded Python/list edits, repair, tampering, review blinding, baseline parity, CLI, archives, collection/calibration, batch and public-source gates. Full suite 578 passes; targeted nine pass after adding source-gate coverage. All 22 archived v16 pairs reproduce with identical findings under a posthoc representation roundtrip.
- Declared and froze four cases before calls: all three v16 baseline-only successes plus the shared-success regression case, sorted numerically. Retained all eight first-run arms. Paired succeeds on 7373/8365 but loses earlier 5227 success; JUnit remains unaccepted. Fresh baseline succeeds on 5692/7373/8365. Paired 2/4 versus baseline 3/4; same-issue historical paired was 1/4. Adaptive selection and sampling variation prevent causal/general claims.
- Paired static rejection falls 8/10 to 2/8, executed generations increase 2/10 to 6/8 and local paired cost falls about 10.5%. Both remaining rejections are resolved-expectation changes; a logger-name-dependent invariant is a candidate false rejection requiring narrow follow-up, not blanket approval. JUnit has three both-fail controls.
- All eight reviews and eight edit proposals have valid contracts. Audited all 22 raw generation/review analyses and 44 request/response files. Prepared full reports/audits/exports, blank independent worksheets and eight calibration packets. Fifteen completed studies/eleven calibration sets replay unchanged. No research judgments auto-filled.
- New usage 22 calls/$0.04073495; cumulative 210/$0.45323280 local debits, no pending request. No cap increase, image pull/build or final-evaluation spending.

## 2026-11-22 - Evidence-reference contracts and eight-issue performance audit

- Implemented v16 as one method change from v13: field-specific source-excerpt IDs resolve to exact quotations and retain raw IDs for replay. Unknown/cross-field/tampered references fail closed. Generation/revision prompts remain byte-identical to v13; v14 planning and v15 enum schema are excluded.
- Froze all eight installed approved pytest cases before paid calls and retained all 16 first-run arms. Baseline fail-pass 4/8, paired 1/8; baseline false acceptance 1, paired 0. Pair construction, not quotation handling, dominated losses: 16/22 generations rejected statically. All 11 reviews had valid contracts; no provider schema errors occurred.
- Audited all 45 paid request/response pairs against saved requests/events, response IDs and reconstructed review analysis. Prepared mechanical/diagnostic reports, execution coverage, control/retrieval audits, exports, blank independent worksheets and 11 calibration packets. No unfavorable result was regenerated.
- Fixed a real reference-runner Git ownership incompatibility with a temporary exact-path safe.directory configuration. All eight benchmark issues reproduce; 13 fail-to-pass and 35 sampled pass-to-pass transitions verify, while ten pytest-7168 fail-to-pass labels pass both revisions and remain explicitly mismatched.
- Isolated host-injected Git config in the disposable repository fixture. Full suite: 569 tests. Fourteen completed study summaries/reports and ten calibration sets replay unchanged. No model performance gain, semantic-control proof or independent-quality approval is inferred.
- Reconciled old uncertain request only after user account-usage check, using full reserved debit. New usage 45 calls/$0.08988715; total 188 calls/$0.41249785 local debits, no pending request. Default cumulative guards 240/$1.50 cover the predeclared 64-call/$0.80 maximum under the authorized $5 development budget. No final-evaluation spending, image pulls or builds.

## 2026-11-19 - Counterfactual repair, live failures and durable API diagnostics

- Traced v13 failures to cosmetic control changes and loss of detailed execution feedback when a static rejection intervened. Implemented opt-in v14 with retained generation/code-bound witnesses, AST difference cues, structural repetition memory, issue-supported counterfactual planning and prerequisite-focused target review. Primary sources include Issue2Test, ReProAgent and NIST metamorphic testing; no new agent or model-call budget was added. Thirteen new regressions; 545 tests passed before the paid cohort. All old study/calibration bytes were preserved.
- Declared/froze v14_counterfactual_development before calls. Retained all four first arms: baseline 2/2, pair 0/2, 13 calls/$0.02784990. The JUnit pair still lacked a passing control and its weakened-oracle attempt was statically blocked. The username pair used retained runtime evidence after static rejection to achieve target fail/control pass, but its final aligned review altered a backtick and exhausted contract repair allowance. This is a worse mechanical result than v13, not an effectiveness gain. Complete reports, blank worksheets and calibration packets remain saved.
- Declared v15_quote_contract_development on the exposed username issue to test exact excerpt enums based on official Structured Outputs documentation. Ten new regressions passed; all 555 tests passed before freezing. Two paid generations settled ($0.00395555), then the review was rejected with HTTP 400/invalid_json_schema. The precise incompatibility is unknown because the old adapter discarded detailed provider errors. No complete arm was written, the paired arm never started and no resampling occurred. Diagnostic: runs/validation/v15-quote-contract-interruption.json. V15 stays experimental; its original frozen inputs are preserved.
- The interruption exposed a data-loss risk for earlier completed responses. Implemented exclusive request/response/failure archives with response persistence before settlement, credential redaction and bounded typed HTTP diagnostics. Both paid CLI paths enable them. Six new regressions pass; a batch simulation now uses a temporary ledger rather than the real project ledger. Final suite: 561 tests. No further paid calls were made after the error. Existing uncertain-charge/no-retry guards remain intact; reconcile_pending requires independent account-usage review and was not invoked.
- Default call cap grew from 144 to 160 for the declared eight-call v15 maximum; $1 local dollar cap and final-evaluation allowance remain unchanged. Current journal: 143 calls/$0.31214870 settled debits, one pending request with $0.010462 reserved estimate and unknown actual charge. No final-evaluation funds spent. Docs/V14_PROTOCOL.md and docs/V15_PROTOCOL.md distinguish supported mechanisms, failed live results and remaining limitations.

## 2026-11-19 - Frozen v13 development test and additional pytest issue

- Declared v13_revision_development on exposed pytest-5692 and previously unused pytest-8365 before paid requests. Explicitly acquired one digest-pinned image and registered 8365 only after exact buggy-source and official-fix environment smoke passed. Selection used public report fields, not gold test/patch content. The public Windows issue was reproduced on Linux using a username containing '/'; independent semantic applicability remains for review.
- Frozen inputs SHA-256: 7d8ef224939eadb3fbd1ac8d7c399df99862534888087c2e3aac9108e9e9a720. All four first-run arms were retained. Baseline 2/2 fail-pass; differential 1/2, with no accepted target failing its fixed check. JUnit baseline repaired a wrong-root assertion after negative review; its pair repaired XML traversal/static structure but still lacked a non-triggering control and remained unaccepted. Both new-issue arms succeeded in one generation plus review.
- Three paid revisions exercised runtime, static and negative-review guidance. No review-contract invalidity occurred. Summed model latency: 90.376 seconds; recorded test runtime: 18.530 seconds excluding some orchestration overhead. Total 11 requests/$0.01916600 in local estimates. Journal 127 calls/$0.28034325, no pending request. Raised only the cumulative call cap to 144; dollar cap stays $1 and final-evaluation funds are untouched.
- After generation, reference validation verified all three declared fail-to-pass tests and ten sampled pass-to-pass tests across buggy/fixed revisions. Prepared source-bound mechanical/diagnostic reports, explicit execution coverage, retrieval/control audits, exports, a blank uncertainty-aware worksheet and four calibration packets. No judgments were auto-filled. See docs/V13_DEVELOPMENT_RESULTS.md; this small adaptive cohort does not establish paired superiority or isolate prompt effects.

## 2026-11-19 - Revision memory and prompt consolidation

- Reviewed the live revision path and found latest-feedback-only context, accumulated overlapping prompt rules and no explicit remaining-call guidance for the generator. Added deterministic bounded attempt memory: generation state, static finding codes, member outcomes, review states and source-only repeat fingerprints. Historical reviewer prose and older candidate bodies are not duplicated; current detailed evidence remains. The baseline has no control evidence, and target-only review receives no revision history.
- Rewrote v13 revision prompts around first unmet prerequisite, minimal coherent repair, retention of earlier fixes and final consistency checks. Baseline instructions shrink from 4,217 to 2,917 characters and pair instructions from 7,711 to 4,215 versus v12. These are instruction-text reductions, not measured cost or effectiveness gains. New history has bounded overhead. No additional model calls or reflection agent were added.
- Runtime and artifact audit reconstruct the same memory and budget guidance. Input archives bind the new module and prompt bytes. This is prospective v13 polish before any v13 paid declaration; legacy v1-v12 behavior and artifacts are unchanged. Self-Refine/Reflexion inform the design without claiming their results or reproducing full algorithms. Details and remaining shortcomings: docs/REVISION_POLISH.md.
- Ten new regressions cover both arms, static/runtime/review repair, multi-attempt memory, repetition, remaining allowance, accepted/rejected replay, tampering and immutability. All 532 tests pass. Eleven archived studies and seven calibration sets replay byte-for-byte; Python 3.10 grammar checks pass. No paid calls or new Docker executions; ledger remains 116 calls/$0.26117725 with no pending request and final-evaluation funds untouched.

## 2026-11-19 - Execution-report integrity fixes

- Reproduced two false-acceptance paths in the shared JUnit parser: UTF-16 DTDs bypassed the ASCII byte guard, and negative suite counters could cancel across suites to yield a pass. Added an encoding-aware TreeBuilder doctype rejection callback and per-suite counter/result checks before aggregation.
- Rejected inconsistent optional wrapper totals, unexpected root tags and hidden nested suite/testcase/result elements. Bounded counter conversion to 32 characters and normalized unknown XML encodings into recorded execution errors instead of uncaught LookupError. Valid Unicode reports, empty sibling suites and escaped XML output remain supported.
- Bound the JUnit parser and bounded-process hashes in new v13 input archives; historical bundles remain unchanged. Added 12 regressions, including all-profile invalid-report execution checks and implementation-drift detection. All 522 tests pass.
- Six trusted fixtures passed legacy/v13 outcome and exit parity in twelve fresh containers. Evidence: runs/validation/v13-xml-5459f70fab28f52e, with prior validation retained. Cache replay needs no containers. All eleven mechanical studies and seven calibration sets remain byte-identical. No paid calls, image pulls or builds; journal remains 116 calls/$0.26117725, no pending request. See docs/JUNIT_RESULT_INTEGRITY.md for the standard-library basis and scope limits.

## 2026-11-19 - Runtime XML oracle-prerequisite evidence

- Implemented opt-in v13 snapshots at direct candidate ElementTree.getroot call sites, recording source line, root tag, attribute names and immediate child tags under strict count/byte bounds. Return identity and original exceptions are preserved in the tested ordinary APIs. Custom element/mapping/string callbacks are avoided; large names are bounded before encoding. Unsupported or absent observations remain inconclusive.
- Passed structured observations separately into target-only alignment review, generation repair and independent packets. They cannot satisfy failure quotations or change mechanical classification. Added artifact replay, source-line/schema binding, versioned prompts and all workflow integration while retaining the legacy bootstrap and default fixed-evaluation path.
- Added 21 regressions (510 tests total). Six trusted cases ran under v5/v13 in twelve fresh containers using the existing image: wrapper, direct suite, wrong-root KeyError, malformed XML, no XML and actual nested pytest XML. All outcomes/exits matched. The nested report exposed testsuites/no root attributes/a testsuite child. Saved source-bound evidence is runs/validation/v13-xml-16dffa443b498275; an audited replay used zero new containers. Earlier validation is retained under its original code hash.
- All eleven archived mechanical studies and seven calibration sets replay byte-for-byte. Python 3.10 grammar checks passed. No paid calls, image downloads or builds occurred. Journal remains 116 calls/$0.26117725, no pending request; no final-evaluation budget used. See docs/V13_PROTOCOL.md for limitations: this is bounded prerequisite context, not a semantic oracle or new model-effectiveness result.

## 2026-11-19 - Bounded review recovery and oracle-cue polish

- Implemented v12 output-contract recovery inside the core generation loop. A completed, accounted invalid JSON/schema/quotation response may receive one correction request using the same target and execution evidence plus bounded local validation codes. No test rerun or replacement generation occurs. Original invalid responses remain charged/archived; corrected negative verdicts are not automatically retried. Incomplete/refused/unknown-usage/transport failures stay terminal, and quote checks and per-arm budgets are unchanged.
- Replayed recovery independently in the artifact auditor, bound every call to the original generation/evidence, and tested that both the invalid review and its correction must have ledger settlement before accepted-target finalization. Call/output-token exhaustion, last-slot repair, repeated invalidity, fabricated feedback, skipped required repairs and extra attempts fail closed.
- Added deterministic bounded XML-root source cues to review context and blinded calibration packets. Cues are explicitly advisory, source-bound and not runtime observations; they cannot be quoted as failure evidence or certify an oracle. They address the observed unsupported suite/root assumption without hard-coding benchmark fixes.
- Fixed calibration coverage to count distinct reviewed generations rather than subtracting review calls from generation calls. Both reviews remain separate call-level packets; duplicate assessments are not independent issue samples. Six earlier calibration sets reproduce exact original indices, worksheets and packet bytes.
- Added nineteen regressions; all 489 offline tests pass. The ten earlier mechanical studies replay unchanged. Frozen inputs, CLI, batch/source gates, collection, reports, exports, finalization and calibration support v12 while retaining legacy behavior.
- Froze one reused representation issue before paid requests. Docker was initially stopped and the no-cost preflight blocked sends; starting the installed engine and rechecking passed. Completed two first-run arms: baseline fail/pass with two calls, pair unaccepted after static revision and valid Misaligned review with three calls. No live invalid review occurred, so the paid probe does not demonstrate contract-repair effectiveness; XML-cue effectiveness also remains unmeasured.
- Saved reports, diagnostics, execution coverage, retrieval/control audits, blank independent quality/viability materials and two calibration packets. New usage five calls/$0.01141040 local estimate; journal 116 calls/$0.26117725 local debits, no pending request. No cap increase, image pull, install or final-evaluation spending. See docs/V12_PROTOCOL.md for exact selection, implementation limits, hashes and results.

## 2026-11-18 - Core control/repair and oracle-review implementation

- Implemented v10 within the proposal's core generation loop: deterministic buggy-only repair hypotheses retain both members' nested witnesses, distinguish both-fail/both-pass/inverted/mechanical contrasts, and avoid asserting semantic causality. Both arms receive prerequisite/oracle planning; target-only review sees the full already-captured 1,000-character nested tails (eight maximum; failure_text bounded at 14,000) and keeps exact quote binding.
- Added one bounded direct positional pytest option/value contrast. Preserved every other operation, setup, argument and oracle with v6 checks. Integrated new profiles through CLI, batch, public-source gates, frozen inputs, collection, reports, finalization, exports and calibration. Added twelve v10 regressions; 463 tests passed before its paid run.
- Froze all four unaccepted v9-pair issues before v10 calls. Completed eight arms: baseline 2/4 and paired 2/4, one baseline false acceptance, no paired false acceptance, and five conclusive accepted-target fixed checks. Pair succeeds on logging and representation; fixture and JUnit pairs remain unaccepted. Baseline representation stopped on invalid quotes; JUnit retained a false XML-root assumption. Twenty requests/$0.03848055 local estimate. This adaptive comparison does not establish general effectiveness.
- Actual v10 testing found KEY=VALUE CLI strings being parsed as embedded Python assignments. Fixed this only in v11's recognized direct positional pytest configuration context with the same literal key and unchanged remaining code. Arbitrary string programs, variable-built argv, changed keys/operations/oracles and multiple trigger edits remain rejected. Added seven regressions, including the exact false rejection, unsafe alternatives, full workflow/archives/calibration and prospective source gates; full suite 470 passes.
- Froze a separate two-arm v11 JUnit probe. Baseline revised after Misaligned review and passed fixed evaluation; pair stayed unaccepted (one unsupported variable-built argv, then two both-fail pairs). Seven requests/$0.01359430. Both outcomes and v10's earlier failures are retained; no unfavorable arm was replaced or acceptance rule weakened. Six total accepted-target fixed checks across both studies are conclusive.
- Collected reports, diagnostics, execution coverage, retrieval/control audits, mechanical exports, blank uncertainty-aware quality/viability worksheets and nine all-review-call calibration packets across v10/v11. All ten studies replay exactly; no real independent judgments were filled. Latest input bundle is current; older archived implementation hashes remain historical.
- Combined new usage: 27 calls/$0.05207485 local estimate, no pending request. Journal: 111 calls/$0.24976685 local debits, same 120-call/$1 cap. No image pulls, installs, budget increases or final-evaluation spending. See docs/V10_PROTOCOL.md and docs/V11_PROTOCOL.md for selection, exact settings, outcomes, resource comparisons and remaining gaps.

## 2026-11-18 - Reference-test validation and benchmark metadata fixes

- Added an evaluation-only reference loader, trusted pinned-container executor and preview-by-default study command. Every FAIL_TO_PASS ID plus the first five valid PASS_TO_PASS IDs is frozen before execution. Reference test patches are applied to both exact archived base trees; only the fixed revision receives the pinned source fix. Imports, exact parameterized node IDs, collection, all test phases, exits, deadlines and output limits are checked. Gold data never enters generation or revision feedback.
- Fixed explicit handling of three pytest-5227 PASS_TO_PASS progress fragments; exclusions retain their exact bytes, other malformed IDs are rejected, and FAIL_TO_PASS is never filtered. Found 7168's eleven listed failing tests contain only one observed failure before the fix under a complete non-crashing reporter run; all eleven pass afterward. Kept issue reproduction separate from exact-label agreement. The cohort command returns 1 because the mismatch remains, while all_issues_reproduced is true.
- All six issues reproduce. The final configuration runs 46 selected tests on each revision: 11 fail/35 pass on buggy code and all 46 pass on fixed code. All 25 sampled PASS_TO_PASS cases are preserved. These are exposed development issues and bounded reference checks, not full repository-suite validation or new held-out evidence.
- Fixed a runner assembly mistake caught by initial containers and added complete-script compilation before Docker. Preserved those setup failures. Normal traceback formatting then reproduced pytest's own representation INTERNALERROR; the final consistently declared --tb=no policy records the underlying failing call without recursive reporter failure. Earlier evidence remains in separate implementation-bound directories.
- Added immutable per-revision persistence, declaration/result hashes, source/plan freshness guards, a scheduler lock and evidence-replayed caching. Repeating the final run was verified to start zero containers and produce identical results. Eighteen regressions cover malformed inputs, contamination, pinned fixes, missing/duplicate tests, phase/exit errors, identity and transition mismatches, transport failures, no-write previews, tampered evidence and mid-run code changes. Full suite: 451 tests pass.
- Rechecked SWT-Bench, Issue2Test and AssertFlip, and read recent failure-taxonomy and oracle-audit preprints. Their relevant foundations and limits are documented in docs/REFERENCE_VALIDATION.md and docs/RELATED_WORK.md. No new generation-effectiveness claim is made. Control construction, oracle derivation, independent quality/calibration, bounded CLI edits and retrieval remain substantive priorities.
- No model calls, image pulls or package installs. Existing paid results and budgets are unchanged. Final declaration: ac72ce0413fb13e7472609defc47475721f04d01ca5f1c11a1012cbffa0265a7. See docs/REFERENCE_VALIDATION.md for commands and the exact retained discrepancies.

## 2026-11-18 - Six-issue broader v9 development testing

- Declared all approved issues except the repeatedly tested 7432 before calls, froze exact inputs and unchanged per-arm v9 settings, and passed pinned buggy/fixed environment checks plus matched context/budget preflight. Preserved every first run, rejection, fixed failure and source-bound result.
- Completed twelve arms with 29 paid calls/$0.05075930 in local usage estimates. Baseline: 3/6 fail-pass, six accepted, three false acceptances. Differential: 2/6 fail-pass, two accepted, four review-budget stops. Eight accepted-target fixed checks were conclusive. These exposed development issues are not final or held-out evidence.
- Prepared mechanical/diagnostic, retrieval/control/oracle and explicit execution audits, two mechanically exported targets, blank uncertainty-aware quality worksheets and ten blinded all-review-call calibration packets. No real independent judgments were supplied. Exact rerun of all seven earlier mechanical studies passed.
- Raised only the default shared call cap from 60 to 120, preserving the $1 local dollar ceiling, journal history and all per-arm budgets. Added a regression for retained history, dollar enforcement, custom old limits and exact default-call boundary. Full offline suite: 433 tests. Journal after this batch: 84 calls/$0.19769200, no pending request; estimates/debits are not provider billing.
- Findings and prioritized follow-up are in docs/V9_BROADER_DEVELOPMENT.md. Control generation, reviewer disagreement, unsupported format/XML assumptions and bounded CLI edit/retrieval limitations remain substantive work. No v9 protocol was changed during this cohort; the separate final-evaluation budget remains untouched.

## 2026-11-18 - Execution denominator and quality-uncertainty fixes

- Added source-bound offline execution coverage for all saved profiles. Reports separate generation calls from reviews, parsed candidates, actually executed/executable targets, both-member executable pairs, any-executable issues, and executable last-generated targets. Empty conditional denominators are null; the historical IssueResult flag and primary summaries are unchanged. Real v4 data demonstrates the distinction: differential historical executable flag 3/3 versus executable last-generated targets 2/3.
- Added Yes/No/Unclear target and control review import. Unclear is stored explicitly as a string, separate from null/not-applicable and true/false. Summaries count only explicit true approvals; negative and uncertain labels remain distinct. Reports show unresolved quality-adjusted pairs and confirmed successes within them instead of silently counting uncertain pairs as failures. Known negative criteria resolve nonqualification even if another judgment is unclear.
- Reviewed export now requires literal true alignment/applicability and positive viability. Truthy uncertainty strings cannot qualify a target. Uncertain exclusions are labeled explicitly; contradictory positive control/unclear viability remains rejected. Historical binary summary/report shapes are retained when no unclear judgments occur.
- New opt-in worksheet generation writes a separate review_uncertainty_template.md, preserving original packets, existing worksheets and provenance. Offline finish_study flags generate both uncertainty worksheets and explicit execution coverage. Prepared blank worksheets for v4/v9, without filling any real judgments.
- Added 19 regressions (432 total) for stale final-candidate flags, request-role separation, skips/errors/timeouts/inconsistent exits, empty denominators, Unclear import/report/export, viability consistency, real collector/CLI integration and safe idempotent outputs. All pass. Historical mechanical reports/summaries and the v2 AI-reviewed outputs reproduce unchanged. V9 frozen generation inputs still match current code/prompts/settings.
- No API keys, paid calls, image pulls or Docker operations were needed. See docs/MEASUREMENT_AND_UNCERTAINTY.md. Remaining work is independent review and broader prospective evaluation, control-review disagreement analysis, and the final research deliverables.

## 2026-11-17 - Priority fixes with real v7-v9 development runs

- Fixed a reproduced proposal mismatch: revision after a misaligned/unclear review now retains bounded target execution observations and control observations in the paired arm, alongside review guidance. Reviewer requests remain target-only; replay reconstructs both-arm feedback and rejects removed/changed evidence.
- Added bounded, non-executing AST contrast checks: reject changed operations/imports/shared structure and multiple literal deltas. Recognizable embedded Python is analyzed recursively; comments/formatting cannot substitute for a trigger. Conservative syntax restrictions and dynamic/opaque cases are documented rather than claimed as semantic proof.
- The frozen v7 live development run used five calls ($0.00820515 local estimate) and accepted neither arm. It exposed over-rejection of natural optional CLI-list removal and quote-contract usability problems. V8 separately permits one literal list/tuple insertion/deletion, preserving all remaining structure, and requests short exact quotations.
- The frozen v8 run used five calls ($0.00675020): baseline review stopped on quote binding; paired target was accepted and passed the official fixed revision. Inspection showed that the baseline quote really existed in nested captured output, but validation only allowed outer failure_text, whose subprocess repr was abbreviated. V9 fixes that evidence-contract mismatch by including the existing bounded direct nested excerpts in quotable failure_text; V7/V8 evidence is unchanged during replay.
- The frozen v9 run used five calls ($0.00706005): both arms received valid aligned reviews; baseline failed the fixed check and remains a recorded false acceptance, while differential achieved fail/pass. First pair generation expected source line 3 in both members; the control reported line 2. Buggy-only differential feedback led to the shared expectation being corrected to line 2 before acceptance. No fixed outcome was used as generation feedback. This is investigator mechanism evidence on a reused issue, not independent review or a general improvement result.
- Each version had a pre-call frozen input bundle, matched resource limits, first-run retention, actual pinned Docker executions and separate finalization/collection/export. CLI, cohort/source gates, archival, collection, reports, packets and calibration support v7-v9. Credentials stayed in ignored .env. No image pulls, budget-cap increases, favorable-run replacement or automatic API retries occurred.
- Added 30 regressions (413 total), including contrast false-positive cases, operation changes, embedded programs, feedback replay, the real nested-quote defect, v8/v9 CLI, archives, source gates and full study integration. All pass. Source/scripts parse with Python 3.10 grammar. Historical mechanical summaries/reports are preserved.
- Prepared five all-call calibration packets across v7-v9 and four target/control/viability packets for v9, plus blank worksheets. No real quality labels were filled automatically. The user confirmed a $5 provider limit and authorized $5 testing plus a separate $5 final evaluation. Current session cost is $0.02201540 in local estimates, not a provider billing statement; the original $1/60-call journal remains unchanged and has five calls left.

## 2026-11-17 - All-call v7 review calibration

- Implemented a missing evaluation path: accepted-only independent packets could not assess useful candidates withheld by the in-loop gate. `scripts/calibrate_study_reviews.py` now prepares blinded same-evidence packets for every review call in an audited frozen v7 study, including intermediate, rejected, unclear, invalid and budget-stopped cases. Unreviewed generations/runs remain explicit coverage counts. It performs no model or Docker operations.
- Added strict source/manifest/evidence/packet bindings, complete named reference worksheets with explicit aligned/misaligned/unclear judgments, up to ten reviewers, retained original rationales, per-arm decision tables and pairwise disagreement counts. Invalid reviews and resource stops stay separate; empty denominators yield null. Call-level comparisons are reference assessments, not ground truth or independent issue samples, and do not change primary outcomes or exports.
- Calibration output archives the exact evidence, template, private answer index and original completed worksheet bytes even without an earlier prepare/write. Writes are exclusive/idempotent and reject linked ancestors or conflicting outputs. Reviewer identity/independence/blinding cannot be established by software; hand off only packets and the blank template before judgments.
- Integration tests exposed a v7 replay defect: serialized JSON key reordering changed a redundant payload hash calculation. Replay now compares canonical JSON values against the reconstructed original request and its original expected hash. It still rejects changed values/types/hashes, and the frozen artifact hash still binds exact archived bytes.
- Added 15 regressions (383 total). All pass, including a real frozen-study collector fixture, duplicate/unknown/unbound judgment rejection, packet/source tampering, uncertainty, multiple reviewers, empty coverage and CLI archival. Python 3.10 syntax checks passed. Frozen v1-v4 summaries and reports reproduce unchanged; historical profiles are correctly excluded from v7 calibration. No paid calls, Docker operations or real reference judgments were made in this pass. See `docs/V7_REVIEW_CALIBRATION.md`.

## 2026-11-17 - V7 retrieval and workflow hardening

- Re-read the proposal and current implementation gaps. Reproduced a retrieval defect: a content-only match in a generically named source file was excluded unless its filename already matched. V7 now ranks exact buggy Git blobs with bounded full-report BM25, explicit identifier/definition, path and CLI-option signals. This adapts Issue2Test's relevant-context principle using established lexical retrieval, without extra model calls or changes to the target/control research intervention.
- Preserved the exact v2-v6 retrieval script. V7 returns at most two source files and one existing test, with original line numbers/blob hashes and at most 1,800 UTF-8 bytes per snippet. Anchor selection prevents filler from truncating away the match. Regular-blob, corpus/file-size and batch-response checks bound reads. Exact context/file allowlists reject duplicate/absolute paths and injected metadata before generation and during replay.
- Fixed scheduler/auditor parity: saved v7 traces cannot generate without reserving a review slot, even for static rejections. Replay checks unused revision prompts against runtime bounds. Pair execution rejects boolean iteration numbers. Skipped targets now terminate both arms instead of allowing baseline-only revision spending.
- Added 20 regression tests (368 total), including an actual disposable Git history where HEAD and dirty code differ from the approved base, giant/symlink blob exclusion, content-only selection, full-report identifiers, prose noise, deterministic selection, UTF-8/passage bounds, both CLI dispatches, and trace tampering. All pass. Frozen v1-v4 summary/report regeneration matches saved outputs.
- The final trusted pinned pytest-7432 Docker rehearsal found `src/_pytest/_io/saferepr.py`, `src/_pytest/assertion/rewrite.py`, and `testing/io/test_saferepr.py`; its scripted aligned/unclear cases passed the controller and auditor. A transient image-inspection failure was followed by a successful read-only image check and rehearsal. No API calls or image pulls. This is a synthetic harness check, not benchmark or model-effectiveness evidence. See `docs/V7_RETRIEVAL.md` for settings and remaining validation.

## 2026-11-16 - V7 shared-budget issue-alignment review

- Added a separate target-only review request after mechanical eligibility, adapting the issue/test/failure review principle in Issue2Test and ReProAgent. Review verdicts are aligned, misaligned or unclear. An aligned verdict requires exact issue/test/failure quotes bound locally to the evidence. Unclear/misaligned reviews guide revision; fabricated evidence, malformed JSON and refusal do not produce acceptance.
- Both arms share four total generation-plus-review calls, the existing token/cost limits and durable sender/ledger. A final generation is not sent unless a review call slot is available. Remaining token/cost constraints can still leave a candidate unreviewed; such a target is rejected. No automatic transport retries or extra classifier budget were added.
- New v7 events record every model call, its exact public payload/hash, source/evidence bindings, usage and sender latency. The auditor reconstructs requests, revision feedback, budgets, execution decisions and reviews. Fixed checking requires every generation/review event to be settled. Review events do not duplicate test runtime.
- CLI commands, distinct artifacts, prompt/schema mirrors, frozen input settings, source/cohort gates, batch execution, collection, reports, independent packets and target exports support v7. Collection rejects mismatched arm resources or drift from frozen issue/prompt/resource settings. Reports distinguish generation/review calls, token-derived costs and request latency. Independent packets omit the in-loop verdict to reduce anchoring.
- Added 21 offline tests (348 total), covering both CLI arms, aligned/unclear/misaligned/invalid reviews, evidence injection/tampering, truncation, call-slot reservation, token exhaustion, provider overrun, no transport retry, all-call ledger settlement, complete study collection and separate review blinding. All pass. Python 3.10 syntax checks passed for new modules.
- `python scripts/smoke_v7_review.py --run` passed fixed trusted fixtures in fresh pinned containers with scripted reviewer replies. Aligned allowed acceptance; unclear prevented acceptance. Both records passed audit. This is synthetic orchestration evidence, not a real model review-quality result or benchmark success. No paid calls or image pulls were made.
- Re-audited pilot_v1, v2_four_issue, v3_oracle_probe and v4_holdout: saved summaries and mechanical reports reproduce unchanged. See `docs/V7_PROTOCOL.md` for provenance, budget semantics and remaining evaluation work.

## 2026-11-16 - V6 bounded oracle validation

- Added a bounded, non-executing abstract interpreter for supported oracle data flow. It catches conditional/aliased expectation changes, changed exception/match expectations, known assertion bypasses and constant oracles. Assignment versions prevent stale aliases from masquerading as current input values. Input-field coincidence checks model only supported records, not arbitrary constructor semantics.
- Negative subprocess-output assertions now require an explicit preceding status precondition for the same process. Both arms receive the rule. Supported flow includes run/Popen aliases, stdout/stderr concatenation, formatting, containers, simple wrappers and wait() status checks. A narrow single-literal actual-call input change is accepted without weakening fixed expectations or operators.
- New v6 CLI/prompts, distinct artifacts, cohort/source gates, batch commands, input archives, complete saved-trace validation, reports and review/export paths are wired through. V6 archives hash the new analyzer. Review packets expose bounded nested evidence and a checklist adapted from issue/test/execution review; independent review remains mandatory for quality claims.
- Prior-work design and limits are documented in `docs/V6_PROTOCOL.md`, citing ReProAgent's triadic review, Li/Offutt's oracle/revealability analysis and CoHarden's limits of fail-pass. No claim of replicating their full systems or proving semantic validity is made.
- Added 38 tests (327 total), including positive input-relative cases, known v4 concerns, false-rejection checks, aliases/rebinding, unsupported control flow, resource bounds, both CLI arms, matched baseline repair, tampered histories, frozen input hashes, source/batch/review integration and retrospective auditing. All pass; new modules also parse with Python 3.10 grammar.
- `scripts/smoke_v6_oracles.py --run` passed the trusted pinned-image harness: an unguarded pair was statically rejected; a guarded control with a passing inner test failed its status precondition; a pair with both inner diagnostics remained mechanically usable. This is synthetic harness evidence, not a benchmark/model outcome. No API call or image pull occurred.
- `scripts/audit_study_oracles.py` provides a separate source-bound retrospective screen. The final v4 screen is `runs/comparison/v4_holdout/oracle-screen-v6-75708fefca9d4bd1.json`; earlier development screens have their own analyzer hashes. Existing v4 outcomes are unchanged. Fresh v1-v4 collector summaries and mechanical reports match their saved outputs.

## 2026-11-16 - V5 candidate-error repair

- Addressed review items I1/I2 for observed setup and collection errors. A new bounded hook records the outer pytest error phase; the adapter requires a consistent one-case JUnit error and exit code. Output text alone and exit code 2 alone cannot trigger repair. Unknown errors, teardown errors, timeouts, malformed results, and mixed infrastructure failures remain terminal.
- Both arms use the existing four-call/token/cost limits, v4 static checks, exact buggy context and isolated executor. New prompts ask for import/fixture/setup repair without skipping, swallowing errors, installing dependencies or weakening the oracle. The design builds on Issue2Test's targeted repair principle, without claiming its full semantic classifier or ranking pipeline.
- Added v5 CLI commands and distinct artifacts; extended source-bound input freezing, prospective cohort declaration/GitHub verification, batch preflight/execution, saved-history auditing, collection, reporting, review viability and provenance-gated exports. Input archives also bind the execution model and auditor for v5.
- Added 18 offline tests (289 total), including both mocked CLI arms, bounded recovery, infrastructure precedence, budget exhaustion, tampering, legacy behavior, batch routing, input archives and study/review integration. All pass.
- `python scripts/smoke_v5_repair.py --run` passed trusted setup-error, collection-error, ordinary-pass and assertion-failure fixtures on the pinned pytest-7432 image. This is a synthetic harness check, not benchmark/model evidence. The script previews without Docker by default.
- Fresh collector audits and rendered mechanical reports for pilot_v1, v2_four_issue, v3_oracle_probe and v4_holdout match their saved outputs. The v5 protocol, evidence, limits and remaining priorities are in `docs/V5_PROTOCOL.md`.

## 2026-11-12 - V4 policy and held-out SWT-Bench onboarding

- Added a separately versioned v4 generation policy that rejects a changed assertion-only expected literal before execution. It addresses the specific oracle evasion observed in the v3 pytest-5221 probe while leaving v1-v3 saved decisions frozen. The v4 saved-run auditor rechecks every attempted revision and rejects relabeling a v3 accepted pair as v4. New v4 pair prompts and matched baseline prompts are wired through the CLI, batch runner, collector, review packets, reports, and exports.
- Declared a three-issue previously unused pytest SWT-Bench Lite set in `config/studies/v4_holdout.plan.json`. Downloaded and checked exact local benchmark images for pytest-5227, pytest-5495, and pytest-5692, then registered their base commit, image, and official patch hashes after trusted no-API smoke tests. Pytest-5413 was initially selected, but its currently published image conflicted with an existing audited source binding; it was excluded before any generation and replaced by the next unused issue ID. The selection and reason are documented in `docs/V4_HOLDOUT_PROTOCOL.md`.
- Raised the local project call ceiling from 40 to 60 while retaining the $1 local estimate cap and explicit live/provider-limit gates. The full three-issue v4 preflight passes: all images and bounded source contexts are ready; 30 call slots remain against a 24-call worst case; no request is pending. No v4 model request was sent.
- The v4 mocked live CLI path, versioned static rejection and saved-run history checks pass. The full offline suite passes 232 tests; frozen v2 and v3 studies re-collect unchanged, and `git diff --check` reports no whitespace errors.

## 2026-11-12 - Paid v3 oracle probe and post-run audit

- Confirmed Docker's Linux engine, pinned image, source context, available local call budget, and the previously confirmed provider spending limit before a declared one-issue live probe. The baseline used one model call and the differential arm two. Both targets failed on buggy code and passed on fixed code; the differential control passed on buggy code. The three calls added a local usage estimate of $0.00622975. No pending request remains.
- Inspected the accepted pair and found that its control weakened the expected output from `scoped_fixture [session scope]` to `scoped_fixture`. The frozen mechanical result is retained, but the control's applicability is not established. Added an offline assertion-binding audit that flags this case, recorded its source-bound finding, and prepared target-first review materials. Detailed result: `docs/V3_ORACLE_PROBE_RESULTS.md`.
- V3 preflight remains unchanged for reproducibility of its saved run. A new versioned policy is needed before relying on the strengthened check in future generation. No additional paid calls were made after this finding.
- Verified the collected study again without API calls. All 228 offline tests pass; `git diff --check` found no whitespace errors. The ledger has 30 settled calls, $0.10329005 in local usage estimates, and no pending request.

## 2026-11-10 - Separate-context AI review integrated

- Verified the completed eight-target/four-control worksheet against the frozen manifest, packets, and source hashes. Compared the reviewer's stated code differences with the four actual candidate diffs; B, D, F, and H descriptions match. The user reports that the reviewer had no prior chat context and received targets before controls. The saved responses support the staged account, but the complete external transcript and exact model snapshot are unavailable. This is an AI review by GPT-6 (Codex), not human evidence or model-family diversity.
- Corrected the review writer to require `--review-kind ai|human`, preventing the completed AI worksheet from being mislabeled as human. Preserved the review bytes under `runs/comparison/v2_four_issue/ai_quality_review.jsonl` (SHA-256 `e593f772d30747593bb6704a58730cea29a540ea0c5f58b0b5e2e08b72cb36cf`), revalidated the importer, and re-collected the source-bound summary without changing mechanical results.
- The AI quality review reports baseline 3/4 issue-aligned fail-pass and differential 4/4 issue-aligned fail-pass, but only 3/4 differential pairs with applicable controls. Under this criterion the quality-adjusted paired table is both 2, baseline-only 1 (pytest-5221), differential-only 1 (pytest-7432), neither 0. Rendered a separate reviewed report and exported only the three differential targets with applicable controls according to this reviewer. The export command now requires `--review-kind` with `--reviews` and records `ai` in its provenance metadata and directory name. No API or Docker request was made.
- Final checks: **177 offline tests pass**; all three AI-reviewed exported Python files exactly match their frozen target hashes and are labeled `ai`; the spend ledger remains at 27 settled calls with no pending request.
- Midterm-safe demonstration: two real issues have complete model-generated buggy-fail/control-pass/fixed-target-pass results. Pytest-7373 took one revision; pytest-7432 has two successful runs. No comparative performance claim is supported.
- Paused-work summary and next-session safety gates: `docs/PAUSE_HANDOFF.md`.

## 2026-11-10 - Source-dependent control oracle audit

- Added a conservative offline `audit-run` finding for a pair whose assertion reads generated source text while that file's literal content changes between target and control. This detects an oracle that may change meaning despite identical assertion syntax. It is a review flag, not a semantic verdict, and is not added to frozen v2 preflight.
- The finding appears on the frozen pytest-5221 differential pair and on none of the other three v2 differential pairs, agreeing with the separate-context AI review's concern. Added focused positive and negative AST tests. Prepared `docs/V2_HUMAN_REVIEW_TEMPLATE.md` with all twelve verified packet links and no AI answers, so a human review can be recorded separately with `--review-kind human`. No API or Docker request was made.
- The full offline suite passes **181 tests**, `git diff --check` finds no whitespace errors, and the ledger remains at 27 settled calls with no pending request.

## 2026-11-10 - Bounded nested pytest collection evidence

- Extended the v2 trace to recognize simple `python -m pytest` or `pytest` shell-command strings, while excluding shell operators that could launch more than one process and non-Python executables that happen to receive `-m pytest`. The trace now records `reported_collected_count` only when captured pytest output explicitly states `collected N items` or exit 5 reports `no tests ran`. Frozen traces without this optional field remain auditable.
- Added bounded validation for the optional count in live container responses and saved run audits. Focused tests cover counts, missing counts, malformed values, and conservative shell-string recognition. Both no-API pinned-image rehearsals passed: direct `Popen` and simple `shell=True` each yielded one nested exit-5 event with reported count 0 and the expected revision diagnosis. No model request or image pull/build occurred.
- The full offline suite passes **179 tests**. Both frozen v1 and v2 manifests still collect without changing their saved summaries, and the scripted no-API v2 baseline/pair/fixed pipeline rehearsal still passes. This trace improvement applies only to future v2 execution evidence; it does not rewrite the frozen live runs.

## 2026-11-10 - Exact final-target export

- Added `target_export.py` and `scripts/export_study_targets.py`. The command re-audits the study, selects only differential targets with buggy-fail/fixed-pass outcomes, and exports each exact frozen Python source plus a provenance JSON. Mechanical exports are labeled review-pending. With a completed source-bound review, only issue-aligned targets with applicable controls are exported to a separate directory.
- Exported four v2 mechanical candidate tests. Detected and corrected a Windows newline-translation bug in the first export attempt; regenerated the files in binary mode and checked all four on-disk SHA-256 values against the frozen target hashes. Applied the same exact-byte rule to the future review JSONL writer so its recorded hash will match its actual bytes. Focused offline tests cover exact target extraction, quality filtering, tampered fixed-target hashes, and byte-exact review output. The full suite passes **176 tests**. No API or Docker request was made.

## 2026-11-10 - Audited offline study-report renderer

- Added `study_report.py` and `scripts/render_study_report.py`. The renderer re-audits a manifest, checks the saved mechanical summary, and writes an idempotent Markdown report with per-issue outcomes, paired counts, attempts, test runtime, token and cost estimates, attempt categories, provenance hashes, related work, and limitations. An optional source-bound review produces a separate reviewed report with issue-level target-alignment and control-applicability judgments; no review yields an explicit pending section.
- Rendered the v2 mechanical report and both mechanical and AI-reviewed v1 pilot reports. Corrected wording so an AI review is not described as independent human review. Three focused renderer tests cover mechanical, reviewed, and inconclusive-fixed cases. No provider or Docker call was made.

## 2026-11-10 - Offline human-review import path

- Added `review_import.py` and `scripts/record_v2_quality_review.py` to turn a completed target-first worksheet into a source-bound JSONL review and separate collected summary. It requires every target and control answer, a named reviewer, and a specific reason. It checks packet links against the first-run manifest and regenerates packet contents from frozen artifacts, rejecting altered evidence. Existing mechanical results are checked and never rewritten.
- The current worksheet remains blank, so the importer deliberately rejects it. An in-memory synthetic worksheet validated against all eight real selected runs and all twelve packets; the complete `--check` command also passed against a temporary synthetic worksheet without writing a review or claiming a human judgment. Three new focused offline tests cover complete import, missing/mismatched judgments, and packet tampering. The full suite passes **169 tests**. The ledger remains at 27 settled calls and about $0.09706 usage-estimated cost, with no pending request. No model or Docker request was made.

## 2026-11-10 - Four-issue live v2 comparison completed

- With the user's explicit approval for sending selected public issue text, bounded buggy-source snippets, generated tests, and execution feedback to OpenAI, ran all eight arms once in the declared order in `docs/V2_LIVE_RUN_PROTOCOL.md`. The OpenAI model was GPT-5.6 Luna. The first saved run for each arm was retained; no favorable retry was substituted. The ignored `.env` key was not printed or saved in study artifacts.
- Finalized every accepted buggy-revision run on the pinned fixed revision. The first `pytest-7432` baseline target still failed after the fix because its oracle expected line 3 while the fixed output reports line 2. The other seven frozen targets passed after the fix.
- Wrote the complete hash-bound `config/studies/v2_four_issue.json` manifest and collected `runs/comparison/v2_four_issue/summary.json`. The collector confirms matched buggy-source context between arms. Mechanical fail-pass: baseline 3/4, differential 4/4; paired table: both 3, differential only 1. Baseline used six calls and an estimated $0.01007345; differential used nine calls and an estimated $0.018617. The full local ledger is at 27 settled calls, about $0.09706 usage-estimated cost, with no pending request.
- Generated eight target and four control review packets from the exact frozen artifacts. Independent review remains pending; mechanical success does not prove issue alignment or control applicability. See `docs/V2_RESULTS.md` and `docs/V2_QUALITY_REVIEW_HANDOFF.md`.
- Re-ran the full offline suite: **166 tests pass**. The live run exercised the Docker buggy and fixed workflows, request ledger, generation revision loop, study preparation, and collection.

## 2026-11-10 - Live v2 study handoff prepared

- Rechecked the exact configured GPT-5.6 Luna model against official OpenAI documentation: standard input $0.20 and output $1.20 per million tokens; cache writes can cost 1.25 times standard input, matching the project's $0.25 local input estimate. The Responses API and structured output are supported for this model. The project ledger has 12 settled calls, about $0.06837 usage-estimated spend, and no pending request. The first-arm no-API preview uses the pinned pytest-7432 image, four-call/$0.05 arm limits, and no provider request.
- Declared the four-issue v2 arm order in `docs/V2_LIVE_RUN_PROTOCOL.md` before any v2 paid call. Added `scripts/run_v2_arm.py` to preview without a key or load an ignored one-line `.env` key only into a live child process, with the provider hard-limit flag explicit. A PowerShell version was discarded because the host execution policy blocks scripts. Two focused launcher tests pass; the full offline suite passes **166 tests**, and the first-arm launcher preview returned `will_send=false`.
- The API key is not yet present and the provider hard spend limit cannot be inspected locally. No model request was made. The user has been asked to create `.env` privately and confirm the hard limit before live calls.

## 2026-11-10 - Late quality-review collection repaired

- Fixed the final reporting path: `collect-study --reviews` can now run after the mechanical study has already been collected. It keeps the base `summary.json` immutable and writes each source-bound review's derived summary to `review-<hash>.json`. Existing outputs are checked before any new file is written. The AI pilot review was collected through this path without changing the mechanical summary.
- Added a regression that collects a study, adds a review later, and repeats the reviewed collection idempotently. No API or Docker request was made.

## 2026-11-10 - Inner pytest static-audit repair

- Replaced the inner-test regex heuristic with bounded AST inspection of literal temporary test files that are actually passed by name to nested pytest. It now detects empty files and tests hidden inside helpers, while ignoring an unrelated file written by the same outer test. Dynamic f-string content is marked unverified instead of falsely rejected from its incomplete visible fragments.
- Added focused regressions for those cases. Both no-API pinned-image rehearsals still pass: scripted v2 baseline/pair/fixed workflow and direct `Popen` zero-collection diagnosis. No provider request, image pull, or build occurred.
- The full offline suite passes **164 tests** and `git diff --check` reports no whitespace errors. `prepare-study` still reports eight missing live v2 arms; `api-doctor` reports no API key in this process.

## 2026-11-10 - Decision and trivial-oracle hardening

- The pair decision layer now treats contradictory pass/fail outcome and process exit-code evidence as an infrastructure stop. Previously it could provisionally accept target-fail/control-pass even if the callback supplied a failed target with exit code 0 or a passing control with exit code 1; the later run auditor would reject the artifact. This closes the gap at generation time.
- Added a v2-only static finding for obvious top-level always-fail oracles (`assert False`, `assert 0`, direct `raise AssertionError`, and `pytest.fail`). The baseline and pair prompts ask for behavior-dependent assertions, and v2 revision feedback identifies this defect. Frozen v1 decisions and prompts remain unchanged. Conditional failure branches are not flagged by this narrow check; semantic issue relevance still needs review.
- Regression tests cover evaluator consistency, workflow stop, static detection, and v2 revision before execution. The full offline suite passes **160 tests**. The no-API pinned-image v2 rehearsal still completed its scripted baseline revision, pair acceptance, and fixed-target pass. No provider request or image pull/build occurred.

## 2026-11-10 - Direct Popen tracing and preflight coverage

- Extended the v2 nested-pytest trace to completed direct `subprocess.Popen` calls, including `communicate`, `wait`, and context-manager completion. A thread-local depth guard prevents duplicate events when `subprocess.run` internally uses `Popen`; the bounded event list remains limited to eight records. The tracer preserves subprocess behavior and restores both functions when outer pytest unconfigures.
- Extended the static inner-test audit to recognize `Popen`, `check_call`, and `check_output` in addition to `run`. A non-collectable embedded pytest file launched through `Popen` is now rejected before generated-code execution in v2.
- Added focused tests and a no-API `scripts/smoke_v2_trace.py` probe. The pinned pytest-7168 Docker image produced one nested exit-5 event with `no tests ran` through direct `Popen`; the outer failure was diagnosed for revision. The full scripted v2 rehearsal still passed baseline revision, pair acceptance, and fixed-target execution. The offline suite passes **152 tests**. No provider request, image pull, or build occurred.
- Shell-command strings and launch mechanisms other than the covered Python APIs remain untraced. Nested process evidence is a mechanical safeguard, not an issue-relevance judgment.

## 2026-11-10 - Matched v2 source-context audit

- Added a source-context contract to the study collector for v2 run artifacts: exact approved base commit, bounded and unique Python paths, blob hashes, and snippets. Both `prepare-study` and `collect-study` now reject an issue when the selected baseline and differential runs have different saved context. This enforces the proposal's matched-context comparison even if retrieval code changes between runs.
- Synthetic source-bound fixtures cover a valid v2 pair of arms, malformed context, and a context mismatch at both preparation and collection. All **155 offline tests** pass. No-API previews of both v2 arms succeeded on all four approved local images and selected the same source paths per issue. These previews do not establish relevance or model performance.

## 2026-11-10 - AI pilot review recorded separately

- Read `docs/PILOT_QUALITY_REVIEW_RESULTS.md`, whose named reviewer is Codex (AI), and independently verified the four cited run hashes against the frozen manifest and artifacts. Re-ran `review-packet` for all four selected runs; the existing packets matched the source-bound output. The review's claim of target-first blinding is recorded as its author's claim, not independently proven.
- Imported the six judgments into `runs/comparison/pilot_v1/ai_quality_review.jsonl` and re-audited the study with `collect_study`. A distinct `summary_with_ai_review.json` reports baseline 1/2 issue-aligned fail-pass and differential 2/2 issue-aligned fail-pass, but only 1/2 differential fail-pass with an applicable control. The original mechanical summary remains unchanged. Interpretation is in `docs/PILOT_QUALITY_REVIEW_INTERPRETATION.md`.
- This is an AI quality assessment, not the human review anticipated by the handoff. The reviewer also identified a weak whole-list scope-marker oracle in both pytest-5221 targets. No model request or Docker run was made.

## 2026-11-10 - Independent pilot review handoff prepared

- Prepared the missing first-run pytest-5221 baseline target packet with `review-packet`. All four target packets now match the source hashes selected in `config/studies/pilot_v1.json`; neither fixed outcomes nor fail-pass labels appear in them.
- Added `docs/PILOT_QUALITY_REVIEW_HANDOFF.md` with a target-first order, separate control stage, explicit yes/no criteria, and blank rationale fields. The user elected to provide the independent judgments. No review verdict was inferred from the earlier assistant audit or written to a quality-review JSONL file.

## 2026-11-10 - Nested-output diagnosis repair and workflow rehearsal

- Reviewed the proposal, current pilot artifacts and study plan, and the prior-work boundary against Issue2Test, AEGIS, AssertFlip, SWT-Bench, and ReProAgent. The project remains a controlled paired-feedback study; the single-target arm is a simplified Issue2Test-style ablation, not a full reimplementation of that system.
- Fixed a v2 false-acceptance gap: the traced nested pytest process can report exit code 5 and `no tests ran` in its own output while the outer failure only displays `assert 5 == 0`. The diagnosis now uses that bounded trace together with related outer evidence. Unrelated nested exit-5 events remain ordinary failures. The tracer also retains nested stderr and output from `check=True` failures. V1 is unchanged.
- Added focused regressions for the concise outer assertion and both nested stderr paths. All **150 offline tests** pass. The no-API v2 integration rehearsal passed on the pinned pytest-7168 image: scripted baseline revision and pair acceptance, then fixed-target pass. It sent no provider request and is not a live v2 model result. `prepare-study` still reports all eight prospective v2 arms missing.
- Independent quality review and live matched v2 runs remain outstanding. The existing two-issue v1 rates cannot establish a general improvement; pytest-5221's control changes its oracle.

## 2026-11-10 - Proposal-aligned study preparation and failure analysis

- Rechecked the written proposal. Its target/control iterative method, single-target matched baseline, fixed-code holdout, and main fail-pass metric are implemented for approved issues. The remaining research requirements are meaningful control/issue alignment review and a larger live matched v2 evaluation; no automated mechanical check can establish semantic relevance by itself.
- Added `prepare-study`, which reads a declared issue-set plan, reports missing generation/finalization stages, and can write an immutable first-run manifest after all arms exist. It audits selected run/result pairs through the existing collector logic, requires the exact approved issue and protocol, and chooses the earliest fixed check rather than a later favorable one. The four-issue v2 plan covers the four already approved local pytest images. Its preview correctly reports eight missing v2 arms. No v2 paid request was made.
- Added `attempt_analysis.json` to `collect-study` as a separate descriptive artifact. It counts static validation rejections, model-output problems, buggy target outcomes, control outcomes, and run stop reasons by arm while keeping the issue-level fail-pass denominator unchanged. Re-collected the frozen v1 pilot successfully; its original summary remained byte-for-byte unchanged. The new analysis reports two baseline attempts and three differential attempts across the two selected pilot issues.
- Tests cover deterministic study preparation, missing stages, duplicate issue rejection, attempt counts, and collection compatibility. The full offline suite passes **149 tests** and `git diff --check` reports no whitespace errors. No API request, image pull, or build was made.

## 2026-11-10 - Unified post-generation finalization

- Added `finalize-one` as a no-API handoff for any saved generation artifact. It routes an accepted run to the existing frozen-target fixed-code preview or, with explicit `--execute-generated`, one isolated fixed-code test. It routes a rejected run to the existing audited, idempotent result record. The individual `fixed-one` and `record-run` commands remain available and share these implementations.
- The command checks that the artifact is a small direct JSON file in `runs/generation/`. Accepted runs retain the settled-ledger, frozen digest, approved source/image, and pinned patch checks. Rejected runs retain the settled-ledger audit. A fixed check with timeout, skip, or error stays inconclusive and does not count as fail-pass success.
- Added focused routing and inconclusive-result regressions. The full offline suite passes **144 tests**, and `git diff --check` reports no whitespace errors. Previewed `finalize-one` on the real settled pytest-7168 differential artifact: it reported the frozen target and patch hashes, with no API call or container execution. No paid request or image download was made.
- Remaining research work: independent quality review, direct nested-process evidence and semantic issue-alignment checks in v2, then a preregistered broader matched study. This workflow change does not establish improved model performance.

## 2026-11-10 - Bounded v2 nested pytest evidence

- Added a v2-only pytest trace plugin inside the existing no-network Docker test container. It observes up to eight completed `subprocess.run` calls that invoke nested pytest and records each return code plus a bounded output tail. The original subprocess arguments, return value, and exception behavior are preserved; v1 runs do not load the plugin.
- The v2 diagnosis uses a directly observed nested exit code 5 only when related outer failure output is present. This avoids treating an unrelated nested zero-collection event as the cause of a target failure. The source-bound run auditor checks event shape and size before accepting saved evidence.
- An isolated no-API probe on the pinned pytest-7168 image observed nested return code 5 and `no tests ran`; the resulting diagnosis requested a collectable inner test. The full offline suite passes **146 tests**, the v2 rehearsal preview remains no-send, and `git diff --check` reports no whitespace errors. No API request, image pull, or build was made.
- Coverage is limited to Python `subprocess.run` calls with recognizable pytest argv. `Popen`, shell commands, and other launch APIs are not traced; collection count is inferred from pytest exit code rather than recorded as an independent field. This is execution evidence, not proof that a generated test matches the issue report.

## 2026-11-09 - No-API v2 integration rehearsal and source-context repair

- Added `scripts/smoke_v2_pipeline.py`, a clearly labeled scripted rehearsal using hash-checked, ledger-settled saved candidates. On the pinned pytest-7168 image it exercised source retrieval, v2 static rejection, revision feedback, baseline and pair buggy-code execution, and a fixed-code check after both generation loops. It returned baseline accepted in two scripted replies, pair accepted in one, and fixed target passed. It sent zero provider requests and is not a v2 model result.
- Previewed both v2 arms across all four currently approved issues with no API calls. Pytest-7432 initially failed source retrieval because that image requires Git's safe-directory setting in a global configuration file. The retriever now writes that setting only in disposable container `/tmp`; rerunning the pytest-7432 preview selected `src/_pytest/skipping.py`, `bench/skip.py`, and `testing/test_skipping.py`. Pair previews on the other three images also passed after the change.
- No image was downloaded. The separately pinned pytest-5413 image is still absent, so a genuinely unseen v2 issue requires image onboarding under the project disk cap. The rehearsal confirms workflow wiring, not generation quality or an improvement over prior work.
- The full offline suite passes 142 tests, `git diff --check` is clean, and the rehearsal's default preview confirms no execution without `--run`.

## 2026-11-09 - Corrected first-run pilot selection

- The collector revealed an earlier accepted pytest-5221 baseline artifact at `20261109T044810Z` that the initial manually assembled comparison overlooked. Its request is settled in the spend ledger and it has a frozen digest. A no-API `fixed-one` run on the pinned image showed its target passes after the fix.
- Replaced the later duplicate baseline in `config/studies/pilot_v1.json` with the true first run and its new fixed-result artifact. The mechanical counts remain baseline 1/2 and differential 2/2. Corrected local usage estimates: baseline $0.0027797, differential $0.0063592, combined $0.0091389. The earlier report of $0.0101961 was based on the wrong baseline selection.
- The later duplicate still incurred an estimated $0.0020936. Across all six model calls on these pilot arms, including the excluded duplicate, the local usage estimate is $0.0112325; provider billing is authoritative.
- Added a collector check that rejects selecting a later saved run for an issue, arm, and protocol when an earlier run artifact exists. The old duplicate remains on disk for audit but is excluded from the primary comparison. Updated the run log and preliminary quality audit to describe the selected first-run target.
- The corrected collector passes all 141 offline tests and `git diff --check`; it reproduces the corrected pilot on repeat. A read-only Docker inspection found the pinned pytest-5413 image is not local, so an unseen v2 issue still needs image onboarding under the project's disk cap. No image was downloaded and no model request was sent.

## 2026-11-09 - Added source-bound matched study collector

- Added `collect-study` with an explicit manifest of issue IDs, arm, protocol version, exact generation and result artifacts, and SHA-256 for both files. It re-audits accepted/rejected generation, checks settled ledger requests, selected result metrics, fixed target/image/patch binding, and issue coverage. It retains unresolved fixed checks rather than assigning them a success or failure. Optional complete quality reviews are summarized separately.
- Created `config/studies/pilot_v1.json` for the already completed two-issue pilot. The manifest is a post-run reproducibility record; the issue set and first-run selection rule were declared before calls, but the artifact hashes necessarily were not. Its first assembly mistakenly selected a later pytest-5221 baseline; the correction above gives the authoritative result.
- Added synthetic settled-ledger and artifact tests for pending versus conclusive fixed checks, tampered hashes/metrics, wrong arm/profile, duplicate issues, and optional quality-adjusted reporting. All 140 offline tests passed and `git diff --check` was clean. No API or Docker call was made.
- Documented future collection and selection rules in `docs/STUDY_WORKFLOW.md`. A larger prospective v2 issue set and actual paid v2 outcomes remain pending.

## 2026-11-09 - Prepared blinded quality-review evidence

- Rechecked [Issue2Test](https://arxiv.org/html/2503.16320v4), which evaluates whether failures match issue reports, and [ReProAgent](https://arxiv.org/html/2607.09123v1), which reviews issue/test/execution together. The paired experiment needs the additional question of whether a passing control preserves the target's operation and oracle. This is a review protocol inspired by prior work, not a claim of a new automated semantic verifier.
- Added `review-packet`: it verifies an accepted run's frozen digest, approved issue/image binding, and settled spend ledger, then writes an arm-blinded target issue/test/failure packet and, for paired runs, a separate control packet. Fixed-code results and official patches are excluded. Packets include exact run and target hashes and never assign a verdict.
- Generated packets from the frozen pytest-7168 and pytest-5221 pilot runs. Added `docs/QUALITY_REVIEW_PROTOCOL.md` with judgment order and criteria. The preliminary assistant audit remains separate; no independent review has yet been recorded.
- All 137 offline tests pass and `git diff --check` is clean. No API request or Docker container was used for packet generation.

## 2026-11-09 - Captured bounded v2 runner output

- The isolated runner now returns at most the final 4,000 bytes of actual outer pytest output. V2 stores that tail in each execution record and sends at most 2,000 characters of it in revision feedback; v1 still leaves the new field empty. The host validates the returned field and rejects oversized or malformed container messages.
- A trusted no-API Docker smoke test on the pinned pytest-7168 image passed and returned a 705-character output tail. A no-API replay of the saved 7168 baseline reproduced its incidental nested exit-5/no-tests failure. The first replay exposed a parser bug: `CompletedProcess` escapes its newline as literal `\n`. Fixed the pattern, added a regression test, and replayed successfully. A separate replay of the 7168 differential target remained classified as nested pytest internal error, not zero collection.
- All 134 offline tests pass and `git diff --check` is clean, including a saved-run audit test that rejects an incidental failure mislabeled as accepted. These replays made no model request and did not change the frozen pilot artifacts. The output tail is outer pytest text; direct nested subprocess records and semantic issue-alignment review are still pending.

## 2026-11-09 - Added v2 runtime zero-collection feedback

- Added deterministic runtime diagnoses to the v2 pair and baseline revision feedback. The pytest-7168 baseline's nested pytest `returncode=5` plus `no tests ran` signature now prompts revision instead of provisional acceptance.
- Kept v1 classification unchanged for the frozen pilot. V2 saved-run audits accept an earlier incidental failure as a revisable attempt and reject one mislabeled as accepted.
- Added offline tests for zero collection versus a real pytest internal error, both revision arms, four-call exhaustion, saved-run auditing, and v1 compatibility. All 132 offline tests passed at this stage; `git diff --check` passed.
- No API request or paid test was made. This check reads outer failure text and recognizes only a narrow signature. Nested subprocess results are not yet first-class runner records, and issue relevance still needs independent review.

## 2026-11-09 - Added bounded buggy-source retrieval to v2

- Compared the written proposal commitment by commitment with the repository in `docs/PROPOSAL_TO_PRODUCT_GAP.md`. The largest absent input was limited source and existing-test context from the buggy revision.
- Added deterministic source-context retrieval from exact Git blobs at each approved issue's base commit, inside its pinned, read-only, no-network Docker image. The retriever limits query terms, Git output, file count, source size, snippet length, and response size. It never reads the official fix or golden-test fields. V2 generation and revisions now receive the same context in pair and baseline arms; v1 request shape is unchanged.
- No-API Docker previews selected relevant paths for pytest-7168 (`saferepr.py`, `_code/code.py`, `test_saferepr.py`) and pytest-5221 (`fixtures.py`, `helpconfig.py`, a fixture test). A first broad query selected irrelevant files; tightened term/path/CLI-option ranking before final verification. The retriever remains heuristic and must be evaluated on more issues.
- Added source-context contract, safety, and request-shape tests. The full offline suite passes 127 tests. No API call or image download/build was made.

## 2026-11-09 - Added versioned v2 structural preflight

- Added `run-one-v2` and `baseline-one-v2` with separate prompt files and a v2 quality policy. After a model response, v2 checks for a statically visible inner pytest file with no collectable test and for changed target/control assertion structure. It sends specific findings back for revision before Docker execution. V1 defaults and frozen prompt files remain intact.
- Retained the same approved-image, private-key, provider-limit, spend-ledger, per-request cap, four-call budget, and isolated execution gates. V2 has distinct artifact labels and records its validation profile so accepted and rejected artifacts can be audited under the correct rule.
- Mocked pair and baseline tests verify that structural defects are not executed, that findings reach the next request, that accepted/rejected v2 artifacts remain auditable, and that v1 default behavior is unchanged. Both v2 CLI previews returned `will_send=false`; an incomplete live-flag invocation stopped without a request. The full offline suite passes 121 tests. No v2 API call was made.
- This is a narrower use of prior work's error categorization: it does not yet classify runtime failures by issue relevance, retrieve source context, or replace independent human review.

## 2026-11-09 - Added post-pilot offline candidate audit

- Added `audit-run`, a read-only command that checks a saved generation artifact and its digest (when present) without API or Docker access. It inspects final candidate source for an inner pytest file with no collectable `test_` function and flags pair assertion changes for review. It does not alter v1 prompt hashes, run status, frozen outcomes, or spending controls.
- Audited the four prospective artifacts: the pytest-7168 baseline is flagged for the actual zero-collection defect, and the pytest-5221 differential pair is flagged because its outer assertion changed. The other two have no findings from these limited structural checks. Flags do not replace issue-alignment review.
- Wrote a preliminary source/trace quality audit in `docs/POST_PILOT_QUALITY_AUDIT.md`. The pytest-5221 differential target appears issue-aligned, but its control violates the proposed same-oracle ideal by changing the assertion as well as fixture scope. An independent reviewer must adjudicate before using quality-adjusted pair counts.
- Listed the remaining versioned runner, feedback, source-context, review, and evaluation gates with concrete completion checks in `docs/FINAL_WORKFLOW_ROADMAP.md`.
- Added focused tests for the actual concatenated-string pattern and control-oracle change. The full offline suite passes 115 tests. No model calls were made.

## 2026-11-09 - Initial two-issue comparison, later corrected

- At the time, the later `baseline-one pytest-dev__pytest-5221` run was incorrectly treated as the first completed baseline. It generated a module-scope fixture test that failed on buggy code and passed on the pinned fix. This duplicate used one model call and a local estimate of $0.0020936; it is no longer selected for the primary comparison.
- The initial manual assembly reported baseline 1/2 and differential 2/2 but used the duplicate baseline, yielding an incorrect combined local estimate of $0.0101961. The first-run correction above supersedes its artifact selection and cost. Exact authoritative paths and hashes are in `docs/PROSPECTIVE_RUN_LOG.md`.
- The sample is exploratory and too small for a general effect claim. A separate human issue-alignment/control review has not yet been supplied; pytest-5221's differential control also changed its oracle and needs a minimality judgment. No prompt, code, or acceptance-rule change was made between arms.

## 2026-11-08 - Reviewed revision feedback against related work

- Inspected the pair and baseline revision prompts and request construction. The next model call receives the prior candidate, structured buggy-run outcomes, exit codes, truncated failure text, and a decision/action; static validation findings are forwarded separately. The pytest-5221 differential revision used that signal successfully.
- Compared the design with Issue2Test, AEGIS, and ReProAgent. The key missing layer is issue-to-failure alignment before acceptance; pytest-7168's baseline false acceptance is a concrete example. Detailed findings and a separately versioned post-pilot improvement sequence are in `docs/REVISION_FEEDBACK_REVIEW.md`.
- Kept the frozen pilot prompts and controller unchanged so the remaining baseline arm is comparable. No API request or Docker test was run for this review.

## 2026-11-08 - Second prospective differential run succeeded after revision

- The user ran `run-one pytest-dev__pytest-5221`, the third paid, frozen-plan arm. The first generated target and control both failed on buggy code because each demanded a scope label. Feedback prompted a second candidate: the session-scope target failed for the missing `[session scope]` label while the function-scope control passed on ordinary fixture listing/docstring behavior.
- Ran the frozen target on the pinned fix with `fixed-one`; it passed conclusively with zero API calls. The run used two model calls, with a local usage-based estimate of $0.00417845. Recorded source/target hashes, usage, and result path in `docs/PROSPECTIVE_RUN_LOG.md`. This is one issue-level differential fail-pass success, pending planned human quality review.
- One baseline arm on pytest-5221 remains before matched analysis. No prompt or acceptance-rule changes were made between arms.

## 2026-11-08 - First prospective differential run succeeded

- The user ran the second paid, frozen-plan arm, `run-one pytest-dev__pytest-7168`. One model call produced a target/control pair on the first attempt, with a local usage-based estimate of $0.00218075. The generated inner pytest file collected `test_case()`: the target produced an `INTERNALERROR` on buggy code while the safe-representation control passed.
- Ran the frozen target on the pinned fix with `fixed-one`; it passed conclusively with zero API calls. This is one issue-level differential fail-pass success. Recorded artifact hashes, usage, trace interpretation, and the fixed result path in `docs/PROSPECTIVE_RUN_LOG.md`.
- The paired pytest-7168 pilot outcome is differential success versus baseline false acceptance. This is one issue, not a general performance estimate; the planned human alignment review remains.

## 2026-11-08 - First prospective baseline run revealed false acceptance

- The user ran the first paid, frozen-plan arm, `baseline-one pytest-dev__pytest-7168`. One model call yielded a buggy-code assertion failure and provisional acceptance, with a local usage-based estimate of $0.0017433. The API key was entered privately and removed from the PowerShell environment by the user's `finally` block.
- Audited the frozen artifact and discovered the generated inner pytest file defined `case()` rather than a collected test function. Its inner run returned exit 5 with `no tests ran`; the outer assertion failed for this unrelated reason. The separate no-API fixed-code check assertion-failed again. This is a conclusive **false acceptance** and remains the issue's baseline result; it will not be rerun or replaced for the primary pilot.
- Recorded artifact hashes, token usage, fixed result path, and interpretation in `docs/PROSPECTIVE_RUN_LOG.md`. The controller's generic acceptance criterion cannot prove issue alignment from an outer assertion failure alone. This weakness will be considered for a post-pilot revision; changing the frozen rules between arms would confound the comparison. No additional model request was made during the audit or fixed check.

## 2026-11-07 - Prospective pilot prepared with no API calls

- Froze `config/experiment_issues.json` to pytest-7168 and pytest-5221 **before any model run on either issue**. The earlier favorable pytest-7432/7373 model runs remain descriptive demonstrations outside the primary comparison. Alternated baseline/differential arm order and pinned prompt/schema hashes in `docs/FINAL_EXPERIMENT_PLAN.md`; new tests guard the declared IDs and hashes.
- Pulled the exact official Linux manifests for 7168 and 5221 after inspecting sizes, registered their immutable local image IDs and SHA-pinned fixes, and ran `verify-issue` successfully for both. Human-written target/control probes each produced target failure/control pass on buggy code and target pass on fixed code. This validates image, patch, runner, and issue feasibility, **not model quality**. Exact hashes and commands are in `docs/CANDIDATE_ISSUES_VERIFICATION.md`.
- Discovered and fixed an overly narrow fixed-code import check: older pytest checkouts use `src/pytest.py`, and fixes may touch modules other than `_pytest.skipping`. The runner now derives importable modules from the pinned patch and verifies those files plus the appropriate pytest entrypoint come from the disposable patched tree. The original no-API baseline smoke was rerun successfully after the change.
- Investigated preplanned pytest-5413 without a model call. Its direct issue-text oracle failed even after the official fix, which removes `ExceptionInfo.__str__` instead of returning the full multiline message. Removed it from the paid-run allowlist, recorded the exclusion, and deleted only its verified unused image reference. It is not counted as a model failure.
- Reviewed the three existing accepted model pairs from two issues; `docs/EXISTING_PAIR_AUDIT.md` records provisional assistant judgments and limitations, explicitly requiring later human confirmation. All four no-cost first-request previews for the new pilot succeeded. The full offline suite passes **108 tests**, and source/tests/scripts/examples compile. Docker reported 56.77 GB of images, unchanged 23.96 GB build cache, and zero running containers at the end. No provider request was sent.
- Added and preview-tested an exact-ID cleanup script for the two prospective images; it leaves unrelated images and build cache untouched and does not remove anything without `-Remove`.

## 2026-11-07 - Full no-API baseline smoke and research-quality review

- Used the already-pinned pytest-7432 Docker image and a previously audited paid pair as **scripted sources** to exercise the single-target baseline controller. Three passing buggy-code targets led to three revisions; the fourth target failed on buggy code; the same target passed on the pinned fix. This ran four buggy containers plus one fixed container and made zero API requests. It is a plumbing check, not a new model-generated baseline or independent benchmark success. See `docs/BASELINE_SMOKE.md`.
- Confirmed the Docker Linux engine, exact image ID, no running containers afterward, and unchanged Docker-reported images/build cache (53.45 GB / 23.96 GB). No image pull or build occurred.
- Added an optional source-run-hash-bound quality review to the matched comparison. It requires an explicit target issue-alignment judgment for each accepted result and a control-applicability judgment for accepted pairs. It reports raw fail-pass, aligned fail-pass, and valid-pair counts separately, preventing a passing control from being treated as proof that the failure matches the issue.
- Rechecked the primary SWT-Bench, Issue2Test, LIBRO, and AEGIS papers and updated the contribution boundary. The baseline is a simplified single-target ablation, not a reproduction of Issue2Test's retrieval pipeline; the research question isolates the value of a non-triggering control under matched context and budgets.
- All **106** offline unit tests pass, including the review binding and comparison checks; source, tests, and scripts compile. No paid service was used.

## 2026-11-07 - Offline baseline and matched-comparison framework

- Extended the accepted-run auditor to validate a single-target baseline's attempt order, static validation, execution outcome and exit code, token totals, and estimated cost. `fixed-one` now freezes an accepted baseline target through the same artifact digest, settled spend ledger, approved image/source, and pinned gold-patch checks used for the paired arm. A mocked CLI regression verifies it runs only that target and makes no model request.
- Added conservative auditing of completed rejected runs. `record-run` now produces a result for auditable generation failures as well as accepted runs, preserving unsuccessful issues in the comparison denominator. It recomputes pair decisions from target/control executions, checks baseline stop reasons, verifies ledger settlements, and rejects inconsistent status or usage. Unknown usage and uncertain transport charges still require separate reconciliation.
- Added read-only `compare-results`: it requires an explicit issue-ID list and exactly one result per issue in each arm. It rejects wrong-arm, duplicate, missing, and extra records; reports issue-level outcomes, the paired 2x2 table, and unresolved fixed checks. The JSONL loader now rejects impossible accepted/fixed combinations and mismatched verification status.
- All **105** local unit tests pass, including fixed-code mock integration, rejected-run accounting, CLI comparison, and coverage checks. No API request, image pull, or paid service call occurred. Docker Desktop's Linux named pipe was unavailable in this session, so no real container baseline/fixed smoke test was run. No baseline model result or comparative performance claim exists yet.

## 2026-11-07 - Single-target baseline implementation, no paid run

- Added a separate single-target schema, generation/revision prompts, static validation, and callback-based revision controller. The baseline sees only its own buggy-code outcome, accepts a failing assertion provisionally, revises a passing or skipped candidate, and stops on infrastructure error, uncertain usage, or budget exhaustion. It permits one initial generation plus three revisions under the same model and issue-level caps as the paired path.
- Added `baseline-one` with a default no-cost preview and the same explicit paid/execution/provider-limit flags, approved image/source preflight, durable spend ledger, and isolated one-test Docker runner as `run-one`. Its accepted artifact has an exact digest sidecar and is labeled `baseline`.
- Mocked integration tests check the live wiring, prompt isolation from the gold patch, local freezing, pre-send gates, and inconsistent execution outcomes. The complete offline suite passes 97 tests. A real `baseline-one pytest-dev__pytest-7432` preview returned `will_send: false`; no API call, generated-code Docker execution, image pull, or charge occurred.
- Remaining: extend the fixed-code audit to baseline artifacts and emit comparable issue-level result records. `fixed-one` currently audits pair artifacts only. No baseline success or comparative effectiveness claim is supported yet.

## 2026-11-05 - Report refresh

- Rewrote and visually verified the three-page midterm PDF and its editable source. The shorter copy-ready version was provided in chat; it has not replaced the repo PDF source.

## 2026-10-25 - Midterm report and presentation draft

- Prepared an editable report source in `docs/MIDTERM_REPORT_DRAFT.md` and a rendered, visually checked three-page PDF in `output/pdf/CS527_Midterm_Report.pdf`. It explicitly covers progress, challenges/solutions, changes since the proposal, and the final-report plan, while distinguishing two demonstrated issues from a representative result.
- Prepared concise eight-minute content and speaking notes for eight slides in `docs/MIDTERM_PRESENTATION_CONTENT.md`. The current Fall 2026 handout says ten minutes, so the eight-minute speaking plan leaves room for questions or timing differences; confirm the assignment page's final format before presenting.
- Rechecked the official local course-project handout and two related-work abstracts, re-ran all 88 local unit tests, checked the saved conclusive records, and rendered all three PDF pages for visual QA. No new model call, Docker image download, or API spend occurred.

## 2026-10-24 - Second model-generated issue passed the fixed-code check

- The user ran the gated `run-one pytest-dev__pytest-7373` command with a private API key. Its first pair had both members fail; the second pair was accepted with target fail/control pass on buggy code. Two GPT-5.6 Luna calls used 2,653 input and 2,055 output tokens; locally estimated cost was **$0.00312925**. The provider's actual billing remains authoritative.
- Inspected the accepted pair. Both members write two pytest modules with the same `skipif` string and different `skip` globals. The control changes the second condition string by one trailing space, avoiding the buggy cache collision. On the buggy image, the target's inner pytest run showed `2 skipped` and failed its expected `1 failed, 1 skipped` oracle; the control passed. This is aligned with the issue's reported behavior, though semantic minimality still warrants human review.
- Ran `fixed-one` on the exact frozen artifact. It verified the settled ledger, source/image binding, artifact digest, and gold-patch SHA, then ran only the frozen target with the fix in a disposable no-network Docker container. The target passed, exit 0. The conclusive result is `runs/results/pytest-dev__pytest-7373-fixed-20261024T081116Z-5ef4c2ca.jsonl`; the source run is `runs/generation/pytest-dev__pytest-7373-run-20261024T081021Z-78bc56b9.json`. This fixed check sent **zero API requests**.
- `summarize` reports one fail-pass success for this second issue's conclusive record. Do not combine it with the two runs of pytest-7432 as three independent issue samples or interpret a two-issue demonstration as a method success rate. See `docs/SECOND_MODEL_RUN.md` for evidence and limitations.

## 2026-10-24 - Second-issue generation/fixed-patch readiness audit

- Reviewed the API request, conservative price estimate, spend journal, four-call revision controller, public-only prompt projection, approved issue/image binding, generated-test Docker isolation, run-record audit, and fixed-patch path. The GPT-5.6 Luna request remains opt-in, with low reasoning effort, no tools, no response storage, no transport retry, a $0.05 per-issue local estimate cap, and the shared $1/40-call ledger. Provider hard-limit enforcement is an independent backstop but is not instantaneous; these checks cannot guarantee an exact bill or perfect sandbox containment.
- Generalized `fixed-one` to both pinned pytest issues. The second issue's patch hash is pinned separately from the generation path. A newly accepted `run-one` artifact now records its image/base binding and receives an exact `.sha256` sidecar; fixed verification requires that digest, the binding, and settled request evidence. The two older first-issue artifacts retain their historical explicit hash allowlist. The sidecar is an accidental-tampering check, not a signature against a local actor able to edit both files.
- Added a mocked second-issue fixed CLI regression test covering missing/wrong digest, wrong image binding, no API call, and correct patch/executor arguments. The full offline suite passes **88 tests**. Confirmed `fixed-one` still previews an older first-issue run. Re-ran `verify-issue` for pytest-7373: ready, zero API calls and no pull/build. Re-ran its human-written probe: buggy target failed with exit 1, pinned patched target passed with exit 0 in disposable containers. No paid request was sent and no model-generated second-issue result exists yet.
- Midterm next step, only when the user wants a paid trial: set the key privately in PowerShell, run the no-cost `run-one pytest-dev__pytest-7373` preview, then explicitly run it with `--send --execute-generated --confirm-provider-limit`. If it accepts, inspect the pair and run `fixed-one` on the returned JSON artifact, first as preview and then with `--execute-generated`. If it does not accept within four calls, stop and report the failed/limited attempt; do not claim a second success.

## 2026-10-24 - Selected and verified a second real SWT-Bench issue

- Selected `pytest-dev__pytest-7373`, a real SWT-Bench Lite pytest issue about string `skipif` conditions cached across modules with different globals. Its two-module interaction is meaningfully harder than the first pilot's CLI-option delta, but model revisions are not guaranteed.
- Inspected the official remote Linux/amd64 image manifest without downloading layers, then pulled the exact manifest digest. Registered the local immutable image ID and benchmark base commit. Docker image storage rose from 49.61 GB to 53.45 GB (about 3.84 GB incremental), within the user's 60 GB incremental cap; no image was deleted.
- Initial source preflight stopped correctly because the image's Git HEAD changes executable bits on 531 tracked files. Confirmed identical content blobs, then changed the verifier to accept **only** identical full blob IDs with 100644/100755 mode flips. The second image now passes `verify-issue`; a different ancestor with changed content is rejected. The original pilot image still passes.
- Ran a separately labeled **human-written, no-API** issue probe: target failed on buggy code because the nested run showed `2 skipped`, then the same probe passed on the exact benchmark fix in disposable container storage. This confirms the environment and issue, not model performance. Details and hashes: `docs/SECOND_ISSUE_VERIFICATION.md`.
- The second `run-one` no-cost preview succeeds; all 87 local tests pass, source/tests/scripts compile, no API call was made, and no disposable second-issue container remains. Added an exact-image dry-run cleanup script. The model has **not** yet generated a pair for this second issue, and `fixed-one` remains pilot-only.

## 2026-10-24 - Approved-issue registry and no-cost second-issue preflight

- Replaced the hardcoded `run-one` issue choice with `config/approved_issues.json`: an exact issue/repository/base-commit/immutable-image/runner binding. The loader validates the whole file, rejects duplicates, mutable tags and unsupported repositories, and checks the selected binding against the public benchmark metadata. The existing pytest-7432 binding remains unchanged.
- Added `verify-issue` for a no-API, no-pull inspection of the local Linux image and a trusted pytest/source-tree smoke test. A live `run-one` repeats the same smoke test **before** sending any billable request. It stops if the image, source revision, or environment is wrong. Only the `pytest-dev/pytest` standalone runner profile is supported so far; other repositories are deliberately blocked.
- Exercised the new preflight on the existing pinned image: `ready_for_live_buggy_run=true`, image size 3,598,100,400 bytes, zero API calls, no image pull/build. Added synthetic second-issue tests for registry rejection, preview, no-send smoke failure, metadata mismatch, and mocked model-to-executor wiring using that issue's distinct image and commit. All 87 local tests pass. No paid call was made.
- Documented second-issue onboarding and the user's updated **60 GB incremental project disk cap** in `docs/SECOND_ISSUE_ONBOARDING.md`. No second real issue/image has been approved or run yet. The fixed-code stage is still pilot-only; neither its success nor this runner's safety generalizes automatically.

## 2026-10-24 - New first-attempt live pair passed fixed-code check

- The user ran a fresh GPT-5.6 Luna `run-one` call for the same pilot issue. Its first candidate was statically valid and produced target failure/control pass on the pinned buggy image; usage-based estimated cost was $0.0013643 for one call. No revision was needed in this run.
- Audited its saved artifact against the settled local spend ledger, then approved its exact SHA-256 alongside the earlier accepted run. The spend ledger alone cannot authenticate the response text; fixed execution still requires an explicitly audited artifact hash, the pinned issue/base, patch hash, and image.
- Ran `fixed-one` on the frozen new target against the exact benchmark fix in disposable container storage. It passed (exit 0); the conclusive record is `runs/results/pytest-dev__pytest-7432-fixed-20261024T064311Z-c9575c54.jsonl`. `summarize` reports one fail-pass success for this one issue and one attempt. No API call, image pull, or build was needed for the fixed check.
- All 85 local tests pass; both old and new accepted-run previews pass. These two runs are not independent issues and must not be combined into a two-issue success rate. Baseline and multi-issue evaluation remain unfinished.

## 2026-10-24 - Verified the third-revision path without API spend

- Added a regression test that reaches acceptance on the fourth attempt (initial plus three revisions) and confirms there is no fifth call. The controller already supported this limit; the new test exercises its success path at the cap.
- Added `scripts/smoke_revision_loop.py`, preview-only by default. Its four replies are explicitly scripted, not sent to or returned by the model. Three reversed target/control pairs produce non-acceptance; the final saved pair produces acceptance. It re-audits the existing paid artifact and uses only the pinned buggy image.
- Ran the smoke test against the real local Docker image: four attempts, decisions `reconsider_target_control_distinction` three times then `accept_pair`; target outcomes passed/passed/passed/failed and control outcomes failed/failed/failed/passed. Eight disposable containers ran, with zero provider requests. This verifies the three-revision orchestration plus buggy-code execution, not model quality or a second benchmark success.
- Docker-reported image storage and build cache stayed at 49.61 GB and 23.96 GB; no pilot container remained. All 85 local unit tests pass and source/tests/scripts compile. No new API cost, image pull, or build occurred.
- The real model-generated pilot still has one actual revision and a confirmed buggy-fail/fixed-pass outcome. A model might need fewer than three revisions or fail after the cap; budget, invalid usage, and infrastructure guards can stop earlier. Baseline and multi-issue evaluation remain unfinished.

## 2026-10-24 - Confirmed one-issue fixed-code pass

- Started Docker Desktop's Linux engine and verified the exact preexisting pinned image (`sha256:8c3e...7ef252`, 3,598,100,400 bytes). Docker-reported images and build cache remained at 49.61 GB and 23.96 GB before and after; no new image, pull, build, or lingering pilot container was observed.
- The first fixed-stage attempt was inconclusive (`missing_junit`). Added bounded pytest startup diagnostics; the second attempt showed the temporary Git archive lacked pytest's untracked generated `_pytest/_version.py`. The runner now copies only that bounded environment file from the verified base image, then checks that both `pytest` and `_pytest.skipping` import from the patched temporary tree.
- The third attempt ran the **same frozen model-generated target** on the exact pinned benchmark fix and passed. The original buggy run remains target=failed/control=passed. The conclusive result is `runs/results/pytest-dev__pytest-7432-fixed-20261024T060741Z-e1121357.jsonl`; `summarize` reports 1 fail-pass success among 1 evaluated issue. The two earlier infrastructure-only records are retained as diagnostics, not counted as issues.
- No API request or additional provider spend occurred. The separate fixed-pending record remains historical; use the conclusive JSONL for the one-issue midterm result. This is not evidence that the method beats a baseline or generalizes.
- Final local regression suite: 84 tests pass. Matched baseline, broader pilot, source retrieval, and manual control-minimality audit remain unfinished.

## 2026-10-24 - Offline fixed-code pipeline stage

- Added a pilot-only `fixed-one` CLI stage. It pins the exact accepted paid artifact by SHA-256, re-audits it against the settled spend ledger, freezes the exact model target by SHA-256, verifies the benchmark fix by a pinned SHA-256, and previews without Docker by default. It never calls the model or needs an API key.
- With explicit `--execute-generated`, the stage reuses the existing pinned buggy image, verifies its base source tree, archives the base commit into a disposable container's tmpfs, applies the gold fix there, checks that Python imports the patched `_pytest.skipping` module, and runs only the frozen target. No second image, host mount, network, or persistent source checkout is created. It writes a separate fixed-result JSONL with source, patch, image, and execution provenance; errors/timeouts remain inconclusive.
- The real accepted artifact passed the new offline preview. Docker's Linux named pipe was unavailable from this session; the live `--execute-generated` attempt correctly stopped before starting a container or writing a result. **No fixed-code test outcome exists yet.**
- Added loader, ledger, transport, and CLI regression tests. All 83 local tests pass. No API request, image pull/build, or paid service use occurred.
- Next at that point: start Docker Desktop and run the fixed-code command; the later entry above records the completed run and its outcome.

## 2026-10-24 - Offline metric-integrity hardening

- Fixed a reporting error: an accepted target awaiting fixed-revision evaluation no longer silently lowers the measured fail-pass rate. The rate is `null` until all accepted results in an arm are resolved; the summary now reports how many issue outcomes are resolved. Fixed-side timeout, collection error, or skip is inconclusive, not a false acceptance or resolved failure.
- The paired baseline/treatment 2x2 table now excludes shared issues whose accepted result is still unverified in either arm and lists those IDs explicitly. A generation rejection remains a resolved non-success without needing a fixed run.
- Verified the real fixed-pending record reports `fail_pass_rate: null`, `outcome_resolved_issues: 0`, and one accepted issue awaiting fixed evaluation. Added regression tests; all 79 local tests pass.
- No API request, Docker image pull/build, or generated-code execution occurred. Fixed-revision verification and a matched baseline remain unfinished; this change improves reporting correctness, not measured performance.

## 2026-10-20/21 - Live buggy-revision acceptance and fixed-pending result record

- The user ran the gated `run-one --resume-artifact` command. The saved first candidate was statically invalid and not executed; one new GPT-5.6 Luna revision produced a statically valid pair. On the pinned buggy image, the target failed because the skip summary pointed to `src/_pytest/skipping.py`, while the control passed. The model-generated pair changed only `--runxfail` between target and control.
- The new call's local usage-based cost estimate was $0.001456; the two completed calls together are estimated at $0.0026438. These are estimates, not billing guarantees. The earlier $0.05 ledger debit for an HTTP 429 remains a conservative local allowance, not a known provider charge.
- Added `run_records.py` and a `record-run` CLI path to audit accepted buggy-only run artifacts, cross-check request hashes/response IDs/usage costs against settled ledger entries, and emit an idempotent JSONL result under `runs/results/`. It never calls an API or Docker and always leaves `fixed_outcome=null`; control applicability also remains unknown pending human audit.
- Ran `record-run` on the real accepted artifact. `summarize` now reports one generation-time acceptance, one accepted issue awaiting fixed evaluation, and **zero confirmed fail-pass successes**. This prevents the midterm result from being overstated.
- The local unit suite passes 76 tests, including malformed/tampered run rejection and no-API/no-Docker recording checks. This workspace process cannot access Docker's Windows pipe, so no fixed image was built, pulled, or run, and no extra disk or API spend was incurred in this session.
- Still required: acquire or prepare a separate pinned fixed-revision environment within the 40 GB incremental disk cap, smoke-test and verify its source tree, run only the frozen target there, then record the fixed outcome. Baseline comparison and multi-issue evaluation are not implemented yet.

## 2026-10-20 - Live output diagnosis and offline hardening

- The user's first completed `generate-one --send` response used 556 input and 874 output tokens; the program estimated $0.001188 from reported usage. The model-generated pair was **not** executed because static validation failed. The spend ledger recorded the completed request; no new paid request was made during this repair session.
- Inspected the saved candidate as untrusted data. It relied on the optional `pytester` fixture, which the standalone container runner does not enable, and used helper assertion calls that the conservative oracle validator does not recognize. The prior assistant-drafted Docker reproduction is separate from this model output.
- Updated both live prompts to require a standalone one-test file, a direct oracle, and fixtures available to the runner. For pytest CLI behavior they recommend `tmp_path` plus a subprocess and forbid relying on `pytester` or repository-local `conftest.py`.
- Added an explicit static finding for `pytester` fixture requests, so even adding a direct assert will not hide that setup failure. Added regression tests for fixture rejection, helper-only oracles, prompt constraints, and the revision controller's no-execution behavior on invalid output.
- Revalidated the saved candidate offline: it now reports both unsupported-fixture and missing-oracle findings for target and control. All 69 unit tests pass. The no-cost `generate-one` preview remains under the configured per-call local threshold; it does not guarantee a provider charge.
- Still required: another explicitly authorized paid generation or bounded `run-one` attempt, manual inspection of its candidate and execution result, and fixed-revision verification. There is no guarantee the model's next candidate will be valid or reproduce the reported bug.

## 2026-10-20 - Resume the paid-but-rejected first candidate

- Added `run-one --resume-artifact` for the one-issue pilot. It revalidates a completed, statically invalid `generate-one` candidate under current rules and uses its defects as revision feedback. It never executes that saved invalid code and does not pay for another initial generation.
- The resume loader requires a small JSON file directly in `runs/generation`, matching issue/model, a completed response with valid usage, and a corresponding settled response/request/cost in the append-only spend ledger. A mismatched or forged artifact fails before any API call or Docker check.
- The resumed attempt counts against the same four-attempt, $0.05 local issue budget; at most three **new** paid calls remain. Live mode still requires `--send --execute-generated --confirm-provider-limit`, a privately entered key, and the pinned image preflight.
- Tested the actual saved artifact through the no-cost CLI preview. Added mocked tests for resume, revision-only sending, invalid initial-code non-execution, the three-new-call cap, ledger matching, and forged response rejection. All 73 tests pass. No paid API request or generated-code Docker execution occurred in this session.
- Still required: the user explicitly runs the live resume command, then inspects the revised pair and buggy-revision outcome. This does not implement fixed-revision verification or establish final system performance.

## 2026-10-20 - First API attempt and conservative reconciliation

- The user privately entered a project API key; `api-doctor` confirmed only its presence. The first `generate-one --send` request received HTTP 429, with no model output. The original error handler did not retain the provider's specific error code. A second invocation was correctly blocked before transport by the pending spend ledger.
- The user shared a `cs527` Usage screenshot showing $0.00 recorded spend, 0 requests, and 0 tokens for the last seven days, and confirmed a provider hard spend limit. This is evidence of no *recorded* usage, not a guaranteed final charge of zero.
- Added bounded parsing of the provider's machine-readable HTTP error code, without printing arbitrary response bodies or API keys. Added and tested explicit append-only manual reconciliation that records `provider_charge_status=unknown` and debits a conservative allowance from the local budget.
- Reconciled only the exact pending HTTP-429 request. The ledger now has one call, $0.05 of **local budget consumed**, and no pending entry; the $0.05 is not a claimed provider bill. No API call was made during reconciliation. The full local suite passes 65 tests.
- Next: user may choose exactly one paid `generate-one --send` attempt with a freshly entered key. Inspect response or the specific error code. Do not run `run-one` until the first live output is reviewed.

## 2026-10-20 - Gated iterative pilot wiring and durable spend guard

### Completed

- Added an append-only, fsynced local spend journal shared by `generate-one` and `run-one`. It reserves before each request, records usage-based settlements, blocks further calls on an uncertain charge or stale lock, and defaults to a $1/40-call project guard. This is not a provider hard billing cap.
- Added `run-one` for **only** `pytest-dev__pytest-7432` and the smoke-tested immutable image. Preview mode costs nothing. Live mode requires `--send --execute-generated --confirm-provider-limit`, a private environment key, and a successful pinned-Linux-image preflight.
- Connected the public-issue-only prompt, fixed GPT-5.6 Luna sender, one-initial-plus-three-revisions controller, and isolated target/control Docker executor. The local issue budget is four calls and $0.05. Run artifacts are saved under ignored `runs/generation/`.
- Added mocked integration tests for preview gates and model-to-executor wiring. The full local suite passes 63 tests. No live API request or model-generated code execution was performed in this session.

### Still required

- User privately configures the API key and a small provider project hard spend limit before approving the first paid run. Inspect first output and actual usage; never retry a timed-out request blindly.
- The first **live** generated pair/revision run is unverified. Fixed-revision validation, wider pilot, comparative evaluation, and final report remain unfinished. No security or defect-free guarantee is possible.

## 2026-10-20 - Pinned image and real buggy-revision pilot

### Completed

- Found the official prebuilt `pytest-dev__pytest-7432` v2 image, inspected its manifest, and pulled only its immutable digest. No local image build was needed.
- Measured Docker image storage before and after: 46.01 GB to 49.61 GB, a 3.60 GB increase; build cache stayed at 23.96 GB. This is below the user's 40 GB cap. No unrelated image/cache was removed.
- Added a project-specific tag and a dry-run-by-default script that removes only the matching image references. Verified the script's preview and that no pilot containers remain.
- Diagnosed the first smoke failure: Git rejected the non-root checkout as an unsafe directory and the official image HEAD is a metadata commit. Kept the non-root execution boundary; the bootstrap now applies a temporary safe-directory setting and verifies base ancestry, equal tracked source, and a clean tree.
- Ran six trusted smoke cases on the pinned image: pass, assertion failure, collection error, skip, timeout, and attempted repository write. All matched expectations.
- Executed the previously assistant-drafted pair for `pytest-dev__pytest-7432` in separate fresh containers. The target failed on the incorrect `--runxfail` skip location, the control passed, and the classifier returned `accept_pair`.
- Recorded provenance, exact commands, storage, and limitations in `docs/PILOT_RUN_RECORD.md`. No model API call, gold-patch feedback, or fixed-revision evaluation occurred.

### Still required

- A live model-generated pair and up-to-three-revision loop remain unverified; the controller is callback-only. The user should privately configure an API key and a small provider hard spend limit only when that gated integration is ready.
- Add persistent per-issue and project spending/audit records before repeated paid calls. Validate the accepted target on a separate fixed image without leaking fixed data into generation.

## 2026-10-20 - Mock-tested benchmark Docker adapter

### Completed

- Added a pinned-image Docker transport with a unique container ID file, no automatic image pull, bounded I/O, and targeted forced cleanup on timeout or output overrun. Cleanup uncertainty is reported as an error rather than silently ignored.
- Added a fixed in-container Python bootstrap: it checks the checkout's full Git commit before writing one submitted test into container `/tmp`, runs pytest, and returns bounded JUnit XML. Candidate source is JSON over stdin, never interpolated into a host shell or Docker command.
- Added a pair adapter that runs target and control in separate fresh containers, rejects malformed or contradictory JUnit/exit-code results, and never treats timeout or infrastructure problems as reproduction failures.
- Added mocked tests for command construction, cleanup, malformed results, revision mismatch, target failure/control pass, timeout, separate pair executions, and model-to-container-to-decision wiring. Source and bootstrap compile; the full local suite passes 56 tests.

### Still required

- No SWT-Bench/pytest image is installed. The image's Python path, checkout layout, file permissions, Docker flags, and test collection behavior have **not** been observed live. The adapter is deliberately not exposed through the CLI or connected to generated output.
- Inspected the local pilot Dockerfile and setup script. The image requires an absent `sweb.env.x86_64.5d1fda9d55d65d8a4e5bdb:latest` environment image; see `docs/PILOT_IMAGE_PLAN.md`. No download or build was initiated.
- Build or obtain a pinned pilot image, inspect its source revision and environment, then smoke-test pass, assertion failure, collection error, skip, timeout, and filesystem mutation. Only after those checks should a generated pair run.
- The revision controller remains callback-only; it still needs a live opt-in sender, durable audit/spend ledger, and a one-issue integration path. No API charges occurred.

## 2026-10-20 - Docker-access check and bounded process transport

### Completed

- Confirmed the Docker Desktop Linux engine responds to a read-only check outside the workspace sandbox (`linux 29.8.2`). The sandboxed process still receives named-pipe permission denied; no Docker setting was changed.
- Listed local images read-only. None is a pinned SWT-Bench/pytest pilot image; no image was pulled, built, or run.
- Added a shell-free, bounded child-process transport for the future Docker adapter. It enforces a combined stdout/stderr memory ceiling, a deadline, a bounded stdin payload, and child termination on timeout or excessive output.
- Tested normal stdin/stdout/stderr handling, timeout, output overflow, and invalid limits with trusted local helper processes. The full unit suite now passes 46 tests.

### Still required

- This transport is not yet a Docker test executor. It does not inject generated tests, verify the in-image revision, parse in-container JUnit, or guarantee cleanup of a container if the Docker client is killed.
- Obtain or deliberately build a pinned benchmark image, audit its environment, complete container cleanup and result transport, then run the six-outcome smoke test before executing generated code.

## 2026-10-20 - Offline one-issue revision controller

### Completed

- Added a callback-based controller for one initial target/control pair and up to three revisions (four calls maximum). It feeds static-validation findings or bounded buggy-revision execution feedback into the next request.
- Added in-memory issue-level call, token, and estimated-cost guards; missing usage, unexpected model output, and infrastructure outcomes stop the run. Transport errors are not automatically retried because a failed request may already have incurred a charge.
- Added a revision prompt that treats issue text, previous source, and test output as untrusted data, plus tests for acceptance after revision, revision cap, invalid candidate, infrastructure stop, budget stops, and missing usage.
- Updated the example configuration and cost notes to distinguish the four-call midterm target from the separate three-call-per-arm final experiment draft.
- Verified the full local unit suite with mocked model/execution responses. No paid model request, Docker container, or model-generated code was run.

### Still required before the midterm vision is live

- Implement and smoke-test the isolated Docker executor against a pinned benchmark image. The controller must not be connected to the local subprocess runner for generated code.
- Connect an explicit opt-in model sender, persist the attempt audit and spending ledger, and then test the live API format with a privately configured key and project hard spend limit.
- Run one real issue end to end and inspect the generated test pair manually. The current controller tests prove orchestration logic only, not bug reproduction or model quality.

## 2026-10-18 - GPT-5.6 Luna key-readiness audit

### Completed

- Reviewed the one-shot API path, CLI, budget guard, public issue loader, candidate validation, local runner, Docker command plan, JUnit parser, metrics, tests, and first-run documentation.
- Locked the paid one-shot CLI to GPT-5.6 Luna and fixed a conservative input price in code, removing the risk of accidentally specifying a much more expensive model or understating price with a CLI typo.
- Set low reasoning effort for the request and fail closed when a completed response reports a different served model or lacks valid usage accounting.
- Added `api-doctor` to report key presence only, without printing credentials or making a network request. Its current check reports `api_key_present: false`.
- Verified the no-cost Luna preview: estimated 6,675 input tokens plus a 4,000-token output cap, about $0.006469 under the built-in conservative rates. No API request was sent.
- Hardened result loading to reject non-finite/mistyped cost and usage values, bounded XML reads and rejected DTD/entity declarations, and made `doctor` tolerate malformed metadata rows.
- Expanded the mocked test suite to 35 passing tests; source and tests compile.

### Still required

- The user must privately set an API key and project hard spend limit before any paid `--send` call. Live API behavior and actual cost have not been observed.
- The one-shot guard is per invocation only; the future bulk controller still needs a durable total-spend ledger and per-issue caps.
- Generated tests remain unexecuted. The isolated Docker benchmark adapter and revision/fixed-evaluation pipeline are not implemented.
- The read-only doctor check still reports `ready_for_generated_tests: false`: Docker is inaccessible from this process and the isolated adapter is absent.

## 2026-10-18 - Out-of-pocket API budget review

### Completed

- Rechecked official OpenAI model and Standard pricing pages after the user ruled out a costly model.
- Prepared `docs/COST_ESTIMATE.md` with explicit development, 5-issue pilot, and 25-issue main-run assumptions, comparison across relevant general-purpose text models, and omitted-cost caveats.
- Changed the documented first-run preview from `gpt-6.1-sol` to older, lower-cost `gpt-5.6-luna` with a $0.01 per-invocation local threshold. The code remains model-configurable.
- No live API request or charge was made.

### Still required

- The user must decide whether to fund even one API request and privately configure a key plus project hard spend limit before `--send`.
- The future iterative controller must enforce and persist a project-wide budget before bulk runs; the current one-shot guard is not a total-spend cap.
- Model quality, token usage, and Docker-based reproduction outcomes remain unmeasured.

## 2026-10-18 - One real-issue midterm candidate

### Completed

- Added `issue-prompt` to render a one-shot prompt for a local SWT-Bench Lite issue through the public-field allowlist. It has no model call and does not read gold patch/test fields into the prompt.
- Added a separate issue-only prompt template; it does not claim source context was supplied.
- Used issue `pytest-dev__pytest-7432` to draft an initial target/control pair. The only code difference is the `--runxfail` flag. The candidate was authored by Codex in this session, not produced by a repeatable provider integration.
- Static validation returned `valid: true` with no findings and a similarity ratio of about 0.99. This checks structure and syntax, not runtime behavior.
- Documented provenance, assumptions, reproduction commands, and limitations in `docs/MIDTERM_REAL_ISSUE_EXAMPLE.md`.
- Final check for this slice: all 21 unit tests passed, source/tests compiled, and the real-issue pair validated with no static findings. No generated code was executed.

### Still required

- The candidate has not run against buggy or fixed pytest. Its predicted outcome is unverified, including the assumption that its subprocess imports the correct repository revision.
- No automatic generation or refinement loop, provider credentials, real execution results, or measured improvement exists yet.

## 2026-10-18 - One-shot model generation adapter

### Completed

- Used official OpenAI documentation for Responses Structured Outputs, model/pricing, API key safety, and project spend limits.
- Added `generate-one`, which defaults to a no-cost request preview and requires explicit `--send` for one Responses API call. It sends only allowlisted issue fields, requests a strict JSON schema, disables response storage and tools, and pins standard service tier.
- Added a conservative pre-call token/dollar estimate, one-call/no-retry transport, response-size cap, refusal/incomplete handling, response usage accounting, local candidate revalidation, and an ignored audit artifact for each received response.
- Hardened budget validation against non-finite values and candidate parsing against malformed or extra fields.
- Verified the dry run for `pytest-dev__pytest-7432` with `gpt-6.1-sol`: conservative local estimate 6,645 input tokens plus a configured 4,000-token output cap, about $0.057 using example rates, below a $0.10 per-invocation threshold. The input count and dollars are estimates, not hard ceilings.
- All 30 unit tests and source compilation passed. Tests include a mocked CLI `--send` flow, malformed structured output, and fake API responses; no live API request or charge occurred.

### Still required

- The user must privately configure `OPENAI_API_KEY` and a project hard spend limit before the first `--send` run. The key must not be pasted into chat or committed.
- `OPENAI_API_KEY` was absent from the current process when checked by presence only; its value was not inspected. A first-run guide is in `docs/FIRST_MODEL_RUN.md`.
- Model access, live API schema acceptance, actual usage/cost, and real model output remain unverified until that request succeeds.
- The local pre-call estimate is not a billing guarantee and there is no persistent budget across separate invocations. Generated code remains unexecuted; Docker benchmark evaluation and refinement are separate future work.

## 2026-10-18 - Docker execution boundary design

### Completed

- Confirmed Docker Desktop's Linux engine is running outside the restricted workspace process.
- Added `container_plan.py` to require a full local SHA-256 image ID and construct a command with no auto-pull, host mounts, or network; it also drops capabilities, disables privilege escalation, uses a non-root user and read-only root filesystem, and limits CPU, memory, swap, and process count.
- Added a read-only image inspection function and tests for immutability, restrictive flags, and malformed configuration.
- Removed two unused helper functions from the prototype.
- Updated the midterm outline and readiness checklist to distinguish working demo code from unimplemented benchmark execution.

### Not yet implemented or verified

- No benchmark image is local. The Docker plan has **not** been run against a benchmark image.
- No generated-code execution entry point exists; timeout and output-size ceilings are not enforced yet.
- No six-outcome container smoke test, clean-revision reset, fixed-revision evaluation, LLM generation loop, or real issue result exists. These are required for the final system.

### Verification

- All 19 unit tests passed; all source and tests compiled successfully.
- Confirmed the planned Docker flags are supported by the installed CLI.
- Exercised the read-only image preflight against an unrelated image already installed locally; it returned the expected Linux image ID and size. This is not a benchmark execution or security smoke test.
- No image was pulled, built, or run. No API request or expense was incurred.
- Ruff is not installed, so no Ruff lint pass was performed.

## 2026-10-18 - Requirements and project recovery

### Completed

- Located and reviewed the Fall 2026 course-project handout.
- Confirmed the midterm deliverables: three-page PDF and ten-minute presentation.
- Extracted the required midterm topics: progress, challenges/solutions, changes since proposal, and plan for the final report.
- Located the existing revised proposal and identified the core contribution: target/control differential execution feedback.
- Located the older proposal presentation and recognized that it describes the pre-feedback, single-test approach.
- Searched local and public course materials for a grading rubric.
- Found no separate public Fall 2026 point-by-point rubric; created a traceability checklist from the official requirements.
- Recorded historical Spring 2023 guidance separately so it is not mistaken for the current rubric.

### Evidence

- `../Course Project cs527.pdf`
- `../project_proposal.txt`
- `docs/RUBRIC_TRACEABILITY.md`
- `docs/MIDTERM_OUTLINE.md`

## 2026-10-18 - Architecture and experiment design

### Completed

- Defined the research question, hypotheses, system boundary, and ten-stage architecture.
- Defined a fair baseline/treatment comparison with matched model, context, iteration, timeout, and issue budgets.
- Defined the primary fail-pass metric and secondary execution, false-acceptance, cost, and applicability metrics.
- Drafted pilot, main-experiment, and analysis milestones.
- Documented risks including control non-minimality, environment errors, fixed-patch leakage, and unequal compute budgets.
- Added a versioned pair-generation prompt and JSON schemas for pair candidates and iteration records.

### Evidence

- `docs/IMPLEMENTATION_PLAN.md`
- `docs/EXPERIMENT_PROTOCOL.md`
- `prompts/pair_generation_v1.txt`
- `schemas/pair_candidate.schema.json`
- `schemas/iteration_record.schema.json`

## 2026-10-18 - Prototype implementation

### Completed

- Implemented typed execution outcomes and feedback decisions.
- Implemented the target/control decision table.
- Implemented conservative normalization for comparing failure signatures.
- Implemented a CLI for classifying previously saved results.
- Added an executable demonstration record.
- Added unit tests for accept, revise-target, reconsider-control, shared-failure, ambiguous-failure, and infrastructure paths.
- Verified the classifier example returns `accept_pair`.

### Evidence

- `src/differential_feedback/models.py`
- `src/differential_feedback/evaluator.py`
- `src/differential_feedback/cli.py`
- `tests/test_evaluator.py`
- `examples/pair_results.json`

## 2026-10-18 - Local execution vertical slice

### Completed

- Confirmed Docker is installed (`Docker version 29.2.1`).
- Implemented a shell-free subprocess adapter with a required `{test_file}` placeholder.
- Added timeout and process-start error handling.
- Ran target and control in separate processes to avoid in-memory state leakage.
- Added optional JSON output for the complete observation and decision.
- Added a hand-written failing target and passing control demonstration.
- Added an end-to-end adapter unit test.

### Limitations discovered

- Separate processes do not protect against filesystem or repository-state mutation.
- Nonzero process results are classified using conservative textual markers until a structured pytest/JUnit parser is added.
- The adapter has not yet run a real SWT-Bench instance.

### Verification note

- The first adapter test attempted to use Windows' default temporary directory and received a sandbox permission error.
- Resolved by placing test scratch directories under the writable project workspace; this is an environment constraint, not a product-code failure.
- The executable demonstration produced `runs/demo-iteration-1.json` with target=`failed`, control=`passed`, and decision=`accept_pair`.

### Next actions

1. Run and archive the demonstration pair record.
2. Inspect the available SWT-Bench Docker harness interface and select one low-cost issue.
3. Add structured pytest/JUnit outcome parsing.
4. Implement repository reset/container isolation.
5. Execute one real issue without an LLM using a hand-written or gold-derived test only as a harness smoke test.
6. Connect the pair-generation prompt to a configurable LLM provider after the harness is stable.

## 2026-10-18 - Pilot selection and structured result parsing

### Completed

- Inspected the included SWT-Bench Docker harness and its local build artifacts.
- Confirmed the Docker CLI is installed (version 29.2.1), but the Docker Desktop Linux engine is not currently running.
- Chose `pytest-dev/pytest` as the single-repository pilot scope.
- Ranked five candidate issues, starting with `pytest-dev__pytest-7432` because it has a minimal `--runxfail` control distinction.
- Added a standard-library JUnit XML parser to distinguish assertion failures, execution errors, all-skipped results, and passes.
- Added `skipped` as an explicit non-acceptable execution outcome.

### Evidence

- `docs/PILOT_SELECTION.md`
- `src/differential_feedback/junit.py`
- `tests/test_evaluator.py`

### Blocker

- A real SWT-Bench container smoke test requires Docker Desktop's Linux engine to be started. No external image was pulled and no container was launched in this session.

### Later update

- Docker Desktop was started by the user. A direct read-only check reported `linux 29.8.2`; no Docker setting change is needed. The isolated adapter and its safety smoke tests remain incomplete.
- Listed local images without pulling anything. None is a SWT-Bench/pytest pilot image, so the first real benchmark run will require a deliberate image build or download after the adapter is ready.

## 2026-10-18 - Evaluation pipeline

### Completed

- Implemented issue-level fail-pass success classification.
- Implemented per-configuration aggregation for executable rate, acceptance, false acceptance, attempts, runtime, tokens, and estimated cost.
- Implemented the paired 2x2 success table: both succeed, baseline only, differential only, and neither.
- Added a JSONL loader and `summarize` CLI command.
- Added synthetic example data strictly for testing the analysis code.

### Evidence

- `src/differential_feedback/metrics.py`
- `examples/demo_experiment.jsonl`
- `tests/test_evaluator.py`

### Verification

- Metric tests validate one baseline-only success, one differential-only success, and one baseline false acceptance.

## 2026-10-18 - Pair-quality validation

### Completed

- Implemented static syntax checks for generated target and control code.
- Added a similarity threshold and unified diff to make non-minimal controls visible.
- Reject identical pairs and candidates without a declared semantic delta.
- Reject a target or control that removes its assertion/exception oracle.
- Added `validate-candidate` CLI support and a schema-conforming example.

### Limitations

- Text similarity is only a screening heuristic; semantic minimality still requires execution evidence and pilot auditing.
- Oracle detection currently recognizes Python `assert`, `pytest.raises`, and `pytest.warns`; custom assertion helpers require future support.

### Verification note

- The initial line-level similarity metric falsely rejected a short pair whose only change was one assertion input.
- Replaced it with character-level similarity while retaining the human-readable unified diff and hard oracle checks.

## 2026-10-18 - Safety, correctness, and literature audit

### Findings addressed

- Removed the general `run-pair` CLI, which allowed arbitrary host commands. `demo-pair` runs only bundled trusted files. The internal subprocess runner remains limited to trusted local smoke tests.
- Tightened local failure classification so text such as `collection failed` cannot count as an assertion failure.
- Required one test and consistent counters in JUnit XML; empty or multi-test reports are rejected.
- Required exactly one `test_` function with an oracle inside it in each candidate; bounded candidate size and similarity threshold.
- Added an explicit pre-call budget guard and default pilot ceilings. No API provider is connected yet.
- Rejected duplicate issue rows and malformed booleans in result aggregation; accepted targets awaiting fixed evaluation are no longer counted as false acceptances.
- Added a read-only `doctor` command and explicit generated-test readiness gate.
- Added and tested a generation-context allowlist that projects only issue ID, repo, base commit, and problem statement; it excludes gold patch, gold test, and hints.
- Initialized local Git history for this project and added ignore rules for generated records, environments, and logs. No commit has been made.

### Research review

- Compared the proposed pair feedback with LIBRO, SWT-Bench, AEGIS, Issue2Test, AssertFlip, e-Otter++, Echo, ReProAgent, CoHarden, and metamorphic testing.
- Narrowed the defensible contribution to an empirical study of non-triggering controls as generation feedback, under matched budgets. Global novelty and effectiveness remain unproven.
- Recorded the paper map and design implications in `docs/RELATED_WORK.md`.

### Remaining blockers

- Docker Desktop Linux engine is unavailable.
- No isolated adapter, LLM loop, real issue run, or issue-alignment reviewer exists yet. Generated tests must not be run by the local subprocess adapter.
- The inspected Issue2Test helper auto-pulls images and mutates evaluation files; it is not a safe direct execution backend for the first run.

### Verification

- Unit tests and local demonstration passed on 2026-10-18. The doctor check reported metadata and Docker CLI present, Docker engine unavailable, and isolated adapter absent.
- Rechecked the updated suite after adding allowlist and strict testcase/counter validation; all 16 tests passed.
- No model API call, image pull, or benchmark container run was made.

# Batch workflow update (2026-11-10)

- Added `scripts/run_study.py` so one invocation can preview all declared v2 issues and both arms, or run missing arms sequentially with explicit live gates. It resumes saved first generations without a paid retry, finalizes each arm, and collects the mechanical report and target exports when complete. The frozen four-issue plan previews as eight complete arms with zero API calls. Offline tests cover preview, full completion, stage transitions, and deterministic first-run selection.
- Audited the full plan-to-export path in `docs/WORKFLOW_AUDIT.md`. Added offline `--collect`, plan/ledger binding and batch locking, prevention of cross-study issue/profile reuse, and a stop for paid requests without a saved response artifact. Fixed mechanical export idempotence and reran the frozen four-issue collection. Added generic multi-issue review packet/worksheet preparation and import with rejected-arm null judgments and labels beyond Z. The saved AI review re-imported and its reviewed report and three filtered exports reproduced offline. The ledger remains at 27 settled calls, about $0.09706 local estimated cost, with no pending request. No paid call was made.

# Study readiness update (2026-11-12)

- Added `run_study.py --preflight` to check each declared issue's pinned-image trusted smoke result, v2 bounded source-context preview, and worst-case local budget for all missing arms. The live batch now requires that same full four-call/$0.05-per-arm capacity before sending anything. The first real no-API preflight caught a mismatch between the preview and verify-issue JSON contracts; after fixing it, all four frozen v2 issues passed their local image and source-context checks. The ledger still has 27 settled calls, no pending request, 13 call slots, and about $0.90294 estimated local capacity. No paid API calls or image pulls/builds occurred.
- Closed two more execution gaps: a fresh checkout can preview a study before generation/results directories exist, and manual v2 paid runs stop when a batch owns the live lock. The paid CLI validates artifact-directory boundaries before sending. An unready study preflight exits nonzero. Focused offline regressions cover these paths; no API call was made.
- Final verification: 202 offline tests pass, `git diff --check` has no whitespace errors, and the frozen four-issue `--collect` rerun remains idempotent. The local ledger is unchanged at 27 settled calls, about $0.09706 usage-estimated cost, with no pending charge.
- Rechecked the primary Issue2Test, AEGIS, and SWT-Bench papers and kept the research contribution scoped to paired trigger/control feedback. Hardened new paid-run persistence: artifacts are serialized and size-checked before writing, written through temporary files, and published only when complete with an accepted-run digest. A simulated failed publication leaves no first-run-shaped JSON. The offline suite passes 205 tests; no paid API call was made.
- Direct paid arms now hold the batch's exclusive live lock from the pre-send checks through generation artifact publication, and batch children must prove the parent lock still exists. This closes the supported-command concurrency gap noted in the workflow audit. Contention, cleanup, and owner behavior are tested offline; 207 tests pass. No paid API call was made.
- Expanded the advisory source-dependent oracle audit to follow a simple local `read_text()` assignment into an assertion. Added a manifest-bound, study-wide structural screen (`scripts/audit_study_controls.py`) for accepted differential arms. Its frozen four-issue report has three advisory flags: dynamic inner source on pytest-7432 and pytest-7373, and an oracle-change warning on pytest-5221. It writes a separate idempotent artifact without changing v2 outcomes. The offline suite passes 210 tests; no paid API call was made.
- Added a separately versioned v3 protocol for future runs. It rejects the source-dependent oracle pattern before pair execution, gives a specific revision instruction, and rechecks the rule when auditing saved runs. V3 commands, prompts, distinct generation filenames, study plans, batch preview/live/collect, and review materials are wired through without changing frozen v1/v2 behavior. Mocked v3 policy and study tests pass, the frozen v2 `--collect` remains idempotent, and the full offline suite passes 216 tests. No v3 paid run or result exists. See `docs/V3_PROTOCOL.md`.
- Hardened accepted v3 run auditing across the entire revision trace, not just the final pair. It now rejects an earlier structural invalidity with execution or mismatched feedback, and an earlier executed attempt with a false or terminal decision. Mocked tampering and valid-revision tests pass; the full offline suite passes 217 tests. No paid API call was made.
- Added an offline mocked v3 CLI integration run covering prompt selection, provider response handling, the shared live lock, v2 execution-evidence adapter reuse, and the saved v3 artifact. The full offline suite passes 218 tests. No paid API call or Docker execution was made.
- Added GitHub URL issue intake with strict URL/commit checks, bounded public issue and commit REST fetches, immutable local snapshots, and an issue-only prompt path. Existing approved pytest issues can be addressed by URL in verify and generation commands. Added pytest SWT-Bench onboarding that checks local benchmark metadata, fixed patch hash, pinned image, and buggy source smoke before atomically extending the registry; new rows carry a fixed patch hash while legacy bindings remain frozen. The full offline suite passes 226 tests, and frozen v2 `--collect` remains idempotent. A read-only live GitHub preview failed because this environment could not resolve `api.github.com`; no snapshot or new binding was written, and no paid model call was made.

## 2026-11-12 - V4 provenance and review completeness

- Froze the exact v4 public generation inputs and linked the archive hash to
  the plan and manifest. Batch preflight and each generation arm check current
  inputs against the archive; collection checks the archive binding. No model
  request was sent.
- Added issue-level meaningful-control viability to v4 review packets,
  worksheet import, source-bound JSONL, quality summary, and report. Each
  declared issue requires a Yes/No/Unclear answer and specific reason,
  including rejected generations. No actual v4 review is claimed.
- Future pytest SWT issue onboarding requires a verified official-patch smoke
  execution in the isolated fixed container, in addition to buggy smoke.
- The offline suite passes 238 tests. The v4 input lock verifies unchanged.
  With permitted elevated local Docker access, the latest no-API batch
  preflight confirmed all three images and source contexts and returned
  `ready_for_live: true`; six generation arms remain. Read-only onboarding
  for pytest-5227 passed both buggy and fixed-patch smoke, with no registry
  write or paid request.

## 2026-11-12 - First frozen v4 live workflow test

- Ran all six declared arms once, with 10 paid model calls and $0.02162725
  local usage-estimated cost. All first-run artifacts finalized and collected.
  Baseline mechanical fail-pass was 1/3; pair was 2/3.
- Generated 10 source-bound review packets plus a blank target-first worksheet.
  Static audit flagged neither accepted pair, but inspection found a likely
  vacuous control for pytest-5495 and a weak filename-coincidence control for
  pytest-5227. Independent quality judgments remain pending.
- Pytest-5692 exposed an XML wrapper parsing error in the baseline and early
  pair attempts; the final pair revision was rejected for oracle mismatch.
  Detailed observations and limitations are in `docs/V4_LIVE_TEST_RESULTS.md`.

## 2026-11-13 - Source-bound per-issue diagnostics

- Added an offline diagnostic renderer that rechecks selected run and result
  hashes after the full collector audit. It reports per-issue calls, tokens,
  local cost, measured test runtime, stop reason, attempt categories, and
  matched retrieved source paths without changing the frozen mechanical report.
- Added an advisory cue when a pair attempt's inner pytest fails for the target
  but passes for the control. It catches the pytest-5495 pattern found in the
  live run and explicitly leaves applicability to independent review.
- The v4 diagnostic report rendered idempotently; 239 offline tests pass, the
  frozen v4 input bundle still verifies, and no API calls were sent.

## 2026-11-13 - V4 review provenance

- V4 review import now archives the exact filled worksheet and a metadata
  record binding its hash to the review JSONL, manifest, reviewer name, and
  declared AI/human type. Reviewed reports display the declared type and state
  that review order and independence are not verified by software.
- A synthetic, write-free import check exercised the real frozen v4 manifest
  and all review packets. It validated successfully and wrote no review or
  research judgment. The synthetic worksheet was deleted afterward.

## 2026-11-13 - Quality-gated final exports

- Added a conspicuous README to mechanical target exports. Reviewed v4
  exports now require the archived worksheet and hash-bound provenance, and
  the declared reviewer kind must match that record.
- The quality summary rejects an applicable control if the same issue's
  control-viability judgment is No or Unclear. The exporter also requires
  viability Yes for an approved v4 pair. The frozen v4 mechanical collection
  still reproduces without API calls. A second synthetic, write-free import
  check passed against the real v4 packets; its temporary worksheet was
  deleted. The full offline suite passes 245 tests.

## 2026-11-15 - Retrieval audit and offline study completion

- Added a post-run, source-bound audit of retrieved buggy-source paths and
  snippet line spans against pinned official-patch file paths and old-side
  hunks. V4 had 2/3 fix-file hits but only 1/4 hunk overlaps; pytest-5495
  missed the changed source file and pytest-5692 retrieved the file but not
  a changed region. These are coverage proxies, not quality judgments.
- Added `scripts/finish_study.py` to reproduce the mechanical report, per-issue
  diagnostics, retrieval audit, control audit, and blank review materials for
  a completed multi-issue study. It ran idempotently on v4, four-issue v2, and
  v3 without API or Docker calls. Tests check hash tampering and that the
  finisher removes the API key from child process environments.

## 2026-11-15 - Verified SWT GitHub issue source bindings

- Found that the v4 SWT instance numbers refer to fixing pull requests, while
  the benchmark report texts come from linked public issues 5214, 5260, and
  5471. The generic issue intake correctly rejected `/issues/5227` as a PR.
- Added a separate, immutable source binding that fetches the actual public
  issue and approved buggy commit, requires exact report-text equality with
  SWT-Bench metadata, and rechecks it on load. All three v4 bindings were
  fetched and saved after the paid run, with no model API calls. The frozen
  v4 generator input remains the benchmark copy; future studies need to bind
  these sources before generation for a direct-GitHub provenance claim. The
  full offline suite passes 252 tests, all three archived bindings reload
  against the approved registry and benchmark text, and the v4 input lock
  remains unchanged.

## 2026-11-15 - Prospective GitHub source gate

Added an immutable source declaration for a future frozen v4 cohort and a
batch wrapper that verifies every linked public GitHub report against the
frozen benchmark mirror before and after execution. The declaration refuses
to be created after a batch binding or v4 generation artifact exists. The
completed v4 holdout is therefore correctly rejected as a prospective use
of this gate. No paid model requests were made for this implementation.

## 2026-11-15 - Linked GitHub issue onboarding

The supported pytest SWT input path now accepts the actual linked GitHub
issue URL plus buggy commit and pinned image. It resolves the fixing PR
instance by exact public-report and commit match, then smoke-checks and saves
the source and approved execution bindings. This fixes the prior assumption
that a linked issue number equals the SWT instance number. Offline tests cover
distinct issue/PR numbers, mismatch/ambiguity/pull-request rejection, and
idempotent registration.
The read-only resolver was also exercised against GitHub's live issue 5214
and exact buggy commit, correctly returning PR instance 5227. A no-write
full onboarding preview reached the Docker image check; Docker Desktop's
Linux engine was unavailable, so live buggy/fixed smoke execution remains
unverified in this session. The command now reports the image failure reason.

## 2026-11-15 - Docker-backed prospective batch preflight

After Docker Desktop started, no-write live GitHub and Docker onboarding
checks passed for all three v4 issues: linked report and commit, pinned Linux
image, buggy smoke, and official-patch fixed smoke. The prospective
GitHub-verified wrapper now repeats those Docker checks for every source-bound
issue in `--preflight` and `--live` before paid generation. The new cohort
helper passed against all three existing v4 bindings without any model call.
The completed v4 paid run remains historically post hoc for GitHub sourcing.

## 2026-11-15 - Multi-issue cohort declaration

Added an offline cohort declaration from an ordered list of linked GitHub
issue URLs and buggy commits. It resolves every entry through approved SWT
image and verified source bindings, rejects duplicates and reused v4 issues,
and writes the v4 plan only after all entries pass. The registry capacity is
now sufficient to hold 100 new issues alongside earlier approvals. Input and
source freezing remain separate explicit steps before generation. The current
60-call/$1 local ledger still prevents a 100-issue paid run.

## 2026-11-15 - Repository cohort onboarding

Clarified that the objective is a sizeable set of issue reports from one
repository, rather than a particular count. Added a bulk onboarding command
that previews every linked GitHub report, buggy revision, local image, and
buggy/fixed smoke before writing any new bindings. It reports per-issue
failures and partial writes. Local SWE-bench image discovery resolves a
unique repository tag to a complete immutable image ID and verifies the
Linux image; callers may still supply a pinned ID. A live no-write bulk
preview passed on all three existing v4 issues. This removes per-issue CLI
invocation but does not acquire missing images or expand the paid ledger.

