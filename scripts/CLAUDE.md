# scripts/: rules

Rules for files in this folder. The repo's root `CLAUDE.md` still applies; see `CONTEXT.md` here for what the folder holds.

- One-off work is saved as `YYYY-MM-DD_<what-it-does>.{py,sh,ps1}` before it runs, never typed inline and thrown away.
- Every file starts with a header: purpose, date, inputs and outputs, how to run.
- Python scripts use `argparse` and end in `if __name__ == "__main__": main()`.
- Logic that gets reused moves into the package; scripts stay thin.
- Secrets come from environment variables, never from the file.
- `scripts/` is importable (`__init__.py`); check tests' imports before renaming or moving a file.
