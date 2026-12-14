# Revision feedback review (2026-11-08)

This review was written after three of the four frozen prospective pilot arms.
It does not change the pilot prompts, controller, issue set, or acceptance rules.
The remaining pytest-5221 baseline must run under the same frozen protocol.

## What the implementation sends on revision

The pair controller sends the public issue, the entire immediately preceding
target/control candidate, and a structured feedback object. After a buggy
execution this includes each member's outcome, exit code, and the last 2,000
characters of stdout and stderr; a decision category and generic next action
are also included. Static validation failures send the prior candidate and
specific findings instead. The model can receive at most three revisions.
Execution is isolated on the pinned buggy image; fixed-side evidence is not
available to generation. The single-target baseline receives the preceding
target and its execution feedback, without a control result.

The Docker adapter first reduces pytest's JUnit failure/error text to its last
2,000 characters. Thus the revision context's stderr tail can omit earlier
traceback lines and inner subprocess evidence. Only the latest candidate and
latest feedback enter the next request; full attempt history remains in the
local run artifact, not the prompt.

## Observed strengths and limits

- In pytest-5221's differential run, both first-attempt tests failed. The
  controller rejected the pair and sent both failures back. The second
  candidate made the function-scope control pass while the session-scope target
  failed for the missing output label; the frozen target later passed on the
  official fixed revision. This demonstrates that the current feedback can
  direct a useful revision in one case.
- The first pytest-7168 baseline was accepted because its inner pytest file
  collected zero tests, then the outer assertion failed. It also failed on
  the fixed revision. This demonstrates that a failing outer test can be
  accepted for a reason unrelated to the issue. The pair signal reduces one
  class of shared failures but does not prove semantic alignment by itself.
- The system does not currently extract a structured failure cause, verify
  the actual inner subprocess result, retrieve relevant source code for the
  model, or perform an issue/test/trace semantic review before acceptance.
  These limits are independent of the three-revision cap.

## Prior work and practical implications

- [Issue2Test](https://arxiv.org/html/2503.16320v4) classifies compilation,
  runtime, and assertion failures, asks whether a failure is relevant to the
  issue, and selects targeted repair actions. It also supplies issue-related
  source, tests, and project-specific test guidance. Its full method is much
  more than a loop with raw error text.
- [AEGIS](https://arxiv.org/html/2411.18015v1) uses structured issue context
  and a finite-state workflow with execution, self-verification, external
  referee feedback, modification, and restart. Failed verifications provide
  reasons and suggestions rather than only a pass/fail label.
- [ReProAgent](https://arxiv.org/html/2607.09123v1) builds a trigger/setup/
  assertion plan and reviews the issue, candidate test, and observed failure
  together. It continues revising if a failure comes from an incidental error
  or does not match the issue.

## After the frozen pilot

The first post-pilot extension is `audit-run`, a no-API, no-Docker command
that verifies a saved artifact's digest when present and checks its final
candidate. It flags a statically visible embedded pytest file with no
collectable `test_` function, which catches the actual pytest-7168 baseline
false acceptance. It also flags changed outer assertion structure in a pair,
which catches the pytest-5221 differential control for reviewer attention.
These are conservative flags, not proof of issue alignment. Dynamic inner
source may remain unverifiable.

The separately named v2 pair and baseline commands now apply these two
objective checks before Docker execution. Their distinct v2 prompts explain
the findings to the model. Mocked runs verify that an invalid candidate is
not executed, that the finding reaches the next request, and that the result
record remains auditable. V2 now also retrieves bounded source and existing-
test snippets from exact buggy-revision Git blobs; see
`PROPOSAL_TO_PRODUCT_GAP.md`. No v2 paid call has been made. This follows the
failure-categorization and context principles of Issue2Test and AEGIS, but
does not reproduce their semantic relevance classifiers or full agents.

The remaining implementation sequence is: (1) extend the new bounded
`subprocess.run` pytest trace to other nested launch patterns; (2) classify no collection,
setup/import errors, and assertion failures separately before provisional
acceptance; (3) add an issue-alignment review or gate; (4) give the model a
concise runtime failure diagnosis and improve source-context relevance; (5) measure extra
tokens, calls, and latency. Version any live workflow changes separately,
keeping the completed matched pilot intact. Keep official fixes and golden
tests out of generation feedback, and give both arms identical new context
if making another causal comparison.
