"""Era-adjusted player-season scores for comparing stars across decades (Aim 2).

Definitions are fixed in references/era_comparison_method.md, written before any results:
- each season's pool is its rotation: the top 8 x (teams) players by minutes, 500+ minutes
  (scaled to the season's length);
- Method 1 (dominance): per-36 stats as z-scores within the pool, summed;
- Method 2 (translation): per-36 stats as ratios to the pool mean, restated in a reference
  season's environment and scored against that season's pool.
Core score uses points, rebounds, assists and true-shooting points added (every season);
the full score adds steals, blocks and minus turnovers (1977-78 onward).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import chisquare

CORE = ["PTS36", "REB36", "AST36", "TSADD36"]
FULL_EXTRA = ["STL36", "BLK36", "TOV36"]
FULL = CORE + FULL_EXTRA
NEGATIVE = {"TOV36"}  # a higher value lowers the score
FULL_FROM = 1977  # first season start with steals, blocks and turnovers
RATE_COLS = ["PTS", "REB", "AST", "STL", "BLK", "TOV"]


def add_rates(df: pd.DataFrame) -> pd.DataFrame:
    """Per-36-minute rates, true-shooting attempts per 36 and TS%."""
    d = df.copy()
    mins = d["MIN"].where(d["MIN"] > 0)
    for c in RATE_COLS:
        d[f"{c}36"] = 36.0 * pd.to_numeric(d[c], errors="coerce") / mins
    d["TSA"] = d["FGA"] + 0.44 * d["FTA"]
    d["TSA36"] = 36.0 * d["TSA"] / mins
    d["TS_PCT"] = d["PTS"] / (2.0 * d["TSA"].where(d["TSA"] > 0))
    return d


def season_pool(df: pd.DataFrame, per_team: int = 8, min_minutes: float = 500.0) -> pd.Series:
    """True for each season's rotation players: top per_team x teams by minutes.

    The minutes floor scales with the season's length (most games by any player, capped
    at 82), so a lockout or a season under way still has a pool.
    """
    in_pool = pd.Series(False, index=df.index)
    for _, g in df.groupby("SEASON_START"):
        season_len = min(float(g["GP"].max()), 82.0)
        floor = min_minutes * season_len / 82.0
        n = per_team * g["TEAM_ID"].nunique()
        top = g[g["MIN"] >= floor].nlargest(n, "MIN").index
        in_pool.loc[top] = True
    return in_pool


def _pool_stats(pool: pd.DataFrame) -> dict:
    """Mean and spread of each component in one season's pool, plus the pool's TS%."""
    ts = pool["PTS"].sum() / (2.0 * pool["TSA"].sum())
    p = pool.assign(TSADD36=(pool["TS_PCT"] - ts) * 2.0 * pool["TSA36"])
    out = {"TS": ts}
    for c in [*FULL, "TSA36"]:
        out[c] = (p[c].mean(), p[c].std(ddof=0))
    return out


def _score(d: pd.DataFrame, stats: dict, comps: list[str]) -> pd.Series:
    total = pd.Series(0.0, index=d.index)
    for c in comps:
        mean, sd = stats[c]
        z = (d[c] - mean) / sd
        total += -z if c in NEGATIVE else z
    return total


def dominance(df: pd.DataFrame, pool_mask: pd.Series) -> pd.DataFrame:
    """Method 1: z-scores against the season's pool. Adds CORE_Z, FULL_Z (NaN before 1977-78)."""
    d = df.copy()
    d["IN_POOL"] = pool_mask
    d["POOL_TS"] = np.nan
    d["TSADD36"] = np.nan
    d["CORE_Z"] = np.nan
    d["FULL_Z"] = np.nan
    for season, g in d.groupby("SEASON_START"):
        stats = _pool_stats(g[g["IN_POOL"]])
        idx = g.index
        d.loc[idx, "POOL_TS"] = stats["TS"]
        d.loc[idx, "TSADD36"] = (g["TS_PCT"] - stats["TS"]) * 2.0 * g["TSA36"]
        gg = d.loc[idx]
        d.loc[idx, "CORE_Z"] = _score(gg, stats, CORE)
        if season >= FULL_FROM:
            d.loc[idx, "FULL_Z"] = _score(gg, stats, FULL)
    return d


def translate(df: pd.DataFrame, ref_season: int) -> pd.DataFrame:
    """Method 2: restate each per-36 line in ref_season's environment and score it there.

    Each rate is divided by its pool mean that season and multiplied by the reference pool's
    mean; TS% is scaled by the ratio of pool TS%. The translated line is scored against the
    reference pool's spread. Expects the output of dominance(). Adds CORE_T and FULL_T.
    """
    d = df.copy()
    ref = d[(d["SEASON_START"] == ref_season) & d["IN_POOL"]]
    ref_stats = _pool_stats(ref)
    d["CORE_T"] = np.nan
    d["FULL_T"] = np.nan
    for season, g in d.groupby("SEASON_START"):
        stats = _pool_stats(g[g["IN_POOL"]])
        t = pd.DataFrame(index=g.index)
        for c in ["PTS36", "REB36", "AST36", "STL36", "BLK36", "TOV36", "TSA36"]:
            t[c] = g[c] / stats[c][0] * ref_stats[c][0]
        ts_t = g["TS_PCT"] / stats["TS"] * ref_stats["TS"]
        t["TSADD36"] = (ts_t - ref_stats["TS"]) * 2.0 * t["TSA36"]
        d.loc[g.index, "CORE_T"] = _score(t, ref_stats, CORE)
        if season >= FULL_FROM:
            d.loc[g.index, "FULL_T"] = _score(t, ref_stats, FULL)
    return d


def peaks(df: pd.DataFrame, col: str, k: int = 3, min_k: int = 2) -> pd.DataFrame:
    """Each player's best mean over k consecutive seasons of his career (pool seasons only).

    Players with fewer than k seasons but at least min_k use all of them (PARTIAL=True).
    Returns PLAYER_ID, PLAYER, PEAK, PEAK_START, N_SEASONS, PARTIAL.
    """
    rows = []
    d = df[df["IN_POOL"] & df[col].notna()].sort_values("SEASON_START")
    for pid, g in d.groupby("PLAYER_ID"):
        vals = g[col].to_numpy()
        starts = g["SEASON_START"].to_numpy()
        n = len(vals)
        if n < min_k:
            continue
        w = min(k, n)
        means = np.convolve(vals, np.ones(w) / w, mode="valid")
        i = int(np.argmax(means))
        rows.append({"PLAYER_ID": pid, "PLAYER": g["PLAYER"].iloc[-1], "PEAK": float(means[i]),
                     "PEAK_START": int(starts[i]), "N_SEASONS": n, "PARTIAL": n < k})
    return pd.DataFrame(rows).sort_values("PEAK", ascending=False).reset_index(drop=True)


def era_bias(df: pd.DataFrame, col: str, top: int = 100) -> tuple[pd.DataFrame, float]:
    """Each decade's share of the top-`top` pool seasons vs its share of pool seasons.

    Returns the table (decade, pool_share, top_share, ratio) and the chi-square p-value of
    the top seasons' decade counts against the pool shares.
    """
    d = df[df["IN_POOL"] & df[col].notna()].copy()
    d["DECADE"] = d["SEASON_START"] // 10 * 10
    pool = d["DECADE"].value_counts(normalize=True).sort_index()
    best = d.nlargest(top, col)["DECADE"].value_counts().reindex(pool.index, fill_value=0)
    t = pd.DataFrame({"pool_share": pool, "top_count": best, "top_share": best / top})
    t["ratio"] = t["top_share"] / t["pool_share"]
    p = float(chisquare(best.to_numpy(), f_exp=pool.to_numpy() * top).pvalue)
    return t.reset_index().rename(columns={"index": "DECADE"}), p


def through_age(df: pd.DataFrame, col: str, age: int) -> pd.DataFrame:
    """Each player's mean score and season count over pool seasons up to and including `age`."""
    d = df[df["IN_POOL"] & df[col].notna() & (df["AGE"] <= age)]
    out = d.groupby("PLAYER_ID").agg(PLAYER=("PLAYER", "last"), MEAN=(col, "mean"),
                                     SEASONS=(col, "size"), BEST=(col, "max"))
    return out.sort_values("MEAN", ascending=False).reset_index()
