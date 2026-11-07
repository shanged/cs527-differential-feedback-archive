# Offline baseline pipeline smoke — 2026-11-07

This is a **scripted execution check**, not a model-generated baseline result
or a new benchmark success. It reuses the previously saved, ledger-audited
pytest-7432 pair only as two known local test sources. The script presents the
pair's passing control source as a single target for three iterations, then
the pair's failing target source on iteration four. The baseline controller
receives only single-target candidates and its own buggy-revision outcomes.

Command, after Docker Desktop's Linux engine is running:

```powershell
$env:PYTHONPATH = 'src'
python scripts/smoke_baseline_pipeline.py
python scripts/smoke_baseline_pipeline.py --run
```

The default command is a preview. The explicit run uses four fresh disposable
buggy-code containers and one disposable fixed-code container, with the pinned
local image ID. It performs no model request, image pull, or build. The
benchmark patch is loaded only after the scripted revision controller stops.

Observed on 2026-11-07:

| Check | Result |
|---|---|
| Audited source run SHA-256 | `06796c6ed787d0b0b111086389af0ca27e841ff1b20f1117fd3d3ef1e488bc46` |
| Four buggy-code outcomes | passed, passed, passed, failed |
| Baseline controller status | `accepted_on_buggy_revision` |
| Fixed-code frozen target | passed, exit 0 |
| Provider requests | 0 |
| Image/build storage before and after | 53.45 GB images; 23.96 GB build cache |
| Running containers after | 0 |

This verifies the same target-execution and fixed-patch machinery used by the
future baseline path, including the three-revision boundary. The scripted
responses do not measure whether the model can generate or improve a target.
The later paid baseline must remain a separate labeled experiment.
