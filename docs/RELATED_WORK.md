# Related work and contribution boundary (reviewed 2026-10-18)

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

## Narrow research question

Given the same issue context, model, total generation budget, and execution environment, does a generated non-triggering control executed alongside a target on the buggy revision improve (a) fail-to-pass reproduction and (b) generation-time false acceptance compared with single-candidate revision?

The credible contribution is a **controlled adaptation and empirical study** of paired trigger/control feedback for issue-based bug reproduction. It may be novel in this exact setting; this search cannot establish global priority. Avoid phrases such as "first ever" or "guaranteed novel." A negative result remains informative if control applicability, extra cost, and failure categories are reported honestly.

## Design consequences

1. Keep the context retriever and LLM backbone identical across arms. The pair is the intervention.
2. Include a matched token/cost budget because generating two tests may consume more resources.
3. Run the tests independently on equivalent buggy states. Shared state can create spurious differential outcomes.
4. Require an issue-alignment review for an accepted target. Target fail/control pass is evidence of specificity, not proof of faithfulness.
5. Keep the official fix and golden test unavailable during generation. Use them only after candidate selection.
6. Audit whether each control preserves the operation and oracle, and record inapplicable issues.
7. Consider an ablation with a random or trivial passing control if sample size permits; this tests whether the *meaningful* control adds value.

## Current evidence and next comparison (updated 2026-11-07)

The project has real model-generated target/control pairs for two SWT-Bench
issues. Each accepted target failed on the buggy revision while its control
passed, and the frozen target passed after the benchmark fix. This verifies
the implementation on those issues, not a general improvement. A separate
two-issue prospective pilot was declared before model calls. Its pinned
environments passed hand-written target/control/fixed probes, but neither arm
has a model result yet. The single-target baseline, fixed-code path, matched
comparison, and structured quality-review input are implemented.

[SWT-Bench](https://arxiv.org/abs/2406.12952) supplies the issue/fix/test
setting and fail-to-pass measurement. [Issue2Test](https://arxiv.org/abs/2503.16320)
already uses context gathering plus iterative single-test execution feedback,
so the fair experimental question is whether an additional non-triggering
control improves feedback under matched issue context and spend. The local
single-target arm is a **simplified ablation**, not a reproduction of
Issue2Test's full retrieval and semantic checking pipeline. [AEGIS](https://arxiv.org/abs/2411.18015)
also uses regulated multi-dimensional feedback; this project does not claim
to invent execution feedback. Human issue-alignment and control-applicability
judgments are reported separately because a passing control and a benchmark
fail-to-pass result alone do not prove a faithful reproduction.

