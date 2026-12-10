import numpy as np
import pandas as pd
import pytest

from nba_fantasy.analytics import add_rates
from nba_fantasy.breakout_model import (
    age_baseline, build_features, build_targets, precision_at_k,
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


def test_precision_at_k():
    y = np.array([1, 0, 1, 0])
    p = np.array([0.9, 0.8, 0.1, 0.0])
    assert precision_at_k(y, p, 2) == 0.5
