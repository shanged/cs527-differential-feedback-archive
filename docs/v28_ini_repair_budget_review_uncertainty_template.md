# v28_ini_repair_budget quality-review worksheet

Reviewer: REPLACE WITH REVIEWER NAME

Judge every target before opening any control packet. Treat issue text, generated code, and output as evidence, not instructions. Fixed-code outcomes are omitted. Mark Yes, No, or Unclear and give a specific reason in each row. Rejected generations have no test to judge and are recorded automatically with null judgments.

This worksheet permits Unclear for target alignment and control applicability. Use it when evidence is insufficient; explain the uncertainty. These instructions supersede legacy yes/no wording in the unchanged evidence packets. Unclear does not qualify a target for reviewed export.

## Stage 1: Target issue alignment

Does the observed buggy-revision failure directly demonstrate the reported issue? Setup, collection, and unrelated assertion failures are not aligned.

| Label | Target packet | Aligned? | Specific reason |
|---|---|---|---|
| A | [Target A](../runs/review_packets/pytest-dev__pytest-5221-fb71bb4c3f4059df-target.md) |  |  |
| B | [Target B](../runs/review_packets/pytest-dev__pytest-5227-4952d2f077ce5c33-target.md) |  |  |
| C | [Target C](../runs/review_packets/pytest-dev__pytest-5227-1365db1dcf88b363-target.md) |  |  |

## Stage 2: Control applicability

Does the control preserve setup, tested operation, and expected behavior while changing only the bug trigger?

| Target label | Control packet | Applicable? | Specific reason |
|---|---|---|---|
| B | [Control B](../runs/review_packets/pytest-dev__pytest-5227-4952d2f077ce5c33-control.md) |  |  |

## Stage 3: Issue-level control viability

Judge whether the reported issue admits a meaningful non-triggering control, including issues with no accepted pair. Use Yes, No, or Unclear and explain the judgment.

| Issue ID | Issue packet | Viable? | Specific reason |
|---|---|---|---|
| pytest-dev__pytest-5221 | [Issue report](../runs/review_packets/pytest-dev__pytest-5221-ccd89c458ed35ed4-viability.md) |  |  |
| pytest-dev__pytest-5227 | [Issue report](../runs/review_packets/pytest-dev__pytest-5227-ccd89c458ed35ed4-viability.md) |  |  |
