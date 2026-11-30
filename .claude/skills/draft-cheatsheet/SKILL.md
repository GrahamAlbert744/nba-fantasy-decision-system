---
name: draft-cheatsheet
description: Generate or refresh the ranked NBA fantasy draft board (pre-draft cheat sheet, or a "best available by position" check between picks). Use when the user asks for draft rankings, best available by position, or to refresh the cheat sheet.
---

This skill wraps deterministic Python ranking code. Don't re-derive rankings by reasoning over the data yourself: run the script and present its output. (Merged from the nba-fantasy repo on 2026-11-29.)

## Steps

1. **Confirm the league and its format.** Call `get_user_session`, then `get_league_info`. If no current-season league is found, tell the user to sync at https://flaim.app/leagues ("Sync all") and stop.
2. **Branch on scoring type.**
   - **Points league:** save `get_league_info` → `data/raw/points_league/league_settings.json`. It must include `"scoring_type": "points"` and the real per-stat point values under `"scoring"`; never substitute guessed weights. Save `get_players` / `get_free_agents` → `data/raw/points_league/players.json`. Then run `python scripts/rank_points_draft_board.py --run-mode live`.
   - **9-category league:** use the 9-cat z-score model (`src/nba_fantasy/scoring.py`, via `scripts/build_sample_rankings.py` and the `prompts/flaim_draft_assistant.md` workflow).
3. **"Best available":** filter to unrostered players first. Use `get_free_agents`, which already excludes rostered players.
4. Read the output CSV (`data/draft_boards/points_draft_board.csv` for points) and present only what the user asked for (e.g. "best available point guards").
5. If `data/raw/points_league/durability.json` doesn't exist, say so plainly. The ranking runs without it (multiplier 1.0) rather than inventing injury history.
6. Never present output from `--run-mode sample` (mock data) as live advice.
