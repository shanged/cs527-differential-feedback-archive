# GitHub issue input and runner onboarding

The input stage accepts a public `https://github.com/OWNER/REPO/issues/NUMBER`
URL and a **full buggy commit SHA-1**. An issue URL alone does not identify
the buggy revision. URL parsing rejects non-GitHub hosts, pull requests,
encoded paths, credentials, query strings, and fragments. The intake command
uses bounded, redirect-free GitHub REST requests for the issue and exact
commit, then saves only public issue text and binding hashes. It does not
read a fix, send a model request, pull an image, or authorize execution.

```powershell
python scripts/onboard_github_issue.py https://github.com/OWNER/REPO/issues/NUMBER FULL_BUGGY_COMMIT --write
python -m differential_feedback.cli issue-prompt-intake config/issue_intake/OWNER__REPO-NUMBER-COMMITPREFIX.json
```

If direct GitHub API access is unavailable, the intake script also accepts
`--offline-issue-json ISSUE.json --offline-commit-json COMMIT.json`. The saved
snapshot labels those supplied responses **unverified**; they are not proof
that GitHub currently serves the claimed issue or commit. Repeating `--write`
with identical content is safe. An edited issue response cannot silently
replace an existing snapshot for the same issue and commit.

An approved pytest issue may be addressed by either its instance ID or its
GitHub issue URL in `verify-issue`, `run-one-v2`, `baseline-one-v2`,
`run-one-v3`, and `baseline-one-v3`. The URL resolves to the exact approved ID;
the usual benchmark metadata, commit, image, ledger, and live gates still
apply.

## Register another pytest SWT-Bench issue

The existing `pytest_standalone_v1` executor is repository-specific. A new
`pytest-dev/pytest` issue from the local SWT-Bench Lite metadata can be
registered from its **actual linked GitHub issue URL**, exact buggy commit,
and a local SWT image. The image ID can be supplied explicitly or discovered
from a unique local SWE-bench image, then checked as a full immutable SHA-256 ID:

```powershell
python scripts/resolve_linked_swt_issue.py https://github.com/pytest-dev/pytest/issues/LINKED_ISSUE FULL_BUGGY_COMMIT
python scripts/onboard_linked_swt_issue.py https://github.com/pytest-dev/pytest/issues/LINKED_ISSUE FULL_BUGGY_COMMIT
python scripts/onboard_linked_swt_issue.py https://github.com/pytest-dev/pytest/issues/LINKED_ISSUE FULL_BUGGY_COMMIT --write
```

The first command checks source resolution without Docker. The onboarding
command fetches the public GitHub issue and exact commit, rejects a pull
request URL, and matches the report text and commit to **exactly one** local
SWT-Bench instance. It does not assume that the linked issue number is the
fixing PR number in the instance ID. It checks the benchmark patch hash, exact
Linux image ID, pinned buggy source tree, and trusted buggy/fixed standalone
pytest smoke tests. `--write` saves an immutable source binding and approved
image/fix binding; a matching repeat is safe. It never pulls or builds an
image and makes no paid model call. The official patch is checked for
finalization binding only; it is not given to the generator. Existing
four-issue bindings keep their historical fixed-patch constants. New rows
carry a `fixed_patch_sha256` field, which finalization verifies against the
local benchmark patch. The earlier `onboard_swt_issue.py` remains for local
instance-number onboarding; it does not fetch the linked public issue.

Other GitHub repositories can be **captured as inputs** today, but cannot yet
run generated tests. They need a separately reviewed runner, pinned image and
source layout, safe fixed-revision method, and study protocol. Intake never
marks such a URL ready for paid generation. The supported pytest path remains
fail-closed when Docker or the pinned image is unavailable.

GitHub's [issue endpoint](https://docs.github.com/en/rest/issues/issues#Get-an-issue)
and [commit endpoint](https://docs.github.com/en/rest/commits/commits#get-a-commit)
are the network interfaces used by public intake.

An earlier read-only live intake preview could not resolve
`api.github.com` in the restricted network environment. The offline response
path, URL validation, immutable snapshot handling, approved URL alias, and
pytest registration path have been exercised with mocked responses and image
checks. No live GitHub snapshot or new runner binding was created by that
earlier preview. Later permitted network access enabled the linked-issue
source bindings described below.

## SWT instance IDs versus linked issue reports

SWT-Bench instance IDs can identify **fixing pull requests**, while their
`problem_statement` comes from a separate linked GitHub issue. For example,
the v4 instances `pytest-dev__pytest-5227`, `-5495`, and `-5692` correspond
to linked issue URLs `/issues/5214`, `/issues/5260`, and `/issues/5471`.
Passing `/issues/5227` to the generic issue intake correctly fails because
GitHub reports it as a pull request. Do not infer an issue URL from the SWT
instance number.

For an approved pytest SWT instance, bind the actual public issue report with:

```powershell
python scripts/bind_swt_github_source.py pytest-dev__pytest-5227 https://github.com/pytest-dev/pytest/issues/5214 --write
```

The command fetches the issue and exact approved buggy commit from GitHub,
rejects pull requests, requires the public title/body to match the local
benchmark report **byte for byte** under its title/body/final-newline format,
and writes an immutable source record under `config/issue_intake/`. A changed
GitHub issue text is rejected rather than silently changing the study input.
The loader rechecks the archived text against the approved image/commit and
benchmark report. This is a repository-specific bridge for SWT-Bench; it
does not make arbitrary repositories executable.

The three v4 source bindings were created after its first paid run. They
confirm that the frozen benchmark report text matched those live public
issues at binding time. The v4 generator itself loaded the benchmark copy,
and these later bindings do not alter its input provenance. A future study
must declare and check the bindings before generation to claim a direct
GitHub-verified source cohort.
## Prospective GitHub-verified v4 study

For a new declared v4 cohort, bind each SWT instance to its *linked GitHub
issue*, which may have a different number from the fixing PR in the instance
ID. New instances can use `onboard_linked_swt_issue.py` above; already approved
instances can use `python scripts/bind_swt_github_source.py INSTANCE_ID
ISSUE_URL --write`.

Create `config/cohorts/STUDY_ID.cohort.json` with the selected linked reports
from the **same pytest repository** in the order they should appear in the
study. Each row may include `"image_id": "sha256:..."`; if absent, onboarding
discovers a unique local SWE-bench image and still pins its full ID:

```json
{
  "version": 1,
  "study_id": "new_cohort",
  "issues": [
    {
      "issue_url": "https://github.com/pytest-dev/pytest/issues/ISSUE_NUMBER",
      "base_commit": "EXACT_40_CHARACTER_BUGGY_COMMIT"
    }
  ]
}
```

Preview and onboard the entire repository cohort first. The preview checks
every source, image, buggy revision, and official-patch fixed smoke and reports
failures by issue; `--write` saves bindings only if every entry passes its
preparation. An unexpected write failure can leave earlier entries saved and
is reported as a partial write, so the command can be rerun after inspection:

```powershell
python scripts/onboard_swt_cohort.py config/cohorts/new_cohort.cohort.json
python scripts/onboard_swt_cohort.py config/cohorts/new_cohort.cohort.json --write
```

The declaration command then requires every entry to have an approved pinned
image and saved verified GitHub source binding. It resolves linked issue
numbers to SWT fixing-PR IDs, rejects duplicate or previously declared v4
instances, and writes a plan only after all entries validate:
Its preview also reports the current local ledger capacity against the
cohort's worst-case call and dollar budget.

```powershell
python scripts/declare_swt_cohort.py config/cohorts/new_cohort.cohort.json
python scripts/declare_swt_cohort.py config/cohorts/new_cohort.cohort.json --write
python scripts/freeze_study_inputs.py config/studies/new_cohort.plan.json --write
```

Before any generation, freeze the GitHub source declaration and run the
Docker-backed preflight:

```powershell
python scripts/freeze_github_study_sources.py config/studies/new_cohort.plan.json --write
python scripts/run_github_verified_study.py config/studies/new_cohort.plan.json --preflight
python scripts/run_github_verified_study.py config/studies/new_cohort.plan.json --live --provider-limit-confirmed
```

The source declaration binds the plan, frozen input bundle, exact report text,
and each GitHub issue/commit evidence file by SHA-256. The runner wrapper
checks it before and after the batch. Its `--preflight` and `--live` modes also
repeat pinned-image buggy and official-patch fixed smoke tests for every issue
before any paid request. The underlying v4 generator still reads
the benchmark mirror, whose report text is required to match the archived
GitHub issue byte for byte. This is a prospective provenance gate, not a
change to the frozen v4 generation algorithm. The standalone `run_study.py`
remains available for studies that do not claim this GitHub provenance.
The current local spend ledger defaults to 120 calls and $1. A larger cohort
will fail its paid preflight when its worst-case budget exceeds that capacity.
The number of local pinned images and public GitHub API availability also
limit how many new issues can be onboarded at once. Cohort declaration alone
does not make a large paid run ready.

The completed `v4_holdout` run predates this gate. The freeze command rejects
its existing batch binding, so its later source bindings cannot be presented
as pre-generation evidence.

