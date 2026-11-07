# First real test: readiness and safeguards

Status on 2026-10-24: the pinned pytest-7432 image passed six adapter smoke cases. An assistant-drafted pair and two live model-generated pairs reproduced a fail/pass distinction on its buggy revision, and both frozen model targets passed against the exact gold fix. A second distinct issue, pytest-7373, produced a revised model pair with target fail/control pass on buggy code and frozen target pass on fixed code. These are two issues, not a security guarantee, representative success rate, or baseline comparison.

## Verified today

- Local unit tests cover outcome decisions, malformed and empty JUnit reports, candidate oracle placement, budget boundaries, and paired metrics.
- The CLI accepts saved observations, synthetic result files, candidates for static inspection, and the bundled demo. It has no arbitrary host execution command.
- `generate-one` is an optional one-shot OpenAI adapter. Its default mode is a no-cost preview; `--send` explicitly makes one potentially billable request. The paid CLI is locked to GPT-5.6 Luna with built-in conservative price rates, uses the public-field allowlist and local budget guard, and has no automatic retries. One completed live response was statically invalid and safely left unexecuted.
- `workflow.py` has a per-issue controller for an initial pair and up to three revisions. `run-one` resolves exact approved pytest issue/image bindings from a strict local registry and runs a trusted source/environment smoke check before any paid call. The adapter has been live-verified for both pinned issues. The second issue's model pair was accepted after one revision.
- A separate no-API scripted smoke run exercised all three revisions and actual buggy-image target/control execution: three non-accepted decisions followed by acceptance on attempt four. This verifies orchestration only; the real model run required one revision.
- The append-only cross-run ledger guards both paid CLI paths at $1/40 calls by default and blocks uncertain charges. `run-one` also caps the local issue at four calls/$0.05. A provider project hard spend limit is still required because local estimates and enforcement cannot guarantee a bill.
- `container_plan.py` constructs a no-pull, no-network, no-host-mount Docker command for an immutable local image ID and can inspect a local image read-only.
- `bounded_process.py`, `container_transport.py`, and `container_executor.py` implement bounded I/O, CID-file-based cleanup, fixed in-container test execution, Git ancestry/source-tree verification, and structured JUnit return. The pinned pilot image passed six trusted smoke cases. The saved assistant-drafted pair then produced target fail/control pass on the buggy image; see `docs/PILOT_RUN_RECORD.md`.

## Required before executing generated tests

- [x] Docker Desktop Linux engine responds to a direct `docker info` check. The restricted workspace process may still lack permission to access Docker's named pipe.
- [x] Select and inspect a pinned local benchmark image. The digest-pinned image was downloaded explicitly, before the smoke test; the adapter itself never auto-pulls.
- [x] Implement and smoke-test an execution adapter around the Docker plan. It includes no host shell interpolation or mounts, network disabled, dropped capabilities, no new privileges, resource limits, bounded I/O, and targeted cleanup.
- [x] Implement and unit-test a bounded host process transport for the future adapter; this alone is not an execution gate.
- [x] Run each pair member in a fresh disposable container with the same verified buggy source tree.
- [x] Capture one structured test result per execution; missing, malformed, multiple, skipped, or collection-error reports are not accepted as target failures.
- [x] Validate pass, assertion failure, collection error, skip, timeout, and test-created file mutation in the container.
- [x] Keep benchmark fixes in a separate evaluation stage after target selection. `fixed-one` accepts the two pinned issues, requires an exact frozen run-artifact hash (or one of two historically audited pilot hashes), verifies ledger settlement and image/base binding, and pins each patch hash; no fixed data enters generation or revision feedback.
- [x] Live-test the temporary fixed-source stage in Docker, including its import-path check, and inspect the frozen target's outcome. The first two attempts were infrastructure errors (`missing_junit`); after copying the exact generated `_pytest/_version.py` environment file, the target passed. All attempts remain saved.
- [x] Use the tested public-field allowlist in `dataset.py`; it excludes `patch`, `test_patch`, hints, and golden test fields from generation context.
- [x] Confirm the current one-shot prompt builder uses only the public-field allowlist.
- [ ] When source retrieval is added, confirm it never adds fixed source or golden tests.
- [x] For the one-shot adapter, perform one live request and inspect its returned token usage and saved artifact. The code enforces a pre-call estimated cap; actual dollar cost still depends on provider pricing and may differ.
- [x] Add a persistent usage ledger so separate invocations cannot silently reset the local project guard. Timeout/unknown usage blocks later sends until reconciled.
- [x] Review and run one saved assistant-drafted candidate for the intended `--runxfail` distinction and issue alignment; this is not an API-generated result.
- [x] Run one gated live model revision and inspect its saved target/control pair, token usage, estimated cost, and buggy-image outcomes. The accepted pair changed only `--runxfail` and matched the reported failure location.
- [x] Export the accepted run to a fixed-pending JSONL issue record, then save a separate conclusive fixed-code record. The latter summarizes as one fail-pass success for this one issue.

The local Issue2Test Docker helper is a research reference, not the execution boundary for untrusted candidates: its inspected source pulls images automatically, modifies evaluation scripts and input files, and uses shell commands. Avoid calling it until a narrow, audited adapter replaces that behavior.

Container controls should be tested against the particular benchmark image. Docker documents [resource limits](https://docs.docker.com/engine/containers/resource_constraints) and [run security options](https://docs.docker.com/reference/cli/docker/container/run); options may need adjustment if the benchmark image requires writes. Any exception should be recorded before a real run.

## User action and separate readiness gates

For any **additional paid model call**, the user needs a private API key available as `OPENAI_API_KEY` and the project hard spend limit. Check the current GPT-5.6 Luna price before sending; the built-in rates must be updated if it changes. Do not paste a key into chat or commit it to Git. The initial live API path has been verified for one issue only.

For **running another live model-generated pair**, both currently pinned pytest images have passed their issue-specific gates. The user gates remain a private API key, a provider project hard spend limit, and explicit acceptance of paid requests plus generated-code Docker execution. Other benchmark issues still need separate image/source checks; no comparative effectiveness claim is supported.

