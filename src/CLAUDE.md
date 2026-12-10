# src/: rules

Rules for files in this folder. The repo's root `CLAUDE.md` still applies; see `CONTEXT.md` here for what the folder holds.

- Follow `../../standards/coding.md` §2: ruff, type-annotated public functions, docstrings, no bare `except`.
- Resolve paths from the project root in the config module, never from the current directory.
- Every change to logic here comes with a test in `tests/`.
- Keep functions short and single-purpose (reconsider anything over ~40 lines).
- The package is `src/nba_fantasy/`.
