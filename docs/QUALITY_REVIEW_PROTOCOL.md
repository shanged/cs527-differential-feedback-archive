# Post-generation quality review protocol

Current update (2026-11-18): the [uncertainty-aware worksheet option](MEASUREMENT_AND_UNCERTAINTY.md)
permits Yes, No or Unclear for target alignment and control applicability. Old
packets and binary reviews remain valid; the separate worksheet explains the
extended response choices. Unclear is preserved, reported separately and cannot
qualify a reviewed export. Do not replace missing review with an automatic label.

V7 also has a separate [all-call reviewer-calibration workflow](V7_REVIEW_CALIBRATION.md).
It covers intermediate/rejected review candidates and preserves multiple
reviewers' uncertainty and disagreements. Use it to assess the in-loop gate;
the target/control applicability and reviewed-export protocol below remains
separate. Neither tool creates independent research judgments automatically.

The primary benchmark result is the frozen buggy-fail/fixed-pass outcome. This
separate review asks whether the generated test faithfully represents the
public issue. It does not change the original run or erase failed attempts.

## Evidence and order

1. Run `review-packet` on each accepted run artifact. It verifies the frozen
   digest, approved issue/image binding, settled spend ledger, and accepted
   execution before writing evidence under `runs/review_packets/`. This step
   makes no API call, starts no container, and does not read the official fix.
2. Give a reviewer the `-target.md` packets first, in a shuffled order. They
   contain the public issue, target source, and buggy-revision failure, but
   omit the experimental arm, control, and fixed outcome. Ask for an explicit
   yes/no judgment on whether the observed failure directly demonstrates the
   reported behavior, with a concrete rationale. Collection/setup failures or
   unrelated assertions count as no.
3. After recording target judgments, give the reviewer each `-control.md`
   packet. Ask whether the control preserves the same setup, tested operation,
   and expected behavior while changing only the bug trigger. A passing
   control with a different assertion is not applicable. The fixed outcome
   remains hidden during this judgment.
4. For a completed multi-issue study, `scripts/prepare_study_review.py` builds
   the packets and blank worksheet in one offline command. Fill the worksheet
   and use `scripts/import_study_review.py` to join judgments to exact run
   hashes. Rejected generations receive null judgments automatically. For a baseline run,
   `control_applicable` is `null`. Keep a named reviewer and a specific
   rationale for each issue and arm. The existing `compare-results --reviews`
   command checks complete issue/arm coverage and exact source hashes, then
   reports mechanical and quality-adjusted results separately.

If a second reviewer is available, have them judge independently before
discussing disagreements. Record disagreements rather than silently changing
the initial labels. The four-issue v2 study has a separate-context Codex AI
review; it is labeled as AI judgment, and human review remains separate.

## Why this is needed

[Issue2Test](https://arxiv.org/html/2503.16320v4) explicitly checks whether
assertion or runtime failures relate to the issue during refinement.
[ReProAgent](https://arxiv.org/html/2607.09123v1) reviews the issue, generated
test, and execution together. The target/control study adds a separate
question: whether the passing control preserves the target's intended oracle.
The review packet supports these judgments without an extra paid model call.
It is a study control, not evidence that this project outperforms either work.

## Limits

The packets contain generated code and test output, which can contain
instructions as text. Reviewers should treat them as evidence. The target
packet is arm-blinded but the source hash can be linked back to the run by
someone with repository access. This is practical blinding, not a cryptographic
guarantee. The reviewer still needs to understand the issue and may disagree
about what counts as an applicable control.
