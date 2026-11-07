# Midterm Report and Presentation Outline

The official deliverables are a three-page PDF report and a ten-minute presentation. The report must cover progress, challenges and solutions, changes since the proposal, and the final-report plan.

Current evidence (2026-10-24): model-generated pairs for **two distinct real
issues** were accepted after isolated buggy-code execution and passed the
separate fixed-code target check. `pytest-dev__pytest-7432` demonstrates the
`--runxfail` distinction; `pytest-dev__pytest-7373` demonstrates one feedback
revision after both initial tests failed, followed by a target-fail/control-
pass result for the string-`skipif` cache bug. A matched baseline and
representative multi-issue performance are **not** complete. Use conclusive
fixed-result records, not historical fixed-pending records, in the report.

## Three-page report

### Page 1 - Problem and revised design

- One-paragraph motivation for bug-reproduction tests.
- Problem with accepting any failing generated test.
- Research question and hypothesis.
- Figure: issue/context -> pair generation -> target/control execution -> differential decision -> accepted target.
- Explicit statement that the fixed revision is evaluation-only.

### Page 2 - Progress, prototype, and pilot design

- Implemented decision layer and unit tests.
- Show the public-context allowlist, strict JUnit checks, and the Docker isolation controls actually smoke-tested on the pinned buggy image.
- Show the `pytest-dev__pytest-7432` live model-revised pair: the only code difference is `--runxfail`; the buggy-image target failed for the reported skip-location error and the control passed. Distinguish this from the earlier assistant-drafted smoke pair.
- Add `pytest-dev__pytest-7373` as the second distinct issue: both initial members failed; after one revision the target failed with `2 skipped` in the nested run, while the trailing-space-string control passed; the frozen target passed with the benchmark fix. Explain the control's minimality as a hypothesis still requiring manual audit.
- Selected architecture and iteration decision table.
- Planned baseline and treatment under matched budgets.
- Dataset sampling and metrics.
- Include per-issue costs separately: the first revised pytest-7432 run used two calls, estimated $0.0026438; the pytest-7373 run also used two calls, estimated $0.00312925. Both required one revision and ended in a confirmed buggy-fail/fixed-pass target. Fixed evaluation added no API cost. A second successful run of pytest-7432 is a repeat of that issue, not a third issue sample.
- If demonstrating the iteration limit, label the four-attempt Docker smoke run as **scripted responses**, not four live model replies. It verifies that three revisions and buggy-code feedback are wired end to end; the real paid example needed only one revision.
- Current evidence is two complete issue-level fail-pass demonstrations, **not** a measured improvement over baseline or a representative success rate.

### Page 3 - Challenges, changes, and final plan

- Change from generic execution-guided refinement to differential target/control feedback.
- Challenges: minimal controls, environment setup, fair budgets, and distinguishing assertion failures from infrastructure errors.
- Solutions/mitigations taken.
- Milestone schedule and expected final artifacts.
- Limitations and fallback scope.

Do not report planned work as completed work. Both accepted issue targets
passed on fixed code; the method has **not** been shown to outperform a
baseline. Link both conclusive run records as evidence and label the first
issue's two infrastructure-only fixed attempts as setup debugging, not failed
model generations.

## Ten-minute presentation (7-8 main slides)

1. Problem and motivating false-failure example (1:00)
2. Why single-test feedback can be misleading (1:00)
3. Target/control idea with one concrete pair (1:15)
4. System workflow diagram (1:15)
5. Decision table and current prototype (1:15)
6. Evaluation: baseline, issue subset, and metrics (1:30)
7. Challenges, changes since proposal, and mitigations (1:15)
8. Timeline, expected contribution, and takeaway (0:45)

Keep backup slides for schema details, issue selection, and failure categories.

