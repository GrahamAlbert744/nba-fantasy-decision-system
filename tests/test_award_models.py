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


# --- MVP -------------------------------------------------------------------------------
def _m(pid, start, team, gp, mpg, pts, pie, w_pct, count=1):
    return {"PLAYER_ID": pid, "PLAYER_NAME": f"P{pid}", "SEASON_START": start, "TEAM_ID": team,
            "TEAM_COUNT": count, "GP": gp, "MIN": gp * mpg, "PTS": gp * pts, "REB": gp * 5,
            "AST": gp * 5, "STL": gp, "BLK": gp, "PLUS_MINUS": gp * 2, "PIE": pie,
            "TS_PCT": 0.6, "USG_PCT": 0.3, "NET_RATING": 5.0, "W_PCT": w_pct}


MVP_SEASONS = pd.DataFrame([
    _m(1, 2022, 10, 82, 35, 30, 0.20, 0.70), _m(2, 2022, 20, 82, 34, 25, 0.18, 0.60),
    _m(3, 2022, 30, 82, 30, 20, 0.15, 0.40), _m(4, 2022, 40, 82, 33, 22, 0.16, 0.65),
    _m(5, 2022, 50, 42, 36, 28, 0.19, 0.30),                        # just over half: still in
    _m(6, 2022, 60, 82, 15, 10, 0.10, 0.50),                        # under 25 MPG: out
    _m(1, 2023, 10, 60, 35, 32, 0.21, 0.70),                        # 60 games after the rule: out
    _m(2, 2023, 20, 82, 34, 27, 0.19, 0.62),                        # full season, so the rule applies at 65
])
MVP_VOTES = pd.DataFrame({"award": ["MVP", "MVP", "MVP"], "PLAYER_ID": [1, 2, 2],
                          "SEASON_START": [2022, 2022, 2023], "award_share": [0.9, 0.5, 0.8],
                          "won": [True, False, True]})


def test_mvp_table_eligibility_games_rule_and_prior_votes():
    from nba_fantasy.award_models import MVP_FEATURES, mvp_table
    t = mvp_table(MVP_SEASONS, MVP_VOTES).set_index(["SEASON_START", "PLAYER_ID"])
    assert set(t.loc[2022].index) == {1, 2, 3, 4, 5}
    assert set(t.loc[2023].index) == {2}                 # player 1 misses the 65-game rule
    assert t.loc[(2023, 2), "PREV_MVP_SHARE"] == 0.5 and t.loc[(2023, 2), "PREV_MVP_WON"] == 0.0
    assert t.loc[(2022, 3), "award_share"] == 0.0 and not t.loc[(2022, 3), "won"]
    assert set(MVP_FEATURES) <= set(t.columns)


def test_mvp_baseline_prefers_top3_team():
    from nba_fantasy.award_models import mvp_baseline, mvp_table
    t = mvp_table(MVP_SEASONS, MVP_VOTES)
    t = t[t.SEASON_START == 2022].assign(base=lambda x: mvp_baseline(x))
    # player 5 has the 2nd-best PIE but the worst team: ranks below all top-3-team players
    order = t.sort_values("base", ascending=False)["PLAYER_ID"].tolist()
    assert order[0] == 1 and order.index(5) > order.index(4)


def test_sign_test_p():
    from nba_fantasy.award_models import sign_test_p
    assert sign_test_p(0, 0) == 1.0
    assert sign_test_p(18, 4) == pytest.approx(0.00434, abs=1e-4)
    assert sign_test_p(3, 3) == 1.0


# --- DPOY ------------------------------------------------------------------------------
def _d(pid, team, mins, def_rating, blk, stl, gp=82, count=1):
    r = _m(pid, 2022, team, gp, mins / gp, 10, 0.12, 0.5, count)
    r.update({"MIN": mins, "DEF_RATING": def_rating, "BLK": blk * gp, "STL": stl * gp,
              "DREB": 6 * gp, "DREB_PCT": 0.2, "PF": 2 * gp})
    return r


def test_team_defense_is_minutes_weighted_and_ranked():
    from nba_fantasy.award_models import team_defense
    s = pd.DataFrame([_d(1, 10, 3000, 100.0, 1, 1), _d(2, 10, 1000, 120.0, 1, 1),
                      _d(3, 20, 2000, 110.0, 1, 1), _d(4, 20, 2000, 112.0, 1, 1, count=2)])
    t = team_defense(s).set_index("TEAM_ID")
    assert t.loc[10, "TEAM_DEF_RATING"] == pytest.approx(105.0)   # (3000*100 + 1000*120)/4000
    assert t.loc[20, "TEAM_DEF_RATING"] == pytest.approx(110.0)   # traded player left out
    assert t.loc[10, "TEAM_DEF_RANK"] == 1 and t.loc[20, "TEAM_DEF_RANK"] == 2


def test_dpoy_table_and_baseline():
    from nba_fantasy.award_models import DPOY_FEATURES, dpoy_baseline, dpoy_table
    rows = [_d(1, 10, 2800, 100.0, 3.0, 1.0), _d(2, 20, 2800, 115.0, 0.5, 2.6),
            _d(3, 30, 2800, 105.0, 0.5, 0.5), _d(4, 40, 1200, 104.0, 4.0, 2.0)]  # 4: under 20 MPG
    votes = pd.DataFrame({"award": ["DPOY"], "PLAYER_ID": [1], "SEASON_START": [2022],
                          "award_share": [0.9], "won": [True]})
    t = dpoy_table(pd.DataFrame(rows), votes).set_index("PLAYER_ID")
    assert set(t.index) == {1, 2, 3}
    assert t.loc[1, "BLK_PG"] == pytest.approx(3.0) and t.loc[1, "won"]
    assert set(DPOY_FEATURES) <= set(t.columns)
    # all three teams are top-10 defences here, so the baseline is blocks + steals
    assert dpoy_baseline(t).idxmax() == 1
