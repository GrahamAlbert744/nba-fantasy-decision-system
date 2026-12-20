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


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.parse_args()
    for i, (name, url) in enumerate(FEEDS.items()):
        if i:
            time.sleep(1.0)
        probe(name, url)


if __name__ == "__main__":
    main()
