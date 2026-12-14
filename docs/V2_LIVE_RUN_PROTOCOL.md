# Four-issue v2 live-run protocol

This document fixes the execution order before any paid v2 request. The issue
set is `config/studies/v2_four_issue.plan.json`, whose SHA-256 before live
runs is `5250b003443870a88b0c9aa7f88e3dcdbb7d82ae17d2bc5b2ea8cafbfc746901`.
The four issues and both arms are included regardless of outcome. The first
saved run for each issue and arm is the study run; a later retry cannot replace
it. V1 pilot artifacts are excluded.

| Order | Issue | Arm | Generation command |
|---:|---|---|---|
| 1 | pytest-dev__pytest-7432 | baseline | `baseline-one-v2` |
| 2 | pytest-dev__pytest-7432 | differential | `run-one-v2` |
| 3 | pytest-dev__pytest-7373 | differential | `run-one-v2` |
| 4 | pytest-dev__pytest-7373 | baseline | `baseline-one-v2` |
| 5 | pytest-dev__pytest-7168 | baseline | `baseline-one-v2` |
| 6 | pytest-dev__pytest-7168 | differential | `run-one-v2` |
| 7 | pytest-dev__pytest-5221 | differential | `run-one-v2` |
| 8 | pytest-dev__pytest-5221 | baseline | `baseline-one-v2` |

Preview one arm with `python scripts/run_v2_arm.py INSTANCE_ID ARM`. To run it,
use `python scripts/run_v2_arm.py INSTANCE_ID ARM --live
--provider-limit-confirmed`, where `ARM` is `baseline` or `differential`.
The launcher passes the CLI's three live flags: `--send`,
`--execute-generated`, and `--confirm-provider-limit`. The last flag is a
user confirmation that an OpenAI Platform project hard spend limit is active;
the local program cannot inspect that setting. The launcher reads the key
from a single `OPENAI_API_KEY=...` line in the ignored `.env` file and sends
it only through the child process environment. Do not paste the key into a
command line or chat. The local ledger currently has no pending request and caps the whole
project at $1 and 40 calls. Each arm caps itself at four calls, 60,000 input
tokens, 16,000 output tokens, and a $0.05 usage estimate. Provider billing and
hard-limit enforcement remain authoritative.

After each generated artifact, run `finalize-one` on its exact path. For an
accepted buggy run, use `--execute-generated` to check the frozen target on
the pinned fixed revision. For a rejected run, `finalize-one` writes the
audited rejected result without a fixed check. Keep infrastructure or fixed
check failures visible; do not select a later favorable generation run.

After all eight arms have results, use `prepare-study ... --write`, then
`collect-study` on the emitted manifest. The collector checks matching
buggy-source context across v2 arms. Quality review can be added later with
`collect-study --reviews`; that creates a separate review-hash summary and
leaves mechanical `summary.json` intact.

This is a selected, previously studied four-issue sample, not a representative
estimate of state-of-the-art performance. All eight arms were run on 2026-11-10
in the declared order, finalized on the fixed revisions, and collected under
`runs/comparison/v2_four_issue/`. See `docs/V2_RESULTS.md`. The
separate-context AI issue-alignment and control-applicability review is
complete; human review remains a separate judgment.
