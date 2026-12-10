"""Analytics track, Phase 1: features, "most average player", breakout labels, aging deltas.

Works on data/processed/player_seasons.parquet (one row per player per regular season,
NBA.com LeagueDashPlayerStats totals + advanced). Pure functions; tested in tests/test_analytics.py.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# Profile used for "most average": per-36 production + shooting/usage shape.
PROFILE_COLS = [
    "PTS36", "REB36", "AST36", "STL36", "BLK36", "TOV36", "FG3A_RATE", "FTA_RATE",
    "TS_PCT", "USG_PCT",
]


def add_rates(df: pd.DataFrame) -> pd.DataFrame:
    """Per-game, per-36 and shot-mix columns. Rows with 0 minutes get NaN rates."""
    out = df.copy()
    mins = out["MIN"].where(out["MIN"] > 0)
    gp = out["GP"].where(out["GP"] > 0)
    for c in ["PTS", "REB", "AST", "STL", "BLK", "TOV"]:
        out[f"{c}36"] = out[c] / mins * 36
    out["MPG"] = out["MIN"] / gp
    out["FPG"] = out["NBA_FANTASY_PTS"] / gp  # NBA.com fantasy formula, per game
    fga = out["FGA"].where(out["FGA"] > 0)
    out["FG3A_RATE"] = out["FG3A"] / fga
    out["FTA_RATE"] = out["FTA"] / fga
    return out


def qualified(df: pd.DataFrame, min_share: float = 0.4) -> pd.Series:
    """Qualified = minutes >= min_share x the season's 90th-percentile minutes.

    Scales with partial seasons, so the in-progress season can be compared fairly.
    """
    p90 = df.groupby("SEASON")["MIN"].transform(lambda s: s.quantile(0.9))
    return df["MIN"] >= min_share * p90


def averageness(df: pd.DataFrame, cols: list[str] = PROFILE_COLS) -> pd.DataFrame:
    """Distance of each qualified player from the minutes-weighted league-average profile.

    Within each season, every profile stat is z-scored against the minutes-weighted mean
    and SD of qualified players. AVG_DIST = root-mean-square z (0 = exactly average).
    Returns the qualified rows with AVG_DIST and the per-stat z columns.
    """
    q = df[qualified(df)].dropna(subset=cols).copy()
    zcols = []
    for season, g in q.groupby("SEASON"):
        w = g["MIN"]
        for c in cols:
            mu = np.average(g[c], weights=w)
            sd = np.sqrt(np.average((g[c] - mu) ** 2, weights=w))
            q.loc[g.index, f"z_{c}"] = (g[c] - mu) / sd if sd > 0 else 0.0
    zcols = [f"z_{c}" for c in cols]
    q["AVG_DIST"] = np.sqrt((q[zcols] ** 2).mean(axis=1))
    return q


def next_season_pairs(df: pd.DataFrame) -> pd.DataFrame:
    """Join each player-season to the same player's next season (t -> t+1)."""
    keep = ["PLAYER_ID", "SEASON_START", "AGE", "GP", "MIN", "MPG", "FPG", "USG_PCT",
            "TS_PCT", "PIE", "PLAYER_NAME", "SEASON"]
    a = df[keep]
    b = df[["PLAYER_ID", "SEASON_START", "GP", "MIN", "MPG", "FPG", "USG_PCT", "PIE"]].copy()
    b["SEASON_START"] -= 1
    return a.merge(b, on=["PLAYER_ID", "SEASON_START"], suffixes=("", "_NEXT"), how="inner")


def label_breakouts(pairs: pd.DataFrame, *, min_minutes: int = 500, min_gp_next: int = 40,
                    rel_jump: float = 0.25, abs_jump: float = 5.0) -> pd.DataFrame:
    """Breakout v1 (definition in references/breakout_definition.md).

    Eligible: >= min_minutes in season t and >= min_gp_next games in t+1.
    Breakout: fantasy points per game (FPG) rises by >= rel_jump (relative) AND >= abs_jump
    (absolute) from t to t+1.
    """
    p = pairs[(pairs["MIN"] >= min_minutes) & (pairs["GP_NEXT"] >= min_gp_next)].copy()
    p["FPG_DELTA"] = p["FPG_NEXT"] - p["FPG"]
    p["FPG_REL"] = p["FPG_DELTA"] / p["FPG"].where(p["FPG"] > 0)
    p["BREAKOUT"] = (p["FPG_REL"] >= rel_jump) & (p["FPG_DELTA"] >= abs_jump)
    return p


def aging_deltas(pairs: pd.DataFrame, metric: str = "FPG", min_minutes: int = 500) -> pd.DataFrame:
    """Delta-method aging curve: mean change in metric from age a to a+1, weighted by the
    harmonic mean of minutes in the two seasons (standard survivor-bias-aware weighting)."""
    p = pairs[(pairs["MIN"] >= min_minutes) & (pairs["MIN_NEXT"] >= min_minutes)].copy()
    p["delta"] = p[f"{metric}_NEXT"] - p[metric]
    p["w"] = 2 / (1 / p["MIN"] + 1 / p["MIN_NEXT"])
    g = p.groupby("AGE")
    return pd.DataFrame({
        "n": g.size(),
        "mean_delta": g.apply(lambda x: np.average(x["delta"], weights=x["w"]), include_groups=False),
    }).reset_index()
