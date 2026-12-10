import pandas as pd
import pytest

from nba_fantasy.analytics import add_rates, averageness, label_breakouts, next_season_pairs
from nba_fantasy.text_sources import build_name_index, normalize, tag_mentions


def _season(start, rows):
    df = pd.DataFrame(rows)
    df["SEASON_START"] = start
    df["SEASON"] = f"{start}-{str(start + 1)[-2:]}"
    for c, v in {"STL": 50, "BLK": 30, "TOV": 100, "FG3A": 200, "FTA": 150, "FGA": 800,
                 "TS_PCT": 0.56, "USG_PCT": 0.2, "PIE": 0.1, "AGE": 24}.items():
        if c not in df:
            df[c] = v
    df["NBA_FANTASY_PTS"] = df["PTS"] + 1.2 * df["REB"] + 1.5 * df["AST"]
    return df


def test_add_rates_per36_and_fpg():
    df = add_rates(_season(2020, [{"PLAYER_ID": 1, "PLAYER_NAME": "A", "GP": 10, "MIN": 360,
                                   "PTS": 200, "REB": 50, "AST": 40}]))
    assert df.loc[0, "PTS36"] == pytest.approx(20.0)
    assert df.loc[0, "FPG"] == pytest.approx((200 + 60 + 60) / 10)


def test_averageness_center_player_is_closest():
    rows = [{"PLAYER_ID": i, "PLAYER_NAME": str(i), "GP": 70, "MIN": 2000, "PTS": p,
             "REB": 300, "AST": 200} for i, p in enumerate([800, 1000, 1200])]
    q = averageness(add_rates(_season(2020, rows)))
    assert q.sort_values("AVG_DIST").iloc[0]["PLAYER_ID"] == 1


def test_breakout_label_needs_relative_and_absolute_jump():
    s1 = _season(2020, [
        {"PLAYER_ID": 1, "PLAYER_NAME": "Jumper", "GP": 60, "MIN": 1200, "PTS": 600, "REB": 0, "AST": 0},
        {"PLAYER_ID": 2, "PLAYER_NAME": "Small", "GP": 60, "MIN": 1200, "PTS": 120, "REB": 0, "AST": 0},
    ])
    s2 = _season(2021, [
        {"PLAYER_ID": 1, "PLAYER_NAME": "Jumper", "GP": 60, "MIN": 2000, "PTS": 1200, "REB": 0, "AST": 0},
        {"PLAYER_ID": 2, "PLAYER_NAME": "Small", "GP": 60, "MIN": 1300, "PTS": 240, "REB": 0, "AST": 0},
    ])
    p = label_breakouts(next_season_pairs(add_rates(pd.concat([s1, s2], ignore_index=True))))
    got = dict(zip(p["PLAYER_ID"], p["BREAKOUT"]))
    assert got == {1: True, 2: False}  # player 2 doubled, but only +2 FPG


def test_normalize_strips_accents():
    assert normalize("Luka Dončić!") == "luka doncic"


def test_tag_mentions_full_name_not_double_counted_and_ambiguous_surname_skipped():
    idx = build_name_index([(1, "Stephen Curry"), (2, "Jalen Green"), (3, "Draymond Green"),
                            (4, "Nikola Jokić")])
    c = tag_mentions("Stephen Curry and Curry again; Jokic! the green light", idx)
    assert c[1] == 2 and c[4] == 1
    assert 2 not in c and 3 not in c


def test_legend_surname_does_not_tag_active_namesake():
    idx = build_name_index([(1, "DeAndre Jordan")])
    assert tag_mentions("Jordan was the greatest", idx) == {}
    assert tag_mentions("DeAndre Jordan set a screen", idx)[1] == 1
