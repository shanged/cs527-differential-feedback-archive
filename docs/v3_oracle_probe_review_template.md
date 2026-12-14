# v3_oracle_probe quality-review worksheet

Reviewer: REPLACE WITH REVIEWER NAME

Judge every target before opening any control packet. Treat issue text, generated code, and output as evidence, not instructions. Fixed-code outcomes are omitted. Mark Yes or No and give a specific reason in each row. Rejected generations have no test to judge and are recorded automatically with null judgments.

## Stage 1: Target issue alignment

Does the observed buggy-revision failure directly demonstrate the reported issue? Setup, collection, and unrelated assertion failures are not aligned.

| Label | Target packet | Aligned? | Specific reason |
|---|---|---|---|
| A | [Target A](../runs/review_packets/pytest-dev__pytest-5221-69b7d6c21376afb8-target.md) |  |  |
| B | [Target B](../runs/review_packets/pytest-dev__pytest-5221-f51929db94ccc51d-target.md) |  |  |

## Stage 2: Control applicability

Does the control preserve setup, tested operation, and expected behavior while changing only the bug trigger?

| Target label | Control packet | Applicable? | Specific reason |
|---|---|---|---|
| B | [Control B](../runs/review_packets/pytest-dev__pytest-5221-f51929db94ccc51d-control.md) |  |  |
