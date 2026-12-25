"""Models for the two tracked breakout labels, New career high and Skill.

Method, fixed before any results: references/tracked_breakout_models.md. Features are known on
opening night of t+1; the outcome is a breakout from season t to t+1.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from nba_fantasy.breakout_labels import label_definition, season_triples
from nba_fantasy.breakout_model import FEATURES_V2

UNDRAFTED_PICK = 61
PICK_EDGES = [0, 3, 7, 14, 30, 60, UNDRAFTED_PICK]  # draft ranges for usual rookie minutes
STATS = [*FEATURES_V2, "FP36_TREND"]
DRAFT = ["LOG_PICK", "UNDRAFTED", "LOG_PICK_EARLY", "ROOKIE_MPG_IN"]


def rookie_minutes_arriving(games: pd.DataFrame, draft: pd.DataFrame,
                            curve_through: int = 2007) -> pd.DataFrame:
    """Per (PLAYER_ID, SEASON_START=t): rookie minutes expected on his team in t+1.

    A rookie's expected minutes are the average rookie-year minutes per team game for his draft
    range, from rookie seasons up to `curve_through`. The team is the one a player opens t+1
    with, or his last team in t if he has no t+1 games. NaN for the last season.
    """
    g = games.sort_values(["SEASON_START", "PLAYER_ID", "GAME_DATE", "GAME_ID"])
    data_start = g["SEASON_START"].min()
    by = g.groupby(["PLAYER_ID", "SEASON_START"])
    ps = by.agg(OPEN=("TEAM_ID", "first"), LAST=("TEAM_ID", "last"), MIN=("MIN", "sum")).reset_index()
    ps["TEAM_GAMES"] = ps["SEASON_START"].map(
        g.groupby(["SEASON_START", "TEAM_ID"])["GAME_ID"].nunique().groupby("SEASON_START").max())
    pick = ps["PLAYER_ID"].map(draft.set_index("PLAYER_ID")["OVERALL_PICK"]).fillna(UNDRAFTED_PICK)
    ps["RANGE"] = pd.cut(pick, PICK_EDGES, labels=False)
    first = ps.groupby("PLAYER_ID")["SEASON_START"].transform("min")
    rookies = ps[(ps["SEASON_START"] == first) & (first > data_start)]
    old = rookies[rookies["SEASON_START"] <= curve_through]
    curve = (old["MIN"] / old["TEAM_GAMES"]).groupby(old["RANGE"]).mean()
    load = (rookies.assign(E=rookies["RANGE"].map(curve))
            .groupby(["SEASON_START", "OPEN"])["E"].sum())

    nxt = ps[["PLAYER_ID", "SEASON_START", "OPEN"]].assign(SEASON_START=ps["SEASON_START"] - 1)
    out = ps[["PLAYER_ID", "SEASON_START", "LAST"]].merge(
        nxt, on=["PLAYER_ID", "SEASON_START"], how="left")
    team = out["OPEN"].fillna(out["LAST"]).astype(int)
    key = pd.MultiIndex.from_arrays([out["SEASON_START"] + 1, team])
    out["ROOKIE_MPG_IN"] = load.reindex(key).fillna(0.0).to_numpy()
    out.loc[out["SEASON_START"] == ps["SEASON_START"].max(), "ROOKIE_MPG_IN"] = np.nan
    return out[["PLAYER_ID", "SEASON_START", "ROOKIE_MPG_IN"]]


def add_draft(feat: pd.DataFrame, draft: pd.DataFrame) -> pd.DataFrame:
    """Draft-position features. Expects YEARS_IN_LEAGUE (0 = first season)."""
    d = feat.copy()
    pick = d["PLAYER_ID"].map(draft.set_index("PLAYER_ID")["OVERALL_PICK"])
    d["UNDRAFTED"] = pick.isna().astype(int)
    d["LOG_PICK"] = np.log(pick.fillna(UNDRAFTED_PICK))
    d["LOG_PICK_EARLY"] = d["LOG_PICK"] * (d["YEARS_IN_LEAGUE"] <= 2)
    return d


def tracked_sample(rates: pd.DataFrame, feat: pd.DataFrame, cfg: dict, name: str,
                   last_complete: int) -> pd.DataFrame:
    """Rows eligible for one label with BREAKOUT for t+1 (NaN if t+1 isn't finished).

    rates: analytics.add_rates output. feat: one row per player-season with the features.
    A player who misses t+1 or plays too few games is a "no".
    """
    spec = cfg["definitions"][name]
    tr = season_triples(rates)
    hit = label_definition(tr, spec) & (tr["GP_N"] >= cfg["eligible"]["min_games_next"])
    need = max(cfg["eligible"]["min_minutes_t"], spec.get("min_minutes_both", 0))
    tr["BREAKOUT"] = hit.astype(float).where(tr["SEASON_START"] < last_complete)
    keep = (tr["MIN"] >= need) & ~tr["LEFT_CENSORED"] & \
        tr["SEASON_START"].between(rates["SEASON_START"].min() + 1, last_complete)
    prev = tr[["PLAYER_ID", "SEASON_START", "FP36"]].assign(SEASON_START=tr["SEASON_START"] + 1)
    cols = ["PLAYER_ID", "SEASON_START", "BREAKOUT", "CAREER_BEST_FPG"]
    out = tr.loc[keep, [*cols, "FP36"]].merge(
        prev, on=["PLAYER_ID", "SEASON_START"], how="left", suffixes=("", "_PREV"))
    out["FP36_TREND"] = (out["FP36"] - out.pop("FP36_PREV")).fillna(0.0)
    return out.drop(columns="FP36").merge(feat, on=["PLAYER_ID", "SEASON_START"],
                                          how="left", validate="one_to_one")


def fit_logit(train: pd.DataFrame, feats: list[str], target: str = "BREAKOUT"):
    """Standardised logistic regression; returns a function scoring new rows (log odds)."""
    med = train[feats].median()
    m = make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000))
    m.fit(train[feats].fillna(med), train[target].astype(int))

    def score(rows: pd.DataFrame) -> np.ndarray:
        return m.decision_function(rows[feats].fillna(med))

    score.coef = pd.Series(m[-1].coef_[0], index=feats)
    return score


def platt(score: np.ndarray, y: np.ndarray):
    """Two-number recalibration of log odds, fitted on out-of-sample scores."""
    m = LogisticRegression(alpha=1e-6, max_iter=5000).fit(np.asarray(score).reshape(-1, 1), y)
    return lambda s: m.predict_proba(np.asarray(s).reshape(-1, 1))[:, 1]
