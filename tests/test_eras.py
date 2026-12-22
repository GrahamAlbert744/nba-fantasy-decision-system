"""Tests for the era-adjusted scores (Aim 2)."""
from __future__ import annotations

import pandas as pd
import pytest

from nba_fantasy.eras import (CORE, FULL, add_rates, component_z, composite, dominance, era_bias,
                              peaks, rank_at_age, season_pool, through_age, translate,
                              vote_weights)


def _player(season, pid, team, mins, pts, gp=80, reb=200, ast=100, fga=None, fta=50,
            stl=40, blk=20, tov=60):
    fga = fga if fga is not None else pts * 0.45
    return {"SEASON_START": season, "PLAYER_ID": pid, "PLAYER": f"P{pid}", "TEAM_ID": team,
            "GP": gp, "MIN": mins, "PTS": pts, "REB": reb, "AST": ast, "FGA": fga, "FTA": fta,
            "STL": stl, "BLK": blk, "TOV": tov}


def _league(season, scale=1.0, star_pts=2000):
    """Two teams, five players each; player 1 is a star. scale multiplies every stat."""
    rows = []
    for i in range(10):
        pts = star_pts if i == 0 else 600 + 40 * i
        reb, ast = (500, 300) if i == 0 else (200 + 5 * i, 100 + 3 * i)
        rows.append(_player(season, season * 100 + i, i % 2, 2000 - 10 * i, pts * scale,
                            reb=reb * scale, ast=ast * scale,
                            fga=pts * 0.45 * scale, fta=50 * scale))
    return rows


def test_add_rates_per36_and_ts():
    d = add_rates(pd.DataFrame([_player(2000, 1, 0, 1800, 1000, fga=800, fta=250)]))
    assert d["PTS36"].iloc[0] == pytest.approx(20.0)
    assert d["TS_PCT"].iloc[0] == pytest.approx(1000 / (2 * (800 + 0.44 * 250)))


def test_season_pool_scales_with_teams_and_season_length():
    rows = _league(2000)
    rows.append(_player(2000, 99, 0, 100, 50))  # too few minutes
    d = pd.DataFrame(rows)
    pool = season_pool(d, per_team=4)
    assert pool.sum() == 8  # 4 per team x 2 teams
    assert not pool[d["PLAYER_ID"] == 99].any()
    # 318-333 minutes: under the 500 floor of a full season, over the 250 floor of half a season
    low = d.assign(MIN=d["MIN"] / 6)
    assert season_pool(low, per_team=8, min_minutes=500).sum() == 0
    assert season_pool(low.assign(GP=41), per_team=8, min_minutes=500).sum() == 10


def test_dominance_is_era_invariant_to_scaling():
    """The same league with every stat doubled (a faster era) gives the same z-scores."""
    d = add_rates(pd.DataFrame(_league(1990) + _league(2020, scale=2.0)))
    out = dominance(d, season_pool(d))
    a = out[out.SEASON_START == 1990]["CORE_Z"].to_numpy()
    b = out[out.SEASON_START == 2020]["CORE_Z"].to_numpy()
    assert a == pytest.approx(b)
    assert out.loc[out.SEASON_START == 1990, "CORE_Z"].idxmax() == 0  # the star is top


def test_full_score_only_from_1977_and_turnovers_count_against():
    d = add_rates(pd.DataFrame(_league(1970) + _league(1980)))
    out = dominance(d, season_pool(d))
    assert out.loc[out.SEASON_START == 1970, "FULL_Z"].isna().all()
    assert out.loc[out.SEASON_START == 1980, "FULL_Z"].notna().all()
    rows = _league(1990)
    rows[1]["TOV"] = 300  # one player turns it over far more
    d2 = add_rates(pd.DataFrame(rows))
    o2 = dominance(d2, season_pool(d2))
    assert (o2.loc[1, "FULL_Z"] - o2.loc[1, "CORE_Z"]) < (o2.loc[2, "FULL_Z"] - o2.loc[2, "CORE_Z"])


def test_translate_reference_season_matches_dominance_and_scaling_cancels():
    d = add_rates(pd.DataFrame(_league(1990) + _league(2020, scale=2.0)))
    out = translate(dominance(d, season_pool(d)), ref_season=2020)
    ref = out[out.SEASON_START == 2020]
    assert ref["CORE_T"].to_numpy() == pytest.approx(ref["CORE_Z"].to_numpy())
    old = out[out.SEASON_START == 1990]["CORE_T"].to_numpy()
    assert old == pytest.approx(ref["CORE_T"].to_numpy())


def test_peaks_uses_consecutive_window_and_flags_short_careers():
    d = pd.DataFrame({"PLAYER_ID": [1] * 5 + [2] * 2, "PLAYER": ["A"] * 5 + ["B"] * 2,
                      "SEASON_START": [1, 2, 3, 4, 5, 1, 2], "IN_POOL": True,
                      "S": [1.0, 9.0, 0.0, 6.0, 6.0, 4.0, 5.0]})
    p = peaks(d, "S").set_index("PLAYER")
    assert p.loc["A", "PEAK"] == pytest.approx(5.0)  # best window 9+0+6 = 15/3
    assert p.loc["A", "PEAK_START"] == 2
    assert p.loc["B", "PARTIAL"] and p.loc["B", "PEAK"] == pytest.approx(4.5)


def test_era_bias_flags_a_decade_with_all_the_top_seasons():
    d = pd.DataFrame({"SEASON_START": [1960] * 50 + [2000] * 50, "IN_POOL": True,
                      "S": [10.0] * 50 + [0.0] * 50})
    t, p = era_bias(d, "S", top=20)
    t = t.set_index("DECADE")
    assert t.loc[1960, "ratio"] == pytest.approx(2.0)
    assert p < 0.01


def test_partial_season_is_left_out_of_peaks_bias_and_rank_at_age():
    """A hot quarter-season (season 4) must not lift a peak or a same-age rank."""
    d = pd.DataFrame({"PLAYER_ID": [1, 1, 1, 1, 2, 2, 2], "PLAYER": ["A"] * 4 + ["B"] * 3,
                      "SEASON_START": [1, 2, 3, 4, 1, 2, 3], "AGE": [20, 21, 22, 22, 20, 21, 22],
                      "IN_POOL": True, "S": [1.0, 2.0, 3.0, 30.0, 2.0, 3.0, 4.0]})
    assert peaks(d, "S").set_index("PLAYER").loc["A", "PEAK"] == pytest.approx(35 / 3)
    done = peaks(d, "S", through_season=3).set_index("PLAYER")
    assert done.loc["A", "PEAK"] == pytest.approx(2.0)
    assert done.loc["A", "PEAK_START"] == 1
    r = rank_at_age(d, "S", season=3, n=2, through_season=3).set_index("PLAYER")
    assert r.loc["B", "RANK_AT_AGE"] == 1 and r.loc["A", "RANK_AT_AGE"] == 2
    assert r.loc["A", "AGE"] == 22
    t, _ = era_bias(d.assign(SEASON_START=d.SEASON_START * 10 + 1960), "S", top=1,
                    through_season=1990)
    assert t["top_count"].sum() == 1 and 2000 not in set(t["DECADE"])


def test_through_age_keeps_seasons_up_to_age():
    d = pd.DataFrame({"PLAYER_ID": [1, 1, 1], "PLAYER": "A", "AGE": [22, 24, 27],
                      "IN_POOL": True, "S": [1.0, 3.0, 10.0]})
    r = through_age(d, "S", 24).iloc[0]
    assert r["MEAN"] == pytest.approx(2.0) and r["SEASONS"] == 2


def _varied_league(season, n=20):
    """n players on two teams whose stats vary independently (no single star)."""
    rows = []
    for i in range(n):
        pts = 800 + 37 * ((i * 7) % n)
        rows.append(_player(season, season * 100 + i, i % 2, 2000, pts,
                            fga=pts * (0.40 + 0.01 * ((i * 19) % n)),
                            reb=200 + 23 * ((i * 3) % n), ast=100 + 11 * ((i * 11) % n),
                            stl=40 + (i * 5) % n, blk=20 + (i * 13) % n, tov=60 + (i * 17) % n))
    return rows


def test_cap_limits_one_skewed_stat():
    rows = _varied_league(1990)
    rows[0]["BLK"] = 1000  # an extreme shot-blocker
    d = add_rates(pd.DataFrame(rows))
    raw = component_z(d, season_pool(d, per_team=20))
    capped = component_z(d, season_pool(d, per_team=20), cap=3.0)
    assert raw.loc[0, "Z_BLK36"] > 3.0
    assert capped.loc[0, "Z_BLK36"] == pytest.approx(3.0)
    assert capped["Z_BLK36"].min() >= -3.0


def test_composite_matches_dominance_and_restandardises_per_season():
    d = add_rates(pd.DataFrame(_varied_league(1980) + _varied_league(2020)))
    pool = season_pool(d, per_team=20)
    z = component_z(d, pool)
    v1 = dominance(d, pool)
    assert composite(z, CORE).to_numpy() == pytest.approx(v1["CORE_Z"].to_numpy())
    r = composite(z, FULL, restd=True)
    for _, g in r.groupby(z["SEASON_START"]):
        assert g.mean() == pytest.approx(0.0, abs=1e-9)
        assert g.std() == pytest.approx(1.0)
    early = composite(z, FULL, from_season=2000)
    assert early[z["SEASON_START"] == 1980].isna().all()


def test_vote_weights_learn_from_training_seasons_only():
    d = add_rates(pd.DataFrame(_varied_league(1980) + _varied_league(1990) + _varied_league(2020)))
    z = component_z(d, season_pool(d, per_team=20))
    # vote share follows scoring before 1996 and rebounding after; only the past may be used
    old = z[z["SEASON_START"] < 2000]
    new = z[z["SEASON_START"] >= 2000]
    votes = pd.concat([
        old.assign(award_share=(old["Z_PTS36"] + 3) / 10),
        new.assign(award_share=(new["Z_REB36"] + 3) / 10),
    ])[["PLAYER_ID", "SEASON_START", "award_share"]]
    w = vote_weights(z, votes, CORE, train_before=1996, alpha=0.01)
    assert max(w, key=w.get) == "PTS36"
    assert sum(w.values()) == pytest.approx(len(CORE))
