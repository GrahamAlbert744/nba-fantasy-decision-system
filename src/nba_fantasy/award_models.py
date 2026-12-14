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


# --- Most Improved Player -------------------------------------------------------------
# Changes from the prior season (t) to the award season (t+1), plus the award-season level.
MIP_RAW = ["D_PPG", "D_MPG", "D_FPG", "D_FP36", "D_PIE", "D_USG", "D_TS", "D_WPCT",
           "PPG_N", "GP_SHARE_N", "AGE_N", "YEARS", "GAIN_OVER_BEST"]


def mip_features(cfg: dict) -> list[str]:
    """Z-scored change features plus one 0/1 column per tracked breakout label."""
    from nba_fantasy.breakout_labels import tracked_definitions
    return [f"Z_{c}" for c in MIP_RAW] + [f"BO_{t}" for t in tracked_definitions(cfg)]


def mip_table(seasons: pd.DataFrame, votes: pd.DataFrame | None = None, cfg: dict | None = None,
              min_gp_share: float = 0.5, min_prior_minutes: float = 200) -> pd.DataFrame:
    """One row per MIP candidate: a player with a prior season (200+ minutes) who played at
    least half his team's games so far in the award season.

    SEASON_START is the award season (so season_ranks works); PRIOR_SEASON is the one before.
    The tracked breakout labels (breakout_definitions.yml) are added as 0/1 features.
    votes: link_to_nba output for award == "MIP"; targets as in rookie_table.
    """
    from nba_fantasy.analytics import add_rates
    from nba_fantasy.breakout_labels import (label_definition, load_definitions,
                                             season_triples, tracked_definitions)
    cfg = cfg or load_definitions()
    r = add_rates(seasons).sort_values(["PLAYER_ID", "SEASON_START"])
    r["PPG"] = r["PTS"] / r["GP"].where(r["GP"] > 0)
    r["YEARS"] = r.groupby("PLAYER_ID").cumcount() + 1  # seasons in the data up to t
    tr = season_triples(r)
    nxt = r[["PLAYER_ID", "SEASON_START", "PPG", "USG_PCT", "TS_PCT", "W_PCT", "AGE"]].copy()
    nxt["SEASON_START"] -= 1
    tr = tr.merge(nxt, on=["PLAYER_ID", "SEASON_START"], how="inner", suffixes=("", "_N"))
    games = r.groupby("SEASON_START")["GP"].max()
    tr["GP_SHARE_N"] = tr["GP_N"] / (tr["SEASON_START"] + 1).map(games)
    tr = tr[(tr["GP_SHARE_N"] >= min_gp_share) & (tr["MIN"] >= min_prior_minutes)].copy()

    tr["D_PPG"] = tr["PPG_N"] - tr["PPG"]
    tr["D_MPG"] = tr["MPG_N"] - tr["MPG"]
    tr["D_FPG"] = tr["FPG_N"] - tr["FPG"]
    tr["D_FP36"] = tr["FP36_N"] - tr["FP36"]
    tr["D_PIE"] = tr["PIE_N"] - tr["PIE"]
    tr["D_USG"] = tr["USG_PCT_N"] - tr["USG_PCT"]
    tr["D_TS"] = tr["TS_PCT_N"] - tr["TS_PCT"]
    tr["D_WPCT"] = tr["W_PCT_N"] - tr["W_PCT"]
    tr["GAIN_OVER_BEST"] = tr["FPG_N"] - tr["CAREER_BEST_FPG"]
    for t in tracked_definitions(cfg):
        tr[f"BO_{t}"] = label_definition(tr, cfg["definitions"][t]).astype(float)

    tr = tr.rename(columns={"SEASON_START": "PRIOR_SEASON"})
    tr["SEASON_START"] = tr["PRIOR_SEASON"] + 1
    for c in MIP_RAW:
        g = tr.groupby("SEASON_START")[c]
        tr[f"Z_{c}"] = ((tr[c] - g.transform("mean")) / g.transform("std")).fillna(0.0)
    if votes is not None and len(votes):
        v = votes[["PLAYER_ID", "SEASON_START", "award_share", "won"]].dropna(subset=["PLAYER_ID"])
        tr = tr.merge(v, on=["PLAYER_ID", "SEASON_START"], how="left")
        has = tr["SEASON_START"].isin(set(v["SEASON_START"]))
        tr.loc[has, "award_share"] = tr.loc[has, "award_share"].fillna(0.0)
        tr.loc[has, "won"] = tr.loc[has, "won"].fillna(False).astype(bool)
    return tr.reset_index(drop=True)
