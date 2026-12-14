# Written proposal versus implementation (2026-11-09)

> Historical checkpoint. The current proposal/functionality review and remaining-priority table are in [IMPLEMENTATION_PROPOSAL_REVIEW_2026_11_23.md](IMPLEMENTATION_PROPOSAL_REVIEW_2026_11_23.md); latest tested fixes/results are in [V28_INI_AND_REPAIR_BUDGET.md](V28_INI_AND_REPAIR_BUDGET.md). Older results below are preserved as dated evidence.

This is a historical checkpoint. For current status, including the completed
four-issue v2 study and multi-issue batch workflow, see
`docs/FINAL_WORKFLOW_ROADMAP.md` and `docs/WORKFLOW_AUDIT.md`.

The scope reference is `../../project_proposal.txt`, the later written proposal
that explicitly compares a single-target iterative baseline with a
target/control modification. The earlier presentation outline describes a
different one-shot/three-sample comparison and is historical context, not the
current controlled study. The completed two-issue prospective pilot is v1;
new v2 changes must be evaluated separately.

| Proposal commitment | Current product | Remaining work |
|---|---|---|
| Take a GitHub issue and buggy repository revision | Approved SWT-Bench Lite metadata supplies public issue text and base commit; exact local Linux image is pinned and smoke checked. | Onboard more selected issues/images under the disk and safety limits. Arbitrary GitHub URLs are outside the current runner. |
| Collect limited source and existing-test context | **New in v2:** bounded deterministic retrieval reads up to two Python source files and one existing test from the exact base commit inside the pinned, network-isolated image. The same context is supplied to pair and baseline requests, including revisions. The fixed patch and golden-test fields are not read. | Validate relevance on a broader issue set; lexical ranking can miss important files. No paid v2 run has tested its effect. |
| Generate a target and minimally changed control | V1 generates a schema-bound pair; v2 prompts and structural preflight reject an obvious changed assertion, a statically visible inner file with zero collectable tests, and an obvious top-level always-fail oracle. | Human control-applicability and issue-alignment review remain needed. Structural equality is conservative and can reject valid pairs with an inline input change. |
| Run both on buggy revision each iteration | Implemented with independent, bounded, no-network Docker containers on the pinned image. V2 records outer pytest output and bounded return-code/output evidence for nested pytest calls made through `subprocess.run` or direct `subprocess.Popen` completion. | Cover shell-command strings and other launch APIs, plus explicit collection counts; a trace alone does not prove that a nested failure caused the outer assertion. |
| Revise from combined outcomes | V1 classifies pass/fail combinations and sends previous code plus bounded error tails. V2 adds static findings and a bounded runtime diagnosis; a target that only fails because nested pytest collected zero tests is revised instead of accepted. Up to three revisions are allowed. | Broaden diagnoses using structured collection/setup evidence; identify oracle and trigger errors without overstating what output proves. Generic pass/fail feedback does not establish issue relevance. |
| Accept only target fail/control pass; output target | Mechanical acceptance is implemented. The accepted target is frozen by source hash. Offline `review-packet` prepares arm-blinded target and separate control evidence for post-generation quality judgment. | Obtain an independent issue/test/failure and control-applicability review before labeling a pair high quality; v2 preflight alone cannot do this. |
| Evaluate frozen target on fixed revision without showing fix to LLM | `finalize-one` routes an accepted artifact to a preview or explicit isolated fixed check, and a rejected artifact to an audited result record. `fixed-one` and `record-run` remain available separately. | Review and interpret fixed-code outcomes for a larger declared sample; a timeout or test error remains inconclusive. |
| Compare matched baseline and pair | The frozen v1 two-issue pilot used the same model, approved issue/image, and limits. `collect-study` re-audits exact run/result pairs and rebuilds baseline 1/2 versus pair 2/2 fail-pass, with cost and unresolved counts. | Independent quality review, larger declared sample, and new v2 evaluation. The pytest-5221 control changed its assertion, so raw fail-pass alone overstates pair quality. |
| Report applicability, failures, tokens, runtime, cost | Source-hash-bound artifacts, result JSONL, matched summary, ledger, and progress log exist. `collect-study` now adds a separate attempt-category file; `audit-run` flags structural quality risks. Applicability and quality-adjusted outcomes use source-bound human review. | Complete independent quality judgments and analyze categories on a larger live v2 sample. |

The next technical priority is broader nested-command coverage and a
versioned relevance check. Prior work such as
[Issue2Test](https://arxiv.org/html/2503.16320v4) classifies failure types
and issue relevance; [AEGIS](https://arxiv.org/html/2411.18015v1) motivates
concise issue-related code context. V2's source retrieval and structural
preflight are smaller, cheaper components inspired by those designs, not
replications of their complete agents or proof of improved performance.
