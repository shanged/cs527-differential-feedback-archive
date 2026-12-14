# V7 bounded source retrieval and workflow hardening

Implementation update: 2026-11-17, America/Indianapolis.

This update addresses proposal requirements for relevant buggy source and
existing-test context, matched comparison resources, and auditable execution.
There is no declared or live v7 study in this workspace yet. These changes
apply prospectively to v7; v2-v6 retain the exact historical retrieval script.
Any future v7 study must freeze the current implementation before generation.

## Defect and resulting behavior

The historical ranker gives a content match two points only when a filename
already has a positive score. A relevant function in a generically named
`helper.py` can therefore never be selected. Its query terms also come only
from the first 2,000 issue characters. The regression fixture demonstrates
empty historical context versus retrieval of the relevant buggy blob.

V7 searches the bounded Python corpus from the exact approved buggy Git
commit. It uses the whole public report, up to 24 lexical terms, eight explicit
inline identifier hints, eight existing path hints and four CLI options.
Snake-case/camel-case identifiers are split while preserving whole names.
BM25 scoring uses k1=1.2, b=0.75 and positive log1p IDF. Explicit identifiers
receive four times the lexical weight; matching function/class definitions
receive six additional points. Path hints add 40, path-token matches add twice
their IDF weight, and literal CLI-option matches add eight points. These are
declared heuristic choices, not learned coefficients or quality guarantees.

Both arms receive the same deterministic selection: at most two implementation
files and one existing test. Ties use path order. Snippets anchor on a matching
line, retain bounded preceding context, and keep original line numbers and
blob SHA-256 hashes. Each snippet is at most 25 lines and 1,800 UTF-8 bytes;
an oversized anchor line is explicitly marked as truncated. Leading filler
cannot consume the snippet budget before its matching anchor.

## Bounds and provenance

- Read only regular Python Git blobs at the approved full buggy commit.
  Never use HEAD, the dirty working tree, a fixed patch, gold tests or model
  suggestions as retrieval inputs. Do not import or execute repository code.
- Admit at most 5,000 safe Python paths; omit files exceeding 150,000 bytes.
  Reject a remaining corpus larger than 12,000,000 bytes before content reads.
- Retrieve contents in one bounded Git cat-file batch. Check every object ID,
  blob type, length, delimiter and the absence of trailing data.
- Preserve the pinned Docker transport: no network, host mounts or image pulls,
  read-only filesystem, disposable tmpfs, and existing time/memory/output caps.
- Validate exact context/file field allowlists, unique relative paths, commit
  binding, blob-hash syntax and byte limits before generation and during audit.
  This validates the saved contract; independent offline audit cannot recreate
  repository blobs without the image. Hashes are provenance bindings, not proof
  that a lexical match is semantically useful.
- Freeze `source_ranking.py` along with the other v7 implementation hashes.
  CLI previews and live calls dispatch to the same v7 retrieval path.

## Related work and scope

[Issue2Test section 2.3](https://arxiv.org/html/2503.16320v4) motivates gathering
relevant context before test generation. The scoring builds on established
[Okapi BM25 retrieval](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/okapi_trec3.pdf),
with project-specific identifier/path heuristics. This is a limited local
adaptation, not Issue2Test's full comprehension agent or a novel retrieval
algorithm. No extra model calls, agents or embeddings were added. The research
intervention remains differential target/control execution feedback under
matched resources.

## Additional workflow fixes

The v7 auditor now enforces the scheduler's reserved review-call slot before
every generation, including statically rejected candidates. It rejects empty
or oversized unused revision prompts. Runtime pair observations reject boolean
iteration numbers. A skipped target stops both arms as uninterpretable evidence,
instead of allowing baseline-only revision spending. These rules apply to v7;
historical decisions and saved study outputs are preserved.

## Verification and remaining work

On 2026-11-17, 368 offline tests passed, including 20 added regression cases.
The exact-Git fixture verifies that later HEAD/dirty changes cannot leak into
context, and that symlink blobs and oversized files are excluded. It also
reproduces the historical content-only selection defect. Other cases cover
late identifiers, prose noise, deterministic ordering, line/UTF-8 bounds,
allowlists, both CLI dispatches, and workflow/auditor parity.

The trusted `python scripts/smoke_v7_review.py --run` rehearsal retrieved
`src/_pytest/_io/saferepr.py`, `src/_pytest/assertion/rewrite.py`, and
`testing/io/test_saferepr.py` from the pinned pytest-7432 buggy commit. Its
scripted aligned/unclear reviewer cases both passed audit. This used no API
calls or image downloads. The synthetic query and scripted responses are
harness checks, not benchmark reproduction outcomes or reviewer-quality data.
Frozen v1-v4 summaries and mechanical reports reproduce unchanged.

Retrieval relevance and any fail-pass benefit still require a prospectively
declared evaluation. Independent target alignment, control minimality and
applicability, issue-level viability judgments, reviewer accuracy analysis,
and final paper/presentation remain substantive project work. This update
does not establish semantic control correctness or a general improvement claim.
