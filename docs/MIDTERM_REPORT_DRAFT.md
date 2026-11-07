# Differential Execution Feedback for Bug Reproduction Tests

Edward Shang  |  CS527: Software Testing and Analysis  |  Midterm Report  |  November 5, 2026

## Project overview

My project focuses on generating bug reproduction tests from natural-language issue reports. A useful reproduction test should fail because of the reported bug, not because the generated code has a bad import, missing fixture, incorrect setup, or unrelated assertion. This distinction matters because a failing test by itself is weak evidence that the model understood the issue.

To make the feedback more informative, the model generates a **target/control pair**. The target includes the condition that is expected to trigger the bug. The control keeps nearly the same setup and expected behavior but changes that trigger. Both tests run separately on the buggy revision. The pair advances only when the target fails and the control passes. If both fail, the system treats the shared setup or oracle as suspicious. If both pass, the suspected trigger may be missing or too weak. The model can revise the pair up to three times.

After a pair is accepted, the target is frozen and evaluated on the official fixed revision. The expected full result is therefore target failure on buggy code, control success on buggy code, and target success after the fix. The fixed code and benchmark tests never appear in the model's generation or revision feedback. SWT-Bench Lite supplies the real issue reports, buggy revisions, and fixes used for these checks [1].

Issue2Test is the closest related approach because it iteratively revises a single generated test using execution feedback [2]. My final question is whether paired feedback produces more trustworthy reproductions than that single-test approach. At the midterm, I have demonstrated the paired pipeline on two real issues, but I have not yet run the matched baseline or enough issues to make a general effectiveness claim.

## Changes since the proposal

The main project idea has not changed. The written proposal already described using a target and a nearby control. The earlier proposal presentation showed a simpler one-test workflow, so the updated presentation makes the control explicit. The main changes are practical changes to scope.

First, I postponed automatic source-code retrieval. The current model receives the public issue ID, repository, base commit, and problem statement, but it does not receive retrieved repository files. This makes the midterm system easier to inspect and reduces the chance of accidentally leaking the official fix, although it also gives the model less context. Second, I limited the first demonstration to two pytest issues with verified Docker environments instead of immediately supporting many repositories. Finally, I separated generation from fixed-code evaluation and added cost and execution safeguards before running model-generated code. These choices let me finish a complete small-scale pipeline while leaving broader evaluation for the final report.

<!-- PAGE BREAK -->

## Progress and current implementation

The prototype now connects issue input, model generation, validation, execution feedback, revision, and fixed-code checking. It asks GPT-5.6 Luna for a structured target/control pair. Before execution, Python validation checks the format, syntax, test and assertion, unsupported fixtures, pair similarity, and size. These checks catch obvious problems but cannot prove issue alignment.

Each pair member runs in a fresh Docker container against the same pinned buggy revision. The system reads a bounded JUnit result and classifies the run as passed, failed, errored, skipped, or timed out. It keeps infrastructure failures separate from test assertion failures. The revision controller allows one initial generation plus at most three revisions and stops early after acceptance or an infrastructure or budget problem.

The execution path is restricted because generated tests are untrusted. Containers have no network or host mounts, run as a non-root user, and have resource, time, and output limits. Images use exact SHA-256 identifiers and are not pulled automatically. A preflight checks the image, Git revision, source tree, and import location. API calls require explicit flags, the local spend journal records requests, and uncertain requests are not retried automatically. A provider hard limit remains the strongest billing safeguard.

The offline suite currently contains **88 passing tests** covering validation, decision rules, JUnit parsing, budgets, workflow limits, and Docker command construction. These test my pipeline, not 88 SWT-Bench issues. A scripted Docker run also exercised the three-revision limit without paid model calls.

## Real-issue demonstrations

| SWT-Bench Lite issue | Model attempts | Buggy revision result | Fixed revision result |
| --- | --- | --- | --- |
| `pytest-7432` | One revised run and one separate first-attempt repeat | Target failed; control passed | Frozen target passed in both runs |
| `pytest-7373` | Initial pair plus one revision | Revised target failed; control passed | Frozen target passed |

For `pytest-7432`, the trigger is the `--runxfail` option. On buggy code, the target exposed the incorrect skip location while the control passed; the frozen target passed after the fix. Two successful runs still count as one issue sample.

For `pytest-7373`, pytest incorrectly reused a string `skipif` result across modules. The first pair omitted the `tmp_path` fixture, so both tests failed. The revision fixed that setup. Buggy code then skipped both inner tests when one should have failed; the trailing-space control passed, and the frozen target passed after the fix. This demonstrates useful revision feedback, although the control still needs a fairness review.

The two-call `pytest-7373` run used 2,653 input and 2,055 output tokens, locally estimated at $0.00313; the fixed check used no API. These two selected issues show feasibility, not a success rate or comparative improvement.

<!-- PAGE BREAK -->

## Challenges and solutions

The first challenge was separating a real reproduction from an unrelated failure. Generated candidates can fail before reaching the reported behavior. I addressed this with static validation, separate target and control runs, structured JUnit outcomes, and revision feedback that explains whether both tests failed, both passed, or only the target failed. The `pytest-7373` fixture mistake is a useful example: the system rejected the first pair's behavior instead of treating two failures as success.

The second challenge was keeping the environment consistent. A test can produce misleading results if it runs against the wrong source tree, installed package, dependency version, or configuration. The runner therefore pins the Docker image and Git revision, checks the source tree and import path, and starts each test in a fresh container. One benchmark image changed executable permissions without changing file contents. I updated the verifier to allow only content-identical permission changes instead of accepting a general source mismatch.

The third challenge involved cost and safety. Model calls cost money, and generated Python should not run directly on the host. The workflow uses explicit paid-run confirmation, a four-call maximum per issue, local request and spending records, no automatic retry after an uncertain request, and a provider hard limit. Generated tests run in restricted containers with no network, no host mount, dropped privileges, and bounded resources. These controls reduce risk, but they do not guarantee perfect isolation or exact billing.

## Current limitations

The most important open question is whether each control is a fair comparison to its target. A passing control may avoid the buggy path for the wrong reason. The automated checks enforce structural similarity and expected outcomes, but a person still needs to review whether the changed trigger preserves the operation and oracle. Passing after the official fix adds useful evidence, but it also does not prove perfect alignment with the issue report.

The current evidence is also small and specialized. Both completed issues come from pytest, the runner currently supports only two pinned environments, and the model does not yet receive retrieved source files. There is no matched single-test baseline, so I cannot claim that the target/control approach is better than ordinary iterative generation. The two selected successes should not be presented as a representative success rate.

## Plan for the final report

For the final report, I will first review the accepted pairs and record whether each control is semantically reasonable. I will then implement a single-test revision baseline using the same model, issue context, call budget, and execution limits. Before running the final pilot, I will choose and document a small issue set and its exclusion rules. Every attempted issue will be reported, including invalid generations, failed revisions, and infrastructure stops.

The main outcome will be issue-level fail-pass reproduction: the final target fails on the buggy revision and passes on the fixed revision. I will also report how many candidates were executable, how many attempts were needed, common failure causes, runtime, token use, cost, and how often a meaningful control could be created. Because the sample will remain small, the final discussion will focus on raw paired results and clear limitations rather than broad statistical claims.

## References

[1] N. Mundler, M. N. Muller, J. He, and M. Vechev, "SWT-Bench: Testing and Validating Real-World Bug-Fixes with Code Agents," 2024. https://arxiv.org/abs/2406.12952

[2] N. Nashid, I. Bouzenia, M. Pradel, and A. Mesbah, "Issue2Test: Generating Reproducing Test Cases from Issue Reports," 2025. https://arxiv.org/abs/2503.16320
