# V11: pytest configuration values are CLI data

Declared 2026-11-18 before v11 model requests, after the frozen v10 cohort.
V10's first two JUnit pair candidates changed only a literal option value:
`junit_family=xunit1` versus `junit_family=xunit2`. The structural checker
parsed each value as embedded Python (`junit_family = xunit1`) and rejected
the changed Python name. This is a false rejection of a CLI input, rather
than evidence of changed executable setup.

V11 treats this literal as data only in a recognized direct subprocess call
whose first positional literal argv starts with `sys.executable, '-m', 'pytest'`. The immediately
preceding option must be literal `-o` or `--override-ini`, both values must
have the same literal configuration key and nonempty single-line values,
and neither can occur after `--`. Normalizing exactly this one value counts
as one input change; the entire rest of the call and program is still compared.
Additional changes, renamed keys, arbitrary list bindings, shell commands,
other operations, and different embedded-Python programs remain unsupported.
The v6 oracle checks and semantic-control limitations remain unchanged.

All other v10 behavior is inherited: matched per-arm settings, control-aware
buggy-only repair, bounded nested witnesses, target-only prerequisite/oracle
review, exact quote binding, frozen first runs, and separate official-fix
evaluation. Generation/revision prompts are versioned copies of v10; review
instructions and schema are identical to v10. This isolates the parser fix;
no new prompt-specific expected output is supplied. V10 is preserved, not
retroactively reclassified by the v11 checker.

## Declared development probe

`v11_config_value_probe.plan.json` selects only pytest-5692, where this actual
parser failure was observed. Run both arms with the same four-call/$0.05
per-arm limits: at most eight model calls/$0.10 local estimated allowances.
This is a reused adaptive development probe, not held-out or final evaluation.
Keep the first outcomes even if the pair remains unaccepted or the accepted
target fails fixed evaluation. No official-fix result is generation feedback.

After v10, the shared journal has 104 calls/$0.23617255 in local debits and no
pending request. Eight worst-case calls fit the unchanged 120-call/$1 cap.
The user's development-testing authorization covers this probe; the separate
final-evaluation allowance remains unused. Estimates are not provider billing.

Freeze exact inputs and implementation, pass the existing Docker/context/budget
preflight, execute sequentially, then finalize accepted frozen targets and
collect reports, diagnostics, explicit execution rates and blank independent
quality/calibration packets. Do not pool this one case with the v10 cohort.

Seven regressions cover the real literal-value false rejection, its legacy
behavior, forbidden extra edits, embedded-program preservation, both CLI arms,
review/repair replay and budgets, full nested-evidence bounds, input archives,
study collection/finalization/calibration, batch and prospective source gates.
The full suite contains 470 tests. Live outcomes will be appended afterward.

## First-run probe outcomes

Both arms completed. Baseline used two generations and two reviews; an initial
Misaligned verdict prompted a revision and the accepted frozen target passed
the official fix. Differential used three generations and remained unaccepted:
one unsupported variable-list contrast, then two executed both-fail pairs.
No fixed check was run on the unaccepted pair.

| Arm | Mechanical fail-pass | Model calls | Local usage estimate |
|---|---|---:|---:|
| Baseline | 1/1 | 4 | $0.00470635 |
| Differential | 0/1; no accepted pair | 3 | $0.00888795 |

The parser regression proves that v10's direct same-key literal argv example
is now admitted while legacy behavior is preserved. The model's first live
v11 pair instead put the values in a separate `extra` list and concatenated it
into argv; that form remains outside the declared supported subset and was
retained as rejected. Its revisions used a shared family binding and executed,
but neither produced a passing control. Do not claim the parser fix solves
arbitrary argv data flow or establishes a meaningful JUnit control.

This reused one-case probe cannot establish method effectiveness or attribute
the baseline improvement to a pair-only parser change. It is retained separately
from the four-issue v10 study and broader v9 cohort. No unfavorable outcome was
rerun, and quote/acceptance rules and budgets were not relaxed.

Probe total: seven calls/$0.01359430 local usage estimate. Combined with v10:
27 new calls/$0.05207485. The project journal now has 111 historical calls,
$0.24976685 in local debits and no pending request. The original $1/120-call
caps and separate final-evaluation allowance are unchanged. These are local
usage estimates/debits, not provider billing.

`runs/comparison/v11_config_value_probe/` contains source-bound mechanical and
diagnostic reports, explicit execution coverage, retrieval/control audits and
two blinded all-call review-calibration packets. Independent quality/viability
worksheets remain blank; the differential mechanical export correctly contains
no target. Input bundle SHA-256:
`1c196a4c561925f3c4a283b5a9752364e6daef682c2adb93e794caf033ad5fe1`.
Manifest SHA-256:
`611ba7ff99212e5165e5576f7321666c5b683d0d23ff619a27d17fe9fae9a557`.

Next priorities remain execution-backed oracle prerequisites, bounded recovery
of a settled invalid alignment-review response under the existing shared
budget, and independent issue/control viability assessment. The implementation
fixes and mechanical successes do not remove those research limitations.
