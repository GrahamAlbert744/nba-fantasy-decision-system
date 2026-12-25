import numpy as np
import pandas as pd

from nba_fantasy.breakout_labels import load_definitions
from nba_fantasy.tracked_breakouts import (UNDRAFTED_PICK, add_draft, fit_logit, platt,
                                           rookie_minutes_arriving, tracked_sample)

CFG = load_definitions()


def _season(pid, start, fpg, mpg=25.0, gp=70, age=20):
    return {"PLAYER_ID": pid, "PLAYER_NAME": str(pid), "SEASON_START": start, "AGE": age, "GP": gp,
            "MIN": mpg * gp, "MPG": mpg, "FPG": fpg, "NBA_FANTASY_PTS": fpg * gp, "PIE": 0.1}


def _sample(rows, name, last_complete=2003):
    d = pd.DataFrame(rows + [_season(99, 1996, 20)])
    feat = d[["PLAYER_ID", "SEASON_START", "AGE"]]
    return tracked_sample(d, feat, CFG, name, last_complete).set_index(["PLAYER_ID", "SEASON_START"])


def test_new_high_ignores_bounce_backs_and_counts_absence_as_no():
    s = _sample([_season(1, 2000, 30), _season(1, 2001, 20), _season(1, 2002, 30),  # bounce-back
                 _season(2, 2000, 20), _season(2, 2001, 30),                         # real new high
                 _season(3, 2000, 20)], "new_high")                                  # gone in t+1
    assert s.loc[(1, 2001), "BREAKOUT"] == 0
    assert s.loc[(2, 2000), "BREAKOUT"] == 1
    assert s.loc[(3, 2000), "BREAKOUT"] == 0


def test_unfinished_outcome_is_unknown_and_few_games_is_no():
    s = _sample([_season(1, 2002, 20), _season(1, 2003, 30), _season(1, 2004, 45),
                 _season(2, 2001, 20), _season(2, 2002, 40, gp=30)], "new_high")
    assert np.isnan(s.loc[(1, 2003), "BREAKOUT"])
    assert (1, 2004) not in s.index
    assert s.loc[(2, 2001), "BREAKOUT"] == 0


def test_skill_needs_1000_minutes_and_stable_role():
    s = _sample([_season(1, 2000, 20), _season(1, 2001, 27),            # per-36 up, same minutes
                 _season(2, 2000, 20), _season(2, 2001, 40, mpg=35),    # minutes jumped
                 _season(3, 2000, 10, mpg=10)], "skill")                # 700 minutes: not eligible
    assert s.loc[(1, 2000), "BREAKOUT"] == 1 and s.loc[(2, 2000), "BREAKOUT"] == 0
    assert (3, 2000) not in s.index


def test_add_draft_marks_undrafted():
    d = add_draft(pd.DataFrame({"PLAYER_ID": [1, 2], "YEARS_IN_LEAGUE": [0, 5]}),
                  pd.DataFrame({"PLAYER_ID": [1], "OVERALL_PICK": [1]}))
    assert d.UNDRAFTED.tolist() == [0, 1]
    assert np.allclose(d.LOG_PICK, [0, np.log(UNDRAFTED_PICK)]) and d.LOG_PICK_EARLY[1] == 0


def test_rookie_minutes_follow_the_opening_team():
    def g(pid, season, team, mins, n=1):
        return [{"PLAYER_ID": pid, "SEASON_START": season, "TEAM_ID": team, "GAME_ID": f"{season}{i}",
                 "GAME_DATE": i, "MIN": mins} for i in range(n)]
    games = pd.DataFrame(g(1, 2000, 10, 30, 2) + g(1, 2001, 20, 30, 2)   # veteran moves to team 20
                         + g(2, 2000, 10, 30, 2)                         # veteran, gone in 2001
                         + g(3, 2001, 20, 24, 2))                        # top pick opens with 20
    r = rookie_minutes_arriving(games, pd.DataFrame({"PLAYER_ID": [3], "OVERALL_PICK": [1]}))
    r = r.set_index(["PLAYER_ID", "SEASON_START"]).ROOKIE_MPG_IN
    assert r[(1, 2000)] == 24 and r[(2, 2000)] == 0 and np.isnan(r[(1, 2001)])


def test_platt_shrinks_overconfident_scores():
    rng = np.random.default_rng(0)
    true = rng.normal(-1, 1, 5000)
    y = (rng.random(5000) < 1 / (1 + np.exp(-true))).astype(int)
    assert abs(platt(true * 3, y)(np.array([3.0]))[0] - 1 / (1 + np.exp(-1.0))) < 0.05


def test_fit_logit_ranks_by_the_useful_feature():
    d = pd.DataFrame({"X": np.arange(100.0), "BREAKOUT": np.arange(100) > 60})
    s = fit_logit(d, ["X"])
    assert s.coef["X"] > 0 and s(d.iloc[[90]])[0] > s(d.iloc[[10]])[0]
