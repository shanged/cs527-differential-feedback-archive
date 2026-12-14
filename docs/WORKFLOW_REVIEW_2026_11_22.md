# Workflow review, 2026-11-22

This review focuses on measured reproduction performance and reliable collection
of broader evidence. V14's planning additions did not improve the two-issue
cohort; v15's enum experiment was interrupted. Neither is promoted as an improved
method. V16 keeps v13 generation/revision behavior and changes citation handling
only, then tests all eight installed approved issues. Details and results belong
in `V16_BROADER_DEVELOPMENT.md`; no outcome-based issue replacement is permitted.

| Component reviewed | Assessment and action |
|---|---|
| Issue intake and registry | All eight exact approved SWT pytest bindings are used. Public benchmark issue mirrors are generation inputs; gold patches/tests are not. These are development-exposed cases, not new GitHub-verified holdouts. |
| Retrieval | Keep bounded BM25 retrieval from exact buggy Git blobs and matched context for both arms. A test exposed inherited host Git configuration contamination; the disposable test repository now isolates Git command-line config. Retrieval is still a lexical proxy, so path and hunk coverage are measured separately. |
| Generation | Preserve v13 prompt bytes and the same model/settings. Do not stack more planning instructions without evidence of a gain. |
| Candidate parsing/static checks | Keep syntax, oracle and bounded contrast checks unchanged. A minimal edit is not semantic control proof; rejection categories will identify false-positive candidates for later investigation. |
| Execution adapter | Preserve immutable local images, fresh containers per member, resource/I/O limits, buggy-source verification and strict one-test JUnit validation. Docker was restarted explicitly; no image pull or build is required for this cohort. |
| Differential feedback/revision | Preserve v13's existing execution/review feedback and shared four-call budget. V14's additional witness/contrast mechanism remains separately reproducible, not silently mixed into v16. |
| Reviewer contract | V16 uses the old six-string response schema. Three short IDs resolve to source excerpts locally; IDs, resolved text, field ownership and exact source membership are checked. Unknown/cross-field IDs fail closed. This removes copying punctuation from the task without relaxing evidence binding. |
| Semantic review | Keep target-only blinding, causal issue/test/failure assessment and valid aligned verdict requirement. Correct IDs do not make a verdict correct. Unclear/negative verdicts remain retained; independent reviewer calibration is still open. |
| Shared budget | User reviewed provider usage ($0.25 total reported). Retain the old reservation as a conservative manual debit. Cover the 64-call/$0.80 cohort under 240 calls/$1.50 cumulative local guards, within the authorized development allowance. Final-evaluation funds remain unused. |
| API transport/persistence | Enable request/response/failure journals before transmission/settlement. Verify live journal coverage after the cohort. No uncertain request is automatically retried, and old incomplete v15 work is not resampled. |
| Acceptance/fixed check | Preserve target-fail/control-pass plus aligned target review. Freeze the selected target before isolated official-fix evaluation. No fixed outcome becomes generation feedback. |
| Batch resumption | Keep first-run selection and unattributed-request protection. Frozen input hashes are checked before paid arms; completed arms cannot be regenerated for a more favorable outcome. |
| Metrics and denominators | Report all eight issues, both arms, false acceptance, explicit execution coverage, invalid citations, static rejection, budget stops, role-level tokens/cost and model/test runtime. Pending outcomes are not silently scored as failures. |
| Review/export | Generate source-bound target/control/viability worksheets and all-call calibration packets without filling judgments. Mechanical exports remain labeled separately from independently reviewed exports. |

The major unresolved strategy risk is still meaningful control selection, not
the existence of an execution loop. Global missing features may have no obvious
non-triggering input under an unchanged invariant; repeated failed controls alone
do not prove non-applicability. The larger cohort must expose these cases rather
than weaken an oracle or drop them from the denominator.

The evidence-ID change has bounded input overhead. No claim of better fail-pass
rate or lower total cost will be made merely because its contract is simpler.

## Findings after the completed cohort

The paired strategy underperformed: baseline 4/8 fail-pass versus paired 1/8,
with higher paired model cost and latency. All 11 reviews used valid evidence
references, while 16/22 paired generations were rejected statically before
execution. The contract fix worked for the observed calls; pair construction
remains the dominant performance bottleneck. Full results and accounting are
in `V16_BROADER_DEVELOPMENT.md`.

All 45 API request/response pairs were replay-audited. Full offline suite: 569
tests pass; fourteen completed studies and ten calibration sets replay unchanged.
A separate reference-runner Git ownership incompatibility was fixed with a
temporary exact-path trust configuration. All eight issues reproduce; ten
pytest-7168 fail-to-pass labels pass both revisions and remain mismatches.

## Remaining differences from the intended workflow

| Priority | Expected behavior | Current shortcoming / missing implementation |
|---|---|---|
| High | Construct a runnable pair differing only in a meaningful trigger | Two code bodies still frequently diverge structurally; 16/22 generations rejected. A single-template/explicit-edit construction path is not implemented. |
| High | Preserve safe oracle structure through supported cleanup contexts | Unknown context managers around assertions are conservatively rejected; three TemporaryDirectory cases need a narrow, justified analysis rather than a blanket exemption. |
| High | Control actually removes the causal trigger while preserving the oracle | Static edit checks and target-fail/control-pass do not establish semantic validity. Independent control applicability/issue-level viability remains unreviewed. |
| High | Accepted target tests the reported behavior | Target-only review can be wrong; baseline had one fixed-code false acceptance. Independent target-quality and all-call reviewer calibration remain blank. |
| High before final claims | Demonstrate reproducible benefit on unseen issues | All eight cases are development-exposed and paired performance is worse. A new frozen holdout/multiple-seed evaluation has not been run; final allowance is untouched. |
| Medium | Complete benchmark labels act as reliable reference transitions | Ten 7168 labels do not match observed pass/pass behavior. Discrepancy is retained; no correction is inferred. Reference checks cover declared failing tests and a bounded passing sample, not the full suite. |
| Medium | General issue/source onboarding and retrieval cover relevant code | The measured cohort is one repository and lexical buggy-source retrieval is a proxy for relevance. Broader repository effectiveness and retrieval completeness remain unestablished. |
| Medium | Provider schema alternatives remain interoperable and diagnosable | V15's enum schema experiment remains incomplete and incompatible in its observed request. V16 avoids it using the earlier supported schema; the original rejection's exact cause remains unknown. |

The next optimization should address pair construction and supported structure,
with unchanged first-run evidence retained. More prompt instructions alone have
not demonstrated a benefit. None of the remaining semantic judgments were
fabricated to make the workflow appear complete.

## Subsequent v17 implementation and diagnostic

The single-target/explicit-edit construction path in the gap table above is now
implemented as opt-in v17. On four predeclared adaptive issues, paired fail-pass
was 2/4 versus fresh baseline 3/4; historical v16 paired was 1/4 on these same
issues. Paired static rejections fell from 8/10 to 2/8, with unchanged checks.
See `V17_PAIR_CONSTRUCTION.md`. This is promising diagnostic evidence, not
paired superiority. Input-dependent expected values and failing JUnit controls
remain high-priority gaps; target-preserving repair scheduling is not implemented.
The independent quality/calibration, applicability and held-out-evaluation gaps
remain open. All 578 offline tests pass; no research judgments were auto-filled.

## Subsequent v18 control-planning experiment

Investigating the logging case found a potential coincidental filename match,
so no input-relative oracle exemption was implemented. V18 instead changes only
paired planning/repair instructions. On three adaptive cases, paired success
was 2/3 versus previous same-issue v17 1/3, with zero static rejections across
five generations. The fresh baseline was 3/3; its unchanged initial requests
also yielded different results, so causal attribution is not established.
See `V18_CONTROL_PLANNING.md`. JUnit remains both-fail. Early target review and
source-bound reuse while repairing its control remain proposed, not implemented;
strict pair acceptance and independent semantic/calibration gaps remain.
Full offline suite: 583 passes. No research judgments were auto-filled.

## V19 checkpoint and fixed-source correction, completed 2026-11-23

Target-quality checkpoints are now implemented and tested. The eight-issue run
produced baseline 6/8 confirmed fail-pass versus paired 3/8 confirmed with one
fixed check inconclusive. Four early checkpoints ran, but none led to pair
acceptance. This does not demonstrate a checkpoint effectiveness gain.

A trusted import probe found a real evaluation defect: an accepted target's
child discarded PYTHONPATH and ran the buggy installation during fixed checking.
The new fixed-only source guard marks that check inconclusive. Guarded rechecks
of all ten accepted frozen targets produced nine passes and one inconclusive.
The original report remains unchanged with a supplemental audit caveat. See
`V19_TARGET_CHECKPOINT.md` and `FIXED_SOURCE_BINDING.md`. Final suite: 599 passes.
Safe argv-binding support, richer context, replicate identity and independent
quality/control applicability remain open. No manual judgments were fabricated.
