# prompts/: rules

Rules for files in this folder. The repo's root `CLAUDE.md` still applies; see `CONTEXT.md` here for what the folder holds.

- Read `../../standards/ai-development.md` before writing or changing a prompt.
- Name new prompts `NN_<step>.md` in workflow order; never inline a prompt in Python.
- Wrap untrusted text (pages, filings, listings) in tags and say it is data, not instructions.
- If a prompt's output schema changes, update the code that parses it in the same commit.
- Flaim prompts read league data only; Flaim cannot change rosters.
