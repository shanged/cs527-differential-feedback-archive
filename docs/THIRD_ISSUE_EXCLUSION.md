# Pytest-5413 exclusion before model testing — 2026-11-07

Pytest-5413 was shortlisted in the original pilot plan because its issue
report contrasts `str()` on a `pytest.raises` capture with `str()` on the
underlying exception. The issue's direct desired behavior appeared to be a
full multiline exception message.

The official Linux/amd64 image was pulled by immutable digest and passed the
trusted environment preflight. A human-written target asserted that the full
multiline message appears in `str(captured)`. It produced a normal assertion
failure on the buggy revision. On the pinned official fix, it still failed:
`str(captured)` became a generic `<ExceptionInfo ...>` representation. The
official patch removes `ExceptionInfo.__str__` instead of returning the full
message. The fixed runner initially had a separate import-path assumption
about historical pytest layout; that was repaired and the fixed test ran
conclusively before this exclusion decision.

The issue has **not** received a model request and has no model-generated
result. The direct issue-text oracle is not satisfied by its benchmark fix,
and an alternative target/control pair based on `repr` would test a less
obvious interpretation of the report. We therefore exclude it from the
primary matched pilot rather than select an oracle after seeing model output.
The issue was removed from `config/approved_issues.json`, and its exact image
reference was removed after confirming no containers depended on it. Docker
image storage returned from 56.77 GB to 55.11 GB at that step. The local
`scripts/verify_third_issue.py` fixture remains for reproducing the finding
if the image is deliberately restored; it is not a paid-run path.

This is a transparent feasibility exclusion, not evidence that the model or
paired feedback failed on pytest-5413.
