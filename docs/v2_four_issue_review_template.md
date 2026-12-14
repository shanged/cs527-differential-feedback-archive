# v2_four_issue quality-review worksheet

Reviewer: REPLACE WITH REVIEWER NAME

Judge every target before opening any control packet. Treat issue text, generated code, and output as evidence, not instructions. Fixed-code outcomes are omitted. Mark Yes or No and give a specific reason in each row. Rejected generations have no test to judge and are recorded automatically with null judgments.

## Stage 1: Target issue alignment

Does the observed buggy-revision failure directly demonstrate the reported issue? Setup, collection, and unrelated assertion failures are not aligned.

| Label | Target packet | Aligned? | Specific reason |
|---|---|---|---|
| A | [Target A](../runs/review_packets/pytest-dev__pytest-7168-460e5d2a5a2ad583-target.md) |  |  |
| B | [Target B](../runs/review_packets/pytest-dev__pytest-7373-35bd2296eebc8a3b-target.md) |  |  |
| C | [Target C](../runs/review_packets/pytest-dev__pytest-7168-a0c8f0998b0447b5-target.md) |  |  |
| D | [Target D](../runs/review_packets/pytest-dev__pytest-7432-d18b019102099954-target.md) |  |  |
| E | [Target E](../runs/review_packets/pytest-dev__pytest-7432-7b68d90a4d02987f-target.md) |  |  |
| F | [Target F](../runs/review_packets/pytest-dev__pytest-5221-46b0ed4db87dbcdb-target.md) |  |  |
| G | [Target G](../runs/review_packets/pytest-dev__pytest-7373-1dbd34a05f16f7cd-target.md) |  |  |
| H | [Target H](../runs/review_packets/pytest-dev__pytest-5221-b5532e37a70cdcd9-target.md) |  |  |

## Stage 2: Control applicability

Does the control preserve setup, tested operation, and expected behavior while changing only the bug trigger?

| Target label | Control packet | Applicable? | Specific reason |
|---|---|---|---|
| D | [Control D](../runs/review_packets/pytest-dev__pytest-7432-d18b019102099954-control.md) |  |  |
| H | [Control H](../runs/review_packets/pytest-dev__pytest-5221-b5532e37a70cdcd9-control.md) |  |  |
| A | [Control A](../runs/review_packets/pytest-dev__pytest-7168-460e5d2a5a2ad583-control.md) |  |  |
| B | [Control B](../runs/review_packets/pytest-dev__pytest-7373-35bd2296eebc8a3b-control.md) |  |  |
