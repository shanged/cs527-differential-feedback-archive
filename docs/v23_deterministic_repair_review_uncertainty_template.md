# v23_deterministic_repair quality-review worksheet

Reviewer: REPLACE WITH REVIEWER NAME

Judge every target before opening any control packet. Treat issue text, generated code, and output as evidence, not instructions. Fixed-code outcomes are omitted. Mark Yes, No, or Unclear and give a specific reason in each row. Rejected generations have no test to judge and are recorded automatically with null judgments.

This worksheet permits Unclear for target alignment and control applicability. Use it when evidence is insufficient; explain the uncertainty. These instructions supersede legacy yes/no wording in the unchanged evidence packets. Unclear does not qualify a target for reviewed export.

## Stage 1: Target issue alignment

Does the observed buggy-revision failure directly demonstrate the reported issue? Setup, collection, and unrelated assertion failures are not aligned.

| Label | Target packet | Aligned? | Specific reason |
|---|---|---|---|
| A | [Target A](../runs/review_packets/pytest-dev__pytest-8365-df295d35ed4d5493-target.md) |  |  |
| B | [Target B](../runs/review_packets/pytest-dev__pytest-7432-3b571345acc36861-target.md) |  |  |
| C | [Target C](../runs/review_packets/pytest-dev__pytest-8365-3aa55f758c04506f-target.md) |  |  |
| D | [Target D](../runs/review_packets/pytest-dev__pytest-5227-7113e4a748ddc774-target.md) |  |  |
| E | [Target E](../runs/review_packets/pytest-dev__pytest-7168-28078250515444c1-target.md) |  |  |
| F | [Target F](../runs/review_packets/pytest-dev__pytest-5495-ccb656ea3ff3f7e6-target.md) |  |  |
| G | [Target G](../runs/review_packets/pytest-dev__pytest-5692-fc620c64e88faf40-target.md) |  |  |
| H | [Target H](../runs/review_packets/pytest-dev__pytest-7373-0326a22a293e5a23-target.md) |  |  |

## Stage 2: Control applicability

Does the control preserve setup, tested operation, and expected behavior while changing only the bug trigger?

| Target label | Control packet | Applicable? | Specific reason |
|---|---|---|---|
| D | [Control D](../runs/review_packets/pytest-dev__pytest-5227-7113e4a748ddc774-control.md) |  |  |
| C | [Control C](../runs/review_packets/pytest-dev__pytest-8365-3aa55f758c04506f-control.md) |  |  |
| F | [Control F](../runs/review_packets/pytest-dev__pytest-5495-ccb656ea3ff3f7e6-control.md) |  |  |

## Stage 3: Issue-level control viability

Judge whether the reported issue admits a meaningful non-triggering control, including issues with no accepted pair. Use Yes, No, or Unclear and explain the judgment.

| Issue ID | Issue packet | Viable? | Specific reason |
|---|---|---|---|
| pytest-dev__pytest-5221 | [Issue report](../runs/review_packets/pytest-dev__pytest-5221-1eec356a17d30d77-viability.md) |  |  |
| pytest-dev__pytest-5227 | [Issue report](../runs/review_packets/pytest-dev__pytest-5227-1eec356a17d30d77-viability.md) |  |  |
| pytest-dev__pytest-5495 | [Issue report](../runs/review_packets/pytest-dev__pytest-5495-1eec356a17d30d77-viability.md) |  |  |
| pytest-dev__pytest-5692 | [Issue report](../runs/review_packets/pytest-dev__pytest-5692-1eec356a17d30d77-viability.md) |  |  |
| pytest-dev__pytest-7168 | [Issue report](../runs/review_packets/pytest-dev__pytest-7168-1eec356a17d30d77-viability.md) |  |  |
| pytest-dev__pytest-7373 | [Issue report](../runs/review_packets/pytest-dev__pytest-7373-1eec356a17d30d77-viability.md) |  |  |
| pytest-dev__pytest-7432 | [Issue report](../runs/review_packets/pytest-dev__pytest-7432-1eec356a17d30d77-viability.md) |  |  |
| pytest-dev__pytest-8365 | [Issue report](../runs/review_packets/pytest-dev__pytest-8365-1eec356a17d30d77-viability.md) |  |  |
