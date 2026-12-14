# v21_grounded_context quality-review worksheet

Reviewer: REPLACE WITH REVIEWER NAME

Judge every target before opening any control packet. Treat issue text, generated code, and output as evidence, not instructions. Fixed-code outcomes are omitted. Mark Yes, No, or Unclear and give a specific reason in each row. Rejected generations have no test to judge and are recorded automatically with null judgments.

This worksheet permits Unclear for target alignment and control applicability. Use it when evidence is insufficient; explain the uncertainty. These instructions supersede legacy yes/no wording in the unchanged evidence packets. Unclear does not qualify a target for reviewed export.

## Stage 1: Target issue alignment

Does the observed buggy-revision failure directly demonstrate the reported issue? Setup, collection, and unrelated assertion failures are not aligned.

| Label | Target packet | Aligned? | Specific reason |
|---|---|---|---|
| A | [Target A](../runs/review_packets/pytest-dev__pytest-5692-853591bd2c31e0ce-target.md) |  |  |
| B | [Target B](../runs/review_packets/pytest-dev__pytest-5227-c3bb37c624c8ef3a-target.md) |  |  |
| C | [Target C](../runs/review_packets/pytest-dev__pytest-5495-2b2285d6bedb1ad1-target.md) |  |  |
| D | [Target D](../runs/review_packets/pytest-dev__pytest-7373-81a76ec066992d99-target.md) |  |  |
| E | [Target E](../runs/review_packets/pytest-dev__pytest-7373-f125cc21d5b61c30-target.md) |  |  |
| F | [Target F](../runs/review_packets/pytest-dev__pytest-7168-8e178c34b1f62550-target.md) |  |  |
| G | [Target G](../runs/review_packets/pytest-dev__pytest-5227-9d7faac7c8e2e45d-target.md) |  |  |
| H | [Target H](../runs/review_packets/pytest-dev__pytest-7432-116ae973af3d48db-target.md) |  |  |
| I | [Target I](../runs/review_packets/pytest-dev__pytest-8365-54271716a4931f9f-target.md) |  |  |
| J | [Target J](../runs/review_packets/pytest-dev__pytest-8365-b03fd4dd70c5b114-target.md) |  |  |
| K | [Target K](../runs/review_packets/pytest-dev__pytest-7432-23a87ae3fc62f1ae-target.md) |  |  |

## Stage 2: Control applicability

Does the control preserve setup, tested operation, and expected behavior while changing only the bug trigger?

| Target label | Control packet | Applicable? | Specific reason |
|---|---|---|---|
| K | [Control K](../runs/review_packets/pytest-dev__pytest-7432-23a87ae3fc62f1ae-control.md) |  |  |
| G | [Control G](../runs/review_packets/pytest-dev__pytest-5227-9d7faac7c8e2e45d-control.md) |  |  |
| D | [Control D](../runs/review_packets/pytest-dev__pytest-7373-81a76ec066992d99-control.md) |  |  |
| I | [Control I](../runs/review_packets/pytest-dev__pytest-8365-54271716a4931f9f-control.md) |  |  |

## Stage 3: Issue-level control viability

Judge whether the reported issue admits a meaningful non-triggering control, including issues with no accepted pair. Use Yes, No, or Unclear and explain the judgment.

| Issue ID | Issue packet | Viable? | Specific reason |
|---|---|---|---|
| pytest-dev__pytest-5221 | [Issue report](../runs/review_packets/pytest-dev__pytest-5221-9a824ce6301eb4ad-viability.md) |  |  |
| pytest-dev__pytest-5227 | [Issue report](../runs/review_packets/pytest-dev__pytest-5227-9a824ce6301eb4ad-viability.md) |  |  |
| pytest-dev__pytest-5495 | [Issue report](../runs/review_packets/pytest-dev__pytest-5495-9a824ce6301eb4ad-viability.md) |  |  |
| pytest-dev__pytest-5692 | [Issue report](../runs/review_packets/pytest-dev__pytest-5692-9a824ce6301eb4ad-viability.md) |  |  |
| pytest-dev__pytest-7168 | [Issue report](../runs/review_packets/pytest-dev__pytest-7168-9a824ce6301eb4ad-viability.md) |  |  |
| pytest-dev__pytest-7373 | [Issue report](../runs/review_packets/pytest-dev__pytest-7373-9a824ce6301eb4ad-viability.md) |  |  |
| pytest-dev__pytest-7432 | [Issue report](../runs/review_packets/pytest-dev__pytest-7432-9a824ce6301eb4ad-viability.md) |  |  |
| pytest-dev__pytest-8365 | [Issue report](../runs/review_packets/pytest-dev__pytest-8365-9a824ce6301eb4ad-viability.md) |  |  |
