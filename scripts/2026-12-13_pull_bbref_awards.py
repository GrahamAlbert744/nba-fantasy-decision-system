"""Pull Basketball-Reference season award pages politely and parse the voting tables.

Purpose : award voting (MVP, ROY, DPOY, SMOY, MIP, Clutch) with vote shares, for the award
          models (Aim 3) and the MIP check of the breakout labels. Graham chose this source
          on 2026-12-13. Date: 2026-12-13.
Rules   : one small, one-off pull of /awards/awards_<year>.html only (about 30 pages).
          Checks robots.txt before each URL and stops if it is disallowed. Waits --delay
          seconds (default 4; robots.txt Crawl-delay is 3) between requests. Pages already
          cached (any earlier date folder) are never fetched again. Personal, non-commercial
          research; the raw pages and the parsed table stay in git-ignored data/.
Inputs  : https://www.basketball-reference.com/awards/awards_<year>.html
Outputs : data/raw/bbref_awards/<YYYY-MM-DD>/awards_<year>.html + manifest.csv
          (url, file, sha256, fetched_at, status); data/processed/award_votes.parquet
Run     : .venv/Scripts/python scripts/2026-12-13_pull_bbref_awards.py --start 1997 --end 2026
          .venv/Scripts/python scripts/2026-12-13_pull_bbref_awards.py --parse-only
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import sys
import time
import urllib.robotparser
from datetime import UTC, date, datetime
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from nba_fantasy.awards import parse_award_page  # noqa: E402

BASE = "https://www.basketball-reference.com"
RAW = ROOT / "data" / "raw" / "bbref_awards"
OUT = ROOT / "data" / "processed" / "award_votes.parquet"
UA = "Mozilla/5.0 (personal sports research; one-off polite pull)"


def cached_page(year: int) -> Path | None:
    hits = sorted(RAW.glob(f"*/awards_{year}.html"))
    return hits[-1] if hits else None


def robots() -> urllib.robotparser.RobotFileParser:
    rp = urllib.robotparser.RobotFileParser()
    r = requests.get(f"{BASE}/robots.txt", headers={"User-Agent": UA}, timeout=30)
    r.raise_for_status()
    rp.parse(r.text.splitlines())
    return rp


def fetch(years: list[int], delay: float) -> None:
    todo = [y for y in years if cached_page(y) is None]
    print(f"{len(years) - len(todo)} cached, {len(todo)} to fetch")
    if not todo:
        return
    rp = robots()
    crawl = rp.crawl_delay(UA) or rp.crawl_delay("*") or 3
    delay = max(delay, float(crawl))
    day = RAW / date.today().isoformat()
    day.mkdir(parents=True, exist_ok=True)
    manifest = day / "manifest.csv"
    new = not manifest.exists()
    with open(manifest, "a", newline="", encoding="utf-8") as mf:
        w = csv.writer(mf)
        if new:
            w.writerow(["source", "url", "file", "sha256", "fetched_at", "status"])
        for i, y in enumerate(todo):
            url = f"{BASE}/awards/awards_{y}.html"
            if not rp.can_fetch(UA, url):
                sys.exit(f"robots.txt disallows {url}; stopping")
            if i:
                time.sleep(delay)
            r = requests.get(url, headers={"User-Agent": UA}, timeout=60)
            if r.status_code == 429:
                sys.exit("HTTP 429 (rate limited); stopping. Re-run later: cached pages are kept.")
            r.raise_for_status()
            f = day / f"awards_{y}.html"
            f.write_bytes(r.content)
            w.writerow(["basketball-reference", url, f.name, hashlib.sha256(r.content).hexdigest(),
                        datetime.now(UTC).isoformat(timespec="seconds"), r.status_code])
            mf.flush()
            print(f"  {y}: {len(r.content) // 1024} KB")


def parse(years: list[int]) -> pd.DataFrame:
    frames = []
    for y in years:
        p = cached_page(y)
        if p is None:
            print(f"  {y}: not cached, skipped")
            continue
        frames.append(parse_award_page(p.read_text(encoding="utf-8"), y))
    df = pd.concat(frames, ignore_index=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(OUT, index=False)
    return df


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--start", type=int, default=1997, help="first season end year")
    ap.add_argument("--end", type=int, default=2026, help="last season end year")
    ap.add_argument("--delay", type=float, default=4.0, help="seconds between requests (min 3)")
    ap.add_argument("--parse-only", action="store_true")
    args = ap.parse_args()
    years = list(range(args.start, args.end + 1))
    if not args.parse_only:
        fetch(years, args.delay)
    df = parse(years)
    print(f"\n{len(df)} vote rows -> {OUT.relative_to(ROOT)}")
    summary = df.groupby("award").agg(seasons=("season_end", "nunique"), rows=("player", "size"),
                                      winners=("won", "sum"))
    print(summary.to_string())
    last = df[df["won"]].sort_values("season_end").groupby("award").tail(1)
    print("\nLatest winners:\n", last[["season_end", "award", "player", "award_share"]].to_string(index=False))


if __name__ == "__main__":
    main()
