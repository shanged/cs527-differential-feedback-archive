# Preparing another real SWT-Bench issue

Current scope: additional `pytest-dev/pytest` issues using the verified
`pytest_standalone_v1` runner. This is not a general runner for every SWT-Bench
repository. No batch execution, image pull, or API call is automatic.

The steps below have been completed for `pytest-dev__pytest-7373`; see
`SECOND_ISSUE_VERIFICATION.md` for the offline checks and `SECOND_MODEL_RUN.md`
for its later two-call model run and conclusive fixed-code result. They remain
the checklist for any later issue.

1. Select one issue from the local SWT-Bench Lite metadata. Review its public
   issue text, repository, and full base commit. Do not put the gold patch,
   gold tests, or fixed source in the model's generation context.
2. Identify a compatible Linux image from a trusted benchmark source. Inspect
   it and record its **complete local `sha256:` image ID**, not a mutable tag.
   Check the image and source revision independently. The registry only accepts
   `pytest-dev/pytest` and a full commit. Do not register an image merely to
   bypass the preflight.
3. Keep incremental project-related Docker storage below the user's **60 GB
   hard cap**. Measure before and after any *manual* image acquisition with
   `docker system df`; Docker image `Size` alone is not unique added disk usage.
   Current code never pulls/builds images or deletes unrelated Docker data.
4. Add exactly one reviewed binding to `config/approved_issues.json`. Its
   fields are `instance_id`, `repo`, `base_commit`, `image_id`, and
   `runner="pytest_standalone_v1"`. The registry rejects unknown fields,
   duplicate IDs, mutable tags, non-pytest repositories, and malformed hashes.
5. With Docker Linux engine running, execute
   `python -m differential_feedback.cli verify-issue INSTANCE_ID`. This
   checks the local image ID, Linux OS, benchmark base tree, and a trusted
   standalone pytest smoke test. It sends **no API request**. If
   `ready_for_live_buggy_run` is false, stop and diagnose before spending.
6. Run `python -m differential_feedback.cli run-one INSTANCE_ID` for a no-cost
   prompt/cost preview. For a live run, privately set `OPENAI_API_KEY`, confirm
   a provider project hard spend limit, then explicitly pass `--send
   --execute-generated --confirm-provider-limit`. The live command repeats
   the trusted image/source smoke test before its first potentially billable
   request. It permits one initial call plus at most three revisions, subject
   to a $0.05 local per-issue budget and the shared $1 journal. These are
   *local estimates/guards*, not exact billing ceilings; provider hard-limit
   enforcement is not instantaneous.

For the two pinned issues, `run-one` now freezes each newly accepted run with
an exact `.sha256` sidecar. Keep that file beside the JSON artifact. After
manually inspecting an accepted buggy-code pair, run `fixed-one RUN_ARTIFACT`
for a no-API preview, then `fixed-one RUN_ARTIFACT --execute-generated` to
test only the frozen target against that issue's SHA-pinned gold patch in a
disposable container. The fixed stage also rechecks ledger settlement and the
image/base binding; no gold patch enters generation or revision. The control's
semantic minimality, matched baseline, and multi-issue statistics remain open
work. Pytest-7373 now has a model-generated pair and fixed outcome; this does
not establish a representative success rate.

Never paste an API key into chat, commit one, or place one in the registry.
Treat benchmark text and model-generated code as untrusted. Docker's
no-network, no-host-mount, read-only, non-root, resource-limited execution
reduces risk but cannot guarantee perfect containment.

OpenAI's [spend-limit guidance](https://developers.openai.com/api/docs/guides/spend-limits)
explains why the project hard limit is an independent backstop and why it may
slightly overshoot its configured amount.
