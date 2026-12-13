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

# v2 (2026-12-12): opportunity on the player's opening-night team in t+1. The prediction
# point moves from "end of season t" to "opening night of t+1" (offseason moves known).
OPPORTUNITY_FEATURES = ["VACATED_MPG", "INCOMING_MPG", "NET_OPEN_MPG", "CHANGED_TEAM"]
FEATURES_V2 = FEATURES + OPPORTUNITY_FEATURES


def team_opportunity(games: pd.DataFrame) -> pd.DataFrame:
    """Per (PLAYER_ID, SEASON_START=t): minutes opened up on his team going into t+1.

    `games` is one row per player-game (SEASON_START, PLAYER_ID, TEAM_ID, GAME_ID,
    GAME_DATE, MIN). The player's context team is his first-game team in t+1, or his
    last-game team in t if he has no t+1 games (so "plays in t+1" is never a feature).

    VACATED_MPG  = minutes other players logged *for that team* in t, by players who don't
                   open t+1 with it (traded, signed elsewhere, retired, or out all of t+1)
    INCOMING_MPG = total t minutes of other players who open t+1 with that team but didn't
                   end t there (rookies bring 0: not captured)
    Both are divided by the team's games in t, so units are team minutes per game.
    NET_OPEN_MPG = VACATED_MPG - INCOMING_MPG; CHANGED_TEAM = he opens t+1 on a new team.
    Rows for the last season in `games` get NaN (no t+1 yet).
    """
    g = games.sort_values(["SEASON_START", "PLAYER_ID", "GAME_DATE", "GAME_ID"])
    first = g.groupby(["SEASON_START", "PLAYER_ID"])["TEAM_ID"].first()
    last = g.groupby(["SEASON_START", "PLAYER_ID"])["TEAM_ID"].last()
    tmin = g.groupby(["SEASON_START", "PLAYER_ID", "TEAM_ID"])["MIN"].sum()
    totmin = g.groupby(["SEASON_START", "PLAYER_ID"])["MIN"].sum()
    team_games = g.groupby(["SEASON_START", "TEAM_ID"])["GAME_ID"].nunique()

    out = []
    seasons = sorted(g["SEASON_START"].unique())
    for t in seasons:
        players = last.loc[t]
        if t + 1 not in seasons:
            out.append(pd.DataFrame({"PLAYER_ID": players.index, "SEASON_START": t}))
            continue
        open_next = first.loc[t + 1]
        # minutes each (player, team) pair logged in t, flagged if the player left that team
        tm = tmin.loc[t].rename("MIN").reset_index()
        tm["OPEN_NEXT"] = tm["PLAYER_ID"].map(open_next)
        tm["DEPARTED"] = tm["OPEN_NEXT"] != tm["TEAM_ID"]  # NaN != x -> True (gone)
        vac_by_team = tm[tm["DEPARTED"]].groupby("TEAM_ID")["MIN"].sum()
        # arrivals: open t+1 on a team other than the one they ended t with
        arr = pd.DataFrame({"TEAM_ID": open_next, "END_T": open_next.index.map(players)})
        arr = arr[arr["END_T"] != arr["TEAM_ID"]].copy()
        arr["MIN"] = arr.index.map(totmin.loc[t]).fillna(0.0)
        inc_by_team = arr.groupby("TEAM_ID")["MIN"].sum()

        ctx = open_next.reindex(players.index).fillna(players)
        own_tm = tm.set_index(["PLAYER_ID", "TEAM_ID"])
        rows = pd.DataFrame({"PLAYER_ID": players.index, "SEASON_START": t,
                             "CTX_TEAM": ctx.to_numpy()})
        rows["CHANGED_TEAM"] = (open_next.reindex(players.index).notna()
                                & (open_next.reindex(players.index) != players)).astype(int).to_numpy()
        # remove the player's own contribution from his context team's totals
        own_dep = [own_tm["MIN"].get((p, c), 0.0) if own_tm["DEPARTED"].get((p, c), False) else 0.0
                   for p, c in zip(rows["PLAYER_ID"], rows["CTX_TEAM"])]
        own_inc = np.where(rows["CHANGED_TEAM"] == 1,
                           rows["PLAYER_ID"].map(totmin.loc[t]).fillna(0.0), 0.0)
        games_t = rows["CTX_TEAM"].map(team_games.loc[t])
        games_t = games_t.fillna(team_games.loc[t].max())  # team new in t+1 (expansion)
        rows["VACATED_MPG"] = (rows["CTX_TEAM"].map(vac_by_team).fillna(0.0) - own_dep) / games_t
        rows["INCOMING_MPG"] = (rows["CTX_TEAM"].map(inc_by_team).fillna(0.0) - own_inc) / games_t
        rows["NET_OPEN_MPG"] = rows["VACATED_MPG"] - rows["INCOMING_MPG"]
        out.append(rows.drop(columns="CTX_TEAM"))
    return pd.concat(out, ignore_index=True)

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
