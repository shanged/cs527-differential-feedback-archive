# First fixed-code verification — 2026-10-24

Issue: `pytest-dev__pytest-7432`. This is **one** end-to-end example, not a
baseline comparison or estimate of method effectiveness.

## Frozen inputs and boundary

- Accepted model run: `../runs/generation/pytest-dev__pytest-7432-run-20261021T015330Z-cdc6b31a.json`
- Run SHA-256: `06796c6ed787d0b0b111086389af0ca27e841ff1b20f1117fd3d3ef1e488bc46`
- Frozen target SHA-256: `5b1972b7f1aaf867a168d0f8efe984ce776b1d7c032e758989aff124f94e660e`
- Gold fix SHA-256: `fe1bcec846085b964928724c5e75591b1e0280ef37dd9cdb7faf31a89cfcf062`
- Existing pinned Linux image: `sha256:8c3e3a3b9bc22d51c79424211e1e4e659d753b2f5eb6e434abf1a334dd7ef252`

The fixed stage is separate from generation. It reads the patch only after
the accepted target is frozen, checks the exact patch hash and base commit,
archives the base source into a disposable container tmpfs, applies the patch
there, verifies that `pytest` and `_pytest.skipping` import from that patched
tree, and runs only the frozen target. It does not modify the original image,
send model feedback, expose a host mount, or use network access.

## Attempts and outcome

1. `../runs/results/pytest-dev__pytest-7432-fixed-20261024T060618Z-cda72d35.jsonl`:
   infrastructure error, missing JUnit report. No fixed outcome inferred.
2. `../runs/results/pytest-dev__pytest-7432-fixed-20261024T060713Z-b1312499.jsonl`:
   bounded diagnostic revealed the Git archive omitted the editable install's
   generated `_pytest/_version.py` module. Still inconclusive.
3. `../runs/results/pytest-dev__pytest-7432-fixed-20261024T060741Z-e1121357.jsonl`:
   after copying only that bounded environment file into the temporary tree,
   the frozen target **passed** (exit 0, one JUnit test).

The earlier buggy run observed the same target **fail** and its control
**pass**, with failure matching the reported incorrect skip location. Thus
this one issue has an observed target fail on buggy code and pass on fixed
code. The old fixed-pending record is historical; summarize only attempt 3
as the completed issue, not all three fixed attempts as separate issues.

## Cost and storage

Fixed verification made **zero** API calls, pulled/built no image, and used
the preexisting image. Docker-reported image storage remained 49.61 GB and
build cache 23.96 GB; no pilot container remained after the run. The original
two model calls remain estimated at $0.0026438 from reported token usage.

## Remaining limits

The control's semantic minimality still needs a documented human audit. There
is no matched single-target baseline, no multi-issue sample, and no evidence
yet that differential feedback improves success rate. Docker isolation and
local cost controls reduce risk but are not guarantees of defect-free code or
provider billing.

## Second accepted run of the same issue — 2026-10-24

The user's fresh paid `run-one` invocation accepted a different model-generated
pair on attempt one: target failed and control passed on buggy code. Its
usage-based estimated cost was $0.0013643 for one model call. The run is
`../runs/generation/pytest-dev__pytest-7432-run-20261024T063521Z-ecc6dc2c.json`
(SHA-256 `86f9b56c615a25d6eece6fdf46a38641bc7f70653d3be2224d86d0baf308bb23`).
The frozen target is SHA-256
`fc4e5878e5bc803b22a14697d9786cbbb591e3bb7b37e0bf38eed958212e8fac`.

After auditing the artifact and its ledger settlement, `fixed-one` approved that
exact run hash while retaining the old approved hash and the same pinned issue,
base commit, patch, and image. The separate no-API fixed check passed (exit 0):
`../runs/results/pytest-dev__pytest-7432-fixed-20261024T064311Z-c9575c54.jsonl`.
No new image was built or pulled. The old and new records are two attempts at
**one** issue, not a two-issue sample; neither supports a comparative claim.
