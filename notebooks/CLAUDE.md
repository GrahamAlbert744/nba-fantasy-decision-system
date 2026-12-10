# notebooks/: rules

Rules for files in this folder. The repo's root `CLAUDE.md` still applies; see `CONTEXT.md` here for what the folder holds.

- Notebooks explore; modules repeat. Code reused across notebooks, or any function or class, moves into the package.
- New notebooks are named `<step>-<initials>-<description>.ipynb`, e.g. `1.0-ga-initial-exploration.ipynb`.
- Import project code from the package; never import one notebook from another.
- Clear outputs that show secrets or personal data before committing.
