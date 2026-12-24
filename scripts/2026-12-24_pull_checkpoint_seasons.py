"""Pull player stats as they stood 25/82 and 41/82 of the way through past seasons.

Purpose : test how reliable an early award leader is (references/early_races.md). 2026-12-24.
Inputs  : stats.nba.com LeagueDashPlayerStats with DateTo, Totals, Base + Advanced;
          data/processed/player_games.parquet (to find each checkpoint's date)
Outputs : data/raw/nba_api/<YYYY-MM-DD>/leaguedashplayerstats_<season>_<measure>_to<date>.json,
          rows in data/raw/nba_api/manifest.csv,
          data/processed/player_checkpoints.parquet (player_seasons columns + MARK, AS_OF)
Run     : .venv/Scripts/python scripts/2026-12-24_pull_checkpoint_seasons.py [--start 1996]
Rules   : home PC only; >= 0.6 s between calls; cached files are never re-downloaded. Seasons
          the holdout protocol locks are refused.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import importlib.util
import json
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from nba_fantasy.early_races import MARKS, checkpoint_date  # noqa: E402
from nba_fantasy.holdout import load_protocol, split_of  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "season_pull", ROOT / "scripts" / "2026-12-09_pull_player_seasons.py")
season_pull = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(season_pull)
RAW, ENDPOINT = season_pull.RAW, season_pull.ENDPOINT


def fetch(season: str, measure: str, day: dt.date, delay: float, timeout: int) -> pd.DataFrame:
    name = f"{ENDPOINT}_{season}_{measure}_to{day.isoformat()}.json"
    hits = sorted(RAW.glob(f"*/{name}"))
    if hits:
        return season_pull.to_frame(json.loads(hits[-1].read_text(encoding="utf-8")))
    from nba_api.stats.endpoints import leaguedashplayerstats
    for attempt in range(3):
        try:
            payload = leaguedashplayerstats.LeagueDashPlayerStats(
                season=season, season_type_all_star="Regular Season", per_mode_detailed="Totals",
                measure_type_detailed_defense=measure, date_to_nullable=day.strftime("%m/%d/%Y"),
                timeout=timeout).get_dict()
            break
        except Exception as exc:  # network hiccups: back off and retry
            print(f"  {season} {measure} {day}: attempt {attempt + 1} failed ({exc!r})")
            time.sleep(5 * (attempt + 1))
    else:
        raise RuntimeError(f"giving up on {season} {measure} {day}")
    path = RAW / dt.date.today().isoformat() / name
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload)
    path.write_text(text, encoding="utf-8")
    df = season_pull.to_frame(payload)
    season_pull.append_manifest({
        "pulled_at": dt.datetime.now().isoformat(timespec="seconds"), "endpoint": ENDPOINT,
        "params": f"season={season};measure={measure};per_mode=Totals;type=Regular Season;"
                  f"date_to={day.isoformat()}",
        "file": str(path.relative_to(ROOT)).replace("\\", "/"),
        "sha256": hashlib.sha256(text.encode()).hexdigest(), "rows": len(df)})
    time.sleep(delay)
    return df


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--start", type=int, default=1996)
    ap.add_argument("--end", type=int, default=2019)
    ap.add_argument("--delay", type=float, default=0.8)
    ap.add_argument("--timeout", type=int, default=60)
    args = ap.parse_args()
    cfg = load_protocol()
    if split_of(args.end, cfg) != "dev":
        raise SystemExit(f"{args.end} is not a development season (references/holdout_protocol.md)")

    games = pd.read_parquet(ROOT / "data" / "processed" / "player_games.parquet")
    frames = []
    for year in range(args.start, args.end + 1):
        season = season_pull.season_str(year)
        g = games[games.SEASON_START == year]
        for mark in MARKS:
            day = checkpoint_date(g, year, mark)
            base = fetch(season, "Base", day, max(args.delay, 0.6), args.timeout)
            adv = fetch(season, "Advanced", day, max(args.delay, 0.6), args.timeout)
            keep = ["PLAYER_ID"] + [c for c in season_pull.ADV_KEEP if c in adv]
            m = base.merge(adv[keep], on="PLAYER_ID", how="left", validate="one_to_one")
            m = m[[c for c in m.columns if not c.endswith("_RANK")]]
            m.insert(0, "SEASON", season)
            m.insert(1, "SEASON_START", year)
            m["MARK"], m["AS_OF"] = mark, day.isoformat()
            # The endpoint must really stop at the date: total games must match the game logs
            logged = int((g.GAME_DATE.dt.date <= day).sum())
            gap = abs(int(m.GP.sum()) - logged) / logged
            flag = "" if gap < 0.01 else "  <-- CHECK: doesn't match the game logs"
            print(f"{season} mark {mark}: to {day}, {len(m)} players, "
                  f"{int(m.GP.sum())} player-games vs {logged} logged{flag}", flush=True)
            frames.append(m)
    out = ROOT / "data" / "processed" / "player_checkpoints.parquet"
    pd.concat(frames, ignore_index=True).to_parquet(out, index=False)
    print(f"Wrote {sum(map(len, frames))} rows -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
