"""Breakout definition workshop: several breakout labels on one common sample.

Aim 1 of the research plan (2026-12-12). Definitions and thresholds live in
references/breakout_definitions.yml. Works on analytics.add_rates output.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from nba_fantasy.config import PROJECT_ROOT

DEFAULT_CONFIG = PROJECT_ROOT / "references" / "breakout_definitions.yml"


def load_definitions(path: Path = DEFAULT_CONFIG) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def tracked_definitions(cfg: dict) -> list[str]:
    """Names of the definitions chosen for tracking (the `tracked` list in the config).

    Raises ValueError if the list names a definition that isn't defined.
    """
    tracked = list(cfg.get("tracked", []))
    unknown = [t for t in tracked if t not in cfg["definitions"]]
    if unknown:
        raise ValueError(f"tracked names unknown definitions: {unknown}")
    return tracked


def season_triples(df: pd.DataFrame) -> pd.DataFrame:
    """One row per player-season t, with t+1 (suffix _N) and t+2 (suffix _N2) joined,
    plus career context known at t: CAREER_BEST_FPG (best FPG in any season <= t with
    >= 500 minutes) and LEFT_CENSORED (career began before the data starts)."""
    d = df.sort_values(["PLAYER_ID", "SEASON_START"]).copy()
    d["FP36"] = d["NBA_FANTASY_PTS"] / d["MIN"].where(d["MIN"] > 0) * 36
    ok = d["FPG"].where(d["MIN"] >= 500)
    d["CAREER_BEST_FPG"] = ok.groupby(d["PLAYER_ID"]).cummax()
    d["PRIOR_BEST_FPG"] = ok.groupby(d["PLAYER_ID"]).transform(lambda s: s.shift(1).cummax())
    first = d.groupby("PLAYER_ID")["SEASON_START"].transform("min")
    age_first = d.groupby("PLAYER_ID")["AGE"].transform("first")
    data_start = d["SEASON_START"].min()
    d["LEFT_CENSORED"] = (first == data_start) & (age_first >= 22)

    cols = ["PLAYER_ID", "SEASON_START", "GP", "MIN", "MPG", "FPG", "FP36", "PIE"]
    nxt = d[cols].copy()
    nxt["SEASON_START"] -= 1
    nxt2 = d[cols].copy()
    nxt2["SEASON_START"] -= 2
    out = d.merge(nxt, on=["PLAYER_ID", "SEASON_START"], how="left", suffixes=("", "_N"))
    nxt2 = nxt2.rename(columns={c: f"{c}_N2" for c in cols if c not in ("PLAYER_ID", "SEASON_START")})
    return out.merge(nxt2, on=["PLAYER_ID", "SEASON_START"], how="left")


def eligible_mask(tr: pd.DataFrame, cfg: dict) -> pd.Series:
    e = cfg["eligible"]
    m = (tr["MIN"] >= e["min_minutes_t"]) & (tr["GP_N"] >= e["min_games_next"])
    if e.get("exclude_left_censored", False):
        m &= ~tr["LEFT_CENSORED"]
    return m


def _reference(tr: pd.DataFrame, spec: dict) -> pd.Series:
    if spec["reference"] == "career_best":
        return tr["CAREER_BEST_FPG"]
    return tr[spec["metric"]]


def label_definition(tr: pd.DataFrame, spec: dict) -> pd.Series:
    """True where season t -> t+1 is a breakout under one definition (NaN-safe: False)."""
    metric = spec["metric"]
    ref = _reference(tr, spec)
    nxt = tr[f"{metric}_N"]
    gain = nxt - ref
    hit = (gain >= spec["abs_jump"]) & (nxt >= ref * (1 + spec["rel_jump"]))
    if "max_mpg_change" in spec:
        hit &= (tr["MPG_N"] - tr["MPG"]).abs() <= spec["max_mpg_change"]
    if "min_minutes_both" in spec:
        hit &= (tr["MIN"] >= spec["min_minutes_both"]) & (tr["MIN_N"] >= spec["min_minutes_both"])
    return hit.fillna(False).astype(bool)


def sticky(tr: pd.DataFrame, spec: dict, keep_share: float, min_games_t2: int) -> pd.Series:
    """For each row: True if in t+2 he keeps >= keep_share of the t -> t+1 gain in the
    definition's metric; NaN when there is no t+2 season with enough games."""
    metric = spec["metric"]
    ref = _reference(tr, spec)
    gain = tr[f"{metric}_N"] - ref
    kept = tr[f"{metric}_N2"] - ref
    res = (kept >= keep_share * gain).astype(float)
    res[~(tr["GP_N2"] >= min_games_t2)] = np.nan
    return res


def label_all(df: pd.DataFrame, cfg: dict | None = None) -> pd.DataFrame:
    """Eligible t -> t+1 rows with one boolean column per definition (BO_<name>) and a
    stickiness column (STICKY_<name>) for each."""
    cfg = cfg or load_definitions()
    tr = season_triples(df)
    tr = tr[eligible_mask(tr, cfg)].copy()
    st = cfg["stickiness"]
    for name, spec in cfg["definitions"].items():
        tr[f"BO_{name}"] = label_definition(tr, spec)
        tr[f"STICKY_{name}"] = sticky(tr, spec, st["keep_share"], st["min_games_t2"])
    return tr


def jaccard(a: pd.Series, b: pd.Series) -> float:
    """Overlap of two flag sets: |A and B| / |A or B|."""
    union = (a | b).sum()
    return float((a & b).sum() / union) if union else float("nan")
