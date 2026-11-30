"""
Points-league draft board (merged from nba-fantasy scripts/rank_players.py, 2026-11-29).

Purpose: rank a player pool for a Yahoo **points** league by durability-adjusted
         projected points (src/nba_fantasy/points.py). Use the 9-category tools
         instead if Flaim's get_league_info says the league is categories.
Inputs:  data/raw/points_league/ (gitignored), pulled via Flaim first:
           league_settings.json  <- get_league_info ("scoring": {stat: points})
           players.json          <- get_players / get_free_agents ("players": [...])
           durability.json       <- optional {player_id: {"games_projected": n}}
         The files there on 2026-11-29 are MOCK placeholders (see their "_note").
Outputs: data/draft_boards/points_draft_board.csv (gitignored)
Run:     python scripts/rank_points_draft_board.py [--run-mode sample|live]
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from nba_fantasy.points import rank_points_players  # noqa: E402

RAW_DIR = PROJECT_ROOT / "data" / "raw" / "points_league"
OUT_PATH = PROJECT_ROOT / "data" / "draft_boards" / "points_draft_board.csv"


def load_json(name: str, required: bool = True) -> dict:
    path = RAW_DIR / name
    if not path.exists():
        if required:
            raise FileNotFoundError(f"{path} not found. Pull it via Flaim first; this script never fabricates league data.")
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--run-mode", choices=["sample", "live"], default="sample")
    args = parser.parse_args()

    settings = load_json("league_settings.json")
    if args.run_mode == "live" and "_note" in settings and "MOCK" in settings["_note"]:
        raise SystemExit("league_settings.json is MOCK data; a live run needs real Flaim data.")
    if settings.get("scoring_type") and settings["scoring_type"] != "points":
        raise SystemExit(f"League scoring_type is {settings['scoring_type']!r}, not points. Use the 9-category tools.")

    rows = rank_points_players(load_json("players.json")["players"], settings["scoring"],
                               load_json("durability.json", required=False))
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["overall_rank", "player_id", "name", "position",
                                               "raw_projected_points", "durability_multiplier",
                                               "adjusted_projected_points"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"[{args.run_mode}] wrote {len(rows)} players to {OUT_PATH}")


if __name__ == "__main__":
    main()
