# V20: bounded local pytest argv support

Declared 2026-11-23 before paid v20 calls. The v19 JUnit pair lost all three
generations to control_shared_structure_changed because its supported pytest
option group was stored in a local argv variable. V20 changes the contrast
validator, retaining v19 prompt bytes, retrieval, checkpoint scheduling, model,
four-call/token/cost limits and the corrected fixed-source guard.

An eligible binding is a list/tuple assigned to one local name, read exactly
once by the immediately following direct subprocess pytest call. Aliases,
mutation, reassignment, delayed use, reflection and explicitly shadowed modules
are not normalized. Only comparison AST copies change: the entire argv moves
to its sole call and the assignment receives an identical marker in both trees.
All argv items, other arguments, setup, operations and assertions remain checked.
Original source still undergoes the unchanged semantic/oracle checks and runs
unchanged in containers. This bounded structural support is not control-validity
proof or whole-program alias analysis.

Offline replay of all fifteen v19 paired generation candidates recovers only
the three observed JUnit rejections; no other candidate changes validity. The
archive is runs/validation/v20-archived-contrast-replay.json. That is a static
compatibility result, not an execution or fail-pass improvement.

Run one fresh baseline and one fresh pair on the implicated development-exposed
JUnit issue, 5692. Retain both first results and fixed-check only a frozen accepted
target. This is a focused regression probe, not a general-effectiveness sample.
The subsequent v21 comparison uses all eight approved cases to evaluate grounded
repository context separately. No old target is rewritten or resampled.

Maximum eight new calls/$0.10. Starting ledger: 270 calls/$0.558118 local debits,
no pending request. Across both declared v20 and v21 studies, maximum 72 calls/
$0.90 fits 400-call/$1.50 cumulative guards. Only the call cap grows from 300;
the dollar cap stays unchanged, within the authorized $5 development allowance.
Separate final-evaluation allowance remains untouched. No image pull/build is
needed. Freeze inputs and pass tests/no-cost preflight before any paid call.

## Observed result

All 613 offline tests passed before freezing either study. The archived contrast
replay changed only the three v19 JUnit candidates among fifteen paired
generations. All eight real-image v21 retrieval checks passed separately before
generation; the 17 older summaries/reports and 13 calibration sets replayed
unchanged.

The focused live comparison retained both first arms: baseline **1/1** confirmed
fail-pass, pair **0/1**. All four generated candidates passed static checks.
The pair used two generations and two early target reviews (one misaligned,
one aligned), but neither generation produced a passing control. This fixes an
admission defect without demonstrating an effectiveness gain. Eight calls cost
$0.01378205 in conservative local estimates. Both arms' raw response analyses
replay exactly; four review calibration packets remain unjudged.

An audit was mistakenly run concurrently with the first paid call and briefly
held the ledger lock during settlement. The complete provider response was
already durably archived. Recovery verified its original wire hash against the
reconstructed payload, exact payload equality, response/issue binding and known
usage; it settled the original request normally and replayed that exact response
without another reservation or API call. Subsequent calls used the normal sender.
No candidate was resampled. The original failure record and recovery script/log
remain in runs/validation and runs/generation/request_records. The recovered
first-call latency is unavailable: its recorded replay latency must not be used
for latency comparisons. Cost, content and call counts retain original usage.
Ledger audits are now kept sequential with paid generation.

Reports: runs/comparison/v20_bound_argv/report-mechanical.md and
report-diagnostics.md. Raw replay: api-journal-audit.json. The earlier protocol
declaration above remains preserved.
