# First live model-generated pair: completed pilot and repeat-run guide

The first one-shot API candidate failed static validation and was **not
executed**. The prompts and validator were tightened; the user then resumed
that saved attempt. One new model revision produced a valid pair whose target
failed and control passed on the pinned buggy image, matching the reported
skip-location issue. The integrated one-issue path has now been live-tested,
but the accepted target has **not** been evaluated on the fixed revision.
The commands below are retained for reproducibility and optional future runs;
there is no need to repeat a paid call for the current midterm evidence.

## Before the paid request

1. In the [OpenAI Platform](https://platform.openai.com/), create or select an
   API project with access to `gpt-5.6-luna`. This model is not supported on the
   API free tier according to its [model page](https://developers.openai.com/api/docs/models/gpt-5.6-luna).
2. Set a small **project hard spend limit**, not merely an alert. OpenAI notes
   that hard-limit enforcement is not instantaneous, so it is a backstop rather
   than a mathematically exact cap: [spend-limit guidance](https://developers.openai.com/api/docs/guides/spend-limits).
3. Create a project API key. Keep it out of chat, source files, command history,
   and Git. The code reads only `OPENAI_API_KEY` from its process environment.
4. Recheck [current model pricing](https://developers.openai.com/api/docs/models/gpt-5.6-luna).
   On 2026-10-18 the listed Standard rates are $0.20/M uncached input,
   $0.25/M cache-write input, and $1.20/M output. The command below uses
   $0.25/M input as a conservative local estimate; it is not a guaranteed
   charge. See the [project cost estimate](COST_ESTIMATE.md) before funding a
   larger experiment. These rates are fixed in the first-run code; update the
   code and tests if official pricing changes.

## Run in a fresh PowerShell session

Open PowerShell in `C:\Users\edrus\Documents\CS527\differential-feedback`:

```powershell
$env:PYTHONPATH = "src"
python -m differential_feedback.cli generate-one pytest-dev__pytest-7432
```

The preview should say `"will_send": false`. If its estimate is under the
configured $0.01 threshold and you accept the possible charge, enter the key
through a hidden prompt and send exactly one request:

```powershell
$env:OPENAI_API_KEY = [System.Net.NetworkCredential]::new("", (Read-Host "OpenAI API key" -AsSecureString)).Password
try {
    python -m differential_feedback.cli api-doctor
    python -m differential_feedback.cli generate-one pytest-dev__pytest-7432 --send
} finally {
    Remove-Item Env:OPENAI_API_KEY -ErrorAction SilentlyContinue
}
```

The command prints the path to an ignored JSON artifact under `runs/generation/`.
Inspect its `valid`, `error`, `usage`, and estimated cost fields. A valid static
candidate still requires manual review and later isolated benchmark execution.
The command makes **one request per invocation** and never retries by itself;
do not rerun blindly after a timeout because the first request may have been
billed. Do not paste the key or artifact's full generated code into an
untrusted place.

If a request returns HTTP 429 or times out, stop. The spend ledger reserves
before transport and leaves the request pending until usage is known or a
specific, manually reviewed reconciliation is recorded. Do not delete or edit
`runs/generation/ledger.jsonl` to bypass this guard. HTTP errors now show only
the provider's short machine-readable error code when present; never paste a
key or raw authorization header into a report.

For the fuller midterm pilot, inspect the no-cost preview first:

```powershell
python -m differential_feedback.cli run-one pytest-dev__pytest-7432
```

If a previous `generate-one` response completed but failed static validation,
you can reuse that saved result as attempt 1. This avoids paying for another
initial generation. The command rechecks the saved candidate with the current
validator and requires its request ID, model, issue, usage cost, and response ID
to match a settled entry in the local spend ledger. It never runs the invalid
saved code. Preview the next *revision* request at no cost:

```powershell
python -m differential_feedback.cli run-one pytest-dev__pytest-7432 --resume-artifact .\runs\generation\pytest-dev__pytest-7432-20261021T013656Z-e8a0b23c.json
```

This preview should show `"resuming_prior_attempt": true`, `"will_send": false`,
and `"max_calls": 3` for the remaining revision requests. Do not edit the saved
artifact or spend ledger to force a match. Without `--resume-artifact`, `run-one`
still starts with a new initial generation and permits up to four new calls.

Once the provider hard spend limit and key are in place, the live command is:

```powershell
$env:OPENAI_API_KEY = [System.Net.NetworkCredential]::new("", (Read-Host "OpenAI API key" -AsSecureString)).Password
try {
    python -m differential_feedback.cli run-one pytest-dev__pytest-7432 --send --execute-generated --confirm-provider-limit
} finally {
    Remove-Item Env:OPENAI_API_KEY -ErrorAction SilentlyContinue
}
```

Those three flags authorize up to four paid GPT-5.6 Luna calls and execution of
the returned tests in isolated Docker containers. The local issue cap is $0.05;
the append-only cross-run ledger defaults to $1/40 calls and refuses further
sends after a timeout or unknown charge. These are local estimates and guards,
not a guaranteed bill. Do not use `--confirm-provider-limit` unless the provider
project **hard** limit is actually configured. The pinned image must still be
installed; the command never pulls it automatically. The first live result was
inspected; it supports only the one-issue buggy-image claim, not broad
reliability or fixed-revision success.

To use the saved invalid attempt instead, add the same `--resume-artifact` path
to the live `run-one` command. That still requires all three safety flags and a
private key. It permits at most **three new paid revision calls** and does not
execute the saved invalid candidate. A successful revised candidate is run in
the isolated buggy-revision container; fixed-revision validation is still
future work. Inspect the preview and manually review the eventual run artifact.
