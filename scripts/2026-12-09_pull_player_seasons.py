"""Pull one row per player per regular season from NBA.com (nba_api), base + advanced.

Purpose : Phase 1 of the analytics track: a multi-season player-season table
          (active players plus historical analogs). Date: 2026-12-09.
Inputs  : stats.nba.com LeagueDashPlayerStats, Totals, measure types Base and Advanced.
Outputs : data/raw/nba_api/<YYYY-MM-DD>/leaguedashplayerstats_<season>_<measure>.json (raw, cached)
          data/raw/nba_api/manifest.csv (one row per pull: time, endpoint, params, file, sha256, rows)
          data/processed/player_seasons.parquet (+ .csv) merged table, one row per player-season
Run     : .venv/Scripts/python scripts/2026-12-09_pull_player_seasons.py --start 1996 --end 2026
          (run from the home PC; stats.nba.com blocks cloud IPs)
Rules   : completed seasons are cached and never re-downloaded (use --force to override);
          the current season is always re-pulled. Delay >= 0.6 s between calls.
          NBA.com terms: private, non-commercial use; data/ is git-ignored (public repo).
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
ENDPOINT = "leaguedashplayerstats"
MEASURES = ("Base", "Advanced")
# Advanced columns to keep (the rest duplicate Base or are rank columns)
ADV_KEEP = [
    "OFF_RATING", "DEF_RATING", "NET_RATING", "AST_PCT", "AST_TO", "AST_RATIO",
    "OREB_PCT", "DREB_PCT", "REB_PCT", "TM_TOV_PCT", "EFG_PCT", "TS_PCT",
    "USG_PCT", "PACE", "PIE", "POSS",
]


def season_str(start_year: int) -> str:
    return f"{start_year}-{str(start_year + 1)[-2:]}"


def current_season_start(today: dt.date) -> int:
    # NBA seasons start in October; before October we are still in last year's season.
    return today.year if today.month >= 10 else today.year - 1


def find_cached(season: str, measure: str) -> Path | None:
    hits = sorted(RAW.glob(f"*/{ENDPOINT}_{season}_{measure}.json"))
    return hits[-1] if hits else None


def fetch(season: str, measure: str, timeout: int) -> dict:
    from nba_api.stats.endpoints import leaguedashplayerstats

    ep = leaguedashplayerstats.LeagueDashPlayerStats(
        season=season,
        season_type_all_star="Regular Season",
        per_mode_detailed="Totals",
        measure_type_detailed_defense=measure,
        timeout=timeout,
    )
    return ep.get_dict()


def to_frame(payload: dict) -> pd.DataFrame:
    rs = payload["resultSets"][0]
    return pd.DataFrame(rs["rowSet"], columns=rs["headers"])


def append_manifest(row: dict) -> None:
    new = not MANIFEST.exists()
    with MANIFEST.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)


def get_season(season: str, measure: str, *, is_current: bool, force: bool,
               delay: float, timeout: int, today: str) -> pd.DataFrame:
    cached = None if (force or is_current) else find_cached(season, measure)
    if cached:
        return to_frame(json.loads(cached.read_text(encoding="utf-8")))
    for attempt in range(3):
        try:
            payload = fetch(season, measure, timeout)
            break
        except Exception as exc:  # network hiccups: back off and retry
            print(f"  {season} {measure}: attempt {attempt + 1} failed ({exc!r})")
            time.sleep(5 * (attempt + 1))
    else:
        raise RuntimeError(f"giving up on {season} {measure}")
    out_dir = RAW / today
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{ENDPOINT}_{season}_{measure}.json"
    text = json.dumps(payload)
    path.write_text(text, encoding="utf-8")
    df = to_frame(payload)
    append_manifest({
        "pulled_at": dt.datetime.now().isoformat(timespec="seconds"),
        "endpoint": ENDPOINT,
        "params": f"season={season};measure={measure};per_mode=Totals;type=Regular Season",
        "file": str(path.relative_to(ROOT)).replace("\\", "/"),
        "sha256": hashlib.sha256(text.encode()).hexdigest(),
        "rows": len(df),
    })
    time.sleep(delay)
    return df


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--start", type=int, default=1996, help="first season start year (1996 = 1996-97)")
    ap.add_argument("--end", type=int, default=None, help="last season start year (default: current)")
    ap.add_argument("--delay", type=float, default=1.0)
    ap.add_argument("--timeout", type=int, default=60)
    ap.add_argument("--force", action="store_true", help="re-download cached seasons")
    args = ap.parse_args()

    today = dt.date.today()
    cur = current_season_start(today)
    end = args.end if args.end is not None else cur
    RAW.mkdir(parents=True, exist_ok=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)

    frames = []
    for year in range(args.start, end + 1):
        season = season_str(year)
        kw = dict(is_current=(year == cur), force=args.force, delay=max(args.delay, 0.6),
                  timeout=args.timeout, today=today.isoformat())
        base = get_season(season, "Base", **kw)
        adv = get_season(season, "Advanced", **kw)
        merged = base.merge(adv[["PLAYER_ID"] + [c for c in ADV_KEEP if c in adv]],
                            on="PLAYER_ID", how="left", validate="one_to_one")
        merged.insert(0, "SEASON", season)
        merged.insert(1, "SEASON_START", year)
        merged["IS_CURRENT_SEASON"] = year == cur
        frames.append(merged)
        print(f"{season}: {len(merged)} players")

    table = pd.concat(frames, ignore_index=True)
    table = table.drop(columns=[c for c in table.columns if c.endswith("_RANK")])
    table.to_parquet(PROCESSED / "player_seasons.parquet", index=False)
    table.to_csv(PROCESSED / "player_seasons.csv", index=False)
    print(f"\nWrote {len(table)} player-seasons, {table['PLAYER_ID'].nunique()} players, "
          f"{table['SEASON'].nunique()} seasons -> data/processed/player_seasons.parquet")


if __name__ == "__main__":
    main()
