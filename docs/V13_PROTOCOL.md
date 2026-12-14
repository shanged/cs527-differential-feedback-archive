# V13: bounded runtime XML observations

Prospective revision feedback and prompt improvements are documented in
[revision polish](REVISION_POLISH.md). The current suite passes 532 tests.
The subsequent [v13 development test](V13_DEVELOPMENT_RESULTS.md) binds these
changes: baseline 2/2 versus paired 1/2 on two issues, including a new pytest
issue. Independent quality review and broader evaluation remain pending.

Subsequent shared-parser hardening is documented in
[JUnit result integrity](JUNIT_RESULT_INTEGRITY.md): 522 passing tests,
encoding-aware DTD rejection, per-suite counter validation and new input-lock
coverage. The original validation record below remains historical; the hardened
parser has separate source-bound container evidence.

Implemented and validated on 2026-11-19. V13 addresses a concrete oracle
prerequisite gap: a reproduction can read attributes from the JUnit
`testsuites` wrapper even though those attributes belong to its `testsuite`
child. V12 supplied advisory source cues; v13 also supplies observations from
the buggy execution. It inherits v12's bounded review-contract repair, v11's
configuration contrasts and the existing four-call budget for each arm.

## Execution and feedback

The trusted pytest plugin observes direct candidate calls to
`xml.etree.ElementTree.ElementTree.getroot()`. At return, it records the
candidate source line, root tag, attribute **names**, and immediate child tags.
It preserves the original returned object and propagates original getroot
exceptions. Instrumentation captures ordinary Element instances with ordinary
dict attribute mappings and string names; unsupported custom objects are
inconclusive. It avoids invoking their callbacks. Large names are sliced before
encoding, rather than scanned or encoded in full.

Capture is limited to four events, six attribute names and four child tags per
event, and 80 UTF-8 bytes per name. Truncation is explicit. Each event is at most
1,200 compact JSON bytes, validated observations at most 5,000 bytes, and the
container metadata file at most 6,000 bytes. Attribute values, full XML trees
and XML file paths are not collected by this observer. Ordinary test output
continues to have its existing bounds and may independently contain values.

Both members' observations are available for generation repair. Alignment
review receives only the target's observations, separately from its failure
text. Source lines must fall within the actual target. Metadata cannot satisfy
the failure-quotation check and is stripped before mechanical classification.
Independent target packets remain blinded to control evidence; the control
stage includes its own observations. Saved replay, CLI, batch, input archives,
collection, reports, export and calibration support the opt-in v13 profile.

The legacy bootstrap literal is preserved. A count-checked, compiled derivation
creates the v13 bootstrap. Legacy profiles retain their existing evidence
format and execution path. The fixed executor supports an explicit v13 option
for instrumentation checks; normal accepted-target fixed evaluation retains
its default path. Fixed-revision information never becomes generation feedback.
Oversized v13 transport payloads yield a recorded execution error before Docker
starts, rather than losing an already accounted generation to an exception.

## Verification

- All **510 offline tests** pass, including 21 new v13 regressions for bounded
  capture, object identity, exceptions, unsupported callbacks, large names,
  class-alias restoration, feedback and quotation separation, source binding,
  review/repair replay, CLI/batch integration, payload limits and cache tampering.
- Six trusted fixtures ran under legacy v5 and v13 in **12 fresh containers**
  using the existing pinned pytest-5692 image. All old/new outcomes and exit
  codes matched. Cases cover wrapper and direct-suite success, wrong-root
  attribute failure, malformed XML, no XML and an actual nested pytest report.
- The nested pytest report observed `testsuites`, no root attributes and an
  immediate `testsuite` child. Reading the wrapper's `hostname` failed in both
  profiles. This verifies the evidence for the known assumption error.
- Final inputs SHA-256:
  `16dffa443b498275ffec90d9eeffa26cdd18ab078f3900b882add60542ad2e84`.
  Source-bound records, input hashes and record hashes are saved in
  `runs/validation/v13-xml-16dffa443b498275/`. The earlier validation remains
  under its own implementation hash. An audited cache replay passed with the
  container executor disabled, proving zero additional container executions.
- All **11** archived mechanical summaries/reports and **seven** calibration
  sets reproduce byte-for-byte. Source and scripts pass Python 3.10 grammar
  checks. No benchmark result or independent judgment was replaced.
- No paid API calls, image downloads or builds were needed. The journal remains
  116 calls/$0.26117725 in local budget debits, with no pending request. The
  existing 120-call/$1 guard and separate final-evaluation allowance are unchanged.

Run `python scripts/smoke_xml_oracles.py` for a no-cost preview. Add `--execute`
to validate or audit cached evidence; uncached cases require local Docker access.
These are trusted executor fixtures, not generated-test effectiveness results.

## Remaining gaps and interpretation

An observation is a snapshot when getroot returns. Later mutations and the
intervening code must still be inspected. Missing, unsupported or truncated
observations do not establish absence of XML use or attributes. This does not
cover arbitrary XML libraries, direct `fromstring()`/`find()` operations, or
getroot calls inside another process. A candidate can also alter its runtime;
the observations are context from an untrusted execution, not attestation.
Instrumentation is not claimed to be transparent to arbitrary introspection.

There is no automatic semantic oracle verdict. Initial fixture validation was
followed by the separately declared v13 development study linked above; neither
the fixture checks nor that small adaptive cohort establish general effectiveness.
Broader execution-backed oracle prerequisites,
meaningful controls and issue-level viability, reviewer disagreement analysis,
bounded variable-argv support, independent quality judgments and prospective
final evaluation remain. These changes stay within the proposal's core
generation, differential feedback and separate fixed-evaluation workflow.
