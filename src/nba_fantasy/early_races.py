"""Early award races: how reliable is the leader part-way through a season, and what odds are honest?

Method and decision rules: references/early_races.md (written before the results).
"""
from __future__ import annotations

import datetime as dt
from math import ceil

import numpy as np
import pandas as pd

MARKS = (25, 41)                      # games out of 82
SCHEDULED = {1998: 50, 2011: 66}      # shortened schedules; every other dev season is 82
TEMPERATURES = np.geomspace(0.5, 20, 200)


def checkpoint_date(games: pd.DataFrame, season_start: int, mark: int) -> dt.date:
    """First date by which the median team has played mark/82 of the scheduled season.
    games: one season's player-game rows (TEAM_ID, GAME_ID, GAME_DATE)."""
    need = ceil(mark * SCHEDULED.get(season_start, 82) / 82)
    t = games.drop_duplicates(["TEAM_ID", "GAME_ID"]).sort_values("GAME_DATE")
    nth = t.groupby("TEAM_ID")["GAME_DATE"].apply(
        lambda d: d.iloc[need - 1] if len(d) >= need else pd.NaT)
    # half the teams have played `need` games on the median team's date
    return nth.sort_values().iloc[(len(nth) - 1) // 2].date()


def as_of(seasons: pd.DataFrame, snapshot: pd.DataFrame, season_start: int) -> pd.DataFrame:
    """The season table as it stood at the checkpoint: complete earlier seasons plus the
    snapshot. Later seasons are dropped, so nothing from the future can leak in."""
    past = seasons[seasons["SEASON_START"] < season_start]
    snap = snapshot[snapshot["SEASON_START"] == season_start]
    return pd.concat([past, snap[[c for c in seasons.columns if c in snap]]], ignore_index=True)


def softmax(score: np.ndarray, temperature: float = 1.0) -> np.ndarray:
    z = np.asarray(score, dtype=float) / temperature
    z = np.exp(z - z.max())
    return z / z.sum()


def fit_temperature(seasons: list[tuple[np.ndarray, np.ndarray]]) -> float:
    """The temperature that gives past winners the highest likelihood. seasons: (scores, won)
    pairs; seasons whose winner wasn't a candidate are skipped (see in_pool_rate)."""
    return _best_temperature([_loss_curve(s, w) for s, w in seasons])


def _loss_curve(score: np.ndarray, won: np.ndarray) -> np.ndarray:
    """-log(probability given to the winner) at every temperature; zeros if he wasn't listed."""
    if not won.any():
        return np.zeros(len(TEMPERATURES))
    z = score[None, :] / TEMPERATURES[:, None]
    z = z - z.max(axis=1, keepdims=True)
    with np.errstate(divide="ignore"):  # a hopeless winner at a low temperature: infinite loss
        return np.log(np.exp(z).sum(axis=1)) - np.log(np.exp(z[:, won]).sum(axis=1))


def _best_temperature(curves: list[np.ndarray]) -> float:
    return float(TEMPERATURES[int(np.argmin(np.sum(curves, axis=0)))])


def in_pool_rate(seasons: list[tuple[np.ndarray, np.ndarray]]) -> float:
    """How often the eventual winner was already a candidate, pulled slightly towards 1/2 so a
    perfect record never means certainty."""
    return (sum(bool(w.any()) for _, w in seasons) + 1) / (len(seasons) + 2)


def race_results(scored: pd.DataFrame, score: str) -> pd.DataFrame:
    """One row per season for one scorer: leader, winner's rank, and the leader's raw and
    tested odds. The temperature and in-pool rate for a season come from the other seasons.
    A winner who wasn't a candidate ranks one place below the whole field."""
    data = {int(s): g for s, g in scored.groupby("SEASON_START")}
    arrays = {s: (g[score].to_numpy(float), g["won"].to_numpy(bool)) for s, g in data.items()}
    curves = {s: _loss_curve(*a) for s, a in arrays.items()}
    rows = []
    for s, g in data.items():
        x, won = arrays[s]
        temp = _best_temperature([curves[o] for o in arrays if o != s])
        rate = in_pool_rate([arrays[o] for o in arrays if o != s])
        raw, tested = softmax(x), softmax(x, temp) * rate
        lead = int(np.argmax(x))
        rank = int((x > x[won].max()).sum()) + 1 if won.any() else len(x) + 1
        p_win = tested[won].sum() if won.any() else 1 - rate
        rows.append({"SEASON_START": s, "leader": g["PLAYER_NAME"].iloc[lead],
                     "leader_won": bool(won[lead]), "winner_rank": rank,
                     "winner_in_pool": bool(won.any()), "raw_odds": raw[lead],
                     "tested_odds": tested[lead], "log_loss": -np.log(p_win),
                     "temperature": temp})
    return pd.DataFrame(rows).set_index("SEASON_START")


def summarize(res: pd.DataFrame) -> dict:
    hit = res["leader_won"].astype(float)
    return {"seasons": len(res), "leader_won": hit.mean(),
            "winner_top3": (res["winner_rank"] <= 3).mean(),
            "winner_in_pool": res["winner_in_pool"].mean(),
            "raw_odds": res["raw_odds"].mean(), "tested_odds": res["tested_odds"].mean(),
            "brier_raw": ((res["raw_odds"] - hit) ** 2).mean(),
            "brier_tested": ((res["tested_odds"] - hit) ** 2).mean(),
            "log_loss": res["log_loss"].mean()}
