# Pilot Issue Selection

Update on 2026-10-24: `pytest-dev__pytest-7373` was selected as the second
real issue and its pinned environment passed a no-API source smoke check. A
human-written probe failed on buggy code and passed with the benchmark fix;
the model has not been run on it. See `SECOND_ISSUE_VERIFICATION.md`.

Status update (2026-10-20/21): the first issue, `pytest-dev__pytest-7432`,
has an issue-aligned live model-generated target-fail/control-pass result on a
pinned buggy image. Fixed-revision verification is pending; issues 2-5 have
not been run. The ranking and stop rule below are the original pilot plan.

## Scope decision

Use one repository for the first pilot: `pytest-dev/pytest`. This reduces environment variation while retaining several bug types with plausible target/control distinctions. The local SWT-Bench Lite metadata and Docker build artifacts contain twelve pytest issues.

## Proposed first five

| Priority | Instance | Target condition | Candidate control condition | Why useful |
|---:|---|---|---|---|
| 1 | `pytest-dev__pytest-7432` | report a skipped test with `--runxfail` | same test without `--runxfail` | exceptionally small CLI-option delta and explicit expected output |
| 2 | `pytest-dev__pytest-5413` | stringify a multiline exception captured by `pytest.raises` | stringify the underlying exception value, or use a single-line exception | clear output oracle and small API/condition change |
| 3 | `pytest-dev__pytest-7168` | exception occurs while the object's `__repr__` also raises | same failing access with a safe `__repr__` | tests whether the failure is specifically caused by broken representation |
| 4 | `pytest-dev__pytest-7373` | same string skip condition evaluated in modules with different globals | equivalent setup without the cross-module cache collision | natural pair but requires two-module setup |
| 5 | `pytest-dev__pytest-5221` | non-function-scoped fixture shown by `--fixtures` | function-scoped fixture shown by the same command | clear scope-based delta, though output matching may be version-sensitive |

## Deferred pytest issues

- `pytest-dev__pytest-8365`: requires simulating an OS/domain username and may be platform-sensitive.
- `pytest-dev__pytest-5692`: XML timestamp/hostname values introduce nondeterminism and need careful oracle design.
- `pytest-dev__pytest-5495`: primarily concerns assertion-message quality; semantic success criteria are less crisp.
- `pytest-dev__pytest-8906`: involves interpreter-version syntax and environment control.
- `pytest-dev__pytest-9359`: output-formatting issue whose full issue statement and oracle need closer inspection.
- `pytest-dev__pytest-5227`: logging-format expectations can be version/configuration sensitive.
- `pytest-dev__pytest-7490`: requires inspection before judging control applicability.

## Pilot order and stop rule

1. Start with `pytest-dev__pytest-7432` as the harness smoke test.
2. Continue with 5413 and 7168.
3. Add 7373 and 5221 only after the first three execute reliably.
4. If the harness consumes more than one work session without a successful smoke test, narrow the midterm demonstration to the local vertical slice and report Docker integration as the main challenge.

## Leakage rule

Gold patches and gold tests may be used only to validate the harness and to understand the benchmark after a generation run. They must not be included in LLM generation prompts, candidate revision feedback, or manual construction of experimental candidates.

