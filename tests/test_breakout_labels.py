import numpy as np
import pandas as pd
import pytest

from nba_fantasy.analytics import add_rates
from nba_fantasy.breakout_labels import jaccard, label_all, load_definitions, tracked_definitions

CFG = load_definitions()


def _row(pid, start, gp, mins, fpts, pie=0.10, age=22):
    return {"PLAYER_ID": pid, "PLAYER_NAME": f"P{pid}", "SEASON_START": start,
            "SEASON": f"{start}-{str(start + 1)[-2:]}", "AGE": age + (start - 2001), "GP": gp,
            "MIN": mins, "PTS": fpts, "REB": 0, "AST": 0, "STL": 0, "BLK": 0, "TOV": 0,
            "FGA": 100, "FG3A": 10, "FTA": 10, "NBA_FANTASY_PTS": fpts,
            "USG_PCT": 0.2, "TS_PCT": 0.55, "PIE": pie}


def _labels(rows):
    # a filler season at the start of the data so test players aren't left-censored
    filler = _row(999, 2000, 10, 100, 10)
    return label_all(add_rates(pd.DataFrame([filler] + rows)), CFG).set_index(
        ["PLAYER_ID", "SEASON_START"])


def test_minutes_only_jump_is_production_not_skill():
    # 20 MPG -> 32 MPG at the same per-minute rate (30 FP36): FPG 16.7 -> 26.7
    lab = _labels([_row(1, 2001, 60, 1200, 1000), _row(1, 2002, 60, 1920, 1600)])
    r = lab.loc[(1, 2001)]
    assert r.BO_production and not r.BO_skill


def test_per_minute_jump_at_same_minutes_is_skill():
    # 25 MPG both years, FP36 25.2 -> 36 (+43 %)
    lab = _labels([_row(1, 2001, 60, 1500, 1050), _row(1, 2002, 60, 1500, 1500)])
    assert lab.loc[(1, 2001), "BO_skill"]


def test_bounce_back_is_production_but_not_new_high():
    lab = _labels([
        _row(1, 2001, 70, 2100, 2100),   # 30 FPG career best
        _row(1, 2002, 60, 900, 900),     # 15 FPG injury year
        _row(1, 2003, 70, 2100, 2100),   # back to 30
    ])
    r = lab.loc[(1, 2002)]
    assert r.BO_production and not r.BO_new_high


def test_impact_uses_pie_change():
    lab = _labels([_row(1, 2001, 60, 1500, 1000, pie=0.08),
                   _row(1, 2002, 60, 1500, 1000, pie=0.11)])
    assert lab.loc[(1, 2001), "BO_impact"] and not lab.loc[(1, 2001), "BO_production"]


def test_stickiness_nan_without_t2_and_true_when_gain_kept():
    lab = _labels([_row(1, 2001, 60, 1200, 1000), _row(1, 2002, 60, 1920, 1600),
                   _row(1, 2003, 60, 1920, 1500),
                   _row(2, 2001, 60, 1200, 1000), _row(2, 2002, 60, 1920, 1600)])
    assert lab.loc[(1, 2001), "STICKY_production"] == 1.0
    assert np.isnan(lab.loc[(2, 2001), "STICKY_production"])


def test_left_censored_players_are_excluded():
    rows = [_row(5, 2000, 60, 1200, 1000, age=30), _row(5, 2001, 60, 1920, 1600, age=30)]
    lab = label_all(add_rates(pd.DataFrame(rows)), CFG)
    assert lab.empty


def test_jaccard():
    a = pd.Series([True, True, False, False])
    b = pd.Series([True, False, True, False])
    assert jaccard(a, b) == pytest.approx(1 / 3)


def test_tracked_definitions_are_new_high_and_skill():
    assert tracked_definitions(CFG) == ["new_high", "skill"]


def test_tracked_definitions_rejects_unknown_and_handles_missing():
    with pytest.raises(ValueError):
        tracked_definitions({"tracked": ["nope"], "definitions": CFG["definitions"]})
    assert tracked_definitions({"definitions": CFG["definitions"]}) == []
