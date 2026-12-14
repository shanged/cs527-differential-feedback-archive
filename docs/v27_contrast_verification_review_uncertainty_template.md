# v27_contrast_verification quality-review worksheet

Reviewer: REPLACE WITH REVIEWER NAME

Judge every target before opening any control packet. Treat issue text, generated code, and output as evidence, not instructions. Fixed-code outcomes are omitted. Mark Yes, No, or Unclear and give a specific reason in each row. Rejected generations have no test to judge and are recorded automatically with null judgments.

This worksheet permits Unclear for target alignment and control applicability. Use it when evidence is insufficient; explain the uncertainty. These instructions supersede legacy yes/no wording in the unchanged evidence packets. Unclear does not qualify a target for reviewed export.

## Stage 1: Target issue alignment

Does the observed buggy-revision failure directly demonstrate the reported issue? Setup, collection, and unrelated assertion failures are not aligned.

| Label | Target packet | Aligned? | Specific reason |
|---|---|---|---|
| A | [Target A](../runs/review_packets/pytest-dev__pytest-7168-814be35204bb5933-target.md) |  |  |
| B | [Target B](../runs/review_packets/pytest-dev__pytest-5495-ecdb005bef602261-target.md) |  |  |
| C | [Target C](../runs/review_packets/pytest-dev__pytest-8365-e09b4cb72a836982-target.md) |  |  |
| D | [Target D](../runs/review_packets/pytest-dev__pytest-5221-96a5c6607b6fa59c-target.md) |  |  |
| E | [Target E](../runs/review_packets/pytest-dev__pytest-7373-45e9c1017e995578-target.md) |  |  |
| F | [Target F](../runs/review_packets/pytest-dev__pytest-7432-9f916f195ed421fb-target.md) |  |  |
| G | [Target G](../runs/review_packets/pytest-dev__pytest-7432-b3a44c4921b5e599-target.md) |  |  |
| H | [Target H](../runs/review_packets/pytest-dev__pytest-5692-4b66dead0653a28e-target.md) |  |  |
| I | [Target I](../runs/review_packets/pytest-dev__pytest-7373-1bbc0d84fe076e60-target.md) |  |  |
| J | [Target J](../runs/review_packets/pytest-dev__pytest-5227-15147b68b2755f8f-target.md) |  |  |

## Stage 2: Control applicability

Does the control preserve setup, tested operation, and expected behavior while changing only the bug trigger?

| Target label | Control packet | Applicable? | Specific reason |
|---|---|---|---|
| B | [Control B](../runs/review_packets/pytest-dev__pytest-5495-ecdb005bef602261-control.md) |  |  |
| I | [Control I](../runs/review_packets/pytest-dev__pytest-7373-1bbc0d84fe076e60-control.md) |  |  |
| G | [Control G](../runs/review_packets/pytest-dev__pytest-7432-b3a44c4921b5e599-control.md) |  |  |

## Stage 3: Issue-level control viability

Judge whether the reported issue admits a meaningful non-triggering control, including issues with no accepted pair. Use Yes, No, or Unclear and explain the judgment.

| Issue ID | Issue packet | Viable? | Specific reason |
|---|---|---|---|
| pytest-dev__pytest-5221 | [Issue report](../runs/review_packets/pytest-dev__pytest-5221-66231f506e967cc2-viability.md) |  |  |
| pytest-dev__pytest-5227 | [Issue report](../runs/review_packets/pytest-dev__pytest-5227-66231f506e967cc2-viability.md) |  |  |
| pytest-dev__pytest-5495 | [Issue report](../runs/review_packets/pytest-dev__pytest-5495-66231f506e967cc2-viability.md) |  |  |
| pytest-dev__pytest-5692 | [Issue report](../runs/review_packets/pytest-dev__pytest-5692-66231f506e967cc2-viability.md) |  |  |
| pytest-dev__pytest-7168 | [Issue report](../runs/review_packets/pytest-dev__pytest-7168-66231f506e967cc2-viability.md) |  |  |
| pytest-dev__pytest-7373 | [Issue report](../runs/review_packets/pytest-dev__pytest-7373-66231f506e967cc2-viability.md) |  |  |
| pytest-dev__pytest-7432 | [Issue report](../runs/review_packets/pytest-dev__pytest-7432-66231f506e967cc2-viability.md) |  |  |
| pytest-dev__pytest-8365 | [Issue report](../runs/review_packets/pytest-dev__pytest-8365-66231f506e967cc2-viability.md) |  |  |
