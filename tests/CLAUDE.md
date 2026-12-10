# tests/: rules

Rules for files in this folder. The repo's root `CLAUDE.md` still applies; see `CONTEXT.md` here for what the folder holds.

- Run `pytest` from the repo root before calling any change done.
- Never weaken, skip or delete a test to make it pass, and never hard-code values to satisfy one.
- Cover edge cases: empty, missing, None, out-of-range, duplicates.
- Fixtures are small, committed and anonymized.
