# V4 held-out SWT-Bench Lite study plan

The proposed evaluation compares a single-target iterative baseline with a
target/control iterative workflow on the **same** selected issue reports,
buggy source context, model, attempt limit, and isolated execution environment.
The target is frozen before fixed-code evaluation. The official fix is never
given to generation or used as revision feedback.

`config/studies/v4_holdout.plan.json` declares three pytest SWT-Bench Lite
issues: pytest-5227, pytest-5495, and pytest-5692. The initial selection was
the first three issue IDs in ascending order among the seven pytest issues in
the local SWT Lite metadata absent from the four-issue v2 development set:
5227, 5413, and 5495. Before any v4 generation, onboarding 5413 failed
because the currently published Docker image ID conflicts with an earlier
audited fixed-source binding. The next unused ID, 5692, replaced it. Selection
used identifiers, repository, and infrastructure readiness only, before any
v4 model outputs or test outcomes. The issue reports and some oracle ideas
were inspected during project development, as documented in the pilot
selection notes. These issues have not been used in this project's paid
generation runs, but they are not fully unseen to project development and are
not guaranteed absent from the model's pretraining data.

V4 inherits v3's bounded buggy-source retrieval, execution and feedback,
source-dependent oracle check, four-call per-arm limit, fixed-code
finalization, source-bound review, and matched batch collection. It adds a
preflight rejection for a literal expectation assigned to a variable and used
only by an assertion when that value differs between target and control. This
blocks the concrete v3 pytest-5221 control failure. The check is conservative
and cannot prove semantic control validity; independent target-first quality
review remains necessary. Earlier v1-v3 results and decisions are frozen.

## Readiness and execution

All three declared issues now have exact local Docker image IDs and are
registered in `config/approved_issues.json` after the benchmark base commit,
official patch hash, Linux image, source tree, and standalone pytest smoke
test passed. The failed 5413 onboarding was not registered. These checks sent
no model requests. Do not select or replace issues based on generation
outcomes. Any later replacement needs a new declaration before generation.

After all three are bound, run `scripts/run_study.py
config/studies/v4_holdout.plan.json --preflight`. Its local ledger must have
enough **worst-case** capacity for six arms: 24 calls and $0.30 at the
configured per-arm caps. The local call cap was raised from 40 to 60 after
three new issues passed no-API onboarding; the $1 local cost cap remains.
With 30 historical calls, the declared study fits the 30 remaining call slots
and approximately $0.897 of local cost capacity. A provider project hard
spend limit and explicit live flags remain mandatory. The first frozen v4
batch has now run; see `V4_LIVE_TEST_RESULTS.md` for actual calls and outcomes.

The exact v4 public issue reports, prompt/schema bytes, approved image and
fixed-patch bindings, model settings, and generation implementation hashes
are archived in `config/studies/v4_holdout.inputs.json`. The declared plan
binds the archive hash. Run `python scripts/freeze_study_inputs.py
config/studies/v4_holdout.plan.json` to verify the existing lock without
model calls. The live batch checks this lock before each generation arm.
Future pytest issue onboarding requires both buggy-image and official-patch
fixed-container smoke tests before registration.

The full `--preflight` completed successfully without API calls. It verified
all three pinned images and bounded buggy-source contexts, found six missing
generation arms, no pending ledger request, 30 available local calls, and
approximately $0.897 remaining under the $1 local estimate cap. Its
worst-case reservation is 24 calls and $0.30. This is execution readiness,
not an evaluation result or confirmation of the provider's current limit.

Before the paid batch, the 2026-11-12 recheck with local Docker access
confirmed all three pinned images and source contexts and returned
`ready_for_live: true`. It reported six missing generation arms and sent
no model requests itself. Docker access from the restricted shell was denied, so
this check used permitted elevated local Docker access. A read-only onboarding
smoke for pytest-5227 also passed both buggy and official-patch fixed
containers; it did not register the issue again.

An explicit live batch runs both configurations for each issue, alternates arm
order by issue, and preserves first-run artifacts. Collect the mechanical
summary, prepare target-first blinded packets, obtain independent issue
alignment and control-applicability judgments, and report mechanical and
reviewed results separately. Analyze per-issue gains, losses, failure
categories, attempts, runtime, tokens, and cost. Three selected issues support
descriptive findings, not a population-level performance estimate.

V4 review materials also require an issue-level Yes/No/Unclear assessment of
whether a meaningful non-triggering control is possible, with a specific
reason for every issue. This includes rejected generations and remains
separate from judging an accepted control.
