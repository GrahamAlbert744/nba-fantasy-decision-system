"""How far era rankings can be trusted: league-strength tests and rank ranges (Aim 2 v3).

Method, fixed before any results: references/era_comparison_method.md, "v3 robustness".
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from nba_fantasy.eras import NEGATIVE

POINTS_SD_PER_SHOT = 1.1  # spread of points on one true-shooting attempt


def fixed_pool(d: pd.DataFrame, size: int) -> pd.Series:
    """True for the `size` players with the most minutes in each season."""
    return d.groupby("SEASON_START")["MIN"].rank(ascending=False, method="first") <= size


def signed_z(d: pd.DataFrame, comps: list[str]) -> np.ndarray:
    """Z_<stat> columns as an array, with turnovers flipped so that more is always better."""
    return np.column_stack([-d[f"Z_{c}"] if c in NEGATIVE else d[f"Z_{c}"] for c in comps])


def restandardise(x: np.ndarray, season: np.ndarray, pool: np.ndarray) -> np.ndarray:
    """z-score of x within each season's pool. season: integer codes 0..n-1."""
    n = season.max() + 1
    s, v = season[pool], x[pool]
    count = np.bincount(s, minlength=n)
    mean = np.bincount(s, v, minlength=n) / count
    var = np.bincount(s, (v - mean[s]) ** 2, minlength=n) / (count - 1)
    return (x - mean[season]) / np.sqrt(var[season])


def best_window(score: np.ndarray, player: np.ndarray, k: int, min_k: int = 2) -> np.ndarray:
    """Each player's best mean over k consecutive rows; shorter careers use all their rows.

    Rows must be sorted by player (codes 0..n-1, each present) then season. Players with
    fewer than min_k rows get NaN. Matches eras.peaks.
    """
    n = player.max() + 1
    count = np.bincount(player, minlength=n)
    total = np.concatenate([[0.0], np.cumsum(score)])
    out = np.bincount(player, score, minlength=n) / np.maximum(count, 1)
    out[count < min_k] = np.nan
    if len(score) >= k:
        same = player[: len(player) - k + 1] == player[k - 1:]
        i = np.flatnonzero(same)
        best = np.full(n, -np.inf)
        np.maximum.at(best, player[i], (total[i + k] - total[i]) / k)
        out = np.where(count >= k, best, out)
    return out


def descending_ranks(x: np.ndarray) -> np.ndarray:
    """1 = highest; NaN stays NaN."""
    return pd.Series(x).rank(ascending=False, method="min").to_numpy()


def returning_change(d: pd.DataFrame, col: str) -> pd.DataFrame:
    """Mean score change of players in the pool in both of two consecutive seasons.

    One row per later season: SEASON_START, change, players, growth (log growth in teams).
    """
    p = d.loc[d["IN_POOL"], ["PLAYER_ID", "SEASON_START", col]]
    before = p.assign(SEASON_START=p["SEASON_START"] + 1)
    m = p.merge(before, on=["PLAYER_ID", "SEASON_START"], suffixes=("", "_before"))
    out = (m[col] - m[f"{col}_before"]).groupby(m["SEASON_START"]).agg(["mean", "size"])
    out.columns = ["change", "players"]
    teams = d.groupby("SEASON_START")["TEAM_ID"].nunique()
    out["growth"] = np.log(teams / teams.shift()).reindex(out.index)
    return out.reset_index()


def expansion_effect(t: pd.DataFrame, shuffles: int = 5000, seed: int = 0) -> tuple[float, float]:
    """Slope of score change on log growth in teams (weighted by players), two-sided shuffle p."""
    w = np.sqrt(t["players"].to_numpy(float))
    y = t["change"].to_numpy()

    def slope(x: np.ndarray) -> float:
        return float(np.polyfit(x, y, 1, w=w)[0])

    x = t["growth"].to_numpy()
    rng, seen = np.random.default_rng(seed), slope(x)
    null = np.array([slope(rng.permutation(x)) for _ in range(shuffles)])
    return seen, float((1 + (np.abs(null) >= abs(seen)).sum()) / (1 + shuffles))


def noise_constant(games: pd.DataFrame, z_sd: pd.DataFrame, weights: dict,
                   comps: list[str], min_minutes: float = 1000.0) -> float:
    """a, where the luck variance of a season's weighted z-score sum is a / minutes.

    Splits each player-season into odd and even games. games: one row per player-game.
    z_sd: pool spread of each per-36 stat plus TSA36 (mean attempts), indexed by season.
    Shooting efficiency isn't in the logs: its variance is calculated from attempts, and
    its covariance with points equals that variance (extra makes raise both alike).
    """
    logged = [c for c in comps if c != "TSADD36"]
    raw = [c.removesuffix("36") for c in logged]
    g = games.sort_values(["PLAYER_ID", "SEASON_START", "GAME_DATE"])
    keys = ["PLAYER_ID", "SEASON_START"]
    g = g.assign(HALF=g.groupby(keys).cumcount() % 2)
    h = g.groupby([*keys, "HALF"])[["MIN", *raw]].sum().unstack("HALF")
    m0, m1 = h["MIN"][0], h["MIN"][1]
    keep = (m0 + m1 >= min_minutes) & (m0 > 0) & (m1 > 0)
    h, m0, m1 = h[keep], m0[keep], m1[keep]
    season = h.index.get_level_values("SEASON_START")
    diff = np.zeros(len(h))
    for c, r in zip(logged, raw, strict=True):
        sign = -1.0 if c in NEGATIVE else 1.0
        sd = z_sd[c].reindex(season).to_numpy()
        diff += sign * weights[c] * 36.0 * (h[r][0] / m0 - h[r][1] / m1).to_numpy() / sd
    # Var(diff) = a / m0 + a / m1
    a = float(np.mean(diff ** 2 / (1.0 / m0 + 1.0 / m1).to_numpy()))
    if "TSADD36" in comps:
        s = z_sd.loc[sorted(set(season))]
        shot = POINTS_SD_PER_SHOT ** 2 * 36.0 * s["TSA36"]  # variance of TSADD36, x minutes
        a += float((weights["TSADD36"] ** 2 * shot / s["TSADD36"] ** 2
                    + 2 * weights["TSADD36"] * weights["PTS36"] * shot
                    / (s["TSADD36"] * s["PTS36"])).mean())
    return a


def rank_ranges(ranks: np.ndarray, names: list[str]) -> pd.DataFrame:
    """Summary per player of a (draws x players) rank array; sorted by median rank."""
    r = np.where(np.isnan(ranks), np.inf, ranks)
    lo, mid, hi = np.quantile(r, [0.05, 0.5, 0.95], axis=0, method="nearest")
    t = pd.DataFrame({"PLAYER": names, "median": mid, "low": lo, "high": hi,
                      "first": (r == 1).mean(0), "top5": (r <= 5).mean(0),
                      "top10": (r <= 10).mean(0)})
    return t.sort_values(["median", "top5"], ascending=[True, False])
