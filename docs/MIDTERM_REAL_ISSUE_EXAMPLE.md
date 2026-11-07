# One real-issue candidate for the midterm

Status of this *original example* (2026-10-20): **assistant-drafted, statically validated, and
executed on the pinned buggy image**. Target failed, control passed, and the
classifier returned `accept_pair`. This is not an API-generated pair, an
automated revision-loop result, or fixed-revision validation.

A **separate later live model-revision run** achieved target-fail/control-pass
on the same buggy issue, and its frozen target later passed with the exact
benchmark fix. See the saved run under `runs/generation/` and the conclusive
fixed result under `runs/results/`. The earlier assistant-drafted pair in this
document has **not** been checked on fixed code.

## Source and boundary

- Dataset: local SWT-Bench Lite metadata, issue `pytest-dev__pytest-7432`.
- Public issue context is loaded by `dataset.py`; `issue-prompt` uses only issue
  ID, repository name, base commit, and problem statement. The metadata's gold
  patch, gold test, and separate hint field are not passed to the prompt.
- The issue statement itself includes a public hint about the affected pytest
  hook. This is part of the issue report, not the benchmark's gold patch.
- No repository source was supplied to this first candidate, so compatibility
  with the buggy revision's test infrastructure is still an assumption.

## Candidate

The issue reports that `--runxfail` incorrectly changes the location shown
for a skipped test. The target and control in
`examples/pytest_7432_initial_pair.json` create the same skipped test and
assert that the summary points to its skip marker. The target adds
`--runxfail`; the control omits it. Nothing else differs in the test code.

The candidate was drafted by Codex in this project session from the permitted
issue description. It was not produced by the one-shot API adapter, and there
is no refinement loop or claim that rerunning the prompt will reproduce the
same text.

After this artifact was drafted, a one-shot OpenAI API adapter was added.
This file remains the assistant-drafted candidate rather than the later
API-generated result. A container run confirmed its predicted buggy-revision
fail/pass result; see
`PILOT_RUN_RECORD.md` for evidence and limitations.

## Reproduce the static stage

From the project root in PowerShell:

```powershell
$env:PYTHONPATH = "src"
python -m differential_feedback.cli issue-prompt pytest-dev__pytest-7432
python -m differential_feedback.cli validate-candidate examples/pytest_7432_initial_pair.json
```

The validator reports `valid: true`, with one flag as the only diff and no
static findings. Static validation alone does not establish runtime behavior.
The subsequent pinned-image run observed the target fail and control pass on
the buggy source tree. It did not check the fixed revision.

## Required next for a stronger result

The isolated runner and pinned buggy-image check are complete for this single
issue. The midterm may describe the *later* live model-revised pair as a
model-generated fail-pass example, while identifying this file as the earlier
assistant-drafted smoke example. The fixed result came from evaluation only;
fixed data was not used during generation. Do not claim improvement over a
baseline or generalization from one issue.
