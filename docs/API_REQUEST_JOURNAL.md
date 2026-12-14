# Durable API request diagnostics

The interrupted v15 test exposed a data-preservation gap. A later request error
could terminate an arm before its earlier paid generations and responses were
saved. Ledger settlement preserved usage metadata, but not the response bodies.

Future paid CLI paths enable per-request archives under
`runs/generation/request_records/`. Each request UUID has separate exclusive
request, response and, when applicable, failure JSON records. Request payloads
are written and fsynced before transmission. Returned responses are written and
fsynced before usage settlement. A later failure leaves earlier records intact.
Files are never overwritten; truncated interrupted writes remain first evidence
rather than being silently replaced. Directory/ancestor link checks and bounded
serialization protect the archive path. The configured API key is redacted from
nested archived values; no environment file or credentials are copied.

HTTP errors now carry bounded status/code/parameter and sanitized provider-detail
metadata. Console errors retain their short form. Unknown exception messages are
not archived because they may contain sensitive data. There are no automatic
transport retries, automatic request replays or billing assumptions. Unknown
usage and rejected/failed requests still remain pending under the existing guard.
An archive is diagnostic evidence, not a completed study arm or permission to
resume generation. Existing batch checks still block unattributed requests.

Six regressions cover an earlier response surviving a later schema rejection,
response preservation before settlement, unknown-usage retention, secret
redaction, immutable paths, hidden arbitrary exception messages, provider-detail
handling and prevention of network access after a failed request archive write.
The simulated missing-arm batch test now uses a temporary ledger instead of the
real project journal, so real pending requests cannot contaminate that test.

This is a shared transport robustness fix, independent of whether the v15 enum
experiment is ultimately usable. Future input bundles bind api_journal.py.
Old frozen bundles and completed reports are preserved. Actual paid validation
of the new archive path has not been performed because the v15 request remains
pending; no additional paid call was needed for its offline tests.

## 2026-11-22 update: usage check and subsequent validation

The user independently checked provider usage and reported $0.25 total. The
old uncertain request was conservatively reconciled with its full $0.010462
reservation as a manual budget debit; its individual provider charge remains
unknown. No prior debit was reduced and no zero-charge assumption was made.
The earlier pending/stopped statements above describe the historical state.
V15 remains an interrupted, incomplete experiment; no arm was resampled.

The separate frozen v16 eight-issue cohort completed 16 first-run arms and 45
paid calls. All 45 request/response journals replay against saved event payloads
and response IDs, and all 11 reviews replay against original evidence. See
`V16_BROADER_DEVELOPMENT.md` and the immutable
`runs/comparison/v16_broader_development/api-journal-audit.json`.
Current ledger: 188 requests/$0.41249785 local debits, no pending request;
cumulative guards 240 calls/$1.50, within the authorized $5 development budget.
The separate final-evaluation allowance is untouched. This live validation
supersedes the earlier statement that journaling had only offline validation.
