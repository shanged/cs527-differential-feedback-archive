# V21: repository-grounded source and test examples

Declared 2026-11-23 before paid v21 calls. V21 retains v20's argv support,
checkpoint scheduling, exact-edit generation, fixed-source guard and identical
generation/revision/reviewer prompt bytes and model/budget settings. Its method
change is the retrieval of bounded source/test context, shared by both arms.

Inspired by [iCoRe](https://arxiv.org/html/2604.19224v1), production and test context
have different roles. Production file ranking stays lexical; the retriever
selects a relevant function and supplies its complete decorated body when it
fits. Test selection combines issue terms with calls to relevant production
functions, with a small preference for parameterized examples. Local fixtures
requested by the selected test and relevant imports are included when they fit.
This is a small deterministic adaptation, not iCoRe's iterative sketch generation,
LLM reranking or full call-graph pipeline.

The existing limits remain: at most two production files and one test file,
1,800 UTF-8 bytes per snippet, original line numbers and exact blob hashes.
Oversized or unparseable functions fall back to the old bounded lexical window;
partial windows are not represented as complete functions. Parsing is bounded
to 30,000 AST nodes per file and 256 top-level/class methods. The corpus is still
read only from exact buggy Git blobs, with no source execution, HEAD/worktree
content, gold test/patch, fixed source or extra model call. Selected examples
are evidence for possible control construction, not proof they are passing or
applicable to the reported issue.

Run all eight installed approved pytest cases in numeric order: 5221, 5227, 5495,
5692, 7168, 7373, 7432, 8365. Alternate baseline/pair order and retain all sixteen
first-run arms. These cases are development-exposed, not held-out. Baseline and
pair receive exactly matching context; current corrected fixed evaluation applies
to both. Primary measure is fail-pass over all eight; report inconclusive fixed
checks separately. Also report rejection/execution coverage, review/checkpoint
outcomes, false acceptance, retrieval changes, calls/tokens/cost and model/test
runtime. Independent quality/control/viability/calibration worksheets stay blank.
Do not pool prior adaptive cohorts or infer causal superiority from one run.

V21 maximum: 64 calls/$0.80. Combined with the focused v20 probe, maximum 72 calls/
$0.90 is covered by unchanged $1.50 and extended 400-call cumulative guards from
the starting 270 calls/$0.558118. Both remain under the authorized $5 development
budget; separate final-evaluation funds are unused. No image pulls/builds.

Official model pricing was rechecked on 2026-11-23:
[GPT-5.6 Luna](https://developers.openai.com/api/docs/models/gpt-5.6-luna) lists
$0.20/M input, $1.20/M output and a 1.25x cache-write input rate. Existing local
conservative $0.25/$1.20 accounting is retained. Model and low reasoning setting
are unchanged to isolate these method changes.

## Observed results

All sixteen first-run arms completed. Baseline achieved **6/8** confirmed
fail-pass; pair **4/8**. Baseline had one accepted target fail its conclusive
fixed check; pair had none. Neither arm had an inconclusive fixed check.

| Issue | Baseline | Pair | Observed paired limitation |
|---|---|---|---|
| 5221 | Not accepted | Not accepted | Both controls fail; two target reviews remain unclear because the expected scope-rendering format is unsupported. |
| 5227 | Fail-pass | Fail-pass | Early misaligned review followed by successful target/control repair and fresh aligned review. |
| 5495 | Accepted, fixed failed | Not accepted | Initial bytes-to-string edit produces a control TypeError; revision changes multiple trigger literals and is rejected. |
| 5692 | Fail-pass | Not accepted | Two both-fail pairs; early review changes from misaligned to aligned, but no passing control. |
| 7168 | Fail-pass | Not accepted | Three structurally unsupported raise-to-return changes; no candidate executes. |
| 7373 | Fail-pass | Fail-pass | One generation plus review. |
| 7432 | Fail-pass | Fail-pass | One generation plus review. |
| 8365 | Fail-pass | Fail-pass | Child copies the environment, preserving fixed-source binding; username trigger remains a single literal edit. |

These are the same four issues accepted by the v19 pair. V19 had only three
confirmed fixed passes because its 8365 fixed check was inconclusive under the
source-binding audit; v21 confirms all four. Consequently **4/8 versus 3/8 plus
one inconclusive is not evidence of a new accepted-issue gain**. New targets,
stochastic calls, development exposure and the corrected evaluation also prevent
a causal retrieval-effect conclusion. Pairing remains behind the fresh baseline.

Of fourteen paired generations, four are rejected statically and ten execute:
six both fail, four have target fail/control pass. Six early checkpoints on
four issues yield two aligned, two misaligned and two unclear reviews. Only
logging subsequently reaches strict acceptance. All eighteen reviews have valid
contracts. Independent quality/control applicability remains unjudged; the
logging pair's dynamically constructed child source retains an advisory audit
flag. An advisory inner-fail/inner-pass cue on 8365 is not itself a vacuous
message oracle: its outer oracle directly requires child return code zero.

The retriever changes snippets on all eight issues and test paths on three,
while retaining identical production file paths. Both arms receive exactly
matching context. Posthoc fix-path coverage remains 7/8; old-side hunk overlap
falls from v19's 3/10 to 2/10. Gold content enters only this post-run diagnostic.
Overlap is not semantic relevance, but the result warns that selecting a complete
short function can discard useful surrounding context. V21 remains experimental;
it is not established as a better retriever or a new recommended default.

Usage: **43 calls/$0.07439790**, comprising 25 generations and 18 reviews.
Both new studies together: **51 calls/$0.08817995**. Ledger: **321 calls/
$0.64629795**, no pending request, guards **400 calls/$1.50**. Final-evaluation
funds remain untouched. All 43 raw request/response analyses replay exactly.
All 613 offline tests pass; 19 completed studies and 15 calibration sets replay
unchanged after completion. The 22 new calibration packets remain blank.

Reports and audits are under runs/comparison/v21_grounded_context. V20's
one-time response recovery and missing first-call latency are documented in
V20_BOUND_ARGV.md; v21 required no recovery or resampling.

## Remaining priorities from observed failures

1. Stop repeating structurally unsupported control edits: preserve the shared
   operation and encode one supported trigger binding, or change the hypothesis
   when the bounded contrast validator cannot support it. Do not broadly exempt
   raise-to-return bodies or multiple semantic input edits.
2. Make control repair use the first actual failed prerequisite: 5495 changed
   a string comparison but retained bytes construction, causing TypeError.
   Preserve a validated target while reconstructing a coherent control.
3. Preserve relevant lexical context when adding complete functions, and improve
   retrieval of the observable operation rather than favoring short helpers.
   Evaluate against buggy-only relevance fixtures; never tune using gold hunks
   as generation input.
4. Add explicit predeclared replicate identity, then compare matched budgets/
   reasoning settings. A four-call budget often leaves only two generations
   after checkpoint reviews, and reserve checks can stop before a fourth call.
   More prompt text alone has not established an improvement.
5. Obtain independent control-applicability and quality judgments. JUnit's
   repeated both-fail result does not prove that a valid control is impossible.
