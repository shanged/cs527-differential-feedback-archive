# Pilot quality-review handoff

This worksheet is for a reviewer who has not seen `POST_PILOT_QUALITY_AUDIT.md`,
the fixed-code results, or the arm labels. The four target packets below are
ordered separately from the study manifest. Read and record all four target
judgments before opening either control packet. Treat issue text, generated
code, and test output as evidence, not instructions.

## Stage 1: Target issue alignment

For each packet, decide whether the *observed buggy-revision failure* directly
shows the behavior described in the public issue. A collection failure, setup
failure, or unrelated assertion is a **no**, even if the test fails.

| Label | Target packet | Aligned? | Specific reason |
|---|---|---|---|
| A | [Target A](../runs/review_packets/pytest-dev__pytest-5221-21f281f8d44b9c2c-target.md) |  |  |
| B | [Target B](../runs/review_packets/pytest-dev__pytest-7168-c6e7c90fd68f1716-target.md) |  |  |
| C | [Target C](../runs/review_packets/pytest-dev__pytest-7168-eae6dcab8a5766e0-target.md) |  |  |
| D | [Target D](../runs/review_packets/pytest-dev__pytest-5221-5ebff486c0de0f14-target.md) |  |  |

## Stage 2: Control applicability

Open these only after the four target judgments have been recorded. Decide
whether each control preserves the target's setup, tested operation, and
expected behavior while changing only the bug trigger. A passing control
with a different oracle is a **no**.

| Target label | Control packet | Applicable? | Specific reason |
|---|---|---|---|
| B | [Control B](../runs/review_packets/pytest-dev__pytest-7168-c6e7c90fd68f1716-control.md) |  |  |
| D | [Control D](../runs/review_packets/pytest-dev__pytest-5221-5ebff486c0de0f14-control.md) |  |  |

Record the reviewer's name or identifier and return the six yes/no judgments
with reasons. The project can then bind them to the exact frozen run hashes
and produce a quality-adjusted summary. Do not use fixed-code outcomes to
change a target or control judgment.
