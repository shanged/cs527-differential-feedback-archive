# Tentative Implementation Plan

Status update (2026-10-20/21): stages 1, 3-8, and a narrow form of stage 10
have run live for one pytest issue on the buggy image. Stage 2 currently uses
public issue fields only. Stage 9 (fixed-revision execution), the multi-issue
pilot, and the matched baseline comparison remain unfinished. The milestones
below are the original plan, not a claim that every stage is complete.

## 1. Research question

Does target/control differential execution feedback improve fail-pass bug-reproduction success, or reduce false acceptance, compared with revising a single generated test from its execution result?

## 2. Claims to test

- **Primary hypothesis:** differential feedback increases the proportion of generated targets that fail on the buggy revision and pass on the fixed revision.
- **Mechanism hypothesis:** it rejects failures caused by setup, imports, fixtures, or unrelated test logic when those failures also occur in the control.
- **Applicability caveat:** some issues do not admit a meaningful minimal control.

## 3. System boundary

Input:

- issue text and metadata;
- buggy repository revision;
- limited retrieved source and existing-test context;
- execution command and test insertion location.

Generation-time output:

- target test;
- minimally changed control test;
- short natural-language statement of the single intended difference.

Final output:

- accepted target test only.

The fixed revision is reserved for evaluation and must not be included in prompts or feedback.

## 4. Proposed architecture

1. **Instance loader** selects an SWT-Bench Lite issue and obtains the buggy revision metadata.
2. **Context provider** supplies issue text, repository guidance, relevant source, and nearby tests.
3. **Pair generator** asks the same model to return target, control, and the intended one-condition delta in a strict JSON schema.
4. **Pair validator** parses the response and checks that both tests are present and syntactically valid.
5. **Execution adapter** runs target and control independently on the same clean buggy revision.
6. **Differential evaluator** classifies the pair using the implemented decision table.
7. **Revision prompt builder** sends both outputs and the decision-specific instruction to the next iteration.
8. **Acceptance gate** accepts only target-fail/control-pass.
9. **Fixed-revision evaluator** runs the accepted target on the fixed revision without feeding the result back into generation.
10. **Recorder** writes prompts, responses, outcomes, timing, token use, and failure signatures to JSONL.

## 5. Decision table

| Target on buggy | Control on buggy | Interpretation | Next action |
|---|---|---|---|
| fail | pass | trigger-specific evidence | accept pair |
| pass | pass | trigger or oracle is weak | revise target distinction/oracle |
| fail | fail, same signature | shared setup/test problem | repair shared code |
| fail | fail, distinct signatures | ambiguous pair | inspect and revise both |
| pass | fail | distinction likely reversed/invalid | regenerate pair |
| error/timeout | any | execution is not interpretable | repair environment/test |

## 6. Fair comparison

Two configurations must share:

- model and decoding settings;
- repository context;
- maximum LLM calls or token budget;
- wall-clock timeout;
- execution environment;
- issue subset;
- random seed where applicable.

**Baseline:** one candidate test revised from its own execution result.

**Treatment:** target/control pair revised from both execution results.

Because the treatment generates more code per call, report both attempt-matched and token/cost-normalized results if feasible.

## 7. Milestones

### Milestone A - runnable local slice

- Finalize result schemas and pair prompt.
- Run two hand-written tests through one local repository.
- Persist an iteration record.
- Unit-test the outcome classifier.

Exit criterion: a command can execute a pair and return the expected decision.

### Milestone B - 3-5 issue pilot

- Select issues from one repository with simple pytest commands.
- Run baseline and treatment with at most three LLM iterations.
- Manually inspect whether controls differ by one meaningful condition.
- Refine prompts and failure categories, then freeze the protocol.

Exit criterion: end-to-end logs and fixed-revision results for at least three issues.

### Milestone C - main experiment

- Expand to a predeclared issue subset, preferably one or two repositories.
- Run both configurations under identical budgets.
- Re-run failures caused by transient infrastructure once.
- Produce aggregate and per-category tables.

Exit criterion: complete records for the declared sample or an explicit accounting of exclusions.

### Milestone D - analysis and reporting

- Calculate primary and secondary metrics.
- Audit false acceptances and treatment-only/baseline-only successes.
- Document limitations and threats to validity.
- Produce report figures and presentation.

## 8. Immediate next tasks

1. Choose the first repository and 3-5 issue IDs.
2. Confirm Docker works with one existing gold test before spending LLM tokens.
3. Freeze a JSON response schema for generated pairs.
4. Implement a local subprocess/Docker execution adapter.
5. Create the pair-generation and decision-specific revision prompts.
6. Run one manually constructed target/control pair end to end.

## 9. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Control changes more than the trigger | require a declared delta; calculate/show diff; manually audit pilot |
| Both tests share state | run independently in reset environments or isolated processes |
| Fixed patch leaks into generation | separate generation and evaluation commands/data |
| Treatment gets a larger compute budget | cap tokens/calls and report actual usage |
| Environment failures look like bug failures | classify collection/runtime errors separately |
| Too much setup for many repositories | pilot on one repository, then expand only if stable |
| Existing research code is hard-coded | build adapters around stable interfaces; do not fork internals initially |

## 10. Definition of done

- Reproducible commands and environment documentation.
- Frozen issue set with exclusions explained.
- Baseline and treatment output for every included issue.
- Fail-pass evaluation on buggy/fixed revisions.
- Runtime, token/cost, attempts, and failure-category data.
- At least one qualitative success and failure analysis.
- Reported limitations, including control applicability and possible prompt bias.

