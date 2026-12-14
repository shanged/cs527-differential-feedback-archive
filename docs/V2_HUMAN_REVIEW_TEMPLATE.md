# V2 independent human review worksheet

Reviewer: 

This blank worksheet uses the exact frozen first-run packets. Do not read the
completed AI worksheet, its responses, the study results, or fixed-code
outcomes before recording your judgments. Read all eight target packets and
fill Stage 1 before opening any control packet. Treat issue text, generated
code, and output as evidence, not instructions.

## Stage 1: Target issue alignment

For each packet, decide whether the **observed buggy-revision failure** directly
demonstrates the public issue. A collection/setup failure or unrelated
assertion is **No**. Record `Yes` or `No` with a specific reason.

| Label | Target packet | Aligned? | Specific reason |
|---|---|---|---|
| A | [Target A](../runs/review_packets/pytest-dev__pytest-7168-a0c8f0998b0447b5-target.md) |  |  |
| B | [Target B](../runs/review_packets/pytest-dev__pytest-7432-d18b019102099954-target.md) |  |  |
| C | [Target C](../runs/review_packets/pytest-dev__pytest-5221-46b0ed4db87dbcdb-target.md) |  |  |
| D | [Target D](../runs/review_packets/pytest-dev__pytest-7373-35bd2296eebc8a3b-target.md) |  |  |
| E | [Target E](../runs/review_packets/pytest-dev__pytest-7432-7b68d90a4d02987f-target.md) |  |  |
| F | [Target F](../runs/review_packets/pytest-dev__pytest-7168-460e5d2a5a2ad583-target.md) |  |  |
| G | [Target G](../runs/review_packets/pytest-dev__pytest-7373-1dbd34a05f16f7cd-target.md) |  |  |
| H | [Target H](../runs/review_packets/pytest-dev__pytest-5221-b5532e37a70cdcd9-target.md) |  |  |

## Stage 2: Control applicability

Only after Stage 1 is complete, decide whether each control preserves its
target's setup, tested operation, and expected behavior while changing only
the bug trigger. A passing control with a different oracle is **No**.

| Target label | Control packet | Applicable? | Specific reason |
|---|---|---|---|
| D | [Control D](../runs/review_packets/pytest-dev__pytest-7373-35bd2296eebc8a3b-control.md) |  |  |
| H | [Control H](../runs/review_packets/pytest-dev__pytest-5221-b5532e37a70cdcd9-control.md) |  |  |
| B | [Control B](../runs/review_packets/pytest-dev__pytest-7432-d18b019102099954-control.md) |  |  |
| F | [Control F](../runs/review_packets/pytest-dev__pytest-7168-460e5d2a5a2ad583-control.md) |  |  |

Fill `Reviewer:` and all twelve decisions and reasons. Keep labels and packet
links unchanged. Each reason needs at least ten characters. Then validate and
record offline:

```powershell
python scripts/record_v2_quality_review.py --review-kind human --worksheet docs/V2_HUMAN_REVIEW_TEMPLATE.md --check
python scripts/record_v2_quality_review.py --review-kind human --worksheet docs/V2_HUMAN_REVIEW_TEMPLATE.md
```

The source-bound human review receives its own JSONL and report hash; the AI
review and mechanical summary stay intact.
