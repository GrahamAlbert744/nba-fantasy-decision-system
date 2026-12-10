# nba-fantasy-decision-system: context

As of 2026-12-09. NBA analytics lab. The **analytics track** learns from stats and pundit text to predict breakouts, MVP races and performance (see `intent.md`, `references/data_sources.yaml`). The **fantasy track** covers Yahoo league decisions (draft, start/sit, waivers, drops, trades) from Flaim data.

Question, hypotheses and status are on the **Purpose card** in `README.md`. Rules are in `CLAUDE.md`.

**Data flow:** Flaim connector → `data/raw/` + manifest → `src/nba_fantasy/` scoring → `data/outputs/` reports

**Folder map** (each main folder has its own `CLAUDE.md` rules and `CONTEXT.md`):
- `data/`: data (gitignored)
- `notebooks/`: exploration
- `prompts/`: versioned prompt library
- `references/`: dictionaries and source catalogs
- `scripts/`: entry points and dated one-offs
- `src/`: importable code
- `tests/`: pytest suite
- `.claude/`: Claude Code rules, skills, agents and hooks (context layer 4)

Layout standard: `../standards/claude-context-layers.md` (ccds v2 with context overrides).
