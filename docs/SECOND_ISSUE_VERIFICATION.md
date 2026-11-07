# Second real issue verification — 2026-10-24

Later update on the same date: the user ran the two-call model generation
workflow, and its revised target/control pair passed the buggy-code gate. The
frozen target also passed the separate fixed-code check. See
`SECOND_MODEL_RUN.md`. The offline-only statements below describe the earlier
verification stage, not the current project status.

Selected SWT-Bench Lite issue: `pytest-dev__pytest-7373`, from
`pytest-dev/pytest`. Its public report describes an incorrectly cached string
`skipif` condition: two test modules use the same condition string but have
different module globals. The first should skip and the second should run;
the buggy revision skips both. This two-module interaction is a more demanding
test-generation target than the first `--runxfail` option difference, but it
does not guarantee that a model will need revisions.

## Pinned inputs and disk

- Public benchmark base commit: `7b77fc086aab8b3a8ebc890200371884555eea1e`.
- Official prebuilt image reference:
  `swebench/sweb.eval.x86_64.pytest-dev_1776_pytest-7373@sha256:0e5b13193f2da19007126d1828b7da0de608aea304caaee24c5014276451a8e0`.
- Local Linux/amd64 image ID: the same `sha256:0e5b...51a8e0`; Docker reports
  3,837,048,008 bytes for the image.
- Docker image storage: 49.61 GB before pull, 53.45 GB after pull/checks,
  an increase of about 3.84 GB. Build cache stayed 23.96 GB. This is below
  the user's 60 GB *incremental project* cap; no unrelated data was removed.
- Dry-run cleanup: `scripts/remove_second_image.ps1`. Only `-Remove` deletes
  the exact verified image reference; neither script run nor this check did so.

## No-API checks

1. `verify-issue pytest-dev__pytest-7373` returned
   `ready_for_live_buggy_run=true` after checking the local image, expected
   Git ancestry/source content, and a trusted standalone pytest smoke test.
2. This official image changes regular-file executable bits between the base
   commit and image HEAD. The source verifier now accepts **only** such
   100644/100755 changes when the complete Git blob IDs match. It still
   rejects content/addition/deletion/type changes and tracked working-tree
   edits. A negative test with the base commit's parent returned
   `revision_mismatch`; the original pytest-7432 image also still passes.
3. The human-written `examples/pytest_7373_issue_probe.py` produced one
   pytest assertion failure on buggy code: its nested run showed `2 skipped`
   instead of the required `1 passed, 1 skipped`.
4. The exact same probe passed (exit 0) with the benchmark fix applied only
   inside disposable container storage. The gold patch SHA-256 is
   `1bba788edb0fbb9bdc5dbfe0b0bc0010211897a71d4a495b357ce73f4fef67ab`.
   The probe source SHA-256 is
   `f1edbca987db466a8627826c0f7ea21298de792c4a5b77aa348cf1b0864e60f6`.
5. The `run-one` preview succeeds with `will_send=false`, at most four model
   calls, and the existing $0.05 per-issue/$1 shared local guards. No API key
   was used; zero API requests were sent. No probe container remains.

This manually drafted probe verifies the issue and environment only. It is
**not** a model-generated pair, is never sent to the model, and must not be
counted as a differential-method success. The live model path has not yet run
for this issue. The user must explicitly opt into a potentially paid run.
The fixed CLI now supports this second pinned issue: it verifies the exact
benchmark patch SHA-256, approved image/base binding, settled spend ledger,
and a frozen accepted-run digest before testing only the model target. A
mocked CLI regression test covers the second binding; the actual hand-written
probe was rerun on buggy and fixed code and again failed/passed respectively.
This does **not** constitute a model-generated result for this issue. A paid
`run-one` call, candidate review, and then `fixed-one` on that accepted
artifact are still needed to claim a second issue-level fail-pass result.
