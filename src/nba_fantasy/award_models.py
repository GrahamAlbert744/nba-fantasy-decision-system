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


# --- Most Valuable Player -------------------------------------------------------------
MVP_RAW = ["PPG", "RPG", "APG", "STOCKS_PG", "MPG", "GP_SHARE", "PIE", "TS_PCT", "USG_PCT",
           "NET_RATING", "PM_PG", "TEAM_WPCT", "PREV_MVP_SHARE"]
MVP_FEATURES = [f"Z_{c}" for c in MVP_RAW] + ["TEAM_TOP3", "PREV_MVP_WON"]
MVP_GAMES_RULE_FROM = 2023  # 65-game eligibility rule, from 2023-24


def team_records(seasons: pd.DataFrame) -> pd.DataFrame:
    """Approximate team win % per season: the record of the team's player with the most
    games (players traded mid-season left out). Adds the team's rank in the league."""
    s = seasons[seasons.get("TEAM_COUNT", 1) == 1]
    top = s.sort_values("GP", ascending=False).drop_duplicates(["SEASON_START", "TEAM_ID"])
    t = top[["SEASON_START", "TEAM_ID", "W_PCT"]].rename(columns={"W_PCT": "TEAM_WPCT"})
    t["TEAM_RANK"] = t.groupby("SEASON_START")["TEAM_WPCT"].rank(ascending=False, method="min")
    return t


def mvp_table(seasons: pd.DataFrame, votes: pd.DataFrame | None = None,
              min_gp_share: float = 0.5, min_mpg: float = 25.0) -> pd.DataFrame:
    """One row per MVP candidate: half the season or more at 25+ minutes a game; from
    2023-24 on, also the 65-game rule (scaled to games played so far in a season under way).

    votes: link_to_nba output for all awards (the MVP rows give the target, and last
    season's MVP share is a feature: known before the season, and voters weigh it).
    """
    d = seasons.copy()
    gp = d["GP"].where(d["GP"] > 0)
    d["PPG"], d["RPG"], d["APG"] = d["PTS"] / gp, d["REB"] / gp, d["AST"] / gp
    d["STOCKS_PG"] = (d["STL"] + d["BLK"]) / gp
    d["MPG"] = d["MIN"] / gp
    d["PM_PG"] = d["PLUS_MINUS"] / gp
    season_len = d.groupby("SEASON_START")["GP"].transform("max").clip(upper=82)
    d["GP_SHARE"] = d["GP"] / season_len
    tr = team_records(seasons)
    d = d.merge(tr, on=["SEASON_START", "TEAM_ID"], how="left")
    d["TEAM_WPCT"] = d["TEAM_WPCT"].fillna(d["W_PCT"])  # traded players: their own games
    d["TEAM_TOP3"] = (d["TEAM_RANK"] <= 3).astype(float)
    ok = (d["GP_SHARE"] >= min_gp_share) & (d["MPG"] >= min_mpg)
    rule = d["SEASON_START"] >= MVP_GAMES_RULE_FROM
    ok &= ~rule | (d["GP"] >= 65 * season_len / 82)
    d = d[ok].copy()

    d["PREV_MVP_SHARE"], d["PREV_MVP_WON"] = 0.0, 0.0
    if votes is not None and len(votes):
        mv = votes[(votes["award"] == "MVP")].dropna(subset=["PLAYER_ID"])
        prev = mv[["PLAYER_ID", "SEASON_START", "award_share", "won"]].copy()
        prev["SEASON_START"] += 1
        d = d.drop(columns=["PREV_MVP_SHARE", "PREV_MVP_WON"]).merge(
            prev.rename(columns={"award_share": "PREV_MVP_SHARE", "won": "PREV_MVP_WON"}),
            on=["PLAYER_ID", "SEASON_START"], how="left")
        d["PREV_MVP_SHARE"] = d["PREV_MVP_SHARE"].fillna(0.0)
        d["PREV_MVP_WON"] = d["PREV_MVP_WON"].fillna(False).astype(float)
        cur = mv[["PLAYER_ID", "SEASON_START", "award_share", "won"]]
        d = d.merge(cur, on=["PLAYER_ID", "SEASON_START"], how="left")
        has = d["SEASON_START"].isin(set(cur["SEASON_START"]))
        d.loc[has, "award_share"] = d.loc[has, "award_share"].fillna(0.0)
        d.loc[has, "won"] = d.loc[has, "won"].fillna(False).astype(bool)
    for c in MVP_RAW:
        g = d.groupby("SEASON_START")[c]
        d[f"Z_{c}"] = ((d[c] - g.transform("mean")) / g.transform("std")).fillna(0.0)
    return d.reset_index(drop=True)


def mvp_baseline(df: pd.DataFrame) -> pd.Series:
    """The research plan's baseline: the best player by PIE on a top-3 team (by win %);
    everyone else ranked below them by PIE."""
    return df["PIE"].fillna(0) + 1000.0 * df["TEAM_TOP3"]


def sign_test_p(better: int, worse: int) -> float:
    """Two-sided exact sign test (ties dropped): how likely a split this uneven is by chance."""
    from math import comb
    n, k = better + worse, min(better, worse)
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)
