# Two prospective issue environments — 2026-11-07

These are **human-written, no-API harness probes** for issues selected before
any model call. They are not generated-test successes. The probes never enter
generation prompts or revision feedback.

| Field | Pytest-7168 | Pytest-5221 |
|---|---|---|
| Reported behavior | internal pytest error when `__repr__` raises while reporting another failure | `pytest --fixtures` omits scope for a module-scoped fixture |
| Base commit | `4787fd64a4ca0dba5528b5651bddd254102fe9f3` | `4a2fdce62b73944030cff9b3e52862868ca9584d` |
| Pinned Linux image ID | `sha256:366912c016c578c45662a842d305fbd94ab8e7b5ccc6328fab388d4e7dda66d8` | `sha256:c190b1e0539cef0e292e5c6e6219734f298d1bdee17189e497c5b116d8c0ca7f` |
| Pinned patch SHA-256 | `6461134e72ddd5997decb656090500402441f32d12bc9f583a9bce0e2f3e806b` | `be5549ceff2ee5643ad3743e8919241e16ebf9549c79c68cd56a0ee3aaaf666b` |
| Human target SHA-256 | `a6353c167b4d180e2dc4977b925ae1bb62b7734a5dbcb70fa56ee0de1c47b8cf` | `f25f63d947402a0f9bf10171692a1ff026b0448460f64a10a20947b37a297267` |
| Human control SHA-256 | `d45334dcb80b6ae05dddfd35cace53059cd58a31323f0593407faeb240f5aeea` | `8d4cfed79d7c436742d33b5f39b3e75b07c6183b162252777b25d0593880b5f6` |
| Buggy target / control | failed, exit 1 / passed, exit 0 | failed, exit 1 / passed, exit 0 |
| Fixed target | passed, exit 0 | passed, exit 0 |

For 7168, the two nested tests differ only in `__repr__`: the target raises,
while the control returns a safe string. Both still have the same failing
attribute access and outer oracle for absence of `INTERNALERROR`. For 5221,
the only trigger change is fixture scope `module` versus `function`; each
checks the corresponding `--fixtures` line. The control oracle differs
because function scope is the unlabeled default. This is a plausible control,
not a semantic-minimality proof for future model output.

Both images passed `verify-issue` (`ready_for_live_buggy_run=true`). The exact
gold patches were applied only in disposable fixed-code containers. The
shared `scripts/verify_candidate_issue.py` reproduces all three outcomes per
issue with `--run`; default invocation is a no-container preview. Image
storage rose from 55.11 GB to 56.77 GB when the second candidate image was
added, under the user's 60 GB Docker image ceiling. Build cache stayed
23.96 GB; no running containers remained after checks. No model request was
made. The local Docker adapter never pulls or builds an image automatically.
`scripts/remove_prospective_images.ps1` previews exact-image cleanup by
default; `-Remove` removes only these two references after checking their IDs
and absence of dependent containers. Keep the images until paid runs finish.
