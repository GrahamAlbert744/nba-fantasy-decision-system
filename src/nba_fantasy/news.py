"""ESPN NBA news items for the weekly journalist newsletter.

Parses ESPN's NBA RSS feed and JSON news endpoint into one table of headlines, writers,
links and short blurbs (never full article text), classifies each story's kind, tags the
players it mentions, and keeps a running archive across weekly pulls. Rules live in
references/newsletter.yml.
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

import pandas as pd
import yaml

from nba_fantasy.text_sources import tag_mentions

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "references" / "newsletter.yml"
DC = "{http://purl.org/dc/elements/1.1/}creator"
COLUMNS = ["id", "source", "published", "headline", "blurb", "writers", "url", "type"]


def load_config(path: Path = CONFIG) -> dict:
    """Read the newsletter config (feeds, tracked writers, story rules)."""
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def split_writers(byline: str | None) -> list[str]:
    """'Brian Windhorst and Tim MacMahon' -> ['Brian Windhorst', 'Tim MacMahon']."""
    if not byline or not byline.strip():
        return []
    parts = re.split(r",\s*|\s+and\s+|\s*&\s*", byline.strip())
    return [p.strip() for p in parts if p.strip()]


def _utc(ts: pd.Timestamp) -> str:
    return ts.tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_rss(content: bytes) -> list[dict]:
    """Items of an RSS feed; the link is the id, dc:creator gives the writers."""
    rows = []
    for item in ET.fromstring(content).findall(".//item"):
        link = (item.findtext("link") or "").strip()
        date = item.findtext("pubDate")
        if not link or not date:
            continue
        rows.append({
            "id": link, "source": "espn_rss",
            "published": _utc(pd.Timestamp(parsedate_to_datetime(date))),
            "headline": (item.findtext("title") or "").strip(),
            "blurb": (item.findtext("description") or "").strip(),
            "writers": split_writers(item.findtext(DC) or item.findtext("author")),
            "url": link, "type": "Story",
        })
    return rows


def parse_json(payload: dict) -> list[dict]:
    """Articles from ESPN's JSON news endpoint; the web link is the id."""
    rows = []
    for a in payload.get("articles", []):
        url = ((a.get("links") or {}).get("web") or {}).get("href", "")
        if not url or not a.get("published"):
            continue
        rows.append({
            "id": url, "source": "espn_json",
            "published": _utc(pd.Timestamp(a["published"])),
            "headline": (a.get("headline") or "").strip(),
            "blurb": (a.get("description") or "").strip(),
            "writers": split_writers(a.get("byline")),
            "url": url, "type": a.get("type", ""),
        })
    return rows


def classify(text: str, kinds: dict[str, list[str]]) -> str:
    """First kind whose words appear (whole words) in the text; otherwise 'analysis'."""
    words = set(re.findall(r"[a-z']+", text.lower()))
    for kind, keys in kinds.items():
        if words & set(keys):
            return kind
    return "analysis"


def merge(archive: pd.DataFrame | None, rows: list[dict], keep_types: list[str]) -> pd.DataFrame:
    """Add new rows to the archive, one row per url.

    The same story can arrive from both feeds; the RSS copy is kept when both exist because
    it carries the writer's name more often. Auto-written types (previews, recaps, video)
    are dropped.
    """
    new = pd.DataFrame(rows, columns=COLUMNS)
    new = new[new["type"].isin(keep_types)]
    frames = [f for f in (archive, new) if f is not None and len(f)]
    if not frames:
        return pd.DataFrame(columns=COLUMNS)
    df = pd.concat(frames, ignore_index=True)
    df["has_writer"] = df["writers"].map(len) > 0
    df = df.sort_values(["has_writer", "source"], ascending=[False, False])
    df = df.drop_duplicates("url").drop(columns="has_writer")
    return df.sort_values("published", ascending=False).reset_index(drop=True)


def annotate(df: pd.DataFrame, cfg: dict, index: dict[str, int | None],
             names: dict[int, str]) -> pd.DataFrame:
    """Add story kind, tracked-writer flag and the players each item mentions."""
    out = df.copy()
    text = out["headline"] + ". " + out["blurb"]
    out["kind"] = text.map(lambda t: classify(t, cfg["kinds"]))
    tracked = set(cfg["tracked_writers"])
    out["tracked"] = out["writers"].map(lambda ws: any(w in tracked for w in ws))
    out["players"] = text.map(
        lambda t: [names[p] for p, _ in tag_mentions(t, index).most_common() if p in names])
    return out


def rising_players(rules: list[dict], tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Up-and-coming players from the lab's own lists, one row per player.

    Each rule names a table (``list``) and selects rows one of three ways: its ``top`` rows
    by ``rank_by`` (highest first), rows where the boolean column ``filter`` is true, or
    rows with ``AGE`` at or below ``max_age``. The reason text may use ``{rank}`` and any
    column of the row (e.g. ``{AGE}``). A player keeps the reason of the first rule that
    names him.
    """
    rows, seen = [], set()
    for rule in rules:
        t = tables[rule["list"]]
        if "filter" in rule:
            t = t[t[rule["filter"]].astype(bool)]
        elif "max_age" in rule:
            t = t[t["AGE"] <= rule["max_age"]].sort_values("AGE")
        else:
            t = t.sort_values(rule["rank_by"], ascending=False).head(rule["top"])
        for rank, row in enumerate(t.to_dict("records"), start=1):
            name = row["PLAYER_NAME"]
            if name not in seen:
                seen.add(name)
                fields = {k: (int(v) if isinstance(v, float) and v.is_integer() else v)
                          for k, v in row.items()}
                rows.append({"player": name, "reason": rule["reason"].format(rank=rank, **fields)})
    return pd.DataFrame(rows, columns=["player", "reason"])


def rising_stories(items: pd.DataFrame, rising: pd.DataFrame) -> pd.DataFrame:
    """One row per (story, rising player it mentions), newest first."""
    why = dict(zip(rising["player"], rising["reason"]))
    out = items.explode("players").rename(columns={"players": "player"})
    out = out[out["player"].isin(why)].copy()
    out["reason"] = out["player"].map(why)
    return out.sort_values("published", ascending=False).reset_index(drop=True)


def week_window(df: pd.DataFrame, end: pd.Timestamp, days: int = 7) -> pd.DataFrame:
    """Items published in the `days` days up to `end` (UTC), newest first."""
    ts = pd.to_datetime(df["published"], utc=True)
    keep = (ts > end - pd.Timedelta(days=days)) & (ts <= end)
    return df[keep].sort_values("published", ascending=False)
