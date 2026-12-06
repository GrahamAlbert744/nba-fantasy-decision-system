# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this project is

A decision-support system for a 10-team Yahoo NBA head-to-head league. It covers the draft, weekly start/sit choices, waiver adds, drops and trades. League context comes from the **Flaim** fantasy connector (`mcp__1edb8835...`). Python handles projections, scoring and the add/drop logic. `README.md` has the full module specs.

**Purpose, hypotheses and status:** see the Purpose card at the top of `README.md`. The
work follows `../standards/research-lifecycle.md`.

**This is the only NBA repo.** On 2026-11-29 the separate `nba-fantasy` repo (points-league draft tools, commit a5edce4) was merged in here and retired. The merged pieces are the points module, the draft-cheatsheet skill, and the news-scanner and trade-proposer agents.

**League format is unconfirmed for 2026-27.** The 2025-26 test league was **9-category**, and nba-fantasy assumed **points**. As of 2026-11-29, Flaim shows no current-season league until Graham syncs at https://flaim.app/leagues ("Sync all"). Check `get_league_info` → scoring type before building or giving advice. Both formats are supported:
- **9-category**: `scoring.py`, `team_needs.py`, `waiver.py` and the rest of the package. This is the main path.
- **Points**: `points.py` + `scripts/rank_points_draft_board.py`. Draft ranking only, so far.

**State:** the **waiver-wire MVP** (9-cat) works end to end on **sample** data: snapshot conversion → projection join → team category needs → add/drop pairs → dated Markdown report + run manifest (audit 2026-07-01, `references/project_audit_2026_07_01.md`). The points draft board runs on MOCK data. The draft assistant (9-cat), start/sit, drop detector and trade modules are specified but not built. 52 tests pass.

## Commands

```powershell
pytest                                   # tests/conftest.py puts src/ on sys.path; there's no package install
pytest tests/test_waiver.py -k <name>    # single test
python scripts/run_waiver_analysis.py --run-mode sample --punt-strategy balanced
python scripts/rank_points_draft_board.py --run-mode sample   # points league; live mode refuses MOCK data
```

The waiver run takes `--free-agent-path`, `--roster-path`, `--free-agent-projection-path` and `--roster-projection-path`, all defaulting to the sample files in `data/`. Its environment is conda `nba-fantasy` (`requirements.txt`).

## Architecture

- `src/nba_fantasy/` is the library:
  - `scoring.py`: 9-cat z-scores, punt strategies, volume-weighted FG%/FT%
  - `points.py`: points-league projected points, durability multiplier (floor 0.6), ranking
  - `team_needs.py`: category profile, weak categories, fit score
  - `waiver.py`: rank available players and rostered players, pair adds with drops
  - `recommendations.py`: tiers and confidence labels
  - `snapshots.py` / `raw_capture.py`: Flaim JSON → dated CSV snapshots, with file hashes
  - `data_quality.py`: gates
  - `reporting.py`
- `scripts/` are thin entry points over `src/`. `run_waiver_analysis.py` is the main workflow and writes a run manifest row to `data/run_manifests/waiver_run_manifest_index.csv`.
- `.claude/` (from nba-fantasy):
  - The **`draft-cheatsheet` skill** branches on league format and runs the deterministic ranking code. It never reasons rankings out by hand.
  - **`news-scanner`** and **`trade-proposer`** agents run on request only, not on a schedule.
- `prompts/flaim_*.md` hold the connector prompt for each decision. `references/project_full_instructions.md` holds the full policy in YAML blocks.

## Rules (from `references/project_full_instructions.md`)

- Every run has a **run mode**, `sample` or `live`. Never give live advice from sample data, sample projections or the MOCK points data in `data/raw/points_league/`.
- Keep raw connector output and transformed snapshots. Use file hashes, run IDs for same-day reruns, and the manifest index.
- No add/drop recommendation without projection data **and** team-fit context.
- Never score a missing projection as average without flagging it. FG% and FT% are impact-weighted by volume, not raw percentages. Turnovers count in balanced mode.
- Points weights come only from the real league settings. Unknown durability = 1.0, never guessed.
- DraftKings is optional schedule context only. If it fails, carry on without it.
