"""Text-track helpers: YouTube channel feeds and player-mention tagging.

Analytics track (2026-12-09). Network functions are thin; the tagging logic is pure and tested.
"""
from __future__ import annotations

import re
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import dataclass

UA = {"User-Agent": "Mozilla/5.0", "Accept-Language": "en-US,en;q=0.9"}
ATOM = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}

# Channel ids resolved 2026-12-09 by scripts/2026-12-09_check_youtube_channels.py
CHANNELS = {
    "HQE": "UCsMlZjD1TYf-LK29xOzhc-A",
    "SROS": "UCaItHk1g4BFncmfuWlhwm7g",  # handle @Sros1 = "Extra SROS"
    "6Man": "UCH9vY_kzBKhDDrpMavKxTIQ",
}


@dataclass
class Video:
    channel: str
    video_id: str
    title: str
    published: str
    url: str


def _get(url: str, timeout: int = 20) -> str:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def recent_videos(channel: str, channel_id: str, include_shorts: bool = False) -> list[Video]:
    """Latest ~15 uploads from the channel's public RSS feed (no API key)."""
    feed = ET.fromstring(_get(f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"))
    out = []
    for e in feed.findall("a:entry", ATOM):
        link = e.find("a:link", ATOM).get("href", "")
        if "/shorts/" in link and not include_shorts:
            continue
        out.append(Video(channel, e.findtext("yt:videoId", namespaces=ATOM),
                         e.findtext("a:title", namespaces=ATOM),
                         e.findtext("a:published", namespaces=ATOM), link))
    return out


# ---------------- mention tagging (pure) ----------------

def normalize(text: str) -> str:
    """Lowercase, strip accents and punctuation: 'Dončić' -> 'doncic'."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"[^a-z0-9 ]+", " ", text.lower())
    return re.sub(r"\s+", " ", text).strip()


# Surnames that are also everyday words or very common; matched only as full names.
AMBIGUOUS_SURNAMES = {
    "green", "brown", "white", "black", "young", "king", "james", "love", "smith", "johnson",
    "williams", "jones", "davis", "harris", "jackson", "thompson", "allen", "walker", "wright",
    "miller", "martin", "murray", "hill", "porter", "holiday", "bridges", "ball", "house",
    "payne", "hart", "rose", "wells", "christie", "watford", "battle", "early", "gay", "best",
    # surnames of legends who dominate pundit talk but share a name with an active player
    # (found 2026-12-09: "Jordan" was tagging DeAndre Jordan for Michael Jordan)
    "jordan", "bryant", "russell", "robinson", "pippen", "oneal", "bird", "chamberlain",
}


def build_name_index(players: list[tuple[int, str]]) -> dict[str, int | None]:
    """Map name keys to player ids.

    Keys are the full normalized name, plus the surname when it is unique among the given
    players and not in AMBIGUOUS_SURNAMES. A surname shared by two players maps to None.
    """
    index: dict[str, int | None] = {}
    surname_owner: dict[str, set[int]] = {}
    for pid, name in players:
        full = normalize(name)
        if not full:
            continue
        index[full] = pid
        parts = full.split()
        if len(parts) >= 2:
            last = parts[-1] if parts[-1] not in {"jr", "sr", "ii", "iii", "iv"} else parts[-2]
            surname_owner.setdefault(last, set()).add(pid)
    for last, owners in surname_owner.items():
        if last in index or last in AMBIGUOUS_SURNAMES or len(last) < 4:
            continue
        index[last] = next(iter(owners)) if len(owners) == 1 else None
    return index


def tag_mentions(text: str, index: dict[str, int | None]) -> Counter:
    """Count player mentions in text. Full names are matched first and consumed,
    so 'Stephen Curry' counts once (not again as 'curry')."""
    t = f" {normalize(text)} "
    counts: Counter = Counter()
    for key in sorted(index, key=lambda k: -len(k)):  # longest keys first
        pid = index[key]
        pattern = f" {key} "
        n = t.count(pattern)
        if n and pid is not None:
            counts[pid] += n
        if n:
            t = t.replace(pattern, " ")
    return counts
