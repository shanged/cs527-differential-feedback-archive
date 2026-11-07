# pytest-7432 local pilot record — 2026-10-20

This is a **single assistant-drafted pair on the buggy revision**, not a live
OpenAI API generation run, not a revision-loop result, and not fixed-revision
validation. No API key or paid model call was used.

This dated record describes the earlier harness smoke test only. A subsequent
live model-revised pair reproduced the same issue-aligned distinction on the
buggy image; see `runs/generation/pytest-dev__pytest-7432-run-20261021T015330Z-cdc6b31a.json`.
That later pair's frozen target passed on the benchmark fix on 2026-10-24;
see `runs/results/pytest-dev__pytest-7432-fixed-20261024T060741Z-e1121357.jsonl`.

## Image and storage

- Source: official `swebench/sweb.eval.x86_64.pytest-dev_1776_pytest-7432:v2`
  manifest, pulled by immutable digest
  `sha256:8c3e3a3b9bc22d51c79424211e1e4e659d753b2f5eb6e434abf1a334dd7ef252`.
- Local project tag: `cs527-differential-feedback:pytest-7432-v2` (a second
  reference to the same layers, not an image copy).
- Docker reported 46.01 GB of image storage and 23.96 GB of build cache before
  the pull; afterward, 49.61 GB of images and the same 23.96 GB of cache.
  The measured incremental image storage was **3.60 GB**, below the user's
  40 GB project cap. This is Docker's reported logical usage; host virtual-disk
  accounting can differ.
- No pilot containers remained after the tests. No other images or cache were
  removed. `scripts/remove_pilot_image.ps1` previews exact-reference removal
  by default; `-Remove` is required to delete this image later.

## Revision verification

The image's Git HEAD is `5ab04c8f6adc19c4c2bf5eb496325d2374d1521b`, a
`SWE-bench` metadata commit on top of the issue's base commit
`e6e300e729dd33956e5448d8be9a0b1540b4e53a`. Read-only inspection found
the base commit present and no tracked source diff between base and HEAD. The
adapter was changed to require base ancestry, equal tracked trees, and a clean
working tree before running a submitted test. It uses a temporary Git
safe-directory setting inside the disposable container so the non-root user
can perform those checks.

## Isolation/outcome smoke tests

`python scripts/smoke_pilot_image.py all` ran only fixed project-authored
tests, each in a fresh container. All six matched their expected outcomes:

| Case | Observed |
|---|---|
| Pass | passed |
| Assertion failure | failed |
| Collection error | error |
| Skip | skipped |
| Test timeout | timeout |
| Attempted write under `/testbed` | rejected; test passed |

The command used the pinned image ID, network disabled, read-only root,
non-root user, dropped capabilities, no new privileges, no host mounts,
resource limits, and bounded host I/O. These checks reduce risk but cannot
guarantee that Docker or the image is free of vulnerabilities.

## Assistant-drafted candidate result

`python scripts/run_pilot_candidate.py --run` statically revalidated
`examples/pytest_7432_initial_pair.json`, then ran target and control in
separate fresh containers on the buggy image:

- Target: **failed**. With `--runxfail`, the skip summary pointed to
  `skipping.py:239` instead of the asserted `test_it.py:3` location.
- Control: **passed**. The same test without `--runxfail` retained the expected
  location.
- Differential decision: `accept_pair`.

This establishes one observed fail/pass reproduction on the buggy image for
that saved pair. It does not prove that a model API call can generate it, that
three revisions work live, that the pair passes on the fixed revision, or that
the method generalizes beyond this issue.
