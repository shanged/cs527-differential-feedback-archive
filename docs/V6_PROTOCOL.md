# V6: bounded oracle data-flow and diagnostic-precondition validation

Implementation date: 2026-11-16, America/Indianapolis.

V6 addresses concrete control-quality gaps from the project review. It rejects
supported patterns of weakened expectations, coincidental control assertions,
and output-absence checks without execution preconditions. It also removes one
specific false rejection of a literal input-only change. It does not establish
semantic issue alignment or prove that every control is meaningful.

V1-v5 behavior and saved outcomes remain separate. V6 inherits v5 error repair,
the four-call total allowance per arm, matched buggy source context, isolated
execution, and evaluation-only official fixes. There is no paid v6 study yet.

## Design grounded in prior work

- [ReProAgent, section 3.6](https://arxiv.org/html/2607.09123v1) reviews the issue,
  test, and execution together rather than accepting an arbitrary failure.
  V6 exposes bounded nested execution evidence and an explicit applicability
  checklist in independently staged review packets. This is an adaptation of
  the review principle, not a reproduction of its agent or semantic classifier.
- [Li and Offutt, Test Oracle Strategies for Model-based Testing](https://www.albany.edu/faculty/offutt/research/papers/testOracle.pdf)
  distinguishes reaching faulty behavior from revealing it through an oracle.
  Our design inference is that an absence-of-diagnostic assertion needs an
  explicit precondition showing the intended subprocess status first.
- [CoHarden](https://arxiv.org/abs/2607.19843) demonstrates limits of fail-pass
  alone for downstream repair. V6 consequently labels every static screen
  `semantic_validity: not_established` and preserves independent review. It
  does not implement mutation-patch hardening or claim rigorous repair tests.

All new analysis is independently implemented. No candidate function is
executed by the analyzer and no extra model/reviewer call is introduced.

## Rules and limits

| Rule | Supported evidence | Response |
|---|---|---|
| Changed resolved expectation | Straight-line literal assignments, aliases, simple concatenation, f-strings, resolvable conditional expressions and comparisons | Reject and explain the expectation change |
| Changed exception/warning oracle | Resolvable aliases/conditionals in simple pytest.raises/warns arguments and match expectations | Reject |
| Input-field coincidence | A direct input-relative expected string also occurs in another unchanged field passed to the same operation, unlike the target | Reject as an ambiguous comparator |
| Negative output precondition | Output flows from subprocess.run/Popen stdout/stderr through supported aliases, concatenation, formatting, containers, or simple wrapper calls | Require a preceding unconditional equality asserting that same process's returncode or wait() result is 0 or 1 |
| Assertion bypass | A known trigger branch changes reached assertion counts, or an unresolved branch/unsupported loop/exception block guards an assertion or early exit | Reject/simplify |
| Constant oracle | Assertion resolves entirely from supported literals/input values without an observed result | Reject |
| Inline call-input change | Exactly one literal actual-call argument changes, with the same call, operator and fixed literal expectation | Allow despite the old structural oracle-shape warning |

For failure-message issues, both members should assert nested exit code 1
before checking the diagnostic; for successful command output, use 0. The
intended status must stay the same across the pair. The checker enforces a
supported explicit status precondition, not its semantic correctness for the
issue. That correctness still belongs in the issue/test/execution review.

The input-field model recognizes keyword fields of logging.LogRecord and
types.SimpleNamespace. It does not assume arbitrary constructors copy keyword
arguments to attributes. Unchanged input-relative properties remain admissible
unless they trigger a specific risk. Literal changes inside an actual call
are normalized only in a narrow comparison with a fixed literal expected side;
expected values, operators, callable names, and multiple input changes are not
normalized away.

The analyzer interprets a bounded pure subset: at most 20,000 source characters,
6,000 AST nodes and depth 32. Strings/integers and inferred input-field lists
are bounded. Calls are analyzed symbolically, never executed. General helper
semantics, arbitrary object mutation, dynamic dispatch, class-based test bodies,
complex subprocess APIs, and arbitrary Python data flow remain unsupported.
Unknown values are not treated as proven correct. Some legitimate tests may
be conservatively rejected; false-positive/false-negative rates are unmeasured.
Use independent review and a future prospective study to assess those costs.

## Integration and usage

```powershell
$env:PYTHONPATH = 'src'
python -m differential_feedback.cli run-one-v6 pytest-dev__pytest-7432
python -m differential_feedback.cli baseline-one-v6 pytest-dev__pytest-7432
```

These are no-model previews requiring local Docker for buggy-source context.
Live mode retains the same three explicit flags. V6 uses v5 container phase
evidence and error routing, with distinct `-run-v6-`/`-baseline-v6-` artifacts.
Rejected static candidates receive actionable revision feedback within the
same four-call limit. The baseline receives the matching single-target rules.

New cohort requests can explicitly set `"validation_profile": "v6"`; the
historical omitted-field default remains v4. Existing onboarding, input/source
freezing, verified batch wrapper, finalization, collection, reviews, and exports
support the new version. V6 freezes its own prompt bytes and analyzer hash.
Saved-run auditing reapplies v6 to every attempted candidate; rejected findings
and decisions cannot be silently changed. A v5 acceptance cannot be relabeled
v6 to bypass the new checks. Reviewed exports still require source-bound
alignment, applicability, viability, and review provenance.

Retrospectively inspect an existing study without changing its outcomes:

```powershell
python scripts/audit_study_oracles.py config/studies/v4_holdout.json
python scripts/audit_study_oracles.py config/studies/v4_holdout.json --write
```

The command first audits the original manifest/runs/results. It writes only a
separate content-addressed `oracle-screen-v6-*.json`, binding the original
manifest, selected run hashes, and analyzer hashes. This screen is neither a
formal quality judgment nor a new experimental outcome.

## Validation

Verification on 2026-11-16: **327 offline tests passed**, along with Python
3.10 syntax checks for the new modules and the trusted Docker checks below.
Frozen v1-v4 mechanical reports and summaries reproduce unchanged.

Offline tests cover known v4 concerns, aliases, conditionals, exception/match
weakening, branch bypass, literal-only oracles, input-only positive cases,
input-relative properties, unknown constructors, precondition ordering,
wrong-process and reassignment cases, output formatting/Popen flow, both CLI
arms, bounded revision, saved-history tampering, legacy behavior, input hashes,
batch/source-gate integration, reports, review packets, and retrospective audit.

`python scripts/smoke_v6_oracles.py` previews fixed trusted fixtures without
Docker. With `--run`, its pinned pytest-7432 container check passed:

- The unguarded negative-output pair was rejected before execution.
- With the shared failure-status precondition, an inner passing control failed
  its outer precondition and the pair was not accepted.
- When both inner runs produced failure diagnostics, target fail/control pass
  remained possible.

These are synthetic harness checks, not benchmark/model-generation successes.
No API calls or image pulls were made. Live-model effectiveness and independent
review of frozen v4 remain outstanding.
