# Second model-generated fail-pass run — 2026-10-24

Issue: `pytest-dev__pytest-7373` (SWT-Bench Lite, `pytest-dev/pytest`).
This is the second distinct benchmark issue demonstrated end to end, not a
representative success-rate estimate or a matched-baseline comparison.

## Provenance and cost

- The user explicitly ran `run-one` with a privately entered API key and the
  required send/execution/provider-limit flags. The no-cost preview ran first.
- Model: GPT-5.6 Luna. Two calls: initial pair plus one revision. Usage:
  2,653 input and 2,055 output tokens. Local estimated cost: `$0.00312925`;
  provider billing is authoritative. The later fixed-code check sent no API
  requests and did not require a key.
- Generation artifact:
  `runs/generation/pytest-dev__pytest-7373-run-20261024T081021Z-78bc56b9.json`.
  Its SHA-256 is
  `d34654d3cc56d416995cef52e53c1e14ce1cd973bafdc5cf08a1c813e06c05da`.
  Keep its adjacent `.sha256` sidecar unchanged.
- Fixed result:
  `runs/results/pytest-dev__pytest-7373-fixed-20261024T081116Z-5ef4c2ca.jsonl`.

## Observed behavior

The first model pair was statically valid, but both members failed on the
buggy revision, so the controller requested a revision. The revised pair was
also statically valid. Both tests write two pytest modules with the same
`skipif` string and different module-level `skip` values; the control changes
the second condition string by one trailing space. On the buggy revision:

| Member | Outcome | Evidence |
| --- | --- | --- |
| Target | Failed, exit 1 | Inner pytest reported `2 skipped` rather than the expected `1 failed, 1 skipped`. |
| Control | Passed, exit 0 | The altered string avoids the cache collision while keeping the expected oracle. |

The fixed stage re-audited the accepted run and ran **only the frozen target**
against the SHA-pinned benchmark patch, applied in disposable container
storage. It passed, exit 0, with conclusive fixed verification and
`fail_pass_success=true`. The patch SHA-256 was
`1bba788edb0fbb9bdc5dbfe0b0bc0010211897a71d4a495b357ce73f4fef67ab`.
The target source SHA-256 was
`227f860f3bc76b0747c3e236d64e558dbdb74e072fc48791ff3c9c2be825659f`.

## Interpretation and remaining work

This is evidence that the midterm pipeline can generate a pair from a second
real issue, use execution feedback to revise it once, distinguish target and
control on buggy code, and check the frozen target on fixed code. It does not
establish broad robustness, semantic minimality of the control, improvement
over a single-test baseline, or a statistical success rate. The trailing-space
control is a narrow, plausible trigger change, but it should be explicitly
reviewed for the final study protocol. The final version still needs a matched
baseline, declared sampling/issue-selection policy, more issues, manual
applicability auditing, and aggregate analysis.
