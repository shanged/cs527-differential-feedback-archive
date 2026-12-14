# Five fresh pytest development cases

Selected five previously unused cases before generation or observing outcomes:

| Benchmark instance | Public issue | Behavior |
| --- | --- | --- |
| pytest-dev__pytest-5262 | [5257](https://github.com/pytest-dev/pytest/issues/5257) | EncodedFile advertises binary mode for a text stream |
| pytest-dev__pytest-5631 | [5606](https://github.com/pytest-dev/pytest/issues/5606) | Collection raises ValueError when a mock replacement is an array |
| pytest-dev__pytest-5787 | [5786](https://github.com/pytest-dev/pytest/issues/5786) | Serialized reports lose chained exceptions |
| pytest-dev__pytest-6197 | [6194](https://github.com/pytest-dev/pytest/issues/6194) | An unrelated `__init__.py` disrupts collection |
| pytest-dev__pytest-6202 | [6189](https://github.com/pytest-dev/pytest/issues/6189) | Parameterized report headlines contain an extra dot |

These come from [SWT-Bench Verified](https://huggingface.co/datasets/eth-sri/SWT-bench_Verified_bm25_27k_zsb),
revision `3e3f8718251e6bd94dfc1528a8a60e1fab62812d`, outside the local Lite pool.
Numeric ordering and public runner feasibility determined selection; no model
outcome determined inclusion. Cases 5809 (external pastebin reproducer) and 5840
(Windows filesystem behavior) were excluded before selecting the fifth case.
This is a development cohort, not a final held-out evaluation or a random sample
of all benchmark repositories. It does not change the previous eight-case score.

## Source and environment checks

All five immutable Docker image IDs are bound to the exact benchmark base commit.
Each passed a trivial test on buggy code and on its official fixed code before
registration. The registry now contains thirteen approved issues. Public issue
links were checked against their fixing PRs; the official 5631 title retains its
trailing whitespace even though the current GitHub title differs in whitespace.

The [official SWT conversion](https://github.com/logic-star-ai/swt-bench/blob/master/dataset/swt_bench.py)
swaps production and reference-test patch fields. Its exported production patches
also truncate final source/context lines. All five fixes were rejected by Git in
preflight, before any paid request. We retrieved byte-exact production fixes from
the original [SWE-bench Verified](https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified)
records, verified matching public fields and that the SWT unified hunks are exact
prefixes after removing diff/index headers, and bound the original patch hashes.
No missing source line was guessed. The original retrieved snapshot is retained
in the ignored cache, while runtime metadata exports no gold reference tests or
retrieved benchmark prompts. The smoke test verifies patch/import operability,
not the correctness of future generated tests.

The supplemental metadata catalog rejects path traversal, linked/oversized files,
duplicate IDs, hash mismatch and shadowing of existing Lite instances. Public
generation context still projects only ID, repository, base commit and issue text.
The existing Lite file remains unchanged. Six additional tests cover this adapter;
the complete offline suite passes **709 tests**.

## Prospective comparison

`config/studies/fresh_five_v36.plan.json` freezes the current V36 implementation,
prompts, schemas, public issue snapshots and image bindings. The corresponding
protocol additionally binds selection, metadata, preflight evidence and each
stored buggy-source context. Both arms receive the same context per issue.

- One fresh baseline and one fresh paired run per issue; no historical response reuse.
- Numeric issue order, alternating which arm runs first.
- Same model/settings and expanded tier: eight total calls, 120,000 cumulative
  input tokens, 32,000 cumulative output tokens and $0.10 per arm. Reviews share
  this budget. Per-call limits remain 60,000 input, 4,000 output and $0.025.
- At most seven generation revisions. No result-based retries or replacements.
- Maximum new reservation: 80 calls/$1.00 within the existing $5 development
  allowance. Separate final-evaluation funds are untouched.
- All ten generation trajectories finish before fixed checks. Only authenticated,
  strictly accepted targets receive the guarded official-fix check. Fixed outcomes
  never feed back into generation or candidate selection.
- Raw request/response receipts are retained and replayed independently. Mechanical
  acceptance/fixed passing does not constitute independent semantic quality review.

Results and audit evidence are stored in `runs/validation/fresh-five-v36/`.

## Results

| Case | Baseline calls | Baseline outcome | Paired calls | Paired outcome |
| --- | ---: | --- | ---: | --- |
| 5262: stream mode | 3 | Accepted; official fixed code passes | 7 | No acceptance; target repeatedly passes while control fails |
| 5631: mock array | 2 | Accepted; official fixed code passes | 7 | No acceptance; both fail initially, then inverted wrapper expectations and invalid oracle edits |
| 5787: exception chains | 6 | Accepted; first fixed check times out; exact recovery check passes | 7 | No acceptance; unavailable xdist repeatedly requested, reviews correctly reject setup failures |
| 6197: unrelated init file | 2 | Accepted; official fixed code passes | 7 | No acceptance; all seven proposals have unresolved control bindings |
| 6202: parameter headline | 3 | No acceptance; two reviews contain invalid evidence references | 7 | No acceptance; repeated malformed/unresolved binding repairs |

Baseline accepts **4/5**. The first fixed phase records **3 passed, 1 timed out**
among those four. During a tool-runtime interruption, the exception-case fixed
check records an anomalous 43,515.781 seconds elapsed and a container deadline.
Docker subsequently responds normally. A separate recovery record executes the
identical frozen source, image, base commit and patch; it passes in 3.609 seconds.
The original timeout remains immutable and is not overwritten or counted as a
first-execution pass. Thus four baseline cases have observed guarded fixed passes
when this explicitly identified recovery check is included. The interruption is
consistent with infrastructure suspension; its precise cause is not established.

Paired accepts **0/5**. One exception-chain proposal has a mechanical fail/pass
contrast, but the target fails because `-n` is unrecognized, so it receives no
success credit. This gate is doing useful work. Other target-only reviews do not
establish a passing paired control. All five terminal paired statuses are
`alignment_review_budget_exhausted`; each uses seven calls under the eight-call
tier. The status reflects the workflow's conservative review reservation rather
than spending the full dollar allowance. None approaches the $0.10 arm cost cap.
More dollars alone would not repair these observed oracle/selector/setup errors.

Total new usage: **51 calls/$0.11786125** local estimate. Baseline uses 16 calls/
$0.02585180; paired uses 35/$0.09200945. Cumulative ledger: **713 calls/
$1.46094810**, no pending request, within the explicit 1,000-call/$5 development
guards. Final-evaluation funds remain untouched.

Independent replay authenticates all **51 raw responses**, settlements, request
payloads and recomputed static/review analyses. Both arms' stored source contexts
match the frozen protocol. All **27 historical primary reports/23 calibration
sets** reconstruct unchanged. Python 3.10 syntax passes for 218 source, script,
test and new experiment files. No semantic quality labels were supplied or inferred
from mechanical success; this is one stochastic trajectory per arm on five cases.

## Priorities exposed by the new data

1. **Repair nested wrapper oracles without inverting the experiment.** In 5262,
   the driver repeatedly asserts child exit code 1 when its scenario should pass
   under the public intended behavior. This makes the buggy target pass and the
   control fail. In 5631, revisions progress to trigger-dependent expected status
   and assertions; the existing oracle gate correctly rejects those edits. Shared
   assertions alone do not guarantee a useful causal test. Any future guard must
   preserve legitimate intentionally failing inner tests such as diagnostic tests.
2. **Expose valid selector locations and stop repeating unsupported constructions.**
   All seven 6197 generations fail binding resolution. Six headline revisions
   similarly fail static construction. Feedback should tie a selector to an actual
   supported assignment in the current returned code, and recognize repeated
   structural errors. It must not silently widen the control intervention or accept
   unchanged members simply to improve the success count.
3. **Provide bounded environment capabilities and feasible revision alternatives.**
   The exception paired run loops on absent xdist despite concrete argument-error
   evidence. A future capability summary could identify missing plugins and direct
   an in-scope test toward supported serialization APIs, as its baseline eventually
   does. Installing an unpinned dependency midway through this cohort would change
   the experiment, so no such mutation was made.
4. **Repair evidence-reference failures without weakening grounded review.** The
   headline baseline receives two aligned verdicts with invalid/missing test/failure
   references and correctly stops. The schema/repair interface should make valid
   references easier to return; accepting unsupported citations would hide the issue.
5. **Improve source retrieval relevance.** For 6197 the three shared files are
   cacheprovider, setup.py and an unrelated warning example, rather than the relevant
   collector. This is a measured relevance defect, but the baseline succeeds despite
   it, so it is not proven to cause the paired failure. Keep both arms matched in any
   future retrieval experiment.

The frozen implementation was not changed during these runs. These findings add
new evidence for specific fixes; they do not demonstrate an improvement in paired
performance or justify pooling this development cohort into the historical score.
