# Final presentation research and implementation review

Prepared November 30, 2026. Presentation constraint: **nine minutes speaking plus three minutes Q&A**. The latest announcement supersedes the older course handout's ten-minute presentation wording.

The project has a defensible negative result: **the implemented strict target/control workflow delivers fewer reproductions than the local iterative single-target baseline across four matched comparisons on the same 100 issues.** Paired acceptance has a lower observed fraction of accepted targets that still fail the official fix, but also lower acceptance coverage and higher cost. More revision capacity narrows the delivered-success gap without reversing it. These results describe this implementation, model, selected cohort, and resource policies; they do not establish that controls are inherently ineffective.

This is preparation content, not a finished slide deck. No model calls, Docker tests, new benchmark acquisition, or changes to historical scores were made for this review. The cancelled 20/new-100 batches remain disabled.

## 1. Evidence and review scope

- Revised written proposal: [project_proposal.txt](../../project_proposal.txt).
- Original proposal slides: [Proposal Presentation.pdf](../../Proposal%20Presentation.pdf).
- Presented midterm: [Midtermreport.pptx](../../Midtermreport.pptx), with extracted text under [the review folder](../runs/presentation-review-20261130/midterm-slides.txt).
- Current baseline, reviewed workflow, joint pair constructor, context retrieval, source/contrast/oracle checks, container transport/executor, repository adapters, fixed-source guard, journals, final-study runners, revision-limited fork, repeat controller, and independent-review tooling.
- Archived protocols and development reports; [28 completed development comparison summaries](../runs/presentation-review-20261130/development-study-inventory.json). These overlap in issues and are not 28 independent effectiveness trials.
- Four final summaries cross-checked against **800 generation/result pairs**, exact cohort/context/image equality, usage totals, success counts, and paired outcome tables.
- **407 archived implementation-file bindings** across those four experiments match their declared hashes; current files also match those original-study versions. This includes repeated bindings of shared files, not 407 distinct implementation files.
- Static AST inventory of all **93 package modules**, with no syntax errors. This is not a claim of exhaustive semantic correctness or a newly executed test suite.
- Existing saved regression log records **789 passing tests**. Earlier milestones had 88, 238, 522, 743, and other suite sizes; use dates/version context rather than treating historical counts as current.
- Primary papers were rechecked online. Historical documentation is versioned and often retains preparation-time statements; completed results and cancellation records take precedence over stale prose.

Rebuild the evidence without a model or Docker:

```powershell
python scripts/build_final_presentation_evidence.py
```

Outputs: [final experiment evidence](../runs/presentation-review-20261130/final-experiment-evidence.json), [repository history index](../runs/presentation-review-20261130/repository-history-index.json), and [evidence build receipt](../runs/presentation-review-20261130/evidence-build.txt).

## 2. The project story and its contribution

### The proposal changed before the final implementation

The original proposal presentation compared one-shot generation with execution-guided revision. The **revised written proposal** records the professor's request for a concrete modification beyond reproducing existing techniques. It changes the question to an iterative single-target baseline versus **differential target/control feedback**.

Use the revised written proposal as the primary methodological commitment. Do not claim that the final study measures one-shot versus iteration or that it implements the proposed three-independent-sample control from an earlier speaker-outline draft. Those are different experiments.

The midterm already presented the paired idea and two successful pytest examples, but had no completed matched baseline, no retrieved source context in the presented workflow, and only two demonstrated issue cases. Since then the work added matched comparison, retrieval, stronger execution evidence, semantic review, typed controls, revision diagnostics, multiple repository adapters, a 100-issue cohort, and repeated final comparisons.

### A suitable contribution statement

> I implemented and evaluated a constrained target/control adaptation of execution-guided bug reproduction. The study tests whether the extra diagnostic signal earns its construction, validation, and review cost. In this implementation, stricter paired completion reduced coverage enough to outweigh its lower accepted-target fixed-failure fraction.

The contribution is a controlled adaptation, working research pipeline, experiment, and failure analysis. It is not the invention of execution feedback, differential testing, metamorphic testing, lexical retrieval, or LLM semantic review. No search establishes a global first-ever novelty claim.

## 3. Final implemented methodology

### Input and common components

Each case supplies a public issue report, an exact buggy commit, and a pinned container environment. Both arms receive identical saved buggy-source context: up to two production snippets and one existing-test snippet, bounded to 1,800 UTF-8 bytes each. Retrieval is deterministic and combines lexical BM25-style ranking, public identifiers/path hints, and bounded function/test/fixture structure. It is not a full repository-exploration agent or resolved call graph.

Both arms use the same `gpt-5.6-luna` backbone, low reasoning effort, environment, and per-condition stopping policy. Their generation prompts differ to express the assigned single-target or paired task. There was no model fine-tuning; development cases informed engineering and prompting.

### Iterative baseline

1. Generate one candidate pytest target.
2. Apply static and oracle checks; run admitted code on the buggy revision.
3. Use setup/collection/runtime/assertion evidence to revise if necessary.
4. Require the in-loop model reviewer to judge the observed target failure aligned with the issue.
5. Freeze the accepted target for separate official-fix evaluation.

This is a **local simplified Issue2Test-style baseline**, not a full replication of Issue2Test or a one-shot baseline.

### Strict paired workflow

1. Generate a complete target plus a typed minimal control intervention.
2. Deterministically materialize the control from that target; reject unsupported edits or changed/weak oracles.
3. Execute the target and control separately against equivalent fresh buggy states.
4. Return structured evidence from both runs. Shared failures motivate setup/logic repair; shared passes motivate trigger/oracle repair; reversed contrast challenges the intervention.
5. Permit **both target and control to change between revisions**. Within each candidate pair, constrain the edit and preserve the shared intended operation and oracle.
6. Accept only target-fail/control-pass plus the required target-alignment and control-validity model review. A target-quality checkpoint alone is not pair acceptance.
7. Output the target; the control is a diagnostic generation artifact.

The final V37 path does **not** invoke the optional protected-target control-repair stage. That older side experiment is not the final methodology. Freezing the selected target before fixed evaluation is an evaluation barrier, not a restriction preventing joint revision during generation.

```mermaid
flowchart LR
    I[Public issue and identical buggy context] --> B[Baseline target]
    I --> P[Target plus typed control edit]
    B --> BE[Static checks and buggy target execution]
    P --> PE[Construct control and execute both on buggy code]
    BE --> BR{Aligned failing target?}
    PE --> PR{Target fails, control passes, review approves?}
    BR -->|Revise target| B
    PR -->|Joint revision| P
    BR -->|Accept| F[Freeze selected target]
    PR -->|Accept| F
    F --> G[Complete and audit campaign generation]
    G --> E[Official fix evaluation only]
```

Revision arrows are bounded by the declared policy; exhaustion produces a retained unsuccessful run. The diagram omits advisory early target checkpoints and review-format repair for readability.

### Evaluation and isolation

Generated code runs in bounded non-root Linux containers with immutable image IDs, no runtime network or host mounts, read-only base filesystems, and disposable writable storage. The runner checks source/import binding, collection/exit evidence, and supported JUnit structure. Fixed execution applies the authenticated production fix to a disposable checkout, with guards against importing the old source.

**Success = accepted final target fails buggy code and passes the official fixed code.** Model prompts and revision/review feedback exclude the official fix, golden tests, and fixed execution. Trusted reference tests use the fix during environment qualification, which is separate from generation. All generated candidates for a campaign are frozen before its fixed-side model-target evaluation. The trusted controller has benchmark metadata; the claim is its exclusion from model-facing inputs, not that the machine never stores a fix.

Failures to obtain a control, static rejections, review failures, and budget stops stay in the 100-issue primary denominator. The study does not replace unfavorable runs or choose the best fixed-passing earlier candidate.

## 4. Dataset and experimental design

The original cohort is **100 selected SWT-Bench Lite issues across nine repositories**. Local Lite metadata contains 276 issues, consistent with the official SWT-Bench documentation. This is a supported, environment-qualified subset, not the full benchmark or a representative random sample of every repository.

| Repository | Issues |
|---|---:|
| SymPy | 62 |
| Sphinx | 10 |
| Matplotlib | 9 |
| xarray | 5 |
| scikit-learn | 4 |
| Seaborn | 4 |
| pytest | 3 |
| Flask | 2 |
| Requests | 1 |
| Total | 100 |

Selection used declared seeded order, retained prepared cases, and bounded setup eligibility; prior development cases were excluded. Forty-one candidates were excluded during preparation for old Python, image timeouts, environment/import problems, or reference-test applicability. Django/Astropy required unsupported harness work. Consequently setup feasibility and the 62% SymPy mix limit generalization. Successful reference qualification does not guarantee every generated test has every optional dependency it might import.

### Two stopping policies, each with two fresh comparisons

| Policy | Actual bound | What the bound means |
|---|---|---|
| Original four-call | Four total model calls per issue/arm, including review; cumulative 60,000 input/16,000 output tokens and $0.05 local cap | Review and construction compete with candidate revisions. Four calls do not mean four candidate generations. |
| Three-revision follow-up | Initial candidate plus at most three revisions; review calls are additional | Removes independent cumulative per-issue spend/call stopping. Still bounded: four candidate generations, at most two reviews per candidate, at most 12 calls, per-request context/output bounds, and a campaign allowance. |

The second policy is **not unlimited** and was a post-hoc follow-up motivated by the first results. Both arms get the same policy within each comparison; their realized resource use differs. The common maximum is not equal actual spending.

Repeats use fresh initial requests with no previous model trajectory or cross-arm response reuse. They still revisit the same cases and were designed after earlier results were known. This is **100 distinct issues and 800 issue/arm executions**, not 400 or 800 independent benchmark issues. Repeated estimates remain correlated through shared issue difficulty.

## 5. Complete results on the original 100 issues

### Delivered fail-to-pass targets

| Policy and run | Baseline | Paired | Paired minus baseline | Both succeed | Baseline only | Paired only | Neither |
|---|---:|---:|---:|---:|---:|---:|---:|
| Four-call original | 65/100 | 36/100 | -29 points | 29 | 36 | 7 | 28 |
| Four-call repeat | 61/100 | 41/100 | -20 points | 37 | 24 | 4 | 35 |
| Three-revision original | 59/100 | 50/100 | -9 points | 39 | 20 | 11 | 30 |
| Three-revision repeat | 62/100 | 49/100 | -13 points | 40 | 22 | 9 | 29 |

The paired arm trails in all four comparisons. Its three-revision results are higher than its four-call results in these runs; the gap is narrower. These fresh stochastic runs and changed prompts/scheduling are not identical draft continuations, so the difference is not a clean estimate of calls alone. A larger maximum does not guarantee a higher score in one fresh run; this also explains the baseline's original 65 versus 59.

### Acceptance and fixed-failure tradeoff

The denominator in parentheses is **accepted targets**, not all 100 issues. This is a mechanical accepted-target fixed-failure rate, not a measured semantic false-positive rate.

| Policy and run | Baseline accepted | Paired accepted | Baseline accepted targets still failing fixed code | Paired accepted targets still failing fixed code |
|---|---:|---:|---:|---:|
| Four-call original | 87 | 46 | 22/87 = 25.3% | 10/46 = 21.7% |
| Four-call repeat | 86 | 47 | 25/86 = 29.1% | 6/47 = 12.8% |
| Three-revision original | 88 | 59 | 29/88 = 33.0% | 9/59 = 15.3% |
| Three-revision repeat | 89 | 60 | 27/89 = 30.3% | 11/60 = 18.3% |

Paired accepts fewer cases and its accepted set has a lower fixed-failure fraction in every comparison. This is consistent with stricter filtering, but conditioning on different accepted sets cannot establish a causal improvement in semantic review accuracy. It does not offset the lower primary success rate.

### Calls, estimated API cost, and request latency

| Run | Calls B / P | Local estimated cost B / P | Summed model-request minutes B / P |
|---|---:|---:|---:|
| Four-call original | 236 / 301 | $0.3390 / $0.6639 | 26.75 / 46.91 |
| Four-call repeat | 238 / 271 | $0.3438 / $0.6076 | 23.86 / 38.91 |
| Three-revision original | 282 / 402 | $0.4120 / $0.9417 | 26.66 / 56.83 |
| Three-revision repeat | 269 / 381 | $0.3940 / $0.8692 | 25.03 / 51.49 |

Paired realized API cost is about 1.8-2.3 times baseline in these comparisons. Costs are local token-rate estimates, not invoice reconciliation. Recorded latency sums are request durations, not campaign wall-clock time; tests, Docker setup, retries/recovery, and host overhead need separate accounting. Pair execution also runs an extra member.

Final studies total approximately **$4.5711 in response-based estimates**, or **$4.5833 including the conservative $0.01222025 debit for one uncertain HTTP 503**. Preserve that distinction; no exact provider-charge claim is justified for that failed transport.

### Repository results for backup slides

Cells show baseline/paired successes; repository denominators stay fixed across runs.

| Repository (n) | Four-call original | Four-call repeat | Three-revision original | Three-revision repeat |
|---|---:|---:|---:|---:|
| SymPy (62) | 46/25 | 44/28 | 41/35 | 43/35 |
| Sphinx (10) | 3/2 | 3/3 | 3/2 | 4/2 |
| Matplotlib (9) | 6/3 | 5/5 | 4/5 | 6/4 |
| xarray (5) | 2/1 | 2/1 | 2/1 | 2/1 |
| scikit-learn (4) | 4/2 | 3/2 | 4/3 | 3/3 |
| Seaborn (4) | 1/2 | 2/1 | 2/2 | 1/3 |
| pytest (3) | 2/0 | 2/0 | 2/1 | 2/0 |
| Flask (2) | 0/0 | 0/0 | 0/0 | 0/0 |
| Requests (1) | 1/1 | 0/1 | 1/1 | 1/1 |

Small per-repository counts are descriptive. They do not establish a bug-category niche, and dataset labels are not an independent semantic taxonomy.

### Statistical backup

The evidence JSON calculates unadjusted two-sided exact McNemar/binomial p-values from discordant issue pairs: four-call original 0.000008963, four-call repeat 0.000179991, three-revision original 0.149613, three-revision repeat 0.029449. Treat them as exploratory, with repeated cases, post-hoc policy selection, and multiple comparisons disclosed. Do not call every result statistically significant, pool the runs as independent issues, or put p-values at the center of a nine-minute talk. The direction, magnitude, paired wins/losses, and limitations are more useful here.

## 6. Why paired lost and what the evidence supports

### Extra acceptance conditions remove useful targets

The V37 development comparison on 13 familiar pytest issues yielded baseline **10/13**, paired **7/13** full-workflow successes, but both arms had **10/13 mechanically correct final targets** under a separate diagnostic. Three paired targets were lost at control/review gates. This explains why generating a good target is not the same as completing the proposed paired workflow.

In a different 13-case matched-seed diagnostic, corrected final-target success was **11/13 in target-only, pair-hidden, and pair-visible branches**. The pair branches completed only **5/13** target-plus-passing-control outcomes. Hidden and visible control-feedback branches succeeded on exactly the same 11 targets, with no observed target-success advantage from visible control execution. Only seven issues actually supplied usable feedback, so this is a limited diagnostic, not proof of zero benefit in general.

The diagnostic has different shared initialization, four mandatory revision opportunities, final-target selection, and exact-response sharing for identical requests. It is not a replacement for the production comparisons. An evaluation guard falsely rejected safe patched-source prefixes; a frozen uniform correction remeasured all 52 endpoints without new model calls and preserved the original measurements. Use the corrected counts and explicitly name the measurement correction.

### Budget pressure is real, but not the whole explanation

In the original four-call run, 39 paired arms ended with `alignment_review_budget_exhausted`; the repeat has 42. The three-revision policy removes that stopping category, raises paired acceptance to 59/60 and success to 50/49, but many cases then exhaust revisions. This makes budget pressure a measured limitation, not a complete explanation.

A terminal review-budget label does not prove a valid pair was simply waiting for one review. It can follow construction failures, both-fail pairs, or unfavorable reviews. Read event traces before assigning causes.

The V35 eight-issue resource diagnostic recorded paired 2/8 at four calls, still 2/8 after only increasing cumulative input allowance, and 5/8 at eight calls; baseline remained 8/8. Some additional paired wins had unresolved control-quality concerns. This adaptive shared-prefix experiment is useful evidence about capacity, not a clean final-cohort effect or a reason to inflate primary scores.

### Construction and review are implementation bottlenecks

The paired static-rejection counts are **57, 48, 56, and 72 generation events** in the four-call original/repeat and three-revision original/repeat respectively. These are event counts, not distinct issues.

Most such events contain both `joint_control_edit_unsupported` and `identical_pair`. The constructor deliberately uses an identical target/control fallback after an unsupported proposal. Therefore these labels do **not** mean the model independently returned identical tests dozens of times. The construction failure is the substantive observation.

Bounded edit selectors, consumed-binding checks, same-oracle constraints, supported literal/configuration transformations, and lexical similarity exclude some valid or useful programs. Model reviews also remain fallible and sometimes disagree on identical evidence. Valid evidence IDs establish traceability, not semantic truth.

A later opt-in repair profile fixed a similarity-heuristic false rejection of tiny edits, supplied concrete construction failures, improved missing-import diagnostics, constrained review citations, and rejected unsupported parameterized collection. Those changes **were not used in the original 100-issue scores**. A replay of 13 archived rejected candidates across five issues admitted all 13 structurally, but first-candidate-per-issue execution recovered only one mechanical target/control/fixed success. It did not revise historical scores or establish full-workflow effectiveness.

This establishes that the apparatus rejected some valid small-edit candidates, but does not quantify how much of the primary success gap a repaired full run would recover. The experiments do not isolate the pure information value of an ideal control oracle.

## 7. Useful case studies

### Compact final-cohort example: Matplotlib 24265

In the original three-revision run, the paired target looks up `plt.style.library['seaborn-colorblind']`, while the control changes only the style name to `'classic'`. Both use the same lookup and non-None assertion. The target fails buggy code, the control passes, and the target passes after the fix. The baseline on this issue is accepted but still fails fixed code.

This illustrates a readily explained control and one paired-only success in that run. It is a selected descriptive example; it does not establish that the control caused the success, certify semantic quality, or imply the paired method wins overall. The baseline/paired targets differ and the baseline has an additional dictionary-type assertion, so do not claim a controlled one-line causal ablation between the arms.

Source: `runs/final-evaluation/lite_mixed_100_revision_limited/generation/matplotlib__matplotlib-24265-{baseline,differential}.json` and corresponding results.

### Development example: pytest 7373

Two modules use equivalent `skipif` condition strings with different module globals. An early control added whitespace to one string, preserving expression semantics while changing a buggy cache key. The first pair's missing fixture made both tests fail; revision repaired setup and produced a successful contrast. The midterm already presented this case, so use it briefly or in backup rather than repeating its full story.

Later versions also show why the exact intervention matters: coupling both module sites or replacing the expression with a Boolean can change more than the intended relation. A mechanically passing control needs independent semantic examination.

### Development failure example: JUnit metadata 5692

A target can expose missing metadata and pass the official fix while changing report family still leaves the control failing. Earlier controls edited unused nested variables. This demonstrates the difference between a syntactically small edit, an actually consumed input, and a working non-triggering control. It does not prove that no meaningful control exists.

## 8. Development history worth discussing

Summarize this as a few engineering/research stages, not 37 version numbers on a slide.

| Stage | What was investigated or implemented | What to say about its evidence |
|---|---|---|
| Demonstrations and pilot, V1-V4 | End-to-end paired execution, matched pilot, source context, structured outcomes, independent-review packets | Small early examples/pilots were encouraging, but sample and control-quality limits prevent a general benefit claim. |
| V5-V9 | Phase-specific setup repair, oracle preconditions, target alignment, bounded retrieval, nested-output evidence | Repairs distinguish execution from genuine reproduction. They add safeguards, not guaranteed performance. |
| V10-V16 | Focused control/configuration/review repair, richer revision memory, counterfactual guidance, evidence IDs, broader eight-issue testing | Adaptive development, including negative and interrupted experiments; citation reliability does not establish semantic accuracy. |
| V17-V18 | Construct control from one bounded target edit, plan the shared invariant and trigger | Inspired by related-test/metamorphic representations; exact anchors and meaningful contrasts remain difficult. |
| V19-V23 | Early target checkpoints, argv binding, function/test/fixture retrieval, execution-witness memory, deterministic diagnostics | Some recoveries, no stable paired aggregate win. Richer feedback can increase cost or misdirect revision. |
| V24-V30 | Typed literal bindings, full-reproducer review, optional subprocess drivers, semantic contrast review, bounded INI support, fixture/environment guidance | Better admission/evidence handling, while eight-case broader comparison remained baseline 8/8 versus pair 3/8. |
| V31-V36 | Duplicate-feedback compaction, public reproducer anchors, input-consumer facts, concise review contracts, resource diagnostic, consumed-binding checks | Distinguish measured local recoveries from general improvements. Known small losses remained. |
| Five new Verified pytest cases, V36 | Test beyond the familiar eight with the same expanded eight-call policy | Paired 0/5; baseline first fixed phase has three passes and one timeout, then the exact-source recovery passes. Report the timeout and recovery separately, not as four original first-execution passes. |
| Optional protected-target branch | Repair a control while preserving an existing target | Separate trial reaches 2/13 strict fixed-passing pairs; five targets need refactoring, five have no proposed supported control, one remains unresolved. Not the final joint-revision proposal workflow or a matched baseline comparison. |
| Matched-seed feedback diagnostic | Hide versus reveal measured control outcomes; separate targets from pair completion; uniform source-guard correction | Corrected target success ties at 11/13; passing controls remain the bottleneck. No demonstrated visible-feedback gain in this small setup. |
| V37 main workflow | Restore explicit joint target/control revision and direct library API tests, typed source-bound interventions, strict execution/review | Full workflow 10/13 baseline versus 7/13 paired on familiar development cases. |
| Final 100 and repeats | Nine repository adapters, reference qualification, frozen inputs, all-generation barrier, four-call and three-revision comparisons | Main presentation evidence; primary counts remain unchanged. |
| Later repair overlay and fresh 20 | Fix representation/report/import/review-schema weaknesses and test a new development cohort | Completed fresh-20 result is 15/20 baseline versus 9/20 paired, 123 calls, local estimate $0.2504881. Separate profile/cohort; not pooled into the final 100. Images later deleted at the user's request. |
| Cancelled new 100 | Candidate/environment preparation only | No new 100-issue model evaluation exists. Do not imply it ran. |

The complete development-comparison inventory is stored separately, including every available completed comparison summary. V15/V22 interruptions, focused continuations, resource branches, protected-target repair, and measurement correction must retain their own provenance and are not silently counted as independent primary replications.

An instructive early result is V2: raw mechanical counts were baseline 3/4 versus paired 4/4, but a separate-context AI review judged one paired control inapplicable, leaving 3/4 applicable pairs. This was not independent human adjudication, and it explains why early favorable mechanical examples were insufficient to establish the hypothesis.

The retired 20 cases were **development tests, not model training**. Cancelling their environments does not erase the completed experiment. A concise appendix disclosure is appropriate if claiming a complete experimental history; the principal results remain the original 100 as requested.

### Recorded development comparisons

These are the 28 completed saved comparison summaries. Counts are historical mechanical fail-to-pass results, not independent semantic labels. The cohorts overlap, profiles differ, and some had inconclusive checks. Do not sum these denominators or substitute these scores for the final 100.

| Saved study | Issues per arm | Baseline successes | Paired successes | Inconclusive accepted fixed checks B / P |
|---|---:|---:|---:|---:|
| [pilot_v1](../runs/comparison/pilot_v1/summary.json) | 2 | 1 | 2 | 0 / 0 |
| [v2_four_issue](../runs/comparison/v2_four_issue/summary.json) | 4 | 3 | 4 | 0 / 0 |
| [v3_oracle_probe](../runs/comparison/v3_oracle_probe/summary.json) | 1 | 1 | 1 | 0 / 0 |
| [v4_holdout](../runs/comparison/v4_holdout/summary.json) | 3 | 1 | 2 | 0 / 0 |
| [v7_development_smoke](../runs/comparison/v7_development_smoke/summary.json) | 1 | 0 | 0 | 0 / 0 |
| [v8_development_smoke](../runs/comparison/v8_development_smoke/summary.json) | 1 | 0 | 1 | 0 / 0 |
| [v9_broader_development](../runs/comparison/v9_broader_development/summary.json) | 6 | 3 | 2 | 0 / 0 |
| [v9_development_smoke](../runs/comparison/v9_development_smoke/summary.json) | 1 | 0 | 1 | 0 / 0 |
| [v10_control_repair](../runs/comparison/v10_control_repair/summary.json) | 4 | 2 | 2 | 0 / 0 |
| [v11_config_value_probe](../runs/comparison/v11_config_value_probe/summary.json) | 1 | 1 | 0 | 0 / 0 |
| [v12_review_repair_probe](../runs/comparison/v12_review_repair_probe/summary.json) | 1 | 1 | 0 | 0 / 0 |
| [v13_revision_development](../runs/comparison/v13_revision_development/summary.json) | 2 | 2 | 1 | 0 / 0 |
| [v14_counterfactual_development](../runs/comparison/v14_counterfactual_development/summary.json) | 2 | 2 | 0 | 0 / 0 |
| [v16_broader_development](../runs/comparison/v16_broader_development/summary.json) | 8 | 4 | 1 | 0 / 0 |
| [v17_pair_construction](../runs/comparison/v17_pair_construction/summary.json) | 4 | 3 | 2 | 0 / 0 |
| [v18_control_planning](../runs/comparison/v18_control_planning/summary.json) | 3 | 3 | 2 | 0 / 0 |
| [v19_target_checkpoint](../runs/comparison/v19_target_checkpoint/summary.json) | 8 | 6 | 3 | 0 / 0 |
| [v20_bound_argv](../runs/comparison/v20_bound_argv/summary.json) | 1 | 1 | 0 | 0 / 0 |
| [v21_grounded_context](../runs/comparison/v21_grounded_context/summary.json) | 8 | 6 | 4 | 0 / 0 |
| [v23_deterministic_repair](../runs/comparison/v23_deterministic_repair/summary.json) | 8 | 5 | 3 | 0 / 0 |
| [v24_paired_bindings](../runs/comparison/v24_paired_bindings/summary.json) | 4 | 4 | 1 | 0 / 0 |
| [v25_reproducer_review](../runs/comparison/v25_reproducer_review/summary.json) | 1 | 1 | 0 | 0 / 0 |
| [v26_paired_driver](../runs/comparison/v26_paired_driver/summary.json) | 1 | 0 | 0 | 0 / 0 |
| [v27_contrast_verification](../runs/comparison/v27_contrast_verification/summary.json) | 8 | 7 | 3 | 0 / 0 |
| [v28_ini_repair_budget](../runs/comparison/v28_ini_repair_budget/summary.json) | 2 | 1 | 1 | 0 / 0 |
| [v29_paired_setup_performance](../runs/comparison/v29_paired_setup_performance/summary.json) | 4 | 3 | 3 | 0 / 0 |
| [v30_v29_broader_development](../runs/comparison/v30_v29_broader_development/summary.json) | 8 | 8 | 3 | 0 / 0 |
| [v37_matched_dev](../runs/comparison/v37_matched_dev/summary.json) | 13 | 10 | 7 | 0 / 0 |

## 9. Prior work and attribution

Use only two or three foundational citations on the main slides; retain this fuller map in notes, backup, and the report. The relationship column distinguishes implementation influence from merely reviewed alternatives.

| Source | Transferable idea | Documented relationship and boundary |
|---|---|---|
| [SWT-Bench, Mündler et al.](https://arxiv.org/abs/2406.12952) and [official repository](https://github.com/logic-star-ai/swt-bench) | Public issues, fixes/reference tests, buggy-to-fixed evaluation | Benchmark foundation. The project uses a selected subset and a custom bounded harness, not the complete official leaderboard evaluation. |
| [Issue2Test, Nashid et al.](https://arxiv.org/abs/2503.16320) | Issue context, iterative execution repair, relevance of the observed failure | Closest baseline motivation; local implementation is simplified. Do not call its published full agent the experimental baseline. |
| [LIBRO, Kang et al.](https://arxiv.org/abs/2209.11515) | Generate and select issue-reproducing tests | Foundational context for the task and validity/ranking problem; full candidate-ranking pipeline is not implemented. |
| [AEGIS, Wang et al.](https://arxiv.org/abs/2411.18015) | Concise context and regulated multi-feedback workflow | Supports structured diagnostics and bounded controller design; not a reproduction of its full FSM agent. |
| [Okapi at TREC-3, Robertson et al.](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/okapi_trec3.pdf) | Lexical relevance scoring | Direct algorithmic basis for BM25-style retrieval, with project-specific bounds and source/identifier heuristics. |
| [iCoRe, Wang et al.](https://arxiv.org/abs/2604.19224) | Different roles of production and test context, call correlations | Motivates bounded function/test/fixture retrieval. No full iterative sketch retrieval, LLM reranker, or resolved repository graph was implemented. |
| [ReProAgent, Zhang et al.](https://arxiv.org/abs/2607.09123) | Bug localization/planning and issue-test-failure review | Motivates evidence-bound alignment and trigger/setup/oracle separation. Full multi-stage tool-augmented agent is not replicated. |
| [MR-Scout, Xu et al.](https://arxiv.org/abs/2304.07548) | Parameterized related tests and relations | Motivates constructing related target/control tests from one representation. No relation-mining algorithm or proof of semantic equivalence is adopted. |
| [GenMorph, Ayerdi et al.](https://arxiv.org/abs/2312.15302) | Relation quality requires avoiding false alarms while exposing faults | Motivation for the common invariant and meaningful intervention. Its genetic-programming search is not implemented. |
| [AssertFlip, Khatib et al.](https://arxiv.org/abs/2507.17542) | Verify passing behavior and reconsider failed plans | Related design motivation; project retains the correct intended oracle and changes the trigger, rather than adopting assertion inversion. |
| [e-Otter++, Ahmed et al.](https://arxiv.org/abs/2508.06365) | Execution-feedback-based generation and selection | Related comparison context; heterogeneous sampling and surrogate-patch selection are not implemented. Current paper title is *Heterogeneous Prompting and Execution Feedback for SWE Issue Test Generation and Selection*. |
| [Echo, Fei et al.](https://arxiv.org/abs/2603.07326) | Graph retrieval and generated-patch feedback | Reviewed alternative. Generated fixes and graph agent are not part of this project's method. |
| [Self-Refine, Madaan et al.](https://arxiv.org/abs/2303.17651) | Iterative critique/refinement | General revision inspiration, not evidence of effectiveness here; this project supplies external execution facts. |
| [Reflexion, Shinn et al.](https://arxiv.org/abs/2303.11366) | Retain feedback across attempts | Explicit motivation in the revision-polish design for bounded attempt memory. Here summaries are deterministic and local; the full reflective-agent method is not implemented. |
| [Huang et al., self-correction limits](https://arxiv.org/abs/2310.01798) | Intrinsic self-correction can fail or regress | Motivation for measured evidence and retaining negative trajectories; different task setting, not a replication or proof about this system. |
| [CoHarden, Tan et al.](https://arxiv.org/abs/2607.19843) | Fail-to-pass can still admit weak tests | Supports limiting quality claims. Mutation hardening and test/fix co-generation are not implemented. |
| [DPIAgent, Liu et al.](https://arxiv.org/abs/2608.23341) | Separate diagnosis and writing with explicit intermediate records | Reviewed architectural direction; not a deployed multi-agent subsystem in the final workflow. |
| [Filippelli et al., SWT-Bench failure taxonomy](https://arxiv.org/abs/2611.13395) | Separate mechanical, implementation, and context failures | Informs diagnosis and interpretation; their model/framework experiment is not replicated. |
| [Liang et al., feedback/oracle audit](https://arxiv.org/abs/2608.19626) | Separate scaffolding, verifier artifacts, and grounded feedback | Relevant motivation for hidden/visible diagnostics and cautious claims. Different benchmark setting and no direct transfer of reported rates. |
| Python AST/XML/configuration and pytest documentation | Reliable parsing, source analysis, collection, string conditions, configuration | Implementation foundations. Standard APIs and engineering safeguards are not new research contributions. |

Older notes quote Issue2Test at 30.4%; the current paper reports 30.4% for GPT-4o-mini and 32.9% for Claude 3.5 Sonnet. Avoid a single unexplained headline number. None is a directly comparable baseline for this selected 100-issue cohort, newer backbone, custom test form, and different budget. The main slides need no leaderboard percentage comparison.

## 10. Suggested nine-minute presentation

Aim for **8:30 speaking, with 30 seconds of buffer**. Eight main slides are sufficient. Put detailed per-repository tables, historical versions, quality forms, and source hashes in backup.

| Slide | Time | Main claim and content | Useful visual |
|---|---:|---|---|
| 1. Question and answer | 0:25 | Can a passing control improve bug-reproducing tests? Paired did not beat the iterative baseline in this study. One sentence of motivation. | Title plus one-sentence finding; Issue2Test/SWT-Bench citations in footer. |
| 2. Final workflow | 1:20 | Matched public context; generate one target or a target plus minimal control; buggy execution, joint revision, semantic gate, frozen target, hidden-fix evaluation. | Two aligned lanes with shared context/environment and a clear fixed-evaluation boundary. |
| 3. Experimental setup | 1:05 | 100 issues, nine repositories, 62 SymPy; two arms; two stopping policies and one repeat each; 100 distinct issues. | Small repository-count strip and compact stopping-policy table. |
| 4. Complete primary results | 1:35 | All four result rows: 65/36, 61/41, 59/50, 62/49. Larger revision capacity narrows the paired gap but never reverses it. | Four paired bar groups with counts and per-policy labels; no pooled denominator. |
| 5. Acceptance versus utility | 1:05 | Original three-revision run: baseline accepts 88, delivers 59; paired accepts 59, delivers 50. Fixed failures 29/88 versus 9/59; cost $0.412 versus $0.942. | Two acceptance-to-success funnels, with each rate's denominator explicit. |
| 6. Why controls are difficult | 1:15 | Constructing a control is another synthesis task. Show one simple final-cohort contrast; explain representation/review bottlenecks and known apparatus limitation. | Tiny style-name target/control diff, alongside three failure categories. |
| 7. What the diagnostics taught us | 1:00 | On shared-seed development cases, target-only/hidden/visible each reach 11/13 targets, but pair completion reaches 5/13. Qualify the shared seeds, corrected measurement, and development exposure. | Target-success and pair-completion counts, clearly labeled separate diagnostic. |
| 8. Conclusion and limitations | 0:45 | Hypothesis unsupported for tested implementation; stricter filtering trades coverage for lower accepted fixed-failure fraction and higher cost. Model/reviewer/representation/cohort limits; no independent semantic review. | Three takeaway sentences and two future directions. |
| Total | 8:30 | Leaves 0:30 buffer before Q&A. | |

If slide 7 is too complex to explain clearly, move it to backup and use its minute for one fully grounded failure trace. Do not rush through a corrected diagnostic table without explaining that it is not the production workflow score.

Suggested opening:

> My project tests whether adding a minimally changed passing control makes execution-guided bug reproduction more useful. I built the complete workflow and evaluated it against an iterative single-target baseline on 100 issues. A smaller fraction of the paired method's accepted targets still failed after the official fix, but the method also rejected or failed to complete many useful targets, so it delivered fewer successful reproductions overall.

Suggested conclusion:

> In the tested implementation, a passing control was an additional condition to satisfy, not a free improvement to the target. More revision capacity helped but did not remove the coverage and cost penalty. The result is a measured limitation of this design, with control construction and review as concrete targets for future work.

### Backup slides

1. Full repository results and paired-only/baseline-only counts.
2. Calls, tokens, recorded latency, test runtime, and local cost definitions.
3. Exact stopping policies and why three revisions is not unlimited calls.
4. Development timeline and all completed comparison counts.
5. Hidden/visible diagnostic protocol and uniform measurement correction.
6. Known constructor similarity defect and isolated repair replay.
7. Independent-review status and applicability/viability definitions.
8. Prior-work map and contribution boundary.
9. Reproduction commands, archived hashes, reference qualification, and infrastructure exceptions.
10. Supplementary retired-20 result and cancelled new-100 status, if asked about later work.

### Likely questions and concise answers

**Why doesn't paired perform at least as well?** It generates a different target while solving an additional control-construction problem, has more acceptance conditions, and spends more calls/tokens reviewing and repairing. It has no fallback that silently counts an unpaired good target as paired success.

**Is budget the cause?** It contributes. Raising the allowance removes review-budget stops and increases paired scores, but the three-revision runs still trail and retain construction/review/revision-limit failures.

**Did the fix leak?** The trusted preparer uses fixes/reference tests for eligibility; generation/review requests contain public issue and buggy context/evidence only. Targets are frozen before their fixed-side evaluation. Source bindings and saved requests support this claim.

**Did repeats remember old attempts?** Their model requests start fresh and do not reuse prior generation history. The researcher knows earlier outcomes, so protocol adaptation and repeated use of the same cohort still limit inference.

**Is this exactly the proposal?** It implements the revised written paired-versus-iterative question, including joint revision and held-out fix evaluation. Typed edit constraints, model semantic review, strict isolation, larger cohort, and the two resource policies are explicit implementation/design additions. The original proposal slides' one-shot comparison is not the final experiment.

**Are the paired tests more trustworthy?** Their accepted set has a lower observed fixed-failure fraction. Independent issue alignment, control validity, and viability are not yet established; do not equate that fraction with semantic correctness.

**Why not compare your 65% to published rates?** Different cohort selection, model, test artifact, harness, and budget. The scientifically controlled comparison is between the two local arms.

**What would you change next?** Independently adjudicate controls and target relevance; remove known accidental construction restrictions in a new frozen version; then evaluate a broader predeclared cohort. A target-only fallback would be a separate hybrid method, not a retrospective paired win.

## 11. Remaining work and differences from the proposal

| Priority | Item | Status and presentation consequence |
|---|---|---|
| High | Independent target alignment and control validity | Not supplied for the final 100. Present mechanical results, not independently verified semantic success or control superiority. |
| High | Issue-level control viability | No complete independent assessment. Failed control generation is not evidence that a control cannot exist. |
| High | Known paired-construction false rejection | Original 100 retains the old heuristic; repair overlay exists separately. Disclose it as an apparatus limitation, not a repaired historical result. |
| High | Distinguish original and revised resource designs | Four total calls is different from initial plus three revisions. Follow-up is post-hoc and bounded, not unlimited or a predeclared pure budget ablation. |
| High | Failure interpretation | Budget-stop labels, static fallback labels, model semantic rejection, test failure, and infrastructure stop mean different things. Do not collapse them into ordinary unsolved bugs. |
| High | Applicability and quality-adjusted claims promised in proposal | Tooling exists, but observed semantic labels are incomplete. Say explicitly which promised analyses remain unmeasured. |
| Medium | Scope and generalization | Nine repositories, but 62% SymPy; selected supported environments; one backbone and few repeats. No universal paired/baseline ranking or contamination-free claim. |
| Medium | Residual environment failures | Recorded stops include SymPy 21612 and isolated repeat failures for SymPy 23191/scikit-learn 25638. They remain in original denominators and are not silently replaced. Accepted fixed checks have no unresolved outcomes in the final summaries; generation stops are a different category. |
| Medium | Independent causal attribution | Full paired strategy bundles construction, constraints, extra execution, and review. The small hidden/visible diagnostic helps isolate feedback exposure but has different initialization and stopping. |
| Medium | Clean external reproducibility | Local environment IDs/archives are preserved; a public clean-checkout package still needs dependency/image availability, public-data licensing, artifact selection, and clear entry points. Some tests depend on local research fixtures. |
| Medium | Historical documentation drift | Several older documents say generation has not started or still link cancelled fresh launchers. Treat them as dated history; use this review, final JSON summaries, and cancellation markers for current claims. |
| Deliverable | Final deck, timed script, figures, citations, and report | Not yet authored by this review. Content and evidence are now organized for construction. No new paid evaluation is necessary to present the existing results honestly. |

The immediate priority is presentation construction and a clear account of the remaining semantic-review limitation, not another round of outcome-driven optimization. Keep the original scores, the cancelled-batch status, and the source archives unchanged.
