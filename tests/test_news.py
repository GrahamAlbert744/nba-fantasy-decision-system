"""Tests for the ESPN news parsing used by the weekly newsletter."""
from __future__ import annotations

import pandas as pd

from nba_fantasy.news import (
    annotate, classify, load_config, merge, parse_json, parse_rss, split_writers, week_window,
)
from nba_fantasy.text_sources import build_name_index

RSS = b"""<?xml version="1.0"?>
<rss xmlns:dc="http://purl.org/dc/elements/1.1/"><channel>
<item><title>Lakers trade for a wing</title><link>https://espn.com/a</link>
<description>LeBron James and the Lakers swap picks.</description>
<pubDate>Sat, 19 Dec 2026 21:46:26 EST</pubDate><dc:creator>Shams Charania</dc:creator></item>
<item><title>No date</title><link>https://espn.com/b</link></item>
</channel></rss>"""

JSON = {"articles": [
    {"headline": "Lakers trade for a wing", "description": "d", "published": "2026-12-20T02:46:26Z",
     "byline": None, "type": "HeadlineNews", "links": {"web": {"href": "https://espn.com/a"}}},
    {"headline": "Suns at Jazz preview", "description": "d", "published": "2026-12-20T01:00:00Z",
     "type": "Preview", "links": {"web": {"href": "https://espn.com/p"}}},
    {"headline": "Wembanyama's ankle sprain", "description": "Spurs star sidelined.",
     "published": "2026-12-18T12:00:00Z", "byline": "Brian Windhorst and Tim MacMahon",
     "type": "Story", "links": {"web": {"href": "https://espn.com/c"}}},
]}
CFG = load_config()


def test_split_writers():
    assert split_writers("Brian Windhorst and Tim MacMahon") == ["Brian Windhorst", "Tim MacMahon"]
    assert split_writers("A, B & C") == ["A", "B", "C"]
    assert split_writers(None) == [] and split_writers("  ") == []


def test_parse_rss_converts_time_and_skips_undated():
    rows = parse_rss(RSS)
    assert len(rows) == 1
    assert rows[0]["published"] == "2026-12-20T02:46:26Z"  # EST + 5 h
    assert rows[0]["writers"] == ["Shams Charania"]


def test_merge_keeps_rss_copy_and_drops_previews():
    df = merge(None, parse_json(JSON) + parse_rss(RSS), CFG["keep_types"])
    assert list(df["url"]) == ["https://espn.com/a", "https://espn.com/c"]
    assert df.iloc[0]["writers"] == ["Shams Charania"]  # the RSS copy, with a writer
    again = merge(df, parse_rss(RSS), CFG["keep_types"])
    assert len(again) == 2  # re-pulling the same story adds nothing


def test_classify_uses_whole_words():
    kinds = CFG["kinds"]
    assert classify("Lakers trade for a wing", kinds) == "trade"
    assert classify("Ankle sprain keeps him sidelined", kinds) == "injury"
    assert classify("Signs a four-year extension", kinds) == "contract"
    assert classify("Who is the best shooter? A traderoute of thoughts", kinds) == "analysis"


def test_annotate_tags_players_and_tracked_writers():
    df = merge(None, parse_json(JSON) + parse_rss(RSS), CFG["keep_types"])
    players = [(1, "LeBron James"), (2, "Victor Wembanyama")]
    out = annotate(df, CFG, build_name_index(players), dict(players))
    a = out.set_index("url")
    assert a.loc["https://espn.com/a", "players"] == ["LeBron James"]
    assert a.loc["https://espn.com/c", "players"] == ["Victor Wembanyama"]
    assert a.loc["https://espn.com/c", "kind"] == "injury"
    assert bool(a.loc["https://espn.com/a", "tracked"]) and bool(a.loc["https://espn.com/c", "tracked"])


def test_week_window():
    df = merge(None, parse_json(JSON), CFG["keep_types"])
    w = week_window(df, pd.Timestamp("2026-12-19T00:00:00Z"), days=7)
    assert list(w["url"]) == ["https://espn.com/c"]


def test_rising_players_first_reason_wins_and_filter():
    from nba_fantasy.news import rising_players
    watch = pd.DataFrame({"PLAYER_NAME": ["A", "B", "C"], "p_blend": [0.2, 0.5, 0.1],
                          "ON_PACE": [False, False, True]})
    roy = pd.DataFrame({"PLAYER_NAME": ["B", "D"], "win_chance": [0.1, 0.9]})
    rules = [{"list": "w", "top": 2, "rank_by": "p_blend", "reason": "Watch #{rank}"},
             {"list": "w", "filter": "ON_PACE", "reason": "On pace"},
             {"list": "r", "top": 5, "rank_by": "win_chance", "reason": "ROY #{rank}"}]
    r = rising_players(rules, {"w": watch, "r": roy}).set_index("player")["reason"].to_dict()
    assert r == {"B": "Watch #1", "A": "Watch #2", "C": "On pace", "D": "ROY #1"}


def test_rising_stories_one_row_per_story_and_player():
    from nba_fantasy.news import rising_stories
    items = pd.DataFrame({"url": ["u1", "u2", "u3"], "published": ["2026-12-01", "2026-12-03", "2026-12-02"],
                          "players": [["A", "X"], ["A", "B"], []]})
    rising = pd.DataFrame({"player": ["A", "B"], "reason": ["r1", "r2"]})
    out = rising_stories(items, rising)
    assert list(zip(out.url, out.player)) == [("u2", "A"), ("u2", "B"), ("u1", "A")]
    assert rising_stories(items.iloc[[2]], rising).empty


def test_rising_players_max_age_rule_formats_age():
    from nba_fantasy.news import rising_players
    watch = pd.DataFrame({"PLAYER_NAME": ["Old", "Kid", "Mid"], "AGE": [31.0, 20.0, 23.0]})
    rules = [{"list": "w", "max_age": 23, "reason": "Young, age {AGE}"}]
    r = rising_players(rules, {"w": watch})
    assert list(zip(r.player, r.reason)) == [("Kid", "Young, age 20"), ("Mid", "Young, age 23")]
