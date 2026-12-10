"""H1 breakout model: features known at the end of season t, target = breakout in t+1.

Analytics track, Phase 2 (2026-12-09). See references/h1_breakout_backtest.md.

Target ("v1-predictive"): every player with >= 500 minutes in t is in the sample. Breakout =
FPG rises >= 25 % and >= 5.0 in t+1 with >= 40 games played. Players who miss most of t+1
or leave the league are negatives, because that can't be known when predicting.
(The Phase 1 v1 rate of 14.0 % conditioned on playing 40+ games in t+1, so it is higher.)
"""
from __future__ import annotations

import numpy as np
import pandas as pd

FEATURES = [
    "AGE", "YEARS_IN_LEAGUE", "MPG", "GP_SHARE", "FPG", "FP36", "USG_PCT", "TS_PCT", "PIE",
    "HAS_PREV", "MPG_TREND", "FPG_TREND", "BOUNCE_GAP",
]

MIN_MINUTES = 500
MIN_GP_NEXT = 40
REL_JUMP = 0.25
ABS_JUMP = 5.0


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    """One row per player-season with the model features. Expects analytics.add_rates output.

    YEARS_IN_LEAGUE counts seasons in the data (which starts in 1996-97), so it is
    left-censored for veterans in the early seasons.
    """
    d = df.sort_values(["PLAYER_ID", "SEASON_START"]).copy()
    d["FP36"] = d["NBA_FANTASY_PTS"] / d["MIN"].where(d["MIN"] > 0) * 36
    d["GP_SHARE"] = d["GP"] / d.groupby("SEASON_START")["GP"].transform("max")
    d["YEARS_IN_LEAGUE"] = d.groupby("PLAYER_ID").cumcount()

    prev = d[["PLAYER_ID", "SEASON_START", "MPG", "FPG"]].copy()
    prev["SEASON_START"] += 1
    d = d.merge(prev, on=["PLAYER_ID", "SEASON_START"], how="left", suffixes=("", "_PREV"))
    d["HAS_PREV"] = d["MPG_PREV"].notna().astype(int)
    d["MPG_TREND"] = (d["MPG"] - d["MPG_PREV"]).fillna(0.0)
    d["FPG_TREND"] = (d["FPG"] - d["FPG_PREV"]).fillna(0.0)

    # Best FPG in any earlier season with real minutes: a gap above today's FPG flags a
    # likely bounce-back (injury or role loss in t).
    d["_fpg_ok"] = d["FPG"].where(d["MIN"] >= MIN_MINUTES)
    d["PRIOR_BEST_FPG"] = d.groupby("PLAYER_ID")["_fpg_ok"].transform(
        lambda s: s.shift(1).cummax())
    d["BOUNCE_GAP"] = (d["PRIOR_BEST_FPG"] - d["FPG"]).clip(lower=0).fillna(0.0)
    return d.drop(columns=["_fpg_ok"])


def build_targets(feat: pd.DataFrame, last_complete: int | None = None) -> pd.DataFrame:
    """Eligible rows (>= MIN_MINUTES in t) with BREAKOUT for t+1.

    `last_complete` is the start year of the last *finished* season (default: the latest
    season in the data). Rows whose t+1 is not finished get BREAKOUT = NaN; otherwise a
    missing t+1 row (out of the league) is a negative.
    """
    last = feat["SEASON_START"].max() if last_complete is None else last_complete
    nxt = feat[["PLAYER_ID", "SEASON_START", "GP", "FPG"]].copy()
    nxt["SEASON_START"] -= 1
    e = feat[feat["MIN"] >= MIN_MINUTES].merge(
        nxt, on=["PLAYER_ID", "SEASON_START"], how="left", suffixes=("", "_NEXT"))
    delta = e["FPG_NEXT"] - e["FPG"]
    hit = ((e["GP_NEXT"] >= MIN_GP_NEXT) & (delta >= ABS_JUMP)
           & (delta >= REL_JUMP * e["FPG"].clip(lower=1e-9)))
    e["BREAKOUT"] = hit.astype(float)
    e.loc[e["SEASON_START"] >= last, "BREAKOUT"] = np.nan  # outcome unknown yet
    return e


def age_baseline(train: pd.DataFrame, test: pd.DataFrame, smooth: float = 20.0) -> np.ndarray:
    """Breakout rate by single year of age (ages clipped to 19-35), shrunk toward the overall
    rate with `smooth` pseudo-observations."""
    a_tr = train["AGE"].clip(19, 35).round()
    overall = train["BREAKOUT"].mean()
    g = train.groupby(a_tr)["BREAKOUT"].agg(["sum", "count"])
    rate = (g["sum"] + smooth * overall) / (g["count"] + smooth)
    return test["AGE"].clip(19, 35).round().map(rate).fillna(overall).to_numpy()


def precision_at_k(y: np.ndarray, p: np.ndarray, k: int) -> float:
    """Share of true breakouts among the k highest-scored rows."""
    order = np.argsort(-p, kind="stable")[:k]
    return float(np.mean(y[order])) if len(order) else float("nan")
