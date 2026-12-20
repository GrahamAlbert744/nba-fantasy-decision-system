"""Probe candidate NBA news feeds (ESPN, NBA.com) for the journalist newsletter.

Purpose : before designing a newsletter of NBA journalists' commentary, check which public
          RSS feeds answer, how many items they carry, and whether items name their author
          (needed to track people such as Shams Charania). Read-only, one request per feed,
          1 s apart; nothing saved. Date: 2026-12-20.
Inputs  : the feed URLs below (public RSS)
Outputs : printed status, item count, newest item, and author counts per feed
Run     : .venv/Scripts/python scripts/2026-12-20_probe_news_feeds.py
"""
from __future__ import annotations

import argparse
import sys
import time
import xml.etree.ElementTree as ET
from collections import Counter

import requests

FEEDS = {
    "ESPN NBA news": "https://www.espn.com/espn/rss/nba/news",
    "NBA.com news (rss.xml)": "https://www.nba.com/news/rss.xml",
    "NBA.com (legacy rss)": "https://www.nba.com/rss/nba_rss.xml",
}
UA = "Mozilla/5.0 (personal NBA research; feed check)"
DC = "{http://purl.org/dc/elements/1.1/}creator"


def probe(name: str, url: str) -> None:
    try:
        r = requests.get(url, headers={"User-Agent": UA}, timeout=30)
    except requests.RequestException as e:
        print(f"{name}: request failed ({type(e).__name__})")
        return
    ctype = r.headers.get("content-type", "")
    print(f"{name}: HTTP {r.status_code}, {ctype}, {len(r.content) // 1024} KB")
    if r.status_code != 200 or "xml" not in ctype and not r.text.lstrip().startswith("<?xml"):
        return
    try:
        items = ET.fromstring(r.content).findall(".//item")
    except ET.ParseError:
        print("  not parseable XML")
        return
    authors = Counter((i.findtext(DC) or i.findtext("author") or "(none)").strip() for i in items)
    print(f"  {len(items)} items; newest: {items[0].findtext('pubDate') if items else '-'}")
    if items:
        print(f"  first title: {items[0].findtext('title')}")
    print(f"  authors: {dict(authors.most_common(8))}")


JSON_NEWS = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/news"


def probe_json(limit: int) -> None:
    """ESPN's JSON news endpoint: how many articles, how far back, and whether bylines exist."""
    r = requests.get(JSON_NEWS, params={"limit": limit}, headers={"User-Agent": UA}, timeout=30)
    print(f"ESPN JSON news (limit={limit}): HTTP {r.status_code}, {len(r.content) // 1024} KB")
    if r.status_code != 200:
        return
    arts = r.json().get("articles", [])
    dates = sorted(a.get("published", "") for a in arts)
    bylines = Counter((a.get("byline") or "(none)") for a in arts)
    types = Counter(a.get("type", "?") for a in arts)
    print(f"  {len(arts)} articles, {dates[0] if dates else '-'} to {dates[-1] if dates else '-'}")
    print(f"  types: {dict(types)}; keys: {sorted(arts[0].keys()) if arts else []}")
    print(f"  bylines: {dict(bylines.most_common(10))}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json-limit", type=int, default=100)
    args = ap.parse_args()
    for i, (name, url) in enumerate(FEEDS.items()):
        if i:
            time.sleep(1.0)
        probe(name, url)
    time.sleep(1.0)
    probe_json(args.json_limit)


if __name__ == "__main__":
    main()
