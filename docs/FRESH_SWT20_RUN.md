# Running the prepared 20-issue study

Completed and independently re-audited: baseline 15/20, paired 9/20. All 40 arm
records and 123 returned requests verify; local estimated cost $0.2504881. No
pending charge or active execution lock. The launch instructions below are
preserved for reproducibility; running them again will audit/reuse completed
records rather than create a new repetition.

Frozen on 2026-11-29; subsequently started in the background at the user's
request. The first arm generation and three settled requests were verified.
Check the live log/status for current progress before launching another copy.
All 20 pinned Linux images passed the final preflight.

The active launch uses the Python entry point directly because Windows
PowerShell's script policy blocked the initial `.ps1` launch. No policy was
changed. Keep the computer awake and Docker Desktop running; this detached
launch does not require an open terminal. Its PID is in the study directory's
`background-launch.json`.

Start generation, fixed evaluation and the final audit from PowerShell:

```powershell
& "C:\Users\edrus\Documents\CS527\differential-feedback\scripts\run_fresh_swt20.ps1"
```

Keep Docker Desktop running and the terminal open. Python/Docker run independently
of Codex. The launcher prints issue/arm progress, request start/completion,
execution outcomes and local budget consumption, and appends
`runs/fresh-swt20-live.txt`.

No-API status check:

```powershell
& "C:\Users\edrus\Documents\CS527\differential-feedback\scripts\run_fresh_swt20.ps1" -Phase preview
```

Direct Python alternative (without automatic console logging):

```powershell
python "C:\Users\edrus\Documents\CS527\differential-feedback\scripts\run_fresh_swt20.py" run --provider-limit-confirmed
```

The launcher retains the provider-limit confirmation already given. The existing
project `.env` is read only when paid generation starts. Preview, preparation,
preflight and audit do not read the API key.

| Setting | Frozen value |
|---|---|
| Issues/arms | 20 fresh development issues, baseline and paired; 40 runs |
| Model | gpt-5.6-luna, same configuration/rate estimates as before |
| Candidates | Initial candidate plus at most three revisions per arm |
| Reviews | Separate from revisions; one bounded review-format repair |
| Per-issue dollar/call cutoff | None; the 12-call envelope is derived from the algorithm |
| Per-request token bounds | 60,000 input / 4,000 output, as before |
| Global safety ceiling | $3 in conservative local accounting |
| Fixed evaluation | After all 40 generations/reviews finish and audit |

The $3 allowance fits previous authorizations: prior development accounting is
about $1.929, and all prior local accounting about $6.512. Adding $3 stays below
both $5 development and $10 combined allowances. The old conservative HTTP503
debit remains included; these are not provider-billed totals.

This is not a worst-case completion guarantee. Forty arms at every token maximum
could total $9.504. The runner reserves room for a full arm envelope ($0.2376)
before starting it. If insufficient global allowance remains, it stops between
arms and retains the partial batch. It does not report a complete-batch score
or apply an arbitrary four-total-call/per-issue spending gate.

## Records and integrity

Frozen inputs/source and future outputs are in:
`runs/development-evaluation/fresh_swt20_20261129_v1/`.

The repaired package is explicitly loaded and hash-bound. Prompts, model,
stopping policy, case order, contexts, images, reference metadata and prior
financial receipts are frozen. All 40 actual initial requests were intercepted
before dispatch during tests and matched their frozen hashes. Inputs contain
only the current public issue and buggy source, not prior candidates or fixed
outcomes. Provider response IDs cannot be reused within/from prior studies.

Completed arms are audited and skipped during ordinary resumption. Uncertain
charges, orphan replies or changed inputs/source stop execution without automatic
paid retries or resampling. Preserve the records and inspect the stop reason.
An execution lock prevents duplicate controllers for this study.

On completion, `summary.json` contains overall/per-repository comparisons,
accepted/fixed-failure counts, stop reasons, tokens/calls, local cost estimates
and timings. Raw requests/responses, candidates, buggy/control observations,
fixed results and successful target exports remain available.
`postrun-verification.json` records the final audit.

Validation: 789 existing tests and 22 focused checks pass, including helper
parity, money/uncertainty guards, zero-API/idempotent freezing, tamper rejection,
the 40-generation barrier, correct 40-arm denominator and fixed execution only
of accepted targets. This is development testing, not a final held-out study
after the results inform further tuning.
