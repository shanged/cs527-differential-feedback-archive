# Final matched-feedback diagnostic

Protocol written before new model calls. This is a development diagnostic on all
13 approved pytest cases, not an unseen final evaluation. Its results must not be
pooled into the historical primary studies or described as independent semantic
quality labels. Prior negative results remain unchanged.

## Question and contrasts

Does measured control execution feedback help revise a target when the starting
target, construction task and execution constraints are held constant? How does
the net paired strategy compare with ordinary target-only revision?

| Branch | Returned object | Feedback after each revision |
| --- | --- | --- |
| target_only | Target test | Target static checks and execution |
| pair_hidden | Target plus typed control intervention | Target checks/execution and control static checks; control execution hidden |
| pair_visible | Identical pair task | Same packet plus measured control execution |

The hidden/visible contrast isolates access to control execution feedback. It is
an ablation, not the production baseline. The target_only/visible contrast measures
the net strategy including the effort of constructing a control. They answer
different questions and must be reported separately.

The latter comparison is conditional on shared target-only seed drafts. It does
not estimate the performance of independently initialized production workflows,
where joint generation could choose a different, more controllable target. Fixed
revision opportunities and final-only selection also differ from production's
adaptive review and stopping. These limitations apply regardless of which branch
wins. The original workflow comparisons remain the evidence for those workflows.

## Frozen design

- Include every currently approved case, in numeric order. No exclusions based on
  old or new success. All cases have been seen during development; no generalization
  claim follows from this selection.
- Generate one new issue-only seed target per case, using the common target prompt.
  All three branches receive that exact source, validation and buggy execution.
  Seed failures and invalid outputs are retained. Do not choose historical winners.
- Give each branch four revision opportunities under the same call, token and cost
  ceilings. Continue even after an apparently good candidate, unless budget or
  infrastructure prevents it. Report the final returned target; no best-of selection.
- Rotate branch execution order by case. The first pair requests are identical;
  share exact raw responses and measured observations for all byte-identical pair
  requests at the same revision round. Charge each response
  logically to both arms and disclose the physical API-call saving.
- Use the same model/settings, public issue, bounded buggy source, pinned image,
  environment-capability summary and target validator/executor for every branch.
  Direct project imports and subprocess drivers are allowed equally. No forced
  driver restriction only for paired tests.
- Construct controls with the existing typed scalar/INI mechanism, v20 structural
  oracle/contrast checks and binding-use checks. Invalid control construction never
  prevents an independently valid target from being executed or evaluated.
- Hide control execution fields, output and nested observations from pair_hidden.
  Both pair branches still receive the same kinds of static construction feedback.
  Missing control observations are never described as passes or failures.
- No fixed patch, gold test, historical result or fixed execution enters a model
  request. No package installation, network access or environment mutation inside
  the runners. Capability summaries identify unavailable xdist/numpy/mock explicitly.

The diagnostic fixes identified comparison confounds and improves common feedback,
but does not alter the historical workflow policy. Common prompts clarify child
versus outer test outcomes; pair feedback lists actual available selectors. These
choices are frozen before generation and are not adjusted after seeing outcomes.

## Outcomes and evaluation

Primary: the **final** statically valid target fails on the buggy revision with
ordinary exit code 1 and passes the guarded official fixed revision with exit code
0. Missing/invalid/error/timeout outcomes are not successes. The denominator is all
13 cases in every branch. Report seed fail/pass behavior separately to reveal
ceiling effects and regressions from the starting target.

Secondary: one common arm-blind target-alignment review per eligible final failing
target, with no arm/control/fix information. Use the existing grounded V36 evidence
contract. Invalid citations, unclear verdicts and review failures remain explicit
and do not become positive labels. This is a fallible model assessment, not human
or independent semantic ground truth. Report mechanical and review-supported
results separately, including counts of unresolved reviews.

Report control construction, execution and target-fail/control-pass separately
from target correctness. A passing control plus static checks is not proof of a
faithful semantic intervention. Preserve any known oracle/control-quality concerns.

Complete all generation, freeze final sources, and complete blinded reviews before
accessing any official fix for target evaluation. Evaluate frozen seeds too, after
generation, for a descriptive starting-point comparison. Duplicate frozen targets
may share one fixed execution under the exact source/image/patch hash.

## Resources, integrity and stopping

- Model `gpt-5.6-luna`, low reasoning/default service, 4,000 output tokens per call;
  same local rate estimates and 60,000 input-token per-call limit as earlier runs.
- Branch ceiling: four calls, 120,000 cumulative input tokens, 16,000 output tokens,
  $0.05. Seed ceiling: one call/$0.025. Final reviews are evaluation costs with an
  equal one-call/$0.025 ceiling, outside revision budgets.
- Worst-case new reservation: 169 generation calls/$2.275 plus 39 reviews/$0.975,
  total 208 calls/$3.25. Starting ledger 713/$1.46094810 leaves room inside the
  explicit 1,000-call/$5 development guards. Final-evaluation funds remain untouched.
- Exact inputs, implementation, prompts, schemas, image/commit bindings, metadata
  hashes, source snippets and capabilities live in the hash-bound `inputs.json` and
  `freeze.json` under `runs/validation/final-feedback-diagnostic-r2/`.
- Durable request journals and raw provider receipts bind each scoped call. Resume
  only settled exact replies; never resample a completed scope. Unknown charges stop
  further API use. Completed events are immutable and reused on resume.
- Independently reconstruct every request, response analysis, validation, feedback
  mask and settlement. Reconstruct blind review requests too, before fixed checks.
- Preserve infrastructure failures. An exact recovery check, if warranted, must be
  stored separately and must not overwrite a timeout or become an unqualified first
  execution success.
- Run this one diagnostic without outcome-driven prompt tuning or replacement
  cases. Report all branches, costs, failures and limitations, then close development.

## Reproduction

Use `scripts/final_feedback_diagnostic.py` for `freeze`, `generate` and the first
`audit`. For evaluation use `runs/validation/run-final-feedback-evaluation.py`
phases `check`, `review`, `audit`, `fixed`. Paid phases require the explicit existing
provider-limit confirmation flags. The runners validate frozen implementation and
adapter hashes. Never run other real ledger readers or live experiments concurrently.

Seven new offline checks cover feedback masking, identical initial pair requests,
target/control endpoint separation, full mock generation/resume and exact settled
reply recovery after interruption. Full suite verification precedes paid generation.

Protocol correction before any paid call: r2 extends shared replies/observations
to all byte-identical same-round pair requests, preventing stochastic differences
from masquerading as a control-feedback effect when no such feedback is available.
The zero-API v1 preflight freeze is preserved in the original diagnostic directory.

## Evaluation interface correction

After generation and its raw audit, the first review launch failed before any API
request: the frozen runner supplied `evidence_profile` to an existing helper whose
keyword is `review_profile`. An evaluation-only adapter translates that keyword.
It leaves the original runner, generation, target sources, evidence policy and
review instructions unchanged. All 37 eligible review payloads were built and
validated offline before starting review calls. The adapter hash, failed-launch
log hash, frozen-runner hash, generation hash and pre-review ledger state are bound
in `evaluation-compatibility.json`. Review audit uses the same recorded adapter.
This corrects a launcher defect, not a result-dependent experimental change.

## Results and uniform measurement correction

All 39 branches completed all four revision calls. The raw audit reconstructs
169 logical generation events from 135 distinct paid responses. All 37 eligible
final target reviews reconstruct with their exact arm-blind requests; none has
invalid citations. Two final pair targets are statically invalid and ineligible.

The original, immutable endpoint report records seed 6/13 and target success
**8/13 target_only, 9/13 pair_hidden, 9/13 pair_visible**. Source-binding errors
remain explicitly recorded there rather than relabeled as ordinary test failures.

Inspection found a fixed-evaluation false positive. Several candidates prepend
the already imported **patched** pytest root while retaining the complete inherited
PYTHONPATH. The guard previously demanded that inherited sequence occur at the very
beginning, rejecting safe copies of a trusted directory in front of it. This was
an apparatus defect affecting both approaches, not evidence of incorrect targets.

The corrected guard admits only absolute prefixes resolving to directories already
in the trusted path, with the full inherited guard/source sequence intact. It still
rejects original-checkout/shadow directories, empty or relative leading entries,
dropped guard paths, isolated interpreters, shells and original-checkout working
directories. It never edits the candidate environment. The frozen original guard
is archived byte-for-byte; two new regression tests cover safe prefixes and the
negative cases.

Before rerunning, a separate correction plan froze **all 52 endpoints** (13 seeds
and 39 finals), the original result hashes, new guard hash and rerun script hash.
Every endpoint was processed uniformly with identical source, buggy observation,
image, base commit and official patch. No new model calls or candidate selection.
All previously resolved passes/failures remain unchanged. Exactly nine unbound
errors become passes: two seeds and seven final targets. No corrected source-binding
error or timeout remains. Original results are not overwritten.

| Branch | Original verified targets | After uniform measurement correction | Model-review-supported corrected targets | Corrected target plus passing control |
| --- | ---: | ---: | ---: | ---: |
| Shared seed | 6/13 | 8/13 | Not reviewed | Not applicable |
| Target-only revision | 8/13 | **11/13** | 11/13 | Not applicable |
| Pair task, control feedback hidden | 9/13 | **11/13** | 11/13 | **5/13** |
| Pair task, control feedback visible | 9/13 | **11/13** | 10/13 | **5/13** |

The review-supported column retains original model verdicts, including the disputed
7373 rejection discussed below. It is not independent semantic ground truth. The
last column is the mechanical proposal condition with a fixed-passing target,
not a claim of production V36 acceptance or certified semantic controls.

### Per-case corrected target outcomes

`Pass` means ordinary buggy failure followed by guarded fixed passing. `Fail` is a
resolved fixed failure; `Invalid` means the final returned source did not pass the
common target validator. The same 13-case denominator is retained.

| Case | Seed passes | Target-only | Pair hidden | Pair visible | Visible final control |
| --- | --- | --- | --- | --- | --- |
| 5221: fixture scope listing | No | Fail | Fail | Fail | Fails |
| 5227: default logging format | No | Pass | Pass | Pass | Passes |
| 5262: stream mode | Yes | Pass | Pass | Pass | Passes |
| 5495: byte-string assertion report | Yes | Pass | Pass | Pass | Fails |
| 5631: mock-array collection | Yes | Pass | Pass | Pass | Invalid construction |
| 5692: JUnit metadata | Yes | Pass | Pass | Pass | Invalid construction |
| 5787: exception serialization | No | Pass | Invalid | Invalid | Invalid construction |
| 6197: unrelated init file | No | Pass | Pass | Pass | Invalid construction |
| 6202: parameter headline | Yes | Pass | Pass | Pass | Invalid construction |
| 7168: raising repr | Yes | Pass | Pass | Pass | Invalid construction |
| 7373: condition-string cache | No | Pass | Pass | Pass | Passes |
| 7432: runxfail skip location | Yes | Pass | Pass | Pass | Passes |
| 8365: username/temporary directory | Yes | Fail | Pass | Pass | Passes |

### What the comparison establishes

- **Control execution feedback adds no observed target-success outcome here.**
  Hidden and visible pair tasks succeed on exactly the same eleven cases. Control
  feedback reaches seven cases and eighteen subsequent revision requests; six
  cases have no usable control feedback, limiting the applicability of that test.
  Fifty-two hidden requests are checked for masking. Thirty-four byte-identical
  same-round pair requests share exact responses and observations.
- **The pair task is not incapable of producing good targets.** Its corrected
  target count ties target-only revision. Against target-only, there are ten shared
  successes, one target-only success (5787), one pair-task success (8365), and one
  shared failure (5221). Both pair branches retain the username seed that target-only
  revision loses; both lose exception serialization, so neither difference is
  attributable to receiving control execution feedback.
- **Control construction/completion is the stronger bottleneck.** Seven final
  controls pass static construction, five pass execution with correct fail/pass
  targets, and two still fail. Six controls fail construction. Valid target results
  are therefore much more common than completed pair results. Failed generation
  does not prove an issue has no meaningful control.
- **The raw reviewers remain fallible.** The 7373 visible reviewer claims that
  passing `condition_one` with value `"skip"` causes a truthy-string condition rather
  than evaluating `skip`. In the source, Python first passes the string value to
  `pytest.mark.skipif`; pytest then evaluates that string in the test module's globals.
  This agrees with [pytest's documented string-condition semantics](https://docs.pytest.org/en/stable/historical-notes.html#conditions-as-strings-instead-of-booleans)
  and the guarded fixed pass. Its reasoning is disputed by engineering inspection;
  the original negative verdict is retained and not replaced through repeated calls.
  Conversely, aligned model verdicts do not prevent the resolved fixed failures.
- Target-only improves four seeds and loses one; either pair task improves three
  seeds and loses none. These are descriptive single trajectories, not proof that
  paired framing generally preserves targets better.

### Cost, checks and artifacts

New paid usage: **172 calls/$0.29656715** local estimate: 13 seed calls/$0.02111735,
122 physical revision calls/$0.22277890 and 37 reviews/$0.05267090. Each branch
has 52 logical revision calls; logical revision cost is $0.08638555 target-only,
$0.10227910 hidden and $0.10358135 visible. Shared-response savings are experimental
accounting, not a deployment efficiency claim. Uniform measurement correction adds
no API cost. Cumulative ledger: **885 calls/$1.75751525**, no pending request, inside
the $5 development allowance. Final-evaluation funds remain untouched.

All **718 offline tests pass** after the guard correction. Archive-aware verification
replays original generation/review audits, checks both old and new guard hashes,
authenticates every corrected source/image/commit/patch and confirms unchanged
resolved outcomes. Historical report/calibration replay is recorded separately.

Important artifacts under `runs/validation/final-feedback-diagnostic-r2/`:

- `results.json`: original preregistered endpoint counts; immutable.
- `coverage-and-failures.json`: descriptive feedback exposure/construction failures.
- `evaluation-compatibility.json`: zero-review-call launcher correction.
- `measurement-correction/plan.json`: uniform measurement correction, frozen first.
- `measurement-correction/results.json` and `verification.json`: corrected counts and audit.
- `frozen-source/fixed_source_guard.py`: the exact original guard implementation.

After the production guard correction, use `runs/validation/verify-final-feedback.py`
for archive-aware replay. The original frozen runner intentionally rejects the
changed production guard; do not edit historical input hashes to suppress that check.

## Development closeout

Stop outcome-driven tuning after this diagnostic. The evidence supports using the
baseline as the practical default for the tested workflow: adding control execution
feedback has not demonstrated an overall benefit, while strict pair completion
reduces coverage and adds work. The diagnostic does **not** establish universal
baseline superiority: target correctness ties once evaluation errors are corrected.
The original production comparisons remain unchanged and should be reported beside
this diagnostic, with its different initialization, stopping and evaluation rules.

| Issue | Closeout status |
| --- | --- |
| Different starting targets and target execution constraints | Matched in this diagnostic; original comparisons preserved |
| Pair acceptance conflated with target correctness | Separate target, control and mechanical completion metrics |
| Random replies when pair requests/evidence are identical | Exact same-round response/observation reuse, independently audited |
| Review-launch interface error | Recorded evaluation adapter, validated before any review call |
| Safe patched-source prefixes rejected during fixed evaluation | Production guard fixed; all endpoints uniformly remeasured; original scores preserved |
| Unsupported/repeated control construction | Remains a measured strategy weakness; no fabricated controls or hidden exclusions |
| Fallible semantic reviewers and control faithfulness | Still require independent quality assessment; model verdicts kept separate |
| Unseen generalization and statistical superiority | Not established by thirteen previously seen cases; no such claim made |

No further paid optimization or new experimental variants are part of this closeout.
