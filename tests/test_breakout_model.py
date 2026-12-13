import numpy as np
import pandas as pd
import pytest

from nba_fantasy.analytics import add_rates
from nba_fantasy.breakout_model import (
    age_baseline, build_features, build_targets, precision_at_k, team_opportunity,
)


def _row(pid, start, gp, mins, pts, age=22):
    return {"PLAYER_ID": pid, "PLAYER_NAME": f"P{pid}", "SEASON_START": start,
            "SEASON": f"{start}-{str(start + 1)[-2:]}", "AGE": age + (start - 2018), "GP": gp,
            "MIN": mins, "PTS": pts, "REB": 0, "AST": 0, "STL": 0, "BLK": 0, "TOV": 0,
            "FGA": 100, "FG3A": 10, "FTA": 10, "NBA_FANTASY_PTS": pts,
            "USG_PCT": 0.2, "TS_PCT": 0.55, "PIE": 0.1}


def _frame(rows):
    return add_rates(pd.DataFrame(rows))


def test_features_trend_and_bounce_gap():
    f = build_features(_frame([
        _row(1, 2018, 70, 2100, 1400),   # 20 FPG
        _row(1, 2019, 70, 1050, 700),    # 10 FPG -> bounce gap 10
    ])).set_index("SEASON_START")
    assert f.loc[2018, "HAS_PREV"] == 0 and f.loc[2018, "BOUNCE_GAP"] == 0
    assert f.loc[2019, "FPG_TREND"] == pytest.approx(-10)
    assert f.loc[2019, "BOUNCE_GAP"] == pytest.approx(10)
    assert f.loc[2019, "YEARS_IN_LEAGUE"] == 1


def test_targets_missing_next_season_is_negative_and_last_season_unknown():
    f = build_features(_frame([
        _row(1, 2018, 70, 1400, 700),    # 10 FPG
        _row(1, 2019, 70, 2100, 1400),   # 20 FPG: breakout
        _row(2, 2018, 70, 1400, 700),    # gone in 2019: negative
        _row(3, 2019, 70, 1400, 700),    # last season: unknown
    ]))
    t = build_targets(f).set_index(["PLAYER_ID", "SEASON_START"])["BREAKOUT"]
    assert t[(1, 2018)] == 1.0
    assert t[(2, 2018)] == 0.0
    assert np.isnan(t[(1, 2019)]) and np.isnan(t[(3, 2019)])
    # if 2019 is still in progress, 2018 outcomes are unknown too
    t2 = build_targets(f, last_complete=2018).set_index(["PLAYER_ID", "SEASON_START"])["BREAKOUT"]
    assert np.isnan(t2[(1, 2018)])


def test_age_baseline_shrinks_toward_overall():
    train = pd.DataFrame({"AGE": [20] * 10 + [30] * 10, "BREAKOUT": [1.0] * 5 + [0.0] * 15})
    p = age_baseline(train, pd.DataFrame({"AGE": [20, 30, 45]}), smooth=10)
    assert p[0] > p[2] > p[1]  # unseen age 45 is clipped to 35 -> overall rate


def _games(rows):
    # rows: (season, player, team, game_no, minutes)
    df = pd.DataFrame(rows, columns=["SEASON_START", "PLAYER_ID", "TEAM_ID", "GAME_NO", "MIN"])
    df["GAME_ID"] = df["SEASON_START"].astype(str) + "-" + df["TEAM_ID"].astype(str) + "-" + df["GAME_NO"].astype(str)
    df["GAME_DATE"] = pd.to_datetime("2020-01-01") + pd.to_timedelta(df["GAME_NO"], unit="D") \
        + pd.to_timedelta((df["SEASON_START"] - 2020) * 365, unit="D")
    return df


def test_team_opportunity_vacated_incoming_and_self_excluded():
    # Team 10 in 2020 (2 games): A 30+30, B 20+20, C 10+10. Team 20: D 25+25.
    # 2021: B leaves for team 20, D arrives on team 10, A and C stay, E (rookie) joins team 10.
    g = _games([
        (2020, "A", 10, 1, 30), (2020, "A", 10, 2, 30),
        (2020, "B", 10, 1, 20), (2020, "B", 10, 2, 20),
        (2020, "C", 10, 1, 10), (2020, "C", 10, 2, 10),
        (2020, "D", 20, 1, 25), (2020, "D", 20, 2, 25),
        (2021, "A", 10, 1, 30), (2021, "C", 10, 1, 30), (2021, "D", 10, 1, 20),
        (2021, "B", 20, 1, 30), (2021, "E", 10, 1, 5),
    ])
    o = team_opportunity(g).set_index(["PLAYER_ID", "SEASON_START"])
    # For A (stays on 10): B's 40 min vacated, D's 50 min incoming, over 2 team games
    assert o.loc[("A", 2020), "VACATED_MPG"] == pytest.approx(20.0)
    assert o.loc[("A", 2020), "INCOMING_MPG"] == pytest.approx(25.0)
    assert o.loc[("A", 2020), "NET_OPEN_MPG"] == pytest.approx(-5.0)
    assert o.loc[("A", 2020), "CHANGED_TEAM"] == 0
    # For D (moves to 10): own 50 incoming minutes excluded; B's 40 vacated still count
    assert o.loc[("D", 2020), "INCOMING_MPG"] == pytest.approx(0.0)
    assert o.loc[("D", 2020), "VACATED_MPG"] == pytest.approx(20.0)
    assert o.loc[("D", 2020), "CHANGED_TEAM"] == 1
    # last season in data: no t+1 -> NaN
    assert np.isnan(o.loc[("A", 2021), "VACATED_MPG"])


def test_team_opportunity_player_absent_next_season_uses_end_team_and_excludes_self():
    g = _games([
        (2020, "A", 10, 1, 30), (2020, "B", 10, 1, 20),
        (2021, "B", 10, 1, 30), (2021, "X", 99, 1, 1),
    ])
    o = team_opportunity(g).set_index(["PLAYER_ID", "SEASON_START"])
    # A is gone in 2021: context = team 10; his own 30 departed minutes are excluded
    assert o.loc[("A", 2020), "VACATED_MPG"] == pytest.approx(0.0)
    assert o.loc[("A", 2020), "CHANGED_TEAM"] == 0
    # for B, A's departure opens 30 minutes over 1 game
    assert o.loc[("B", 2020), "VACATED_MPG"] == pytest.approx(30.0)


def test_precision_at_k():
    y = np.array([1, 0, 1, 0])
    p = np.array([0.9, 0.8, 0.1, 0.0])
    assert precision_at_k(y, p, 2) == 0.5
