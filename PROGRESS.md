# Project Progress Log

This is the living record of work completed for the CS527 project. Update it after every meaningful implementation, experiment, or reporting session. Planned work is kept separate from completed work.

The **Current status** block and newest entries are authoritative. Older dated
entries preserve what was true *at that time*; their "still required" and
"next" notes may have been completed by later entries.

## Current status

- Phase: two-issue model-generated fail-pass demonstration completed; a separate two-issue prospective matched pilot is frozen and both new environments are verified without API calls; baseline and comparison framework are implemented; actual paid pilot remains
- End-to-end SWT-Bench issues completed: 2 (`pytest-dev__pytest-7432` and `pytest-dev__pytest-7373`; two issues are not a representative success-rate estimate)
- Pilot results: two separate live accepted pairs on pytest-7432 and one revised accepted pair on pytest-7373 each produced target failure/control pass on buggy code and frozen-target pass on fixed code; these are three runs across two issues, not three independent benchmark successes
- Main remaining work: run each arm once on the two predeclared prospective issues when paid testing is desired, perform a human issue-alignment/control review, and analyze the matched outcomes. A preliminary assistant review of the older pairs is documented separately. The user privately configured an API key and provider hard spend limit for earlier paid live calls; no baseline API request has been made.
- Docker Desktop Linux engine: running; approved local Docker checks reach its named pipe, though sandboxed checks without that access may report it unavailable
- Next milestone: paid matched pilot on the frozen 7168/5221 issue set when the user chooses to spend on model calls; then human review and final analysis
- Midterm-safe demonstration: two real issues have complete model-generated buggy-fail/control-pass/fixed-target-pass results. Pytest-7373 took one revision; pytest-7432 has two successful runs. No comparative performance claim is supported.
- Paused-work summary and next-session safety gates: `docs/PAUSE_HANDOFF.md`.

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

