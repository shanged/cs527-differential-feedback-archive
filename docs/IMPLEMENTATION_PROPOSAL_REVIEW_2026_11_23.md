# Current implementation versus the written proposal

> Final closeout update (2026-11-24): see [the matched-feedback diagnostic](FINAL_FEEDBACK_DIAGNOSTIC.md).
> Common-seed target reproduction ties at 11/13 across target-only, hidden-control
> and visible-control branches after a uniform measurement correction. The
> proposal's additional mechanical control condition completes on 5/13. No
> target-success benefit from revealing control execution is observed. A safe
> patched-root prefix rejection in fixed evaluation is repaired and regression
> tested; original scores and frozen artifacts remain intact. All 718 tests and
> 27 historical reports/23 calibration sets pass. These development diagnostics
> do not replace the production studies, certify semantic control quality or
> establish unseen generalization. The detailed review below preserves its
> earlier implementation checkpoint.

> Latest implementation update (2026-11-24): [V36](V36_BINDING_USE.md) rejects bounded unsupported control read paths and supplies source-bound repair facts while preserving unknown dynamic/source-text use. Three diagnostics retain 1/3 success; summary reaches fixed-pass in 3 calls versus the saved 6. Scope/JUnit remain unsuccessful. [V35](V35_BUDGET_ABLATION.md) budget results and bytes/cache semantic concerns are unchanged; the new gate is not semantic certification. Original V30 primary scores remain 8/8 baseline versus 3/8 paired, with no new independent quality or generalization claim.

Reviewed 2026-11-23 against `../../project_proposal.txt`. This supersedes the older proposal/gap inventories for current functionality; older dated files and experiments remain historical evidence. The proposal's hypothesis of better reproduction is an empirical question, not a promise the code can guarantee.

## Review scope and conclusion

Traced the public issue/approved revision path, buggy-source retrieval, pair construction and oracle/contrast validation, baseline and reviewed generation state machines, outcome classification and nested observations, checkpoint/revision budgeting, review evidence and artifact reconstruction, isolated execution, fixed-source verification, collection/metrics, independent review/calibration and target export. Reconstructed completed historical reports/calibration packets and ran the complete offline suite. This is a source and functional review, not formal verification of every legacy variant or arbitrary generated program.

The approved pytest benchmark workflow implements the proposal's central sequence: issue plus buggy revision, matched bounded context, minimally altered target/control, buggy-only differential revision, strict target-fail/control-pass acceptance, frozen target, isolated official-fix evaluation, and target-only export. Current versions additionally require source-bound AI target alignment and control validity. These are declared safeguards beyond the proposal's mechanical acceptance condition, consume the matched call budget, and remain fallible. They must not be treated as independent quality ground truth.

Two high-priority implementation defects are fixed in opt-in V28: explicit source-bound pytest INI input construction and call-slot-aware both-fail checkpoint scheduling. A separate calibration metadata omission is also fixed and regression-tested, with its original derived index preserved. Earlier protocols retain their old decisions, including failures; the new behavior is not retroactively applied to improve old scores. See `V28_INI_AND_REPAIR_BUDGET.md` for the frozen protocol and results.

## Proposal requirements checked

| Written requirement | Current implementation and evidence | Assessment |
|---|---|---|
| GitHub issue and buggy revision as input | Public SWT metadata and GitHub onboarding project only public issue fields; approved repository/commit/immutable runner bindings are checked. Source is read from exact buggy Git blobs. | Implemented for registered runners. Arbitrary repositories still require onboarding and runner validation. |
| Limited source and existing-test context | Bounded buggy retrieval/ranking and function/test excerpts; frozen study collection checks that both arms receive identical context. | Implemented; relevance remains imperfect, especially repr context. |
| Nearly identical target/control, changing only the trigger | Typed scalar constructor and structural/oracle gates preserve shared source. V28 adds an explicit one-setting INI data intervention bound to an actual file and pytest consumer. | Implemented for a deliberately bounded subset. Semantic trigger validity is not established by syntax. |
| Preserve setup, operation and intended behavior | Code/driver/oracle checks reject supported weakening patterns; V27/V28 reviewers separately assess actual control validity. | Enforced conservatively, not completely provable. Some generated controls still fail or change expected behavior. |
| Run both on buggy code during an iteration | Fresh isolated containers share the approved buggy image; result/exit-code/JUnit and bounded nested observations are audited. Statically invalid generations are rejected before execution. | Implemented for executable candidates. Skips/timeouts/unknown errors cannot count as reproductions. |
| Both fail similarly: repair shared setup/logic | Differential evaluator, candidate setup/collection diagnosis and retained execution/review memory feed revision. | Implemented. V28 prevents a late advisory checkpoint from consuming a repair's only remaining call slot. |
| Both pass: revise trigger/oracle | Combined-outcome feedback revises rather than accepts. | Implemented; some revisions still remove a working target trigger. |
| Target passes/control fails: reconsider distinction | Dedicated outcome classification and next action, with both observations retained. | Implemented. No reversed pair acceptance. |
| Accept only target fail/control pass | Exit-code-consistent mechanical contrast plus fresh source-bound aligned target and valid control assessments. Both-fail checkpoints never accept. | Implemented with additional declared AI gates. Their instability is an unresolved empirical weakness. |
| Control is diagnostic, final output is the target | Frozen target hash, fixed evaluation and target-only export; raw pairs remain as audit evidence. Mechanical exports are distinguished from independently reviewed exports. | Implemented. Keeping audit records does not add a control to the delivered test. |
| Fixed revision evaluated only after generation; no fix feedback | Frozen accepted artifacts and settled usage checked before pinned official patch access; fixed-only source guard detects wrong child imports. No fixed outcomes/patch/gold tests enter model requests. | Implemented on the registered path; inconclusive outcomes remain separate. |
| Same model, context, attempt limit and environment | Frozen inputs bind model/prices/low reasoning, four total API calls, generation limits, same per-issue context/image and limits. All generation/review calls are counted. | Implemented resource matching. Four calls are not four guaranteed executed candidates; paired-specific checks and review costs are part of the method. |
| Primary fail-pass rate; false acceptance and cost/failure measures | Collector audits first runs and complete denominators; fixed failures, incomplete checks, costs, tokens, runtime and call roles are distinct. Explicit execution-coverage audit supplements the legacy executable flag. | Implemented. Do not describe the legacy last-executed flag as final-candidate executability. |
| Record meaningful-control applicability and gained/lost successes | Separate issue-only viability and target-first/control-second review packets, uncertainty-aware import/export, paired success tables. | Tooling implemented; current independent judgments are still unfilled. Applicability analysis is incomplete as research evidence. |
| Selected Python SWT-Bench Lite issues, preferably few repositories | Eight approved pytest development issues; further linked GitHub/SWT onboarding tools exist. | Within the small-repository scope, but too narrow and repeatedly tuned for a general effectiveness claim. |

## Fixed defects and why the fixes are bounded

**INI input rejected as Python.** The preserved V27 logging candidate assigns `[pytest]` and `log_cli=true` to `config_text`. This text parses as Python, so generic embedded-program detection descends into it and loses the named data binding. Repeated calls cannot fix the unsupported representation merely by repeating that selector. V28 requires the explicit `pytest_ini` type, strict flat configuration parsing with interpolation disabled, one supported setting change, one local assignment/write, and an explicit direct pytest `-c` consumer of that file. The target bytes and common oracle remain intact. The normalizer operates only after exact proposal reconstruction and original oracle validation. Tests reject Python-file substitutions, executable payloads, changed assertions, duplicate/default sections, extra settings, aliases, rebinding and alternative consumers. Generic embedded-code detection is unchanged for all earlier profiles.

**Review consumes the repair slot.** With one static rejection followed by a both-fail candidate, the old scheduler spends call three reviewing a candidate it cannot accept and then cannot afford another generation plus review. V28 uses those actual execution results directly for revision unless three remaining call slots and a future generation exist. An early checkpoint can still inform revision. A passing mechanical contrast always requires fresh review. Tests run both schedules on the same scripted sequence and audit the resulting artifacts; V28 can repair and accept on call four where V27 stops. This does not guarantee that live repairs will find a meaningful control.

The INI grammar/data handling follows [Python's configuration parser documentation](https://docs.python.org/3/library/configparser.html) and [pytest's configuration documentation](https://docs.pytest.org/en/stable/reference/customize.html). Its source-binding approach extends the project's existing argv normalization. It is intentionally a small supported subset, not a general code/data classifier, arbitrary INI editor or proof of causal validity.

## Current research evidence

The latest all-eight comparison remains V27: baseline 7/8 and pair 3/8 confirmed buggy-fail/fixed-pass; zero accepted fixed failures/inconclusive fixed checks. The paired aggregate has not improved over V23's 3/8. V28's targeted study is reported separately and must not replace or be pooled into that denominator.

V27 also proves reviewer instability on identical input: the original low-effort repr review is misaligned, while an out-of-loop replay with the exact same wire hash is aligned. Medium effort does not show an isolated advantage in the small diagnostic. Original decisions remain unchanged; there is no repeat-until-approval acceptance policy. The control-validity gate does cause a real cache-case revision before acceptance, but machine control assessments are still not independent quality labels.

V28's targeted comparison completes all four first arms: baseline 1/2 and pair 1/2, baseline one accepted fixed failure, pair none, no inconclusive fixed checks. Logging is recovered with a meaningful configured contrast and confirmed fixed pass. Scope still both-fails in the pair, but the new schedule executes a further repair rather than consuming its slot on a checkpoint. The baseline scope test guesses unsupported exact scope strings and fails its held-out check. These results expose semantic/oracle weaknesses without using the official fix as generation feedback. The full suite passes 665 tests; all eleven new raw responses replay; twenty-five completed reports/twenty-one calibration sets reconstruct. Newly added constructor regressions use a minimal local fixture instead of requiring a paid run archive.

## Remaining weaknesses and differences, in priority order

| Priority | Remaining weakness or proposal gap | Current status / necessary next evidence |
|---|---|---|
| High | A fallible reviewer can reject a source-supported failure chain and steer revision away from the public reproducer. | Still open. Identical-input disagreement is established. Need independent all-call calibration and a separately declared target-preservation/verification experiment, not automatic approval after a favorable replay. |
| High | Aligned targets do not necessarily have demonstrated non-triggering controls; scope/JUnit changes can leave both members failing. | Still open. Improve operation/common-invariant planning and separately assess issue viability. No automatic inapplicability labels or denominator exclusions. |
| High, evidence | Independent issue alignment, control applicability and issue-level viability judgments are unfilled. | Tooling exists; research quality/applicability claims remain incomplete. Same-backbone reviews cannot substitute for independent evidence. |
| High, evidence | Many versions are tuned on the same eight pytest issues, one seed per condition; V28 targets two known failures. | Development evidence only. Freeze a final protocol and genuinely unused evaluation cases or declared replications before a general improvement claim. Separate final-evaluation budget is untouched. |
| Medium | Retrieval can miss the relevant implementation even with a long public traceback. | Existing posthoc coverage audits expose this. Any retrieval change needs matched inputs and measured relevance/gain; do not expose official-patch locations to generation. |
| Medium | Supported pair edits/INI syntax and subprocess tracing are deliberately narrow. Some legitimate tests are rejected; unobserved launch APIs cannot be inferred from absent traces. | Explicit limits, not universal support. New consumers/settings need source-bound rules and tests, preserving execution/error safeguards. |
| Medium | Four total API calls leave little space for construction repair, semantic review and revision. | Late-checkpoint waste fixed in V28; overall opportunity cost remains. Any larger budget must be declared and matched across arms. |
| Medium | Historical generic CLI commands select old protocols; many repeated version capability sets create maintenance risk. | Use explicit V28 study plans for current work. Legacy commands remain for reproducibility; consolidation should preserve archived request bytes and behavior. |
| Medium | Some older regression tests require the local benchmark corpus and archived research runs. | New INI constructor tests use a minimal local regression fixture. A reproducible public test/data package is still needed for clean-checkout research delivery. |
| Scope | Arbitrary GitHub projects do not automatically have a reviewed runner/image/dependency setup. | Registration/onboarding is still required. The current selected pytest scope matches the proposal's manageable-cohort choice, not universal Python support. |
| Deliverable | Final independent evaluation, applicability analysis and final research write-up are unfinished. | Workflow implementation does not by itself complete the proposed research study or establish its hypothesis. |
