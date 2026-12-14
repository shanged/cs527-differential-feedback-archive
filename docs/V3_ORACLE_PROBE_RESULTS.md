# V3 oracle regression probe

The one-issue v3 method-development probe on pytest-5221 completed on
2026-11-12 Chicago time (2026-11-13 UTC). The prospective plan is
`config/studies/v3_oracle_probe.plan.json`; the frozen manifest is
`config/studies/v3_oracle_probe.json`. The source-bound mechanical summary is
`runs/comparison/v3_oracle_probe/summary.json`. This was a previously studied
issue, not an unseen evaluation.

| Arm | Model calls | Buggy revision | Fixed revision | Local cost estimate |
|---|---:|---|---|---:|
| Baseline | 1 | fail | pass | $0.00111825 |
| Differential | 2 | fail, control pass | pass | $0.00511150 |

The three calls used 7,495 input and 3,630 output tokens, with a combined
local usage estimate of **$0.00622975**. Provider billing is authoritative.
The differential first attempt was rejected after execution; the second was
accepted. Both final targets passed the fixed-code check.

The accepted differential pair has a **changed oracle**. The target creates
`@pytest.fixture(scope='session')` and expects
`scoped_fixture [session scope]` in `pytest --fixtures` output. The control
creates `scope='function'` and checks only for `scoped_fixture`, dropping the
scope requirement. Thus control pass does not show that the same expected
behavior survives a trigger change. The mechanical fail/pass result is
preserved, but this pair cannot count as an applicable control based on the
present evidence. The independent quality review is still pending.

V3's preflight blocked one earlier source-dependent oracle pattern. It did
not catch this pair because the expected text was assigned to a local variable
before an otherwise identical assertion. The post-run offline audit now flags
that pattern as `oracle_expected_literal_changed`, and
`runs/comparison/v3_oracle_probe/control_audit.json` records one flagged pair.
This finding is advisory; it does not retroactively change the v3 generation
decision or the frozen mechanical summary. The new check has focused positive
and negative tests. Its coverage and false-positive rate are unknown.

Blinded target and control packets and a blank response sheet are available
through `docs/v3_oracle_probe_review_template.md`. A later human review can
be recorded without rewriting the mechanical study. Further paid runs should
first use a newly versioned preflight policy that blocks changed assertion
expectations, then evaluate that policy on separately declared issues.
