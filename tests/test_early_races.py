"""Early award races: checkpoint dates, no look-ahead, and odds."""
import datetime as dt

import numpy as np
import pandas as pd
import pytest

from nba_fantasy.early_races import (
    as_of, checkpoint_date, fit_temperature, in_pool_rate, race_results, softmax, summarize)


def _games(n_games: int, teams=(1, 2, 3)):
    rows = [{"TEAM_ID": t, "GAME_ID": f"{t}-{i}", "GAME_DATE": pd.Timestamp("2000-11-01")
             + pd.Timedelta(days=i * t)} for t in teams for i in range(n_games)]
    return pd.concat([pd.DataFrame(rows)] * 2)  # two players a game: must not double count


def test_checkpoint_is_the_median_teams_date():
    # team t plays every t days; team 2 is the median, its 25th game is on day 48
    assert checkpoint_date(_games(82), 2000, 25) == dt.date(2000, 11, 1) + dt.timedelta(days=48)


def test_checkpoint_scales_with_a_short_season():
    # 1998-99 had 50 games: 41/82 of it is the 25th game
    assert checkpoint_date(_games(50), 1998, 41) == dt.date(2000, 11, 1) + dt.timedelta(days=48)


def test_as_of_drops_the_future():
    full = pd.DataFrame({"SEASON_START": [2000, 2001, 2002], "PTS": [1, 2000, 3]})
    snap = pd.DataFrame({"SEASON_START": [2001, 2002], "PTS": [500, 9], "MARK": 25})
    t = as_of(full, snap, 2001)
    assert t.SEASON_START.tolist() == [2000, 2001]
    assert t.PTS.tolist() == [1, 500]
    assert list(t.columns) == list(full.columns)


def test_temperature_flattens_overconfident_scores():
    x = np.array([3.0, 0.0])
    lead, upset = np.array([True, False]), np.array([False, True])
    t = fit_temperature([(x, lead)] * 6 + [(x, upset)] * 4)
    assert softmax(x)[0] > 0.95                              # the model says 95 %
    assert softmax(x, t)[0] == pytest.approx(0.6, abs=0.01)  # it was right 60 % of the time


def test_winner_outside_the_pool_is_a_miss():
    rows = []
    for s in range(2000, 2010):
        won = [s != 2009, False, False]                      # 2009: nobody listed won
        rows += [{"SEASON_START": s, "PLAYER_NAME": n, "won": w, "m": v}
                 for n, w, v in zip("ABC", won, [2.0, 1.0, 0.0])]
    r = race_results(pd.DataFrame(rows), "m")
    assert r.loc[2009, "winner_rank"] == 4 and not r.loc[2009, "leader_won"]
    assert np.isfinite(r.log_loss).all()
    assert (r.tested_odds < 1).all()
    s = summarize(r)
    assert s["leader_won"] == pytest.approx(0.9)
    assert s["winner_in_pool"] == pytest.approx(0.9)


def test_in_pool_rate_is_never_certain():
    assert in_pool_rate([(np.array([1.0]), np.array([True]))] * 8) == pytest.approx(0.9)
