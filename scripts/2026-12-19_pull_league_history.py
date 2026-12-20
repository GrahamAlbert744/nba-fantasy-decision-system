"""Pull every NBA regular season's player totals from NBA.com, 1951-52 to now, cached.

Purpose : Aim 2 (stars across eras) needs player seasons before 1996-97. NBA.com's
          `leagueleaders` endpoint (Totals, regular season) returns one row per player-season
          back to 1951-52. One call per season, --delay seconds apart (default 1.0; the
          project minimum is 0.6). Seasons already cached are never fetched again, except the
          season under way, which is re-pulled when --refresh-current is given.
          Date: 2026-12-19.
Inputs  : stats.nba.com via nba_api (home PC only; cloud IPs are blocked)
Outputs : data/raw/nba_leagueleaders/<YYYY-MM-DD>/<season>.json + manifest.csv
          (source, endpoint, params, file, sha256, fetched_at);
          data/processed/league_player_seasons.parquet (git-ignored)
Run     : .venv/Scripts/python scripts/2026-12-19_pull_league_history.py --start 1951
          .venv/Scripts/python scripts/2026-12-19_pull_league_history.py --parse-only
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import time
import warnings
from datetime import UTC, date, datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "nba_leagueleaders"
OUT = ROOT / "data" / "processed" / "league_player_seasons.parquet"
CURRENT_START = 2026  # the 2026-27 season is under way


def season_str(start: int) -> str:
    return f"{start}-{str(start + 1)[-2:]}"


def cached(start: int) -> Path | None:
    hits = sorted(RAW.glob(f"*/{season_str(start)}.json"))
    return hits[-1] if hits else None


def fetch(starts: list[int], delay: float, refresh_current: bool) -> None:
    from nba_api.stats.endpoints import leagueleaders

    todo = [s for s in starts if cached(s) is None or (refresh_current and s == CURRENT_START)]
    print(f"{len(starts) - len(todo)} cached, {len(todo)} to fetch")
    if not todo:
        return
    day = RAW / date.today().isoformat()
    day.mkdir(parents=True, exist_ok=True)
    manifest = day / "manifest.csv"
    new = not manifest.exists()
    with open(manifest, "a", newline="", encoding="utf-8") as mf:
        w = csv.writer(mf)
        if new:
            w.writerow(["source", "endpoint", "params", "file", "sha256", "fetched_at"])
        for i, s in enumerate(todo):
            if i:
                time.sleep(max(delay, 0.6))
            params = {"season": season_str(s), "per_mode48": "Totals", "scope": "S",
                      "season_type_all_star": "Regular Season", "stat_category_abbreviation": "PTS"}
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", DeprecationWarning)
                raw = leagueleaders.LeagueLeaders(**params, timeout=60).get_dict()
            body = json.dumps(raw).encode("utf-8")
            f = day / f"{season_str(s)}.json"
            f.write_bytes(body)
            w.writerow(["nba.com", "leagueleaders", json.dumps(params), f.name,
                        hashlib.sha256(body).hexdigest(), datetime.now(UTC).isoformat(timespec="seconds")])
            mf.flush()
            n = len(raw["resultSet"]["rowSet"])
            print(f"  {season_str(s)}: {n} players")


def parse(starts: list[int]) -> pd.DataFrame:
    frames = []
    for s in starts:
        p = cached(s)
        if p is None:
            print(f"  {season_str(s)}: not cached, skipped")
            continue
        rs = json.loads(p.read_text(encoding="utf-8"))["resultSet"]
        d = pd.DataFrame(rs["rowSet"], columns=rs["headers"])
        d.insert(0, "SEASON_START", s)
        frames.append(d)
    df = pd.concat(frames, ignore_index=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(OUT, index=False)
    return df


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--start", type=int, default=1951, help="first season start year")
    ap.add_argument("--end", type=int, default=CURRENT_START, help="last season start year")
    ap.add_argument("--delay", type=float, default=1.0, help="seconds between calls (min 0.6)")
    ap.add_argument("--refresh-current", action="store_true", help="re-pull the season under way")
    ap.add_argument("--parse-only", action="store_true")
    args = ap.parse_args()
    starts = list(range(args.start, args.end + 1))
    if not args.parse_only:
        fetch(starts, args.delay, args.refresh_current)
    df = parse(starts)
    print(f"\n{len(df)} player-seasons, {df.SEASON_START.nunique()} seasons -> {OUT.relative_to(ROOT)}")
    print(df.groupby(df.SEASON_START // 10 * 10).size().rename("rows").to_string())


if __name__ == "__main__":
    main()
