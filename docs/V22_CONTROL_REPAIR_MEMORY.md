# V22: retain repair evidence and diagnose rejected control representations

Declared 2026-11-23 before paid v22 calls. V21's four failed pairs expose two
repair problems: three unsupported raise-to-return edits repeat, and a failed
bytes/string control loses detailed execution context after static rejection.
Inspection confirms that v16-v21 use basic v13 revision memory, while the richer
v14-v15 execution-witness/structural-repeat implementation is not selected.
V16 deliberately inherited the v13 revision branch; this is a capability absent
from the latest branch, not evidence of an accidental historical selector bug.
Bringing it forward is a new experiment and does not establish that the v14
method previously improved performance.

V22 restores that retained memory and adds bounded AST edit diagnostics,
including literal embedded child programs. Guidance distinguishes a shared-body
change from multiple literal changes and proposes a coherent single trigger
binding only when justified by public/buggy-source evidence. It does not rewrite
code, add a validator exemption, invert assertions, infer control impossibility
or accept a target-only checkpoint. Direct nested exception lines are historical
cues, not automatic classification of an incidental failure. Latest target
review metadata stays bound to its original source and execution; final
acceptance still requires fresh execution and review.

[AssertFlip](https://arxiv.org/html/2507.17542v2) uses prior plans/tests/errors to
replan unsuccessful refinement. V22 adapts the evidence-retention/reconsideration
idea within this project's same-oracle target/control workflow. It does not
adopt AssertFlip's pass-first/assertion-inversion strategy. Existing v14 code is
reused instead of creating another parallel history implementation.

Baseline receives the same retained target history without pair-only fields.
All generation/revision/reviewer prompt bytes, exact-edit schema, v20 validator,
v19 checkpoint schedule, v21 retrieval, fixed-source guard, model/low reasoning
and four-call budgets remain unchanged. V21 retrieval stays experimental and is
held constant to isolate repair memory. Older artifacts reconstruct their
original requests; no historical byte is overwritten.

Run all eight installed approved cases in numeric order: 5221, 5227, 5495, 5692,
7168, 7373, 7432, 8365, alternating arm order. Retain every first arm. These are
development-exposed cases, not held-out tests or independent replications.
Primary metric: confirmed fail-pass/all eight, with inconclusive fixed checks
and accepted fixed failures separate. Also report static rejection, executed
contrasts, checkpoint/review outcomes, unchanged-context checks and costs. No
quality, control-applicability or calibration labels are auto-filled.

Maximum 64 calls/$0.80, starting from 321 calls/$0.64629795 local debits and no
pending request. Combined worst case 385 calls/$1.44629795 fits the unchanged
400-call/$1.50 guards and authorized $5 development allowance. Separate $5 final
evaluation funds remain untouched. No image pull/build. Complete tests, archived
study replay, frozen inputs and no-cost preflight before paid requests; keep
ledger audits sequential with live generation.

## Interrupted run: do not count as a completed comparison

V22 saved fourteen first arms, finalized thirteen, then stopped during paired
7432 finalization. A sequence-length diagnostic used repr(list_of_AST_nodes),
which embeds process-specific memory addresses. The saved request therefore
cannot reproduce exactly in another process. The auditor correctly refused
finalization; no fixed check was run for that target. Both 8365 arms never
started. No paid v22 request was sent after correcting the implementation.

Preserved: original input bundle, all fourteen source artifacts, 38 paid
request/response pairs and original module bytes in
runs/validation/v22-control-repair-memory-original.py. The interruption audit
binds all source/archive hashes and verifies every settlement. Thirteen arms
still fully replay; the fourteenth remains explicitly unauditable under exact
request reconstruction. This incomplete study is excluded from completed-study
counts, rather than repaired by suppressing audit differences or pooling profiles.

The broken-repr case did demonstrate a bounded recovery before interruption:
first rejected raise-to-return edit, then a shared body controlled by one Boolean
literal, strict target-fail/control-pass, fresh aligned review and conclusive
fixed pass. This is a case observation, not an eight-issue result. The bytes pair
was a false acceptance: a direct private-helper oracle still failed on fixed
source. Neither observation is hidden or resampled within v22.

Usage: **38 calls/$0.06509480**, cumulative **359/$0.71139275**, no pending
request. V23 declares the deterministic serialization correction and another
complete eight-issue run under a new freeze; no original v22 bytes are replaced.
