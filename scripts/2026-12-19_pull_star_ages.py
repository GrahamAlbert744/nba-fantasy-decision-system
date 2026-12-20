"""Pull season ages for pre-1996 star players from NBA.com, cached, for Aim 2's age matching.

Purpose : the league-history table has no ages. Our 1996-97+ player table does, so only
          players whose careers started before 1996-97 and who had at least one top-10
          season (core score, within their season) need a lookup: one `playercareerstats`
          call each, --delay seconds apart. Players already cached are skipped.
          Date: 2026-12-19.
Inputs  : data/processed/league_player_seasons.parquet; stats.nba.com via nba_api
Outputs : data/raw/nba_careerstats/<YYYY-MM-DD>/<player_id>.json + manifest.csv;
          data/processed/star_ages.parquet (PLAYER_ID, SEASON_START, AGE)
Run     : .venv/Scripts/python scripts/2026-12-19_pull_star_ages.py
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import time
from datetime import UTC, date, datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from nba_fantasy.eras import add_rates, dominance, season_pool  # noqa: E402

RAW = ROOT / "data" / "raw" / "nba_careerstats"
LEAGUE = ROOT / "data" / "processed" / "league_player_seasons.parquet"
OUT = ROOT / "data" / "processed" / "star_ages.parquet"


def star_ids(top: int) -> list[int]:
    d = add_rates(pd.read_parquet(LEAGUE))
    d = dominance(d, season_pool(d))
    d = d[d["IN_POOL"]]
    d["RANK"] = d.groupby("SEASON_START")["CORE_Z"].rank(ascending=False)
    first = d.groupby("PLAYER_ID")["SEASON_START"].min()
    stars = d.loc[d["RANK"] <= top, "PLAYER_ID"].unique()
    return sorted(int(p) for p in stars if first[p] < 1996)


def cached(pid: int) -> Path | None:
    hits = sorted(RAW.glob(f"*/{pid}.json"))
    return hits[-1] if hits else None


def fetch(ids: list[int], delay: float) -> None:
    from nba_api.stats.endpoints import playercareerstats

    todo = [p for p in ids if cached(p) is None]
    print(f"{len(ids) - len(todo)} cached, {len(todo)} to fetch")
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
        for i, pid in enumerate(todo):
            if i:
                time.sleep(max(delay, 0.6))
            raw = playercareerstats.PlayerCareerStats(player_id=pid, timeout=60).get_dict()
            body = json.dumps(raw).encode("utf-8")
            (day / f"{pid}.json").write_bytes(body)
            w.writerow(["nba.com", "playercareerstats", json.dumps({"player_id": pid}), f"{pid}.json",
                        hashlib.sha256(body).hexdigest(), datetime.now(UTC).isoformat(timespec="seconds")])
            mf.flush()
            if i % 50 == 0:
                print(f"  {i + 1}/{len(todo)}")


def parse(ids: list[int]) -> pd.DataFrame:
    rows = []
    for pid in ids:
        p = cached(pid)
        if p is None:
            continue
        sets = {s["name"]: s for s in json.loads(p.read_text(encoding="utf-8"))["resultSets"]}
        s = sets["SeasonTotalsRegularSeason"]
        d = pd.DataFrame(s["rowSet"], columns=s["headers"])
        d["SEASON_START"] = d["SEASON_ID"].str[:4].astype(int)
        rows.append(d.groupby("SEASON_START", as_index=False)["PLAYER_AGE"].first()
                    .assign(PLAYER_ID=pid))
    df = pd.concat(rows, ignore_index=True).rename(columns={"PLAYER_AGE": "AGE"})
    df = df[["PLAYER_ID", "SEASON_START", "AGE"]]
    df.to_parquet(OUT, index=False)
    return df


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--top", type=int, default=10, help="season rank that counts as a star season")
    ap.add_argument("--delay", type=float, default=0.8, help="seconds between calls (min 0.6)")
    ap.add_argument("--parse-only", action="store_true")
    args = ap.parse_args()
    ids = star_ids(args.top)
    print(f"{len(ids)} pre-1996 players with a top-{args.top} season")
    if not args.parse_only:
        fetch(ids, args.delay)
    df = parse(ids)
    print(f"{len(df)} player-season ages for {df.PLAYER_ID.nunique()} players -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
