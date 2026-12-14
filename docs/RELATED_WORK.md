# Related work and contribution boundary (reviewed 2026-11-12)

This is a literature map for the course project, not a claim that every paper has been replicated. URLs point to papers or official project pages. Reported performance figures use different datasets, models, and budgets and must not be compared as a head-to-head ranking.

| Work | Relevant method | Relationship to this project |
|---|---|---|
| [LIBRO (Kang et al., 2023)](https://arxiv.org/abs/2209.11515) | Generates and ranks tests from bug reports. | Establishes issue-to-test generation and the difficulty of deciding whether a failure is relevant. |
| [SWT-Bench (Mündler et al., 2024)](https://arxiv.org/abs/2406.12952) | Evaluates generated tests on buggy and fixed revisions. | Supplies the primary fail-to-pass outcome and benchmark protocol. |
| [AEGIS (Wang et al., 2024)](https://arxiv.org/abs/2411.18015) | Agent with concise context and finite-state, multi-dimensional feedback. | Feedback itself is established prior work; a new result must isolate the contribution of the passing control. |
| [Issue2Test (Nashid et al., 2025)](https://arxiv.org/abs/2503.16320) | Iteratively repairs a single candidate using compilation/runtime feedback and semantic failure checks. | Closest baseline for single-test revision. The proposal's original generic iteration idea overlaps this work. |
| [AssertFlip (Khatib et al., 2025/2026)](https://arxiv.org/abs/2507.17542) | Generates a passing test and inverts its assertion to reproduce a bug. | A passing test is already part of prior generation workflows. Our control keeps the intended correct oracle and alters the trigger condition; it is run beside the target on the same buggy revision to direct revision. These differences require empirical validation. |
| [e-Otter++ (Ahmed et al., 2026)](https://hirzels.com/martin/papers/arxiv25-eotter.pdf) | Uses execution feedback for repair and surrogate patches for candidate selection. | Further rules out a broad novelty claim about feedback or test selection. Our proposed signal is the target/control outcome contrast on the buggy revision. |
| [Echo (Fei et al., 2026)](https://arxiv.org/abs/2603.07326) | Graph retrieval, execution feedback, and generated patches for fail-to-pass guidance. | Shows stronger context and surrogate-fix signals; our study should keep retrieval fixed to isolate pair feedback. |
| [ReProAgent (Zhang et al., 2026)](https://arxiv.org/abs/2607.09123) | Localization, root-cause analysis, planning, generation, and triadic issue/test/failure review. | A failure matching the issue is already an explicit acceptance check. A passing control alone is not enough: include an issue-alignment audit. |
| [CoHarden (Tan et al., 2026)](https://arxiv.org/abs/2607.19843) | Hardens co-generated tests and patches; argues fail-to-pass alone can admit weak tests. | Our metric measures reproduction under the official fix, not resistance to alternate wrong patches. Do not claim rigorous test quality from fail-to-pass alone. |
| [Metamorphic testing review (Chen et al., 2018)](https://www.cs.hku.hk/data/techreps/document/TR-2017-04.pdf) | Checks expected relations between transformed inputs and outputs. | Target/control construction is related to this long-standing principle. Do not claim invention of differential or metamorphic testing. |

## Reference validation and current failure modes (2026-11-18)

The new [reference validator](REFERENCE_VALIDATION.md) builds on SWT-Bench's
gold execution, while preserving the separation between issue alignment and
fixed-code evaluation emphasized by Issue2Test. AssertFlip's passing-first
verification motivates checking prerequisites; its oracle inversion is not
adopted for the paired intervention.

Two additional preprints were checked: the
[SWT-Bench failure taxonomy](https://arxiv.org/html/2611.13395v1) and an
[oracle-problem audit](https://arxiv.org/abs/2608.19626). They inform mechanical/
oracle/requirement diagnosis and cautious interpretation of execution feedback.
Their experiments are not replicated here. The implementation fixes reference
validation and exposes metadata problems; it does not claim improved generation
performance or semantic correctness from reference execution alone.

## Narrow research question

Given the same issue context, model, total generation budget, and execution environment, does a generated non-triggering control executed alongside a target on the buggy revision improve (a) fail-to-pass reproduction and (b) generation-time false acceptance compared with single-candidate revision?

The credible contribution is a **controlled adaptation and empirical study** of paired trigger/control feedback for issue-based bug reproduction. It may be novel in this exact setting; this search cannot establish global priority. Avoid phrases such as "first ever" or "guaranteed novel." A negative result remains informative if control applicability, extra cost, and failure categories are reported honestly.

The primary papers for Issue2Test, AEGIS, and SWT-Bench were rechecked on
2026-11-12. They support keeping iterative execution feedback, structured
context, and buggy/fixed evaluation as prior-work foundations. This code pass
improves artifact durability only; it does not add a new research method or
change the frozen v1/v2 comparisons.

## Design consequences

1. Keep the context retriever and LLM backbone identical across arms. The pair is the intervention.
2. Include a matched token/cost budget because generating two tests may consume more resources.
3. Run the tests independently on equivalent buggy states. Shared state can create spurious differential outcomes.
4. Require an issue-alignment review for an accepted target. Target fail/control pass is evidence of specificity, not proof of faithfulness.
5. Keep the official fix and golden test unavailable during generation. Use them only after candidate selection.
6. Audit whether each control preserves the operation and oracle, and record inapplicable issues.
7. Consider an ablation with a random or trivial passing control if sample size permits; this tests whether the *meaningful* control adds value.

## Current evidence and comparison (updated 2026-11-10)

The project has real model-generated target/control pairs for two SWT-Bench
issues. Each accepted target failed on the buggy revision while its control
passed, and the frozen target passed after the benchmark fix. This verifies
the implementation on those issues, not a general improvement. A separate
two-issue prospective pilot was declared before model calls and is now
complete: baseline achieved 1/2 fail-pass successes, while the target/control
arm achieved 2/2. The baseline's pytest-7168 candidate was a false acceptance
caused by zero inner tests collected. These counts are exploratory, with only
one discordant issue and a separate issue-alignment/control review still
outstanding; they do not establish general superiority. See
`PROSPECTIVE_RUN_LOG.md` for exact runs, usage, and caveats.

[SWT-Bench](https://arxiv.org/abs/2406.12952) supplies the issue/fix/test
setting and fail-to-pass measurement. [Issue2Test](https://arxiv.org/abs/2503.16320)
already uses context gathering plus iterative single-test execution feedback,
so the fair experimental question is whether an additional non-triggering
control improves feedback under matched issue context and spend. The local
single-target arm is a **simplified ablation**, not a reproduction of
Issue2Test's full retrieval and semantic checking pipeline. [AEGIS](https://arxiv.org/abs/2411.18015)
also uses regulated multi-dimensional feedback; this project does not claim
to invent execution feedback. Issue-alignment and control-applicability
judgments must be reported separately because a passing control and a benchmark
fail-to-pass result alone do not prove a faithful reproduction.

The separately versioned four-issue v2 study completed all eight declared
arms. Its mechanical fail-pass counts are baseline 3/4 and differential 4/4.
A separate-context Codex AI reviewer judged all eight targets issue-aligned
but found the pytest-5221 differential control inapplicable because it tests
absence of a session-scope label rather than display of its declared function
scope. The resulting applicable-pair count is differential 3/4, matching the
baseline's 3/4 issue-aligned count. These AI judgments are secondary evidence,
not an independent human assessment or a cross-model replication. The selected
sample is too small to claim a general advantage; see `V2_RESULTS.md` for the
frozen artifacts and paired gains/losses.


## V6 design follow-through (2026-11-16)

V6 implements bounded oracle data-flow checks and explicit negative-output
preconditions, and enriches source-bound issue/test/execution review packets.
[ReProAgent section 3.6](https://arxiv.org/html/2607.09123v1) motivates inspecting
all three kinds of evidence. [Li and Offutt's oracle-strategy analysis](https://www.albany.edu/faculty/offutt/research/papers/testOracle.pdf)
motivates distinguishing execution from revealing the intended behavior; our
same-process status-precondition rule is a project-specific design inference.
[CoHarden](https://arxiv.org/abs/2607.19843) supports retaining the distinction
between fail-pass and stronger test quality. V6 does not replicate their full
agents, mutation hardening, or experimental results. See `V6_PROTOCOL.md` for
limits, false-positive risks and validation. No general quality gain is claimed.

## V7 issue-alignment gate (2026-11-16)

V7 adapts the semantic failure-checking principle in
[Issue2Test section 2.5](https://arxiv.org/html/2503.16320v4) and the
[issue/test/execution review in ReProAgent section 3.6](https://arxiv.org/html/2607.09123v1).
A separate target-only request must return an evidence-bound aligned verdict
before acceptance. Both arms use this policy within four shared model calls;
review usage/latency is accounted for, and unclear judgments cannot pass.
This is a limited same-backbone AI gate, not a replication of either complete
system, a proof of correctness, or independent evaluation. Independent packets
omit that verdict. See `V7_PROTOCOL.md`; reviewer accuracy and v7 effectiveness
still need prospective measurement.

## V7 context retrieval follow-through (2026-11-17)

[Issue2Test section 2.3](https://arxiv.org/html/2503.16320v4) emphasizes collecting
context before generation. V7 now fixes the local filename-only selection gate
using bounded [Okapi BM25](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/okapi_trec3.pdf)
ranking of exact buggy Python blobs, with explicit identifier/definition and
path hints from the public issue. The implementation keeps matched context
limits and adds no localization model calls. This is established lexical
retrieval adapted to this project, not a new retrieval algorithm or a replication
of Issue2Test's full comprehension agent. Neither retrieval effectiveness nor
fail-pass improvement is established by the trusted harness checks.
See `V7_RETRIEVAL.md` for coefficients, bounds, tests and remaining work.

## V7 reviewer calibration (2026-11-17)

The triadic review in [ReProAgent section 3.6](https://arxiv.org/html/2607.09123v1)
motivates considering issue, test and observed failure together. The local v7
gate already adapts that idea. The new all-call calibration tool exposes that
same bounded evidence for independent reference review, including candidates
the gate discarded. It preserves unclear judgments and reviewer disagreement
instead of treating the gate as ground truth. This is a project-specific
evaluation extension; no classifier-accuracy or reproduction improvement result
is claimed. See `V7_REVIEW_CALIBRATION.md`.

## Live-tested contrast and evidence fixes (2026-11-17)

[ReProAgent section 3.5](https://arxiv.org/html/2607.09123v1) separates minimal
trigger conditions, setup and assertion derivation. V7-v9 follow that separation
with project-specific bounded AST contrast checks while preserving the paired
feedback intervention. These checks are a conservative supported subset, not a
general semantic equivalence algorithm or a reproduction of that full agent.

Actual development testing motivated V8's single literal-list edit allowance
and V9's binding of directly captured nested output into quotable failure
evidence. Those fixes concern local implementation behavior. The v9 pair's
buggy-fail/fixed-pass and baseline's fail/fail on one previously used issue do
not establish a general benefit over published methods or the local baseline.
Independent control/viability judgments and prospective evaluation remain open.

## V17 pair representation (2026-11-22)

[MR-Scout](https://arxiv.org/abs/2304.07548) synthesizes parameterized related-test
methods from existing tests and filters poor relations. V17 takes the narrow
representation lesson: emit one target and a bounded explicit input edit, then
construct its control locally. It does not reproduce MR mining, establish
semantic applicability, or assume the project's pairs are metamorphic relations.
Unchanged oracle/contrast gates and independent review remain necessary. The
four-issue adaptive comparison is documented in `V17_PAIR_CONSTRUCTION.md`;
paired still trails its fresh baseline despite fewer structural rejections.

## V18 invariant-first control planning (2026-11-22)

[GenMorph](https://arxiv.org/abs/2312.15302) evaluates candidate relation quality
using false alarms and missed faults. V18 adopts only the design lesson to
justify the intervention and observation rather than optimize acceptance by
loosening checks. Its evolutionary search is not implemented. Official
[pytest logging configuration](https://docs.pytest.org/en/4.6.x/reference.html)
provides a concrete example of a supported behavior setting; models still must
use their exact buggy-source/public context. The new prompts contain no
issue-specific option, gold fix or prewritten control. Results and limits are
in `V18_CONTROL_PLANNING.md`; this small adaptive result is not causal proof.

## Architecture search and trace audit (2026-11-22)

Re-read the original project_proposal.txt, current reviewed loop, retriever,
revision memory, batch/freeze selection and saved v16-v18 traces. Consulted
primary papers and local Issue2Test/iCoRe/ReProAgent replication source. This
is a research/design review; no new live experiment or implemented architecture
change is implied.

| Direction | Primary source and transferable idea | Project-specific adaptation to test |
|---|---|---|
| Semantic checkpoint | [Issue2Test](https://arxiv.org/html/2503.16320v4) checks whether a failure matches the issue before refining/ranking. | Permit target review on a credible failing target even when its control fails; retain strict target-fail/control-pass plus aligned review for pair acceptance. |
| Structured diagnosis | [DPIAgent](https://arxiv.org/html/2608.23341v1) separates exploration and test writing with explicit handoff artifacts. [ReProAgent](https://arxiv.org/html/2607.09123v1) uses localization, cause analysis, planning and review. | Persist a bounded invariant/trigger/evidence/hypothesis record, rather than relying only on a longer prompt. No need to reproduce their full agent/tool stacks. |
| Better repository context | [iCoRe](https://arxiv.org/html/2604.19224v1) separates production/test retrieval and uses call relationships plus generation feedback. | Retrieve complete bounded functions and related existing tests/fixtures; allow a logged buggy-only follow-up query triggered by execution. Match retrieval interventions across arms when measuring pair feedback. |
| Escape failed strategies | [AssertFlip](https://arxiv.org/html/2507.17542v2) switches plans after repeated unsuccessful refinement. [LIBRO](https://arxiv.org/abs/2209.11515) generates and ranks candidates. | Keep candidate/hypothesis history and switch the intervention after repeated evidence against it; compare diverse candidates under an equal budget. Do not import assertion inversion into the same-oracle control method. |
| Budget/backbone ablation | ReProAgent permits 50 calls per stage and 20 feedback iterations; iCoRe's basic generator samples ten candidates. | The current four-call total and fixed low reasoning are not comparable budgets. Separately test a larger matched budget and model/reasoning setting, including identical treatment of the baseline. |
| Quality rather than metric gaming | [CoHarden](https://arxiv.org/html/2607.19843v1) distinguishes fail-pass from resistance to incorrect fixes. [Oracle audit](https://arxiv.org/abs/2608.19626) questions whether feedback gains survive equal-budget resampling and oracle checks in a different task setting. | Preserve independent quality review and compare repeated matched runs; do not infer semantic correctness from valid citation IDs or adopt generated-patch coevolution as an unannounced scope expansion. |
| Failure-specific evidence | [SWT-Bench failure taxonomy preprint](https://arxiv.org/html/2611.13395v1) analyzes mechanical/implementation/context failures. | Use observed failure categories to choose a repair, new hypothesis or context query. Its small remediation study is not a guarantee of transfer. |

Concrete current findings:

- In v18 JUnit, three failing targets received no alignment review because the
  control never passed. One generated pair repeated an earlier pair's AST.
  V17 JUnit had the same counts. These are distinct runs, not pooled samples.
- V16 retrieval found 7/8 fix paths but its snippets overlapped only 3/10 old-side
  fix hunks; v18 overlaps 3/5. This is a posthoc diagnostic, not generation input
  or proof that omitted hunks caused failures. Current context is at most two
  production files and one test, with short line windows rather than complete
  function/test structure.
- Latest v18 has no static rejections in five paired generations. Loosening gates
  therefore does not directly address the current JUnit loss. Changing schema
  family did not restore missing suite metadata in either observed run; no
  semantic reviewer has established control applicability or impossibility.
- _first_run and study_preparation bind first-run selection to issue/arm/profile,
  without a replicate identity. Overlapping issue/profile declarations are
  rejected. Honest repeated experiments need explicit predeclared replicate
  namespaces, not repeated new method-version labels or replacement of a first
  unfavorable result.

Recommended order: add strict replicate-aware identity and a target-quality
checkpoint; compare that scheduling change at the same four-call budget. Then
add evidence-triggered context retrieval and hypothesis switching as separate
ablations. Measure any budget/backbone increase separately. Use all eight
exposed development issues with predeclared independent repetitions, then new
held-out issues for generalization. Retain all-issue primary denominators and
separate applicability judgments. A target-only fallback, if explored, is an
explicit additional arm rather than a successful strict pair.

A possible four-call target-review schedule is generation/execution, target-only
review, focused pair repair/execution, final target-only review. Early review
can help identify a bad target, but may also spend a call without improving a
control; effectiveness must be measured. Any reused judgment needs exact source
and evidence binding, fresh evidence cannot silently inherit an earlier verdict,
and the official fix must remain isolated. No guaranteed gain is claimed.

### 2026-11-23 implementation follow-up

V19 implemented the early target checkpoint and did not recover a strict pair
from a both-fail case on the eight-issue run. V20 then fixed a specific bounded
argv-binding admission defect; its focused JUnit comparison still achieved
paired 0/1 against baseline 1/1. Neither change demonstrates a paired gain.

V21 implements a deliberately small part of iCoRe's retrieval motivation:
different production/test selection, complete functions when they fit the
existing snippet cap, lexical call-name correlation, and local fixture/import
context. It does not implement a resolved call graph, iterative sketch retrieval
or LLM reranking. Both arms receive the same deterministic buggy-only context
with unchanged prompt bytes, model and four-call budget. See
[V21_GROUNDED_CONTEXT.md](V21_GROUNDED_CONTEXT.md) for the declared experiment
and measured results. Explicit replicate identity, evidence-triggered follow-up
retrieval and meaningful hypothesis switching remain separate unimplemented
priorities, rather than inferred benefits of this retriever.

### 2026-11-23 repair-memory follow-up

V22/v23 reuse v14's retained execution witnesses and structural history while
keeping the latest strict pair workflow. The connection to AssertFlip is bounded
evidence retention and reconsideration after failure, not pass-first assertion
inversion. V22's process-dependent diagnostic text interrupted the cohort;
the source/bundle/first arms remain preserved and excluded from completed counts.
V23 corrects deterministic rendering and completes all eight issues, with pair
3/8 versus baseline 5/8 (v21: 4/8 versus 6/8). One bytes diagnostic repairs after
new guidance, but richer feedback does not establish an aggregate gain.

The next concrete engineering target is control construction: three 7373 edits
fail because exact anchors are escaped at the wrong level, then the model sees
an identical materialized pair instead of useful failed-proposal details.
Locally resolved, source-bound edit identifiers or a grammar-constrained literal
intervention can address that mechanical problem without loosening oracles.
Explicit predeclared replication is still needed before more adaptive tuning.

## V27 interpretation and verifier effort (2026-11-23)

[V27](V27_CONTRAST_VERIFICATION.md) uses the constructed negative relation as
buggy-only evidence and separately screens semantic control validity, consistent
with the oracle/negative-testing distinction in [NIST's metamorphic-testing
work](https://www.nist.gov/publications/metamorphic-testing-cybersecurity).
This is a scoped implementation, not invention of causal or metamorphic testing.
The all-eight fail-pass outcome remains paired 3/8 versus baseline 7/8; SWT-Bench
measurement does not imply control quality or generalization from this tuned cohort.

The [official reasoning guide](https://developers.openai.com/api/docs/guides/reasoning)
and [model page](https://developers.openai.com/api/docs/models/gpt-5.6-luna) support
comparing effort settings on matched evidence. Four adaptive low/medium reviews
provide no basis to raise the default. Both settings align the repr case on replay,
but the identical low-effort request was originally misaligned. Machine control
assessments remain fallible; a single favorable replay is not independent validation
and does not alter the preserved first-run result.

## V28 implementation boundary (2026-11-23)

[V28](V28_INI_AND_REPAIR_BUDGET.md) fixes a concrete code/data classification
failure and wasted late-checkpoint call slots. The INI parser follows the
[Python configuration documentation](https://docs.python.org/3/library/configparser.html)
with interpolation disabled and a bounded subset of
[pytest configuration](https://docs.pytest.org/en/stable/reference/customize.html).
Source-bound file/consumer validation extends the project's existing V20 argv
handling; these engineering fixes are not a new research method. Fresh targeted
results are baseline 1/2/pair 1/2, with the logging pair recovered; latest all-eight
evidence remains V27 7/8 versus 3/8. Independent quality and a frozen final
evaluation are still needed. The broader proposal review lists unresolved
semantic, applicability and generalization limitations explicitly.

## Source-grounded revision diagnostics (2026-11-23)

[Self-Refine](https://arxiv.org/abs/2303.17651) studies iterative feedback and
refinement. [Large Language Models Cannot Self-Correct Reasoning Yet](https://arxiv.org/abs/2310.01798)
reports limitations of intrinsic correction without external feedback, including
degradation. Neither establishes that this project's paired revisions improve.
The engineering implication tested here is to supply specific source/execution
facts, preserve public reproducer conditions, and require fresh execution and
review rather than assuming that another reflection is beneficial.

V32 adds bounded public-condition anchors and a shorter paired repair prompt.
V33 adds direct input-consumer facts and corrects inherited blanket advice to
derive every related input from one binding: coupled operand types differ from
relations between independent sites. These are syntactic analyses, not resolved
data flow or a semantic verifier. V34 consolidates conflicting inherited review
instructions only when the full review reservation cannot fit. It retains the
entire evidence/citation catalog and all validation. This changes prompt wording;
it is not a claim of semantically lossless instruction compression.

These adaptively chosen saved-prefix diagnostics preserve original outcomes and
do not estimate an aggregate gain. See V32_V34_PAIRED_REPAIR_DIAGNOSTICS.md for
the complete results, including unsuccessful repairs and budget stops.
