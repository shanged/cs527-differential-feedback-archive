# V37 matched development comparison

The complete proposal workflow succeeds on **7/13 paired issues versus 10/13
baseline issues**. When evaluating each arm's final generated target separately,
both reach **10/13 mechanical buggy-fail/fixed-pass targets**. Paired target
generation therefore ties this baseline run mechanically, but the full paired
workflow loses three of those targets at the control/review gates.

These are fresh runs on thirteen familiar development issues, not unseen final
evaluation. No independent human quality judgment is supplied. Mechanical
fail/pass does not establish issue relevance or semantic control validity.

| Measure | Baseline | Paired |
|---|---:|---:|
| Full accepted workflow, buggy fail / official fixed pass | 10/13 | 7/13 |
| Final-generation target diagnostic, independent of acceptance | 10/13 | 10/13 |
| Accepted on buggy code | 12/13 | 7/13 |
| Accepted target still fails the official fixed code | 2 | 0 |
| API calls, including reviews | 33 | 40 |
| Generation calls / review calls | 18 / 15 | 25 / 15 |
| Local token-usage estimate, USD | $0.049903 | $0.087693 |
| Recorded model latency, seconds | 194.389 | 294.216 |
| Recorded generation test runtime, seconds | 48.92 | 62.67 |

The primary outcomes have six shared wins, four baseline-only wins, one
paired-only win (7432), and two shared failures. The target-only diagnostic has
nine shared wins, one baseline-only win (6202), one paired-only win (7432), and
two shared failures. Diagnostic successes never replace primary paired scores.

| pytest issue | Baseline workflow | Paired workflow | Baseline final target | Paired final target |
|---|---|---|---|---|
| 5221 | Success | Rejected | Fail/pass | Fail/pass |
| 5227 | Success | Success | Fail/pass | Fail/pass |
| 5262 | Success | Success | Fail/pass | Fail/pass |
| 5495 | Fixed still fails | Rejected | Fail/fail | Fail/fail |
| 5631 | Success | Success | Fail/pass | Fail/pass |
| 5692 | Success | Rejected | Fail/pass | Fail/pass |
| 5787 | Rejected | Rejected | Buggy passes | Fail/fail |
| 6197 | Success | Success | Fail/pass | Fail/pass |
| 6202 | Success | Rejected | Fail/pass | Buggy passes |
| 7168 | Success | Rejected | Fail/pass | Fail/pass |
| 7373 | Success | Success | Fail/pass | Fail/pass |
| 7432 | Fixed still fails | Success | Fail/fail | Fail/pass |
| 8365 | Success | Success | Fail/pass | Fail/pass |

The three successful paired final targets excluded from the primary score are:

- **5221:** both target and control fail after revision. The checkpoint reviewer
  aligns the target but rejects the control. The final target passes the fix;
  the missing passing control remains a real workflow limitation.
- **5692:** initial static rejection, then both members fail on two executions.
  The final target passes the fix, but no passing control is achieved.
- **7168:** the generated pair mechanically has target fail/control pass, but
  the reviewer rejects target alignment. Another request cannot be reserved
  within the declared budget. The final target mechanically passes the fix;
  this does not prove that the semantic rejection was wrong. The original
  reviewer verdict is preserved.

Other paired failures remain distinct: 5495 encounters a semantic-control veto
and an invalid citation response, and its final target still fails the fix;
5787 is rejected for alignment and its final target still fails the fix; 6202
has repeated unsupported-edit rejections and its final target passes buggy code.
Four paired runs stop with the generic review-budget-exhausted status, but this
does not mean four useful, valid pairs were merely waiting for review. The
per-event evidence above distinguishes control failures from review failures.

Paired generation has eight static rejections versus one for baseline, and
three invalid review responses. These observations identify construction and
review efficiency as remaining weaknesses. They do not establish that increasing
money alone would resolve them. No algorithm or acceptance threshold was changed
in response to these outcomes.

## Execution and integrity

The predeclared plan/protocol uses one fresh run per arm on all thirteen approved
pytest issues, alternating arm order by issue, with the same model, exact buggy
image, public issue and source context. All thirteen source-context pairs match.
Each arm has four total API calls, 60,000 input tokens, 16,000 output tokens and
a $0.05 local cap, with reviews charged to the same allowance. Total maximum was
104 calls/$1.30. There were no warm starts, cross-arm response reuse, outcome-based
replacement runs or prompt/constructor/scoring changes during the study.

All 26 first generation artifacts were completed and hash-bound before any
official-fix execution. Both tests remained jointly revisable during generation.
The secondary target diagnostic runs afterwards with no API calls and selects
only the final generation target, never an earlier successful candidate. Targets
already passing buggy code cannot succeed and do not need a fixed execution.

Actual usage is **73 new calls**, with a cumulative-ledger estimate increment of
**$0.13759550**. Rounded per-run analysis sums to $0.137593; the difference is
rounding, not another request. Cumulative ledger: **980 calls/$1.92895995**, no
pending charge. This uses the existing $5 development allowance; the separately
authorized final-evaluation allowance remains untouched.

All 746 offline tests passed before the live run. Every one of the 73 raw provider
responses replays against its saved analysis; requests, review evidence and state
transitions reconstruct. All 26 selected runs and result receipts pass study
collection audit. The secondary artifact sources also match the final-generation
hashes and generation-completion barrier. All 54 generation implementation files
are archived with their declared hashes. A report-only correction removes stale
V26 mandatory-subprocess boilerplate for V37; it changes no generation, scoring
or historical-profile output.

Artifacts:

- [Declared protocol](../config/studies/v37_matched_dev.protocol.json)
- [Audited primary report](../runs/comparison/v37_matched_dev/report-mechanical.md)
- [Final-target diagnostic](../runs/comparison/v37_matched_dev/target-diagnostic/summary.json)
- [Raw-response replay and integrity verification](../runs/validation/v37-matched-verification.json)
- [Rejected-pair event breakdown](../runs/comparison/v37_matched_dev/rejected-pair-breakdown.json)

Baseline remains stronger on the complete workflow in this single comparison.
Paired has useful target generation and one exclusive success, but control
discovery and review/budget overhead still reduce delivered results. Neither the
mechanical tie nor the seven accepted pairs establishes a general paired benefit.
