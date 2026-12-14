"""Tests for award_models.py on a tiny synthetic league."""
import pandas as pd
import pytest

from nba_fantasy.award_models import ppg_baseline, rookie_table, season_ranks, summarize_ranks


def _p(pid, start, gp, pts, w_pct=0.5, age=21):
    return {"PLAYER_ID": pid, "PLAYER_NAME": f"P{pid}", "SEASON_START": start, "GP": gp,
            "MIN": gp * 25, "PTS": pts, "REB": gp * 4, "AST": gp * 2, "STL": gp, "BLK": 0,
            "PIE": 0.1, "TS_PCT": 0.55, "USG_PCT": 0.2, "W_PCT": w_pct, "AGE": age}


SEASONS = pd.DataFrame([
    _p(1, 2000, 80, 800, age=30),          # in the first data season: dropped (may be a veteran)
    _p(1, 2001, 80, 800, age=31),          # not a rookie
    _p(2, 2001, 80, 1600),                 # rookie, 20 PPG
    _p(3, 2001, 30, 750),                  # rookie, 25 PPG but only 30 games
    _p(4, 2001, 70, 700),                  # rookie, 10 PPG
    _p(5, 2002, 60, 900),                  # rookie in a season without votes yet
])
VOTES = pd.DataFrame({"PLAYER_ID": [4, 2], "SEASON_START": [2001, 2001],
                      "award_share": [0.9, 0.3], "won": [True, False]})


def test_rookie_table_keeps_only_rookies_and_fills_targets():
    r = rookie_table(SEASONS, VOTES).set_index("PLAYER_ID")
    assert set(r.index) == {2, 3, 4, 5}
    assert r.loc[3, "award_share"] == 0.0 and not r.loc[3, "won"]
    assert pd.isna(r.loc[5, "won"])                      # season without votes stays unknown
    assert r.loc[2, "PPG"] == pytest.approx(20.0)


def test_ppg_baseline_prefers_rookies_with_enough_games():
    r = rookie_table(SEASONS, VOTES)
    r["base"] = ppg_baseline(r)
    top = r[r.SEASON_START == 2001].sort_values("base", ascending=False).iloc[0]
    assert top.PLAYER_ID == 2                            # 20 PPG over 80 games beats 25 over 30


def test_season_ranks_finds_winner_position():
    r = rookie_table(SEASONS, VOTES)
    r["base"] = ppg_baseline(r)
    ranks = season_ranks(r, "base")
    assert ranks.loc[2001, "winner_rank"] == 2           # winner (P4) is second by baseline
    assert ranks.loc[2001, "predicted"] == "P2"
    s = summarize_ranks(ranks)
    assert s["top1"] == 0.0 and s["top3"] == 1.0


# --- MIP -------------------------------------------------------------------------------
def _s(pid, start, gp, mins, pts, fpts, pie=0.1, age=22):
    return {"PLAYER_ID": pid, "PLAYER_NAME": f"P{pid}", "SEASON_START": start, "GP": gp,
            "MIN": mins, "PTS": pts, "REB": 0, "AST": 0, "STL": 0, "BLK": 0, "TOV": 0,
            "FGA": 100, "FG3A": 10, "FTA": 10, "NBA_FANTASY_PTS": fpts, "PIE": pie,
            "TS_PCT": 0.55, "USG_PCT": 0.2, "W_PCT": 0.5, "AGE": age + start - 2001}


MIP_SEASONS = pd.DataFrame([
    _s(99, 2000, 80, 2000, 800, 1600),                                 # filler: first data season
    _s(1, 2001, 80, 1600, 800, 1600), _s(1, 2002, 80, 2800, 1800, 3200),  # big jump: 10 -> 22.5 PPG
    _s(2, 2001, 80, 1600, 800, 1600), _s(2, 2002, 80, 1600, 820, 1650),   # flat
    _s(3, 2001, 80, 1600, 800, 1600), _s(3, 2002, 20, 1000, 600, 900),    # too few games in 2002
    _s(4, 2001, 10, 100, 40, 80), _s(4, 2002, 80, 2400, 1200, 2400),      # under 200 prior minutes
])


def test_mip_table_candidates_and_labels():
    from nba_fantasy.award_models import mip_features, mip_table
    from nba_fantasy.breakout_labels import load_definitions
    cfg = load_definitions()
    votes = pd.DataFrame({"PLAYER_ID": [1], "SEASON_START": [2002], "award_share": [0.8],
                          "won": [True]})
    t = mip_table(MIP_SEASONS, votes, cfg).set_index("PLAYER_ID")
    assert set(t.index) == {1, 2}                       # 3: half-season rule; 4: prior minutes
    assert (t["SEASON_START"] == 2002).all() and (t["PRIOR_SEASON"] == 2001).all()
    assert t.loc[1, "D_PPG"] == pytest.approx(12.5)
    assert t.loc[1, "BO_new_high"] == 1.0 and t.loc[2, "BO_new_high"] == 0.0
    assert t.loc[1, "won"] and not t.loc[2, "won"] and t.loc[2, "award_share"] == 0.0
    assert set(mip_features(cfg)) <= set(t.columns)
