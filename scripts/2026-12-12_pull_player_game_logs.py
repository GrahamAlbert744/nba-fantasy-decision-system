"""Pull every regular-season player-game from NBA.com (LeagueGameLog), one call per season.

Purpose : team-by-game data for the H1 "opportunity" features (minutes vacated / added on a
          player's team between seasons). Date: 2026-12-12.
Inputs  : stats.nba.com LeagueGameLog, player_or_team_abbreviation=P, Regular Season.
Outputs : data/raw/nba_api/<YYYY-MM-DD>/leaguegamelog_P_<season>.json (raw, cached)
          data/raw/nba_api/manifest.csv (appended)
          data/processed/player_games.parquet (one row per player-game)
Run     : .venv/Scripts/python scripts/2026-12-12_pull_player_game_logs.py --start 1996
Rules   : same as the player-season pull: home PC only, >= 0.6 s between calls, completed
          seasons cached and never re-downloaded (--force overrides), current season re-pulled.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "nba_api"
PROCESSED = ROOT / "data" / "processed"
MANIFEST = RAW / "manifest.csv"
ENDPOINT = "leaguegamelog_P"
KEEP = ["PLAYER_ID", "PLAYER_NAME", "TEAM_ID", "TEAM_ABBREVIATION", "GAME_ID", "GAME_DATE",
        "MIN", "PTS", "REB", "AST", "STL", "BLK", "TOV", "FANTASY_PTS"]


def season_str(y: int) -> str:
    return f"{y}-{str(y + 1)[-2:]}"


def current_season_start(today: dt.date) -> int:
    return today.year if today.month >= 10 else today.year - 1


def append_manifest(row: dict) -> None:
    new = not MANIFEST.exists()
    with MANIFEST.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)


def get_season(season: str, *, refresh: bool, delay: float, timeout: int, today: str) -> pd.DataFrame:
    hits = sorted(RAW.glob(f"*/{ENDPOINT}_{season}.json"))
    if hits and not refresh:
        payload = json.loads(hits[-1].read_text(encoding="utf-8"))
    else:
        from nba_api.stats.endpoints import leaguegamelog
        for attempt in range(3):
            try:
                payload = leaguegamelog.LeagueGameLog(
                    season=season, player_or_team_abbreviation="P",
                    season_type_all_star="Regular Season", timeout=timeout).get_dict()
                break
            except Exception as exc:
                print(f"  {season}: attempt {attempt + 1} failed ({exc!r})")
                time.sleep(5 * (attempt + 1))
        else:
            raise RuntimeError(f"giving up on {season}")
        out = RAW / today
        out.mkdir(parents=True, exist_ok=True)
        path = out / f"{ENDPOINT}_{season}.json"
        text = json.dumps(payload)
        path.write_text(text, encoding="utf-8")
        append_manifest({
            "pulled_at": dt.datetime.now().isoformat(timespec="seconds"),
            "endpoint": "leaguegamelog",
            "params": f"season={season};player_or_team=P;type=Regular Season",
            "file": str(path.relative_to(ROOT)).replace("\\", "/"),
            "sha256": hashlib.sha256(text.encode()).hexdigest(),
            "rows": len(payload["resultSets"][0]["rowSet"]),
        })
        time.sleep(delay)
    rs = payload["resultSets"][0]
    return pd.DataFrame(rs["rowSet"], columns=rs["headers"])[KEEP]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--start", type=int, default=1996)
    ap.add_argument("--end", type=int, default=None)
    ap.add_argument("--delay", type=float, default=1.0)
    ap.add_argument("--timeout", type=int, default=90)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    today = dt.date.today()
    cur = current_season_start(today)
    end = args.end if args.end is not None else cur
    PROCESSED.mkdir(parents=True, exist_ok=True)
    frames = []
    for y in range(args.start, end + 1):
        s = season_str(y)
        g = get_season(s, refresh=args.force or y == cur, delay=max(args.delay, 0.6),
                       timeout=args.timeout, today=today.isoformat())
        g.insert(0, "SEASON_START", y)
        frames.append(g)
        print(f"{s}: {len(g)} player-games")
    games = pd.concat(frames, ignore_index=True)
    games["GAME_DATE"] = pd.to_datetime(games["GAME_DATE"])
    games.to_parquet(PROCESSED / "player_games.parquet", index=False)
    print(f"\nWrote {len(games)} player-games -> data/processed/player_games.parquet")


if __name__ == "__main__":
    main()
