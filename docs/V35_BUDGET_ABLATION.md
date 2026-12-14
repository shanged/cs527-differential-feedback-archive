# Why paired underperforms: controlled resource diagnostics

2026-11-23. Completed **48 logical development runs** across eight issues, two
arms and three resource settings. These share frozen initial drafts and exact
responses where possible; they are **not 48 independent replications**. No
primary score changes: the earlier V30 cohort remains baseline 8/8, paired 3/8.

The new experiment shows that additional calls help the *recorded* paired
fail-pass rate, but also exposes concrete ineffective controls and review
weaknesses. A larger score is not proof that all accepted pairs are faithful.

## Resource comparison

All recorded successes below satisfy the existing buggy acceptance gates and
pass the pinned official fix. No accepted fixed failures or inconclusive fixed
checks occurred. Both arms receive the same limits within each row.

| Resource setting | Maximum total calls | Cumulative input allowance | Baseline fail-pass | Paired fail-pass |
|---|---:|---:|---:|---:|
| Standard | 4 | 60,000 | 8/8 | 2/8 |
| Input allowance only | 4 | 120,000 | 8/8 | 2/8 |
| Expanded | 8 | 120,000 | 8/8 | 5/8 |

Calls include generation, advisory checkpoints, final reviews and review-contract
repair. Per-call input/output/cost limits stay 60,000/4,000/$0.025. Standard and
input-only totals are 16,000 output/$0.05; expanded totals are 32,000/$0.10.
Actual expanded output and dollar use remain below even the smaller totals;
neither was the observed terminal bottleneck. Raising cumulative input does
not add source context: source snippets and per-request information stay fixed.

The model, low reasoning setting, generation/revision prompts, source context,
runner, constructor/oracle gates and review contract are constant across tiers.
V35 uses the concise review contract for **every** review in **both** arms,
removing V34's budget-dependent wording change as a comparison confound.
Checkpoint/revision scheduling and remaining-call guidance respond normally to
the available budget. The expanded setting therefore tests additional capacity
and the workflow's planning response, not identical later drafts plus four calls.

## What happens to candidate targets

A separate exhaustive diagnostic evaluates **all locally valid, actually
executed failing targets**, not just accepted ones. Fixed data are unavailable
until the entire generation phase ends. A target that fails buggy code and
passes fixed code is a *mechanically available fail-pass candidate*, not an
independent semantic quality judgment.

| Paired setting | Issues with an available fail-pass target | With an available fail-pass target AND passing buggy control | Final recorded successes |
|---|---:|---:|---:|
| Standard | 3/8 | 3/8 | 2/8 |
| Input allowance only | 3/8 | 3/8 | 2/8 |
| Expanded | 8/8 | 6/8 | 5/8 |

In the expanded run, the remaining three losses are localized: scope and JUnit
have an available target but no passing control for it; repr has available
target/control contrasts that review rejects. Availability is weaker than
faithfulness: the scope example below is a particularly important warning.

| Issue | Four-call result | Eight-call result | What the trace establishes |
|---|---|---|---|
| Fixture scopes 5221 | Rejected | Rejected, 7 calls | Both-pass drafts, oracle/static errors, then both-fail. One bracket-only target passes the fix, but is a weak proxy; later exact-format revision fails fixed code. Its outer selected scope is unused by the child. |
| Logging 5227 | Success | Success, 2 calls | Default versus explicit supported live-log formatting already supplies a passing control. |
| Bytes 5495 | Rejected | Recorded success, 8 calls | Several reversed pairs precede a contrast. **Accepted control b'1' is explicitly another buggy public example; ordinal 49 remains.** |
| JUnit metadata 5692 | Rejected | Rejected, 7 calls | Repairs undefined family and XML wrapper assumptions; eventually observes missing hostname with a fixed-passing target. Control edits unused child/family while pytest reads the unchanged outer family. |
| Repr 7168 | Rejected | Rejected, 8 calls | Original and final contrasts pass the official fix, but target reviews reject them while approving their controls. Public unconditional attribute failure is treated as an incidental confound. |
| Cached conditions 7373 | Rejected | Recorded success, 8 calls | Three both-fail checkpoints precede acceptance. Final control changes both conditions to False and changes the public skip pattern; semantic validity is disputed. |
| Summary 7432 | Success | Success, 6 calls | Repairs inactive/incorrect control selection to an actually consumed runxfail input. The larger-budget path uses more calls rather than improving the already-successful issue count. |
| Username 8365 | Rejected | Success, 5 calls | Fixes unsupported stdin '-' invocation, obtains a real-file username contrast, then repairs invalid review references. This is the clearest additional recovery with a directly supported intervention. |

## Concrete weaknesses found

### 1. Existence of a binding does not establish an effective intervention

The constructor can change a real, correctly qualified literal that the tested
operation never reads. In expanded JUnit call 5, child/family changes an unused
assignment inside a literal test module. The actual --junit-family setting reads
the distinct outer family variable. In scope call 7, the edited outer scope
variable is unused while the child hardcodes scope="module".

An AST scan finds 17 zero-direct-read binding warnings across the shared
conditions, including summary drafts. These are repeated observations, not 17
independent issues or 17 proven inactive inputs. Two summary occurrences have
an effective enclosing consumer: the outer driver tests whether the string
`runxfail = True` appears in child_program. Changing a child literal can therefore
change the outer invocation despite no child Name Load. A blanket unused-name
gate would wrongly reject this effective data flow. The concrete scope/JUnit
command and child-program sources do corroborate inactive inputs, which current
local validation admits.

**Implementation priority:** reject or explicitly diagnose unsupported/inactive
binding use, tracing enclosing literal consumers and retaining unknown results
for dynamic/textual data flow. A selectable literal is insufficient evidence
that changing it removes a trigger; a zero Name Load count alone is also
insufficient evidence that the intervention is inactive.

### 2. A control can pass by changing diagnostic wording while retaining the bug

The bytes report contains both b"42" -> ordinal 52 and b"1" -> ordinal 49 as
examples of the same confusing behavior. The accepted expanded control uses
b"1". Its actual output still contains `Right contains one more item: 49`.
The common oracle bans only `first extra item:`, so the control passes through
a phrasing difference. The review nevertheless declares it valid.

This is direct public/execution evidence against a faithful negative control;
it is not fixed-code knowledge supplied to a model. The target itself still
passes the fix, so the recorded primary-style fail-pass metric is 1, while
control quality is defective. **Do not describe 5/8 as five verified faithful
pairs.** Existing outcomes are preserved rather than relabeled after inspection.

**Implementation priority:** evaluate the shared public property across known
diagnostic variants, and check proposed controls against *all* public reproducer
examples. A different phrase is not removal of an ordinal-rendering fault.

### 3. Control review is inconsistent about changed intended behavior

The cached-condition issue explicitly expects one test skipped and the other
executed. The accepted control replaces the shared expression with False in
both modules and produces two ordinary failures. Its oracle checks exit 1 and
the second test name, preserving only part of the public scenario. The fresh
review approves it as removing global lookup; earlier development reviews have
rejected similar behavior changes.

This needs independent semantic adjudication. It is not silently subtracted from
the mechanical score or used to declare the issue inapplicable. It demonstrates
that passing execution and a valid AI verdict do not settle the common-invariant
question. The bytes and cache concerns affect **two of the three additional
recorded successes**, so the three-point score gain overstates established
faithful-pair improvement.

### 4. Review can discard an available contrast and consume repair capacity

The repr arm starts with target-fail/control-pass and ends with another such
contrast. Both targets pass fixed code in the post-generation diagnostic, while
their in-loop reviews reject target alignment and approve control validity.
The disputed unconditional __getattribute__ failure is also in the public
reproducer. This is strong evidence of a potentially costly veto, not automatic
semantic alignment or permission to override reviews using held-out outcomes.

The source anchor blocks one attempted removal of that public condition.
Other revisions make both members fail; one later target fails fixed code.
Source-bound causal review and preserving an available target during control
repair remain priorities. Official outcomes must never become repair feedback.

### 5. Advisory reviews consume calls without accepting a pair

Expanded cache spends four of eight calls on reviews: three both-fail checkpoints
followed by the final passing-contrast review. Each checkpoint says the target
is aligned and the control invalid. Repeated checkpoints can consume slots that
might otherwise repair the control. Their removal has **not** been tested in
this experiment; a scheduler ablation is the next useful efficiency test, keeping
fresh final review and target/control execution mandatory.

## Work and cost

| Expanded setting, all eight issues | Baseline | Paired |
|---|---:|---:|
| Generation calls | 9 | 32 |
| Review calls | 11 | 19 |
| Total logical calls | 20 | 51 |
| Static rejections | 0 | 4 |
| Executed generation events | 9 | 28 |
| Reconstructed logical model cost | $0.03000 | $0.12473 |

Paired has 14 both-fail, four reversed, three both-pass and seven target-fail/
control-pass execution events in the expanded setting. It spends about 4.16 times
the baseline's logical model cost while accepting fewer issues. The price of
control construction and repair is a larger part of the observed gap than a
simple shortage of money. The repr veto and questionable accepted controls show
why merely weakening or removing review would be unsafe for the research claim.

Actual **new** API use for this entire batch is **69 calls/$0.15478325** local
estimates: standard 28/$0.05388865, input-only 2/$0.00330610, expanded
39/$0.09758850. Logical costs include reused calls and are distinct from newly
paid costs. Cumulative ledger is **648/$1.31345895**, no pending request.
The experiment explicitly uses **1,000 calls/$5** guards inside the existing
development authorization. Final-evaluation funds are untouched. Older generic
send paths retain their historical 600/$2 defaults; those need explicit guard
configuration before another paid cohort now that the call count exceeds 600.

## Integrity, implementation and limitations

- Added opt-in V35 exact standard/input/expanded tiers. Eight-call traces and up
  to seven revisions are accepted only under the declared experiment settings;
  earlier profiles cannot inherit expanded limits. Ordinary V35 CLI defaults to
  the standard tier; this research runner explicitly selects the other tiers.
- All **696 offline tests pass**. Eight-call acceptance/reconstruction, tampered
  limits, hard resource gates, unchanged old protocols, fixed review wording and
  CLI/collection integration are covered. Production and diagnostic scripts
  parse as Python 3.10. Latest V35 inputs match the executing source.
- All 48 initial events match frozen V30 first-generation events exactly. New
  identical requests share responses only across conditions, never repeat a
  response ID inside one run. Original usage still counts against each logical
  run. New generation candidates execute freshly; process paths can differ.
- Raw replay authenticates **159 logical event appearances / 85 distinct provider
  responses**, including 16 historical initial responses and 69 newly paid
  responses. All receipts, request hashes and settlements match.
- After all generation and raw authentication, 33 accepted run appearances pass
  fixed code using 15 distinct targets. The exhaustive availability supplement
  covers 68 failing-target appearances/34 distinct targets, reusing those 15
  exact fixed checks and executing 19 additional targets once. Negative results
  are retained; fixed-source guards and pinned patches remain active.
- The availability supplement was declared after 13 sealed runs, while generation
  was still ongoing and before any new fixed check. Its selection covers every
  eligible candidate, independent of review/fixed verdict. It is an adaptive
  diagnostic, not an initially preregistered primary endpoint.
- The 27 completed primary reports/23 calibration sets reproduce unchanged.
  All new runs, fixed checks, flags and metrics stay outside primary selection.
  No rejected target is accepted/exported because of a posthoc fixed pass.
- This is one conditional trajectory per development issue with shared initial
  states, later model variability and repeatedly tuned issues. No significance,
  unseen-cohort advantage or independent human semantic quality is established.
  Applicability remains a separate unfilled judgment; failures are not removed
  from denominators. Fix-pass availability can include weak oracles such as the
  generic scope-bracket assertion.

Plans: config/studies/v35_budget_ablation.plan.json and .protocol.json;
supplement: config/studies/v35_candidate_availability.protocol.json.
Evidence: runs/validation/v35-budget/generation-summary.json, raw-audit.json,
fixed-summary.json, candidate-availability.json, fixed-audit.json,
source-review-flags-v2.json and analysis-v2.json. The first derived analysis and
its exact executed script remain archived; v2 additionally counts later fixed
failures when detecting loss of an earlier fail-pass target.

Reconstruction uses audit-v35-budget.py, audit-v35-fixed.py and
analyze-v35-budget.py under runs/validation. The live producer has a one-shot
started sentinel; do not rerun it to replace unfavorable outcomes.
