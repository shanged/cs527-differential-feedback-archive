# JUnit result-integrity fixes

Implemented 2026-11-19 in the shared host-side execution-result parser.
These runner correctness fixes apply across profiles. They do not add
generation calls, change the paired acceptance rule or replace saved outcomes.

## Reproduced issues and fixes

| Issue reproduced before the fix | Corrected behavior |
|---|---|
| UTF-16 encoded DTD/entity declarations bypassed the raw ASCII byte check. | A custom TreeBuilder rejects document types after encoding detection, before entity use. The earlier byte guard remains a fast rejection path. |
| Negative suite counters offset positive counters elsewhere and yielded an apparent pass. | Every suite's counters must be nonnegative and match its own direct testcase/results before aggregation. |
| Nonnegative counter mismatches could offset each other; wrapper totals were ignored. | Each suite is checked independently and optional wrapper counters must equal the aggregate. |
| Unexpected roots and nested suites/testcases/result markers were silently ignored. | Only the supported pytest one-test layout is accepted. Literal escaped XML output remains ordinary text. |
| Unknown XML encodings raised LookupError outside the executor's validation handler. | Unsupported encodings produce a recorded execution error instead of aborting the workflow. |
| Counter conversion relied on interpreter-specific integer digit limits. | Counter strings are bounded to 32 characters before integer conversion, including wrapper counters. |
| V13 input archives omitted the parser and bounded-process implementation. | New v13 archives bind both hashes, so input freshness detects changes. Historical archives remain unchanged. |

The callback uses Python's documented
[custom TreeBuilder doctype hook](https://docs.python.org/3.10/library/xml.etree.elementtree.html#xml.etree.ElementTree.TreeBuilder.doctype).
This applies the standard XML API; no new research technique or dependency is
introduced.

## Verification and limits

All **522 offline tests** pass, including 12 new integrity/input-lock regressions.
Coverage includes UTF-8 and both UTF-16 byte orders, valid Unicode reports,
internal/external/plain document types, unknown encodings, oversized counters,
counter cancellation, hidden result elements and ordinary escaped XML output.
Mocked transport checks verify malformed reports become execution errors under
v1, v2, v5 and v13 evidence profiles.

Six trusted XML fixtures passed old/new profile outcome and exit-code parity
in **12 fresh pinned containers** with the hardened parser. Source-bound evidence
is in `runs/validation/v13-xml-5459f70fab28f52e/`, input SHA-256
`5459f70fab28f52e1f7158607f4cb421615efb65817dfaf1fb8ef6fa20212843`.
Cached evidence re-audits with the executor disabled. Earlier records remain
under their original implementation hashes.

All 11 saved mechanical summaries/reports and seven calibration sets replay
byte-for-byte. No paid requests, image downloads or builds were used. The journal
remains 116 calls/$0.26117725 in local debits, with no pending request.

This protects the parser's supported contract; it is not proof that a candidate
cannot tamper with in-container artifacts, nor that an assertion is issue-relevant.
Namespace variants and nested multi-suite formats are outside this one-test
pytest adapter. Broader semantic-oracle and meaningful control validation remain.
