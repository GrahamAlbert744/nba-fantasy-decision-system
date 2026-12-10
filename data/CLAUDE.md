# data/: rules

Rules for files in this folder. The repo's root `CLAUDE.md` still applies; see `CONTEXT.md` here for what the folder holds.

- `raw/` is immutable: never edit, overwrite or hand-fix a raw file. Code reads raw and writes to `interim/` or `processed/`.
- Every new raw pull gets a dated filename and, where the project has them, a run manifest.
- Don't commit data unless it is a small, stable, anonymized reference or test fixture.
- Never write personal data (owner names, account IDs) anywhere that is committed.
- Missing or bad values are flagged, never filled with guesses.
- Flaim captures go in `raw/` with a run manifest in `run_manifests/`.
