# Midterm presentation content (8 minutes)

These are speaking notes and proposed on-slide words, not a finished visual deck. Aim for about eight minutes of speaking. The course handout says ten minutes; this pacing leaves roughly two minutes for questions or schedule differences. Use the saved run artifacts for any screenshots or code snippets, and keep the slide text sparse.

## Slide 1 - Title and question (0:20)

**Display**

Differential Execution Feedback for Bug-Reproduction Tests

Edward Shang, CS527

Question: Does a passing control make generated failing tests more trustworthy?

**Say**

I am generating regression tests from issue reports. My focus is the feedback signal: a test that fails on buggy code may be failing for the wrong reason, so I compare it with a nearly identical control.

## Slide 2 - Problem and change from the proposal (0:55)

**Display**

- A failure can come from the bug, bad setup, or a wrong oracle.
- Target: suspected trigger. Control: one changed trigger.
- Proposal idea retained; implementation narrowed to two verified pytest issues and public issue text.

**Say**

The proposal already described target/control feedback. Since then, I chose a smaller executable scope. The current model sees the public issue report but no retrieved source code. I wanted a reproducible end-to-end test before adding retrieval or more repositories.

## Slide 3 - Current pipeline (1:10)

**Display**

Public issue -> model-generated pair -> static checks -> separate buggy-code runs -> decision/revision -> frozen target -> fixed-code check

Acceptance on buggy code: target fails, control passes.

Maximum: one initial pair plus three revisions. The fix is evaluation-only.

**Say**

Briefly explain the two main revision cases. If both tests fail, the shared setup or oracle may be wrong. If both pass, the trigger may be missing. Only a target failure paired with a control pass is accepted. After that, I test the frozen target against the official fix without feeding that result back to the model.

## Slide 4 - What is implemented (0:55)

**Display**

- GPT-5.6 Luna generation with structured pair output
- Python validation and JUnit-based outcome classification
- Pinned, isolated Docker execution; separate fixed-patch stage
- 88 passing offline tests

**Say**

These are running components, not just a design diagram. The program limits calls and estimated local spending, requires explicit paid-run flags, and checks each image before execution. It does not automatically pull images or run generated tests on the host.

## Slide 5 - First real issue: `pytest-7432` (0:55)

**Display**

Trigger difference: `--runxfail` present versus absent

Buggy code: target failed, control passed

Patched code: frozen target passed

Two successful runs on the same issue = one issue sample

**Say**

The target exposed the reported skip-location problem. The first live run needed one model revision; a separate repeat accepted on its first attempt. I count this as one distinct benchmark issue, not two independent successes.

## Slide 6 - Second issue: feedback changed the pair (1:15)

**Display**

`pytest-7373`: string `skipif` condition cached across modules

Attempt 1: both tests failed (missing `tmp_path` parameter) -> revise

Attempt 2: target failed (`2 skipped`), control passed

Patched code: frozen target passed

**Say**

The issue uses the same condition string in modules with different globals. The first pair mistakenly referenced `tmp_path` without requesting the fixture, so both tests failed for an unrelated reason. The revision corrected that setup; the accepted control differs by a trailing space in the second condition string, which appears to avoid the cache collision. This is the clearest example of the revision feedback actually mattering. It still needs a careful control-minimality review.

## Slide 7 - Challenges and current limits (1:10)

**Display**

- Wrong failure versus real reproduction: strict validation and structured outcomes
- Environment drift: pinned images, source/import checks
- Cost and untrusted code: bounded calls, spend journal, restricted containers
- Remaining concern: is each passing control semantically fair?

**Say**

Mention one concrete setup problem: an official image changed executable bits without changing source contents, so I made the source verifier accept only content-identical permission changes. Avoid claiming these controls eliminate all security or billing risk. Two selected issues show feasibility, not general effectiveness.

## Slide 8 - Final-report plan and takeaway (1:20)

**Display**

Next: audit controls -> matched single-test baseline -> declared small pilot

Compare issue-level fail-pass results under equal budgets.

Also report failures, applicability, attempts, runtime, tokens, and cost.

Midterm result: complete paired pipeline on two real issues; comparative result pending.

**Say**

The baseline will use the same model, issue context, total budget, and execution environment, but revise a single test. I will choose and document the issue set before running it and report unsuccessful attempts too. The final report should answer whether the extra control earns its cost and when a meaningful control is possible. Do not frame the two current passes as a success rate or an improvement over Issue2Test.

## Backup details for questions

- SWT-Bench Lite gives real issues with buggy and fixed revisions; the benchmark fix is hidden during generation.
- The two-call `pytest-7373` run used 2,653 input and 2,055 output tokens, locally estimated at $0.00313. Provider billing is authoritative.
- The three-revision maximum has been exercised with scripted model responses and real buggy-code Docker runs. Both live revised successes required one revision, not three.
- No matched baseline has been run. Source retrieval and cross-repository scaling are incomplete.
- Prior work to name briefly: SWT-Bench (Mundler et al., 2024) and Issue2Test (Nashid et al., 2025).
