"""Award models (Aim 3): candidate tables, season-level evaluation, simple baselines.

Rule from CLAUDE.md: split by season, never by row (one winner per season). Models score
every candidate; each season's candidates are ranked by score, and we report where the
real winner landed (rank, top-1, top-3), not only accuracy.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# Rookie features, all known by season's end. Z-scored within season so the model compares
# a rookie with his own class, not with other eras.
ROY_RAW = ["PPG", "RPG", "APG", "STOCKS_PG", "MPG", "GP_SHARE", "PIE", "TS_PCT", "USG_PCT",
           "W_PCT", "AGE"]
ROY_FEATURES = [f"Z_{c}" for c in ROY_RAW]


def rookie_table(seasons: pd.DataFrame, votes: pd.DataFrame | None = None) -> pd.DataFrame:
    """One row per rookie season (a player's first season in the data), with ROY features.

    The first season in the data is dropped: its "first appearances" include veterans.
    votes: link_to_nba output for award == "ROY" (PLAYER_ID, SEASON_START, award_share,
    won). Rookies without votes get share 0 and won False. Seasons with no ROY votes
    (e.g. the one in progress) keep NaN targets.
    """
    d = seasons.copy()
    first = d.groupby("PLAYER_ID")["SEASON_START"].transform("min")
    d = d[(d["SEASON_START"] == first) & (d["SEASON_START"] > d["SEASON_START"].min())].copy()
    gp = d["GP"].where(d["GP"] > 0)
    d["PPG"] = d["PTS"] / gp
    d["RPG"] = d["REB"] / gp
    d["APG"] = d["AST"] / gp
    d["STOCKS_PG"] = (d["STL"] + d["BLK"]) / gp
    d["MPG"] = d["MIN"] / gp
    season_games = d.groupby("SEASON_START")["GP"].transform("max")
    d["GP_SHARE"] = d["GP"] / season_games
    for c in ROY_RAW:
        g = d.groupby("SEASON_START")[c]
        d[f"Z_{c}"] = ((d[c] - g.transform("mean")) / g.transform("std")).fillna(0.0)
    if votes is not None and len(votes):
        v = votes[["PLAYER_ID", "SEASON_START", "award_share", "won"]].dropna(subset=["PLAYER_ID"])
        d = d.merge(v, on=["PLAYER_ID", "SEASON_START"], how="left")
        voted = set(v["SEASON_START"])
        has = d["SEASON_START"].isin(voted)
        d.loc[has, "award_share"] = d.loc[has, "award_share"].fillna(0.0)
        d.loc[has, "won"] = d.loc[has, "won"].fillna(False).astype(bool)
    return d.reset_index(drop=True)


def ppg_baseline(df: pd.DataFrame, min_gp: int = 50) -> pd.Series:
    """Score = points per game, with rookies under min_gp games pushed below all others.

    The "sharp fan" guess: the top scorer among rookies who played most of the season.
    """
    return df["PPG"].fillna(0) + np.where(df["GP"] >= min_gp, 1000.0, 0.0)


def season_ranks(df: pd.DataFrame, score: str) -> pd.DataFrame:
    """Per season: the actual winner's rank under `score` (1 = top). Ties among co-winners
    count the best-ranked one."""
    d = df.dropna(subset=["won"]).copy()
    d["_rank"] = d.groupby("SEASON_START")[score].rank(ascending=False, method="min")
    w = d[d["won"].astype(bool)].groupby("SEASON_START")["_rank"].min()
    top = d.loc[d.groupby("SEASON_START")[score].idxmax(), ["SEASON_START", "PLAYER_NAME"]]
    return pd.DataFrame({"winner_rank": w}).join(
        top.set_index("SEASON_START").rename(columns={"PLAYER_NAME": "predicted"}))


def summarize_ranks(ranks: pd.DataFrame) -> dict:
    r = ranks["winner_rank"]
    return {"seasons": len(r), "top1": float((r == 1).mean()), "top3": float((r <= 3).mean()),
            "mean_rank": float(r.mean()), "worst_rank": float(r.max())}
