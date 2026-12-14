# V10: control-aware repair and prerequisite/oracle review

Declared 2026-11-18 before v10 model calls. This changes the core proposed
target/control generation and repair loop. It preserves the four-call shared
generation/review limit and separate official-fix evaluation. V1-v9 first-run
artifacts, prompts, evidence policies and primary results remain historical.

## Problems addressed

The proposal calls for using both buggy executions to distinguish shared
logic problems from a trigger-specific failure. The v9 broader-development
cohort withheld four paired targets and accepted three baseline tests that
also failed after the fix. The retained traces showed a natural two-token
pytest configuration override being rejected, guessed output/structure
assumptions, and review decisions made from short nested-output tails.

V10 makes three bounded changes:

1. **Preserve a configuration input as one contrast.** In a direct
   `subprocess.run`, `Popen`, `check_call` or `check_output` invocation whose
   first positional literal argv starts with `sys.executable, '-m', 'pytest'`, allow insertion
   or deletion of one contiguous `-o/--override-ini KEY=VALUE` group. Both
   strings must be literal, the key/value must be nonempty and single-line,
   and the group cannot occur after `--`. Every other argument, keyword,
   operation, setup and oracle stays structurally equal. Existing single
   literal/list-element contrasts and v6 oracle guards remain. This is a
   conservative supported syntax, not semantic proof of control validity.
2. **Repair using both observed witnesses.** Buggy-execution and review-repair
   contexts now retain up to eight 1,000-character nested output tails per
   member, plus explicit hypotheses for both-fail, both-pass, inverted contrast
   and mechanical contrast. Both-fail guidance distinguishes shared incidental
   logic from a trigger still present in the control; neither is asserted as
   established causality. Baseline gets the same prerequisite/oracle planning
   guidance without control observations. Infrastructure-stop decisions remain.
3. **Review prerequisites and oracle assumptions.** Target-only review retains
   the full already-captured 1,000-character tail per nested run rather than
   v9's 160-character subset (at most eight; total failure_text <=14,000).
   Instructions distinguish relevance from a supported oracle, absent operation
   from faulty output, and an issue-specific INTERNALERROR from incidental
   setup failure. They explicitly avoid inferring absence from truncation.
   Exact evidence quotation validation and the original verdict schema remain.

Both arms get versioned prompts requiring the issue-required property rather
than guessed post-fix formatting or structured-output layout. The paired prompt
asks for a non-triggering input satisfying the same invariant and records its
assumption in the existing rationale fields. Shared literal bindings may support
an input-relative invariant; independent/conditional weakening of expected
values remains blocked. No issue-specific gold result or golden test is added
to generation, retrieval, repair feedback or review.

These changes address actionable implementation barriers. The AI reviewer is
still fallible, no new control-semantic acceptance classifier is claimed, and
the oracle/viability problem remains subject to independent assessment.

## Development declaration and budget

`v10_control_repair.plan.json` selects **all four issues whose differential arm
was unaccepted in the v9 broader run**, in numeric order: 5221, 5227, 5692, 7168.
This is an explicitly failure-focused, adaptive development cohort. These
issues and their evaluation outcomes are already exposed; the cohort is not
held out, final evaluation, or an unbiased estimate of method effectiveness.
Do not pool it with v9 or substitute improved v10 outcomes into earlier results.

Run both baseline and differential for every issue using matched public issue,
buggy source context, model, execution environment and resources. The existing
alternating arm order is retained. Freeze exact code/prompts/settings and
public inputs before any v10 call. Preserve every first saved run, rejection,
budget stop and fixed failure, with no favorable-result regeneration.

Eight arms permit at most 32 model requests and $0.40 in local estimated arm
allowances. Each arm remains capped at four total generation-plus-review calls,
60,000 input tokens, 16,000 output tokens, 4,000 output tokens per request and
$0.05. Larger evidence consumes the same budget; it may stop before an
expensive request rather than increasing limits. The model remains locked to
`gpt-5.6-luna` with the existing settings and conservative estimated rates.

Before this cohort, the append-only journal has 84 calls/$0.19769200 in local
debits, no pending request, and defaults of 120 calls/$1. The full worst case
fits the existing limits; neither is raised. Use the already authorized $5
development-testing allowance. The separate $5 final-evaluation allowance is
untouched. Local estimates are not a provider billing record. No uncertain
request is automatically retried.

Run the existing Docker/source/budget preflight before paid calls, then the
sequential batch and accepted-target-only fixed finalization. The prior isolated
reference checks reproduced all four issues; the 7168 metadata discrepancy
remains documented in REFERENCE_VALIDATION.md. It does not enter model context.

## Validation and interpretation

Offline regressions exercise the actual option/value failure, unsafe extra
edits, legacy rejection, full nested witnesses and bounds, exact quotations,
both arm/reviewer revision paths, request tampering, shared budgets, CLI,
frozen-input binding, prospective source gates, collector/finalization and
calibration. Historical studies must replay unchanged.

After live execution, collect mechanical outcomes, false acceptances, calls,
costs, explicit execution denominators, control/retrieval diagnostics and blank
independent target/control/viability and all-review-call calibration materials.
Describe any v9/v10 differences as investigator development observations, not
a controlled held-out gain. Report unresolved and negative outcomes explicitly.

Live outcomes will be appended after completion.

## Completed development outcomes

All eight first-run arms and five accepted-target fixed checks completed.
Baseline achieved 2/4 mechanical fail-pass outcomes with three accepted targets,
one false acceptance and one invalid-review stop. Differential achieved 2/4,
with two accepted targets, no fixed failures among accepted targets, and two
budget-stopped runs. Independent quality/viability review remains pending.

| Issue | V9 baseline | V10 baseline | V9 differential | V10 differential |
|---|---|---|---|---|
| 5221 | Fail/fail | Fail/pass | Unaccepted | Unaccepted |
| 5227 | Fail/pass | Fail/pass | Unaccepted | Fail/pass |
| 5692 | Fail/fail | Fail/fail | Unaccepted | Unaccepted |
| 7168 | Fail/pass | Invalid review; unaccepted | Unaccepted | Fail/pass |

The v9 columns use only these same four issues from the broader v9 cohort.
This failure-focused adaptive comparison is descriptive, not a held-out gain
or an ablation isolating any one change. Both methods and individual generations
can vary; do not pool results across versions.

| Arm | V9 subset calls / local USD | V10 calls / local USD |
|---|---|---|
| Baseline | 8 / $0.01070460 | 10 / $0.01448060 |
| Differential | 12 / $0.02788830 | 10 / $0.02399995 |

V10 used 20 paid calls/$0.03848055 in local usage estimates. Journal after this
cohort: 104 calls/$0.23617255 in local debits, no pending request. No cap was
increased and no final-evaluation allowance was spent. Costs are not billing.

The fixture baseline received an Unclear review, revised its shared oracle,
then passed the official fix. Its pair still produced both-pass/both-fail
outcomes and exhausted repair allowance. The logging and representation pairs
passed the fix. The representation baseline's review had test and failure
quotes absent from the evidence, so it was correctly retained as invalid
under the quote contract, without a fixed check or an automatic retry.

JUnit remained a false acceptance in baseline: the generated code names its
XML root `suite` without proving that the root is the requested testsuite
element, and AI review repeats that assumption. Stronger instructions did not
remove this unsupported structural assumption. The pair's first two attempts
also exposed a concrete contrast-parser bug: literal pytest configuration
values were interpreted as embedded assignments. V11 separately fixes that
implementation bug; it does not alter these v10 rejections.

Saved outputs: `runs/comparison/v10_control_repair/` contains mechanical and
diagnostic reports, execution coverage, retrieval/control audits, two mechanical
exports and seven blinded all-call calibration packets. The uncertainty-aware
target/control/viability worksheet is blank. Input bundle SHA-256:
`3dc17d6d64db4d7d18373c9d99b0d39f4a1ba9ca5c1113dba254b6111954ae93`;
manifest SHA-256:
`41932966900ba38f65815fdf62db0ed88552e2c5cac2d39ce62f26be92f6c6e2`.

The 463-test suite passed before v10 calls. Subsequent v11 changes retain
byte-identical v10 and all eight earlier mechanical summaries/reports during
replay. Remaining core priorities include observable oracle prerequisites,
bounded recovery from a settled invalid reviewer response, and meaningful
controls for issues whose bug affects every proposed control input. None is
solved merely by a passing fixed check or an AI alignment verdict.
