import numpy as np
import pandas as pd

from nba_fantasy.era_robust import (best_window, descending_ranks, expansion_effect, fixed_pool,
                                    noise_constant, rank_ranges, restandardise, returning_change)
from nba_fantasy.eras import peaks


def test_best_window_matches_peaks():
    rng = np.random.default_rng(1)
    d = pd.DataFrame([{"PLAYER_ID": p, "PLAYER": str(p), "SEASON_START": 2000 + s,
                       "IN_POOL": True, "X": rng.normal()}
                      for p, n in enumerate([1, 2, 3, 7, 10]) for s in range(n)])
    for k in (3, 5):
        got = best_window(d.X.to_numpy(), d.PLAYER_ID.to_numpy(), k)
        want = peaks(d, "X", k=k).set_index("PLAYER_ID").PEAK
        assert np.isnan(got[0])
        assert np.allclose(got[1:], want.sort_index().to_numpy())


def test_restandardise_uses_only_the_pool():
    x = np.array([1.0, 2.0, 3.0, 50.0, 10.0, 20.0])
    z = restandardise(x, np.array([0, 0, 0, 0, 1, 1]), np.array([1, 1, 1, 0, 1, 1], bool))
    assert np.allclose(z[:4], [-1, 0, 1, 48])
    assert np.isclose(z[4], -z[5])


def test_fixed_pool_takes_top_minutes_each_season():
    d = pd.DataFrame({"SEASON_START": [1, 1, 1, 2, 2], "MIN": [5, 9, 7, 1, 2]})
    assert fixed_pool(d, 2).tolist() == [False, True, True, True, True]


def test_returning_change_ignores_newcomers_and_gaps():
    d = pd.DataFrame({"PLAYER_ID": [1, 2, 1, 3, 2], "SEASON_START": [1, 1, 2, 2, 3],
                      "TEAM_ID": [1, 1, 1, 2, 1], "IN_POOL": True, "S": [1.0, 0, 1.5, 9, 4]})
    t = returning_change(d, "S")
    assert t.SEASON_START.tolist() == [2]
    assert t.change[0] == 0.5 and np.isclose(t.growth[0], np.log(2))


def test_expansion_effect_finds_a_planted_slope():
    rng = np.random.default_rng(0)
    g = np.repeat([0.0, 0.1, 0.2], 10)
    t = pd.DataFrame({"growth": g, "change": 2 * g + rng.normal(0, 0.02, 30), "players": 50})
    s, p = expansion_effect(t, shuffles=300)
    assert abs(s - 2) < 0.2 and p < 0.01


def test_noise_constant_recovers_poisson_luck():
    rng = np.random.default_rng(0)
    g = pd.DataFrame([{"PLAYER_ID": p, "SEASON_START": 2000, "GAME_DATE": i, "MIN": 36,
                       "REB": rng.poisson(9)} for p in range(400) for i in range(80)])
    # per-36 rebounds over M minutes have variance 9 * 36 / M; the pool spread here is 3
    a = noise_constant(g, pd.DataFrame({"REB36": [3.0]}, index=[2000]), {"REB36": 1.0}, ["REB36"])
    assert abs(a - 36) < 6


def test_rank_ranges_counts_missing_as_last():
    r = np.array([descending_ranks(np.array([3.0, 2.0, np.nan])), [2, 1, 3]])
    t = rank_ranges(r, ["a", "b", "c"]).set_index("PLAYER")
    assert t.loc["a", "first"] == 0.5 and t.loc["c", "top5"] == 0.5
