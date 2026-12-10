"""Check NBA YouTube channels: resolve channel IDs and list recent uploads via public RSS.

Purpose : source review for the NBA text-data track (2026-12-09). Read-only, no API key.
Inputs  : channel handles in HANDLES below.
Outputs : prints channel id, title and the latest uploads (date + title) per channel.
Run     : python scripts/2026-12-09_check_youtube_channels.py
Notes   : uses https://www.youtube.com/feeds/videos.xml?channel_id=... (last ~15 uploads).
          Transcripts are a separate step (youtube-transcript-api from a home IP).
"""
import re
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")  # video titles contain emoji; Windows console defaults to cp1252
import xml.etree.ElementTree as ET

HANDLES = ["thehqenba", "Sros1", "6manYT"]
UA = {"User-Agent": "Mozilla/5.0", "Accept-Language": "en-US,en;q=0.9"}
NS = {"a": "http://www.w3.org/2005/Atom"}


def get(url: str) -> str:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8", "replace")


def channel_id(handle: str) -> str | None:
    html = get(f"https://www.youtube.com/@{handle}")
    m = re.search(r'"(?:externalId|channelId)":"(UC[\w-]{22})"', html)
    return m.group(1) if m else None


for h in HANDLES:
    try:
        cid = channel_id(h)
        if not cid:
            print(f"@{h}: channel id not found")
            continue
        feed = ET.fromstring(get(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}"))
        title = feed.findtext("a:title", namespaces=NS)
        entries = feed.findall("a:entry", NS)
        print(f"\n@{h}  id={cid}  title={title}  entries={len(entries)}")
        for e in entries[:12]:
            print("  ", e.findtext("a:published", namespaces=NS)[:10], "|", e.findtext("a:title", namespaces=NS))
    except Exception as exc:  # report and continue with the next channel
        print(f"@{h}: error {exc!r}")
