# Private CS527 project archive

This repository preserves the final code and its original Git history, including previously uncommitted development work. See README.md for the project workflow. Editable and PDF final reports, presentations, and the proposal are in `deliverables/`.

## Complete research evidence

Download `cs527-research-complete-2026-12-14.zip` from the `archive-2026-12-14` release. It contains the original project tree, all experimental runs and raw responses/logs, frozen source snapshots, development diagnostics, related-work checkouts (including Git history), and document/figure builders. The large results are release assets, not Git LFS pointers or an omitted ignored directory.

The SHA-256 checksum and size are in `archive/archive-info.json`. `archive/manifest.json` records the SHA-256 of every preserved original file and names deliberately excluded credential files and rebuildable caches. The ZIP also contains the manifest and Docker inventory. Original Git working-state changes are preserved as both files in the ZIP and a final commit here.

## Restore

1. Clone this private repository for the source code and documents.
2. Download the release ZIP. Check its SHA-256 against `archive/archive-info.json` before extracting.
3. Extract it into a directory of your choice; the full saved workspace is under `CS527/`.
4. Install the Python dependencies described by `pyproject.toml` and follow the saved setup documentation. Historical absolute paths may need adjustment.
5. Supply a fresh API key privately in `.env` when needed. Credentials are intentionally excluded from the backup.
6. Re-pull/rebuild the required Docker environments using the archived setup scripts, approved-issue bindings, and `archive/docker-inventory.json`. Docker image layers themselves are not archived; future availability of external images/dependencies is not guaranteed.

The original final evaluation results are under `CS527/differential-feedback/runs/final-evaluation/`. No new evaluation or paid API call was performed for this archive. Unrelated coursework and unrelated Docker images/containers were outside the removal scope.
