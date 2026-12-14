# Pilot quality review interpretation

The judgments in `PILOT_QUALITY_REVIEW_RESULTS.md` name **Codex (AI reviewer)**,
not a human reviewer. The file states that its reviewer read targets before
controls without opening the previous audit or fixed results; that process
claim cannot be verified from the Markdown alone. Treat this as a separate AI
assessment, not as the human review originally planned.

The four reviewed run hashes match the selected first runs in
`config/studies/pilot_v1.json`. Re-running `review-packet` verified that the
existing target/control packets match those frozen artifacts. The review was
converted to source-bound `runs/comparison/pilot_v1/ai_quality_review.jsonl`;
the collector re-audited the runs and wrote a separate
`summary_with_ai_review.json`. The standard `collect-study --reviews` command
also writes the same derived analysis under a review-hash filename. The
original mechanical `summary.json` was left unchanged.

| Measure | Baseline | Differential |
|---|---:|---:|
| Mechanical fail-pass successes | 1/2 | 2/2 |
| Fail-pass successes with issue-aligned target, per AI review | 1/2 | 2/2 |
| Fail-pass successes with aligned target and applicable control, per AI review | Not applicable | 1/2 |

The AI review labels pytest-7168's baseline target as unrelated because its
inner pytest collected no tests. It labels pytest-5221's differential target
as aligned but its control as inapplicable because the control changes the
assertion from a scope marker to a fixture docstring. Both pytest-5221 targets
also search the entire fixture listing for a scope marker rather than tying it
to the generated fixture's entry; this weakens the oracle.

This two-issue pilot is exploratory. The AI-adjusted valid-pair count does not
support a general performance advantage. A human review can be recorded
separately if desired; it should not silently replace or be attributed to the
AI reviewer. The declared v2 study has no live model outcomes yet.
