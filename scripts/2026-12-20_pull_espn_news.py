"""Weekly pull of ESPN NBA news for the journalist newsletter (run by hand once a week).

Purpose : fetch ESPN's NBA RSS feed and JSON news endpoint (2 requests, 1 s apart), save
          both raw responses, add new stories to a running archive, and tag each story's
          kind, writers and players. Headlines, writers, links and blurbs only; never full
          article text. Date: 2026-12-20.
Inputs  : references/newsletter.yml; data/processed/player_seasons.parquet (names to tag)
Outputs : data/raw/espn_news/<YYYY-MM-DD>/<HHMMSS>_{rss.xml,news.json} + manifest.csv,
          data/processed/news_items.parquet (archive, one row per story; all git-ignored)
Run     : .venv/Scripts/python scripts/2026-12-20_pull_espn_news.py
          (--offline re-annotates the archive without fetching)
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from nba_fantasy.news import annotate, load_config, merge, parse_json, parse_rss  # noqa: E402
from nba_fantasy.text_sources import build_name_index  # noqa: E402

RAW = ROOT / "data" / "raw" / "espn_news"
ARCHIVE = ROOT / "data" / "processed" / "news_items.parquet"
SEASONS = ROOT / "data" / "processed" / "player_seasons.parquet"
UA = {"User-Agent": "Mozilla/5.0 (personal NBA research; weekly news pull)"}


def append_manifest(row: dict) -> None:
    path = RAW / "manifest.csv"
    new = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)


def fetch(url: str, dest: Path, params: dict | None = None) -> bytes:
    """GET once, save the raw bytes and a manifest row; raise on HTTP errors."""
    r = requests.get(url, params=params, headers=UA, timeout=30)
    r.raise_for_status()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(r.content)
    append_manifest({"fetched_at": datetime.now(UTC).isoformat(timespec="seconds"),
                     "url": url, "params": json.dumps(params or {}), "file": dest.name,
                     "sha256": hashlib.sha256(r.content).hexdigest(), "bytes": len(r.content)})
    return r.content


def name_index() -> tuple[dict, dict]:
    """Players from the last two seasons: active names to tag in headlines."""
    s = pd.read_parquet(SEASONS, columns=["SEASON_START", "PLAYER_ID", "PLAYER_NAME"])
    s = s[s.SEASON_START >= s.SEASON_START.max() - 1].drop_duplicates("PLAYER_ID")
    pairs = list(zip(s.PLAYER_ID, s.PLAYER_NAME))
    return build_name_index(pairs), dict(pairs)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--offline", action="store_true", help="re-annotate the archive only")
    args = ap.parse_args()
    cfg = load_config()
    archive = pd.read_parquet(ARCHIVE) if ARCHIVE.exists() else None
    if archive is not None:
        archive["writers"] = archive["writers"].map(list)
    rows: list[dict] = []
    if not args.offline:
        now = datetime.now(UTC)
        stem = RAW / now.strftime("%Y-%m-%d") / now.strftime("%H%M%S")
        rows += parse_rss(fetch(cfg["feeds"]["espn_rss"], Path(f"{stem}_rss.xml")))
        time.sleep(1.0)
        payload = fetch(cfg["feeds"]["espn_json"], Path(f"{stem}_news.json"),
                        {"limit": cfg["json_limit"]})
        rows += parse_json(json.loads(payload))
    before = 0 if archive is None else len(archive)
    keep = [c for c in ("id", "source", "published", "headline", "blurb", "writers", "url", "type")]
    base = None if archive is None else archive[keep]
    df = annotate(merge(base, rows, cfg["keep_types"]), cfg, *name_index())
    ARCHIVE.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(ARCHIVE, index=False)
    print(f"fetched {len(rows)} items; archive {before} -> {len(df)} stories")
    if len(df):
        print(f"covers {df.published.min()} to {df.published.max()}")
        print(df.kind.value_counts().to_dict())
        writers = df.writers.explode().dropna().value_counts().head(10).to_dict()
        print(f"writers: {writers}")
        print(f"stories by tracked writers: {int(df.tracked.sum())}")


if __name__ == "__main__":
    main()
