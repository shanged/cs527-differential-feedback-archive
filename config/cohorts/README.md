# Prospective cohort requests

Create `STUDY_ID.cohort.json` here before any generation. Include one linked
GitHub issue URL and exact buggy commit per selected pytest SWT-Bench instance.
Optionally include its full `image_id`; bulk onboarding can discover a unique
local SWE-bench image when this is omitted.
See `docs/GITHUB_ONBOARDING.md` for the format and declaration commands.
Explicitly set `"validation_profile": "v7"` for shared-budget issue-alignment
review plus oracle checks and candidate-error repair. Omitted profile preserves
the historical v4 default. See `docs/V7_PROTOCOL.md` for the current requirements.

The instance ID usually names the fixing pull request; do not substitute it
for the linked issue number. The declaration tool resolves the match against
approved source bindings and rejects previously declared v4-v7 instances.
