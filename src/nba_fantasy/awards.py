"""Parse Basketball-Reference season award pages (/awards/awards_<year>.html) into vote rows.

Aim 3 (award models) and the MIP check of the breakout labels. Each page has one voting
table per award (MVP, ROY, DPOY, SMOY, MIP, ...). Most tables sit inside HTML comments, so
comments are parsed too. Every cell is read by its `data-stat` attribute, which is stable
across seasons, rather than by column position.
"""
from __future__ import annotations

import pandas as pd
from bs4 import BeautifulSoup, Comment

from nba_fantasy.text_sources import normalize

SUFFIXES = {"jr", "sr", "ii", "iii", "iv"}
# Basketball-Reference full name -> NBA.com nickname, found when linking MIP votes (2026-12-13)
ALIASES = {"isaacaustin": "ikeaustin", "ronaldmurray": "flipmurray"}

# table id on the page -> award code used in this project
AWARD_TABLES = {"mvp": "MVP", "roy": "ROY", "dpoy": "DPOY", "smoy": "SMOY", "mip": "MIP",
                "clutch_poy": "CLUTCH"}
NUMERIC = ["age", "votes_first", "points_won", "points_max", "award_share"]


def _tables(html: str) -> list:
    """All <table> elements, including those hidden in HTML comments."""
    soup = BeautifulSoup(html, "html.parser")
    found = soup.find_all("table")
    for c in soup.find_all(string=lambda s: isinstance(s, Comment)):
        if "<table" in c:
            found.extend(BeautifulSoup(c, "html.parser").find_all("table"))
    return found


def _rows(table) -> list[dict]:
    out = []
    body = table.find("tbody") or table
    for tr in body.find_all("tr"):
        if "thead" in (tr.get("class") or []):
            continue  # repeated header rows inside long tables
        cells = tr.find_all(["th", "td"])
        row = {c.get("data-stat"): c.get_text(strip=True) for c in cells if c.get("data-stat")}
        player = tr.find(attrs={"data-stat": "player"})
        if not player or not row.get("player"):
            continue
        row["player_id"] = player.get("data-append-csv") or ""
        out.append(row)
    return out


def parse_award_page(html: str, season_end: int) -> pd.DataFrame:
    """Vote rows for one season: one row per player per award.

    season_end is the year the season ends (2025 for 2024-25). Columns: season_end,
    award, rank, player, player_id, age, team_id, votes_first, points_won, points_max,
    award_share, won (rank 1, ties included). Stats columns from the page are kept as text.
    """
    frames = []
    for t in _tables(html):
        award = AWARD_TABLES.get(t.get("id", ""))
        if award is None:
            continue
        rows = _rows(t)
        if rows:
            df = pd.DataFrame(rows)
            df.insert(0, "award", award)
            frames.append(df)
    if not frames:
        return pd.DataFrame(columns=["season_end", "award", "rank", "player", "player_id"])
    out = pd.concat(frames, ignore_index=True)
    out.insert(0, "season_end", season_end)
    for c in NUMERIC:
        if c in out:
            out[c] = pd.to_numeric(out[c].replace("", None), errors="coerce")
    if "rank" in out:
        out["won"] = out["rank"].str.rstrip("T").eq("1")
    return out.drop_duplicates(["award", "player_id", "player"])


def name_key(name: str) -> str:
    """Join key for names across sources: 'P.J. Tucker' and 'PJ Tucker' -> 'pjtucker';
    accents and Jr./III suffixes dropped."""
    tokens = normalize((name or "").replace("ı", "i")).split()
    # a suffix only counts after the first name: "JR Smith" keeps its "jr"
    tokens = tokens[:1] + [t for t in tokens[1:] if t not in SUFFIXES]
    key = "".join(tokens)
    return ALIASES.get(key, key)


def link_to_nba(votes: pd.DataFrame, seasons: pd.DataFrame) -> pd.DataFrame:
    """Add the NBA.com PLAYER_ID to award vote rows, matching name within the season.

    votes: parse_award_page output (season_end). seasons: player_seasons table
    (PLAYER_ID, PLAYER_NAME, SEASON_START). A season ending in Y starts in Y-1.
    Rows with no match, or an ambiguous one, get PLAYER_ID = NA (never guessed).
    """
    s = (seasons[["PLAYER_ID", "PLAYER_NAME", "SEASON_START"]]
         .drop_duplicates(["PLAYER_ID", "SEASON_START"]).copy())
    s["KEY"] = s["PLAYER_NAME"].map(name_key)
    counts = s.groupby(["SEASON_START", "KEY"])["PLAYER_ID"].transform("nunique")
    s = s[counts == 1]
    v = votes.copy()
    v["SEASON_START"] = v["season_end"] - 1
    v["KEY"] = v["player"].map(name_key)
    out = v.merge(s[["SEASON_START", "KEY", "PLAYER_ID"]], on=["SEASON_START", "KEY"], how="left")
    out["PLAYER_ID"] = out["PLAYER_ID"].astype("Int64")
    return out.drop(columns="KEY")
