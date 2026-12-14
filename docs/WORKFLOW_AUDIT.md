# Workflow audit (2026-11-10)

> Historical checkpoint. The current proposal/functionality review and remaining-priority table are in [IMPLEMENTATION_PROPOSAL_REVIEW_2026_11_23.md](IMPLEMENTATION_PROPOSAL_REVIEW_2026_11_23.md); latest tested fixes/results are in [V28_INI_AND_REPAIR_BUDGET.md](V28_INI_AND_REPAIR_BUDGET.md). Older results below are preserved as dated evidence.

Scope: the proposal in `../../project_proposal.txt`, the v1 and v2 study plans,
the runnable CLI and scripts, and the saved four-issue artifacts. This review
followed the path from issue declaration through output and used no paid API
requests or image pulls. It is a code and workflow audit, not a new empirical
evaluation of the method.

| Stage | Verified path | Remaining limit |
|---|---|---|
| Declare issues | A plan lists unique approved issue IDs. The first saved run per issue, arm, and protocol is selected. Reusing the same issue and protocol under a different study ID is rejected. Any public GitHub issue URL plus a full buggy commit can now be frozen as a separate intake snapshot. Approved pytest issue URLs resolve directly in the live CLI, and a verified SWT onboarding command can register another compatible pinned pytest issue. | The registry currently contains four pinned pytest issues. The 100-issue plan limit is a format limit, not 100 ready-to-run images. Other repositories still need a reviewed executor and fixed-check method; an intake snapshot alone never authorizes execution. |
| Spend and resume | Live batch mode requires the provider-limit flag, a private key only for missing generation, a local ledger with no pending charge, and a plan binding before its first call. It locks out a second batch process, refuses to repeat a paid request without a saved response artifact, and requires enough local budget for all missing arms at four calls and $0.05 each. Direct manual paid arms now hold the same live lock through artifact publication; batch children use their batch owner's lock. | The provider hard limit is set outside this program. The existing ledger has 27 settled calls and about $0.09706 local usage-estimated cost; 13 of its 40 call slots remain. A crash can leave `runs/generation/batch.lock`; inspect its PID and ledger before removing it. |
| Retrieve context and generate | V2 reads bounded buggy-revision source/test snippets from the pinned image. Baseline and differential arms use the same model, issue context, and per-arm call/usage limits. The paired arm executes target and control independently on buggy code each iteration. | Lexical retrieval may miss relevant files. Structural checks and nested pytest tracing catch some invalid candidates but cannot prove that a failing assertion matches the issue. |
| Finalize | An accepted first run is frozen by hash and checked only on the pinned fixed revision. The batch now detects an accepted result marked `not_run` and performs its missing fixed check. Rejected runs receive an audited result without a fixed check. | Fixed execution can remain inconclusive due to infrastructure or test errors. The batch preserves that outcome rather than selecting a later favorable check. |
| Collect and report | `run_study.py --collect` re-audits all arms and regenerates the immutable manifest, comparison, mechanical report, and exact target files without an API key or Docker. The frozen four-issue study completed this command twice. | The four selected issues are descriptive; they do not estimate performance on unseen issues. A new protocol version is needed to rerun the same issue set as a new study. |
| Quality review | `prepare_study_review.py` builds target-first packets and a blank worksheet for accepted arms. `import_study_review.py` imports source-bound judgments, records nulls for rejected arms, and writes separate reviewed reports and exports. Labels now extend beyond Z for larger plans. The existing v2 AI worksheet validated and reproduced its reviewed outputs. | The saved review is from a separate-context Codex AI reviewer, not a human or a different model family. Human judgment remains optional but needed for stronger quality claims. Review packets are practically blinded, not cryptographically blinded. |

## Defects found and fixed in this audit

1. The batch required `--live` to regenerate a completed study. `--collect`
   now performs the entire offline output path.
2. Mechanical target export metadata changed after the frozen files were
   written, breaking idempotent collection. Mechanical exports again omit the
   absent `quality_review_kind` field; the frozen four-issue export reran
   without changing file bytes.
3. A later study ID could silently reuse an earlier run of the same issue and
   protocol. Plan preparation now rejects that overlap. Fresh live batches
   also bind the plan hash and ledger starting position before sending.
4. A settled request with no saved generation artifact could have triggered a
   new paid generation on resume. The batch now checks request and response IDs
   against saved attempts and stops for inspection.
5. The review importer supported at most 13 issues and assumed every arm had
   an accepted test. It now supports the 100-issue plan format and assigns null
   judgments to rejected generations. A generic packet and worksheet workflow
   replaces hand assembly for future studies.
6. The one-arm launcher listed four IDs in code even though the registry is
   the actual allowlist. It now validates IDs through that registry.

## Verification

- `python scripts/run_study.py config/studies/v2_four_issue.plan.json --collect`
  completed with no API calls and unchanged frozen mechanical artifacts.
- `python scripts/prepare_study_review.py config/studies/v2_four_issue.json --write`
  produced twelve source-bound packets and a blank worksheet.
- The existing v2 AI worksheet passed the generic importer and reproduced its
  reviewed report and three quality-filtered target exports offline.
- The offline unit suite passes 194 tests, including new cases for rejected
  review arms, labels beyond Z, batch locking, plan conflicts, and unattributed
  paid requests.

## Follow-up (2026-11-12)

The batch now has a study-wide `--preflight` mode. It runs each approved issue's
trusted pinned-image smoke check and v2 buggy-source-context preview, then
reports whether the local ledger can cover the worst-case allowance for every
missing generation arm. Live mode enforces the same budget gate before any
paid request. On the completed four-issue plan, the offline preflight verified
all four images and source-context previews; it sent zero API requests and
pulled or built no image. The ledger still has 13 call slots and about $0.90294
of local estimated capacity. The initial preflight surfaced a preview-contract
mistake in the new checker, which was corrected and reverified.

The next code pass made a fresh-checkout preview work when `runs/generation`
and `runs/results` do not exist yet. It also rejects linked artifact directories
before paid generation and prevents a manual v2 arm from sending while a batch
holds its live lock. An unready `--preflight` now exits nonzero for shell users.
The full offline suite passed 202 tests after these changes, and the frozen
four-issue `--collect` command remained idempotent. No paid calls were made.

## Artifact persistence follow-up (2026-11-12)

The paid CLI previously wrote directly to the final generation filename. An
interrupted write could leave partial JSON with a first-run-shaped name. New
runs now serialize and size-check before writing, flush a temporary file, and
publish accepted-run digest and complete JSON in that order. First-run
selection ignores the temporary filenames. An interrupted publication was
tested to leave no selected JSON or digest. A crash before publication still
requires manual ledger and file inspection; the batch will not buy another
response automatically. The full offline suite passed 205 tests after this
change, with no paid request.

## Shared paid-generation lock (2026-11-12)

Direct manual paid arms now acquire the same exclusive lock used by the batch,
from the pre-send image check through complete generation artifact publication.
A batch child verifies its inherited owner marker and reuses the parent's lock;
it cannot run if that lock has disappeared. Two manual arms, or a manual arm
and a batch, cannot send concurrently through the supported commands. Offline
tests cover contention, exception cleanup, and batch-child ownership. The
full suite passes 207 tests. No paid request was made.

## Study-wide structural review screen (2026-11-12)

The offline `audit_study_controls.py` command now applies candidate audit
checks to every accepted differential arm after re-auditing the study manifest.
It binds each finding to the first-run source hash and writes a separate,
idempotent `control_audit.json`; frozen generation, mechanical summaries, and
review judgments remain unchanged. On the four-issue study, three pairs have
advisory flags. Pytest-7432 and pytest-7373 have dynamically generated inner
pytest source that static inspection cannot verify; pytest-5221 has the
source-dependent oracle-change flag. Exactly one pair has an oracle-change
flag. The audit now also follows a single-assignment `read_text()` result used
by an assertion. These warnings require reviewer interpretation and are not
automatic proof of an invalid control. The full offline suite passes 210
tests, and no paid call was made.
