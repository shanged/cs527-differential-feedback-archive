> Final execution is superseded by the [100-issue setup](FINAL_LITE100_SETUP.md). This document preserves the earlier fifty-issue preparation snapshot. Use the expanded runner for the current study; the older runner does not accept the changed current source tree.

# Final evaluation: fifty held-out SWT-Bench Lite issues

**Status: ready, 2026-11-25.** Fifty issues have passed both environment smoke
checks and official reference fail/pass verification. The cohort, 150 source
snippets and 97 implementation/schema files are frozen and archived. All 755
offline tests pass. Final API calls/cost are **0/$0**; no final generated tests
exist yet. The development ledger remains unchanged.

The readiness and binding audit is saved in
`runs/final-evaluation/sympy_lite_50/setup-verification.json`. Input SHA-256:
`052fa9a96fc342b7cdb2d9fa13ebb816c049a58546edbc099e5dcc3f995038ce`.
One candidate before the final selection, `sympy__sympy-11400`, is excluded for
reference-test collection incompatibility. One additional reserve environment
completed in parallel; it is not part of the selected fifty. No generated model
outcomes influenced selection. `ready.json` is the authoritative execution gate.

Preparation targets **50 SymPy issues**, selected from the 71 SymPy cases in the
local SWT-Bench Lite metadata. The thirteen paid development issues are excluded.
This follows the revised written proposal's selected-Python-issues scope and
iterative-baseline versus paired comparison. It evaluates one new repository,
not all repositories in Lite, and makes no pretraining-contamination claim.

## Selection and eligibility

The candidate order is declared in
`config/cohorts/final_sympy_lite_50.selection.json`, with seed **20261125** and the
exact metadata hash. The final cohort is the first fifty eligible cases in that
order. Parallel completion cannot skip an earlier unchecked candidate. Reserve
cases are used only for recorded environment/reference exclusions, never for
baseline/paired model outcomes or whether a meaningful control can be generated.

Every selected issue must have:

- An official Linux/amd64 SWE-bench base image, pinned by manifest and local image
  ID, with the exact clean buggy source revision.
- A derived, pinned test environment. It installs pytest 7.4.4, py 1.11.0 and
  explicitly pinned test-framework dependencies without changing project source.
  The py package preserves the legacy `py.test` alias used by old SymPy test
  utilities; see the [upstream compatibility mapping](https://github.com/pytest-dev/py/blob/1.11.0/py/__init__.py).
- Passing buggy and fixed import/environment smoke checks. Fixed execution uses
  a disposable archive of the buggy revision with the authenticated production
  patch, and verifies patched modules import from that archive.
- Verified official reference tests: the benchmark's FAIL_TO_PASS cases fail on
  buggy code and pass after the fix, with no collection errors or skips. Bare
  SymPy test names resolve uniquely within official test-patch files. These are
  infrastructure/reference checks, not generated-model outcomes.
- A bounded supported production fix: Python source under `sympy/`, at most
  20,000 UTF-8 bytes. Unsupported cases are recorded, not silently relabeled.

All checks run in fresh bounded containers without runtime network or host
mounts. Image preparation uses at most two concurrent Docker jobs. Original
failed setup evidence is retained when a common adapter/dependency repair causes
uniform revalidation. No final generated tests are used to repair the adapter.

## Final experiment

| Setting | Both arms |
|---|---|
| Cases | Same fifty eligible issues |
| Model | gpt-5.6-luna |
| Context | Identical frozen public issue and buggy source snippets |
| Call limit | Four total calls, including reviews |
| Token limits | 60,000 input and 16,000 output per issue/arm |
| Local cost limit | $0.05 per issue/arm |
| Maximum total | 100 runs, 400 calls, $5 |
| Arm order | Alternates baseline-first / paired-first by issue |

The controller uses the existing reviewed V37 algorithm with a SymPy adapter and
a common prompt prefix clarifying that SymPy is the system under test and pytest
is the test framework. The iterative baseline revises one target. Paired revises
target and control jointly, accepting only target-fail/control-pass plus the
required in-loop semantic review. It outputs only the target. The fix is never
part of model context or revision feedback.

The final list, source contexts, prompts, schemas, algorithm source, model
settings and environment bindings must be frozen before any final generation.
The SymPy adapter permits a 60 MB ranked source corpus because the repository
exceeds the development retriever's 12 MB corpus cap. Model context remains
limited to the same three 1,800-byte snippets. Retrieval is deterministic, uses
only buggy Git blobs, and is performed once per issue for both arms.
All 100 generation runs finish and pass receipt/raw-response audit before any
generated target is evaluated against the official fix. Reference tests used in
preparation are a separate eligibility check. First runs are retained; interrupted
paid requests block resampling and require exact-response recovery/reconciliation.

The primary denominator is fifty per arm, including non-acceptance and budget
stops. Success means an accepted final target fails buggy code and passes fixed
code. Reports include exclusive/shared successes, accepted targets still failing
fixed code, unresolved fixed checks, calls/tokens/cost/latency, execution outcomes
and failure categories. A failed attempt to generate a control does not prove
that the issue admits no meaningful control. Independent semantic quality review
is reported separately and is not replaced by mechanical pass/fail.

## Commands and readiness

From the project directory, with `PYTHONPATH=src`:

```powershell
python scripts/prepare_final_sympy_batch.py --workers 2
python scripts/run_final_sympy.py freeze
python scripts/run_final_sympy.py preview
```

The preview must report ready before final execution. Preparation and freezing
make **zero model calls**. Preparation progress is in
`runs/final-evaluation/sympy_lite_50/preparation-status.json`; the final readiness
declaration is `ready.json`. Failed/incomplete checks cannot be treated as ready.

The later paid and evaluation phases are explicit:

```powershell
python scripts/run_final_sympy.py generate --provider-limit-confirmed
python scripts/run_final_sympy.py evaluate
```

The key is read privately from `.env` only for paid generation. The final journal
is **separate** at `runs/final-evaluation/sympy_lite_50/ledger.jsonl`, capped at
$5/400 calls; the development ledger and historical scores are preserved. A
provider project limit remains the independent billing backstop. The setup task
does not launch the paid phase.
