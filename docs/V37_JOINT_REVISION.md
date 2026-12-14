# V37: main proposal workflow

V37 develops the proposal's joint target/control revision loop. It does not invoke
the optional protected-target repair stage. Both source files may change between
iterations; within one iteration, the control is deterministically constructed
from the returned target using one bounded input intervention.

## Changes

- Direct pytest API tests may import pytest/_pytest. Subprocess isolation remains
  available for crashes, collection and CLI behavior. V26's blanket paired-only
  driver requirement is not applied; common oracle and setup checks remain.
- Scalar, existing pytest INI and bounded inline data edits use the existing
  contrast validators. Python `True`/`False` wire spellings normalize explicitly.
- A unique `@path:filename` alias can select a literal filename directly used in a
  tmp_path-derived write/mkdir expression. Resolution produces an exact hashed
  selector before construction/review. Ambiguous paths, traversal, unsupported
  flow and stale hashes are rejected. The executed source is not projected or
  instrumented; static path normalization is only an analysis aid.
- Revision feedback includes a source-bound site menu and an explicit joint
  repair contract. Both failures should guide shared setup/logic repair. An
  unsupported edit becomes a static-repair turn, rather than an unusable response
  that ends the run. Unsupported programs can be refactored on the next turn.
- Execution, review-format repair, semantic contrast review, shared budgets,
  archived responses, deterministic saved-run audit, study collection and blinded
  official-fix evaluation retain their existing roles.

Commands: `python -m differential_feedback.cli run-one-v37 INSTANCE_ID` and
`baseline-one-v37 INSTANCE_ID`. These preview by default; live calls use the
existing live-mode flags, spend ledger and provider-limit safeguard. Study plans
can declare `validation_profile: "v37"`; frozen inputs include the new schema,
prompts, constructor and site helper. Earlier profiles remain selectable.

## Validation and limits

Seven focused tests cover joint revision after both members fail, direct imports,
canonical booleans, path alias ambiguity and unsupported flow, static-rejection
recovery, control review, tamper-resistant replay, both CLI arms and complete
study collection with review-format repair. They use scripted model/executor
responses: they verify implementation, not semantic effectiveness.

The complete offline suite passes: **743 tests** (`runs/v37-suite-final.txt`).
The seven V37 checks also pass separately after the final alias ambiguity guard.

The subsequent [matched V37 development comparison](V37_MATCHED_DEVELOPMENT_RESULTS.md)
is complete: baseline 10/13 versus paired 7/13 on full workflow success, with
10/13 each on a separate final-target mechanical diagnostic. All 746 offline
tests passed before that run. Older protected-target results remain separate.
Reviewer error, meaningful control discovery and unseen generalization remain
open research questions; no paired superiority is established.
