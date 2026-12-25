"""Pull every NBA draft pick from NBA.com (one request).

Purpose : draft position for the tracked-breakout models. Date: 2026-12-24.
Inputs  : stats.nba.com DraftHistory, all years
Outputs : data/raw/nba_api/<date>/drafthistory_all.json (cached), a manifest row,
          data/processed/draft_history.parquet (PLAYER_ID, DRAFT_YEAR, OVERALL_PICK, ...)
Run     : .venv/Scripts/python scripts/2026-12-24_pull_draft_history.py [--force]
          (home PC only; NBA.com blocks cloud IPs. Terms: private, non-commercial; data/ is ignored)
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "nba_api"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--force", action="store_true", help="download again even if cached")
    args = ap.parse_args()
    hits = sorted(RAW.glob("*/drafthistory_all.json"))
    if hits and not args.force:
        text = hits[-1].read_text(encoding="utf-8")
    else:
        from nba_api.stats.endpoints import drafthistory

        text = json.dumps(drafthistory.DraftHistory(timeout=60).get_dict())
        path = RAW / dt.date.today().isoformat() / "drafthistory_all.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        row = [dt.datetime.now().isoformat(timespec="seconds"), "drafthistory", "all years",
               path.relative_to(ROOT).as_posix(), hashlib.sha256(text.encode()).hexdigest(),
               len(json.loads(text)["resultSets"][0]["rowSet"])]
        with (RAW / "manifest.csv").open("a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(row)
    rs = json.loads(text)["resultSets"][0]
    d = pd.DataFrame(rs["rowSet"], columns=rs["headers"])
    d = d.rename(columns={"PERSON_ID": "PLAYER_ID"}).assign(DRAFT_YEAR=d["SEASON"].astype(int))
    d = d[["PLAYER_ID", "PLAYER_NAME", "DRAFT_YEAR", "ROUND_NUMBER", "OVERALL_PICK"]]
    d = d.sort_values("DRAFT_YEAR").drop_duplicates("PLAYER_ID", keep="last")
    d.to_parquet(ROOT / "data" / "processed" / "draft_history.parquet", index=False)
    print(f"{len(d)} drafted players, {d.DRAFT_YEAR.min()} to {d.DRAFT_YEAR.max()}")
    print(d[d.DRAFT_YEAR >= 1990].groupby("DRAFT_YEAR").OVERALL_PICK.agg(["size", "min", "max"]).T.to_string())


if __name__ == "__main__":
    main()
