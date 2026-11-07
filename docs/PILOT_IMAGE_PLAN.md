# Pilot benchmark image: preparation decision

Target: `pytest-dev__pytest-7432`, buggy commit
`e6e300e729dd33956e5448d8be9a0b1540b4e53a`.

The local research build directory contains an instance Dockerfile and
`setup_repo.sh`. The script clones pytest, checks out the target commit, and
installs it in the `testbed` conda environment. The Dockerfile depends on
`sweb.env.x86_64.5d1fda9d55d65d8a4e5bdb:latest`, which is **not installed**
locally. Rather than build that dependency chain, the project explicitly
downloaded the official prebuilt pytest-7432 v2 image by immutable digest.
See `PILOT_RUN_RECORD.md` for the image ID, measured storage, smoke results,
and uninstall command.

The adapter expects `/testbed` to contain a Git checkout whose tracked source
matches that exact commit and `/opt/miniconda3/envs/testbed/bin/python` to
exist. Both were verified in the running pinned image. The image's HEAD is a
metadata-only commit above the base, so the adapter checks ancestry and
tracked-tree equality rather than requiring an identical HEAD hash. The local
image build materials are a reference, not a trusted execution
backend; the evaluator scripts in that tree must not be called directly.

## Alternative local build route (not used)

If a future run cannot use the pinned prebuilt image:

1. Choose a documented source for the missing base/environment image. Record
   its immutable digest and inspect its Dockerfile and setup steps.
2. Confirm the expected download, build time, and disk footprint. A build will
   contact external package and source repositories; it is not part of the
   current no-cost/no-network unit tests.
3. Build only the buggy instance image, then record its full local SHA-256
   image ID. Do not tag-based run, auto-pull, or mix in the gold patch.
4. Read-only inspect the image and run fixed, trusted smoke tests for one pass,
   assertion failure, collection error, skip, timeout, and filesystem mutation.
   Check the Git commit and Python executable from inside the container.
5. Only after those tests pass, connect the candidate executor to the
   one-issue revision controller. Keep fixed-revision evaluation separate.

The prebuilt image has now been pulled and tested. No local image build was
performed; the five-step build route above is retained only as a future
alternative, not as unfinished work for this pilot.
