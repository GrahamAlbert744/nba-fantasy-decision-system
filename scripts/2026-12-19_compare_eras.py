"""Aim 2: era-adjusted scores, the era-bias and MVP checks, and today's stars vs past stars.

Purpose : runs the method fixed in references/era_comparison_method.md: rotation pools,
          Method 1 (z-score dominance) and Method 2 (translation to 2025-26), peaks, the
          era-bias check, MVP winners' ranks by decade, the spread-over-time check, and an
          age-matched comparison of today's stars with every earlier player at the same age.
          Date: 2026-12-19.
Inputs  : data/processed/league_player_seasons.parquet (2026-12-19_pull_league_history.py)
          data/processed/player_seasons.parquet (ages 1996-97+)
          data/processed/star_ages.parquet (ages of pre-1996 stars; 2026-12-19_pull_star_ages.py)
          data/processed/award_votes.parquet (MVP voting; 2026-12-13_pull_bbref_awards.py)
Outputs : data/outputs/eras/ season_scores.parquet, peaks_<score>.csv, era_bias.csv,
          mvp_ranks.csv, spread_by_decade.csv, method_agreement.csv, todays_stars.csv
Run     : .venv/Scripts/python scripts/2026-12-19_compare_eras.py
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from nba_fantasy.awards import link_to_nba  # noqa: E402
from nba_fantasy.eras import (add_rates, dominance, era_bias, peaks, season_pool,  # noqa: E402
                              translate)

PROC = ROOT / "data" / "processed"
OUT = ROOT / "data" / "outputs" / "eras"
SCORES = ["CORE_Z", "CORE_T", "FULL_Z", "FULL_T"]
REF_SEASON = 2025
CURRENT = 2026


def load() -> pd.DataFrame:
    d = add_rates(pd.read_parquet(PROC / "league_player_seasons.parquet"))
    d = translate(dominance(d, season_pool(d)), ref_season=REF_SEASON)
    ages_new = pd.read_parquet(PROC / "player_seasons.parquet")[["PLAYER_ID", "SEASON_START", "AGE"]]
    ages_old = pd.read_parquet(PROC / "star_ages.parquet")
    ages = (pd.concat([ages_new, ages_old]).dropna()
            .drop_duplicates(["PLAYER_ID", "SEASON_START"]))
    d = d.merge(ages, on=["PLAYER_ID", "SEASON_START"], how="left")
    d["DECADE"] = d["SEASON_START"] // 10 * 10
    return d


def mvp_ranks(d: pd.DataFrame) -> pd.DataFrame:
    votes = pd.read_parquet(PROC / "award_votes.parquet")
    mvp = votes[(votes["award"] == "MVP") & votes["won"]]
    linked = link_to_nba(mvp, d.rename(columns={"PLAYER": "PLAYER_NAME"}))
    pool = d[d["IN_POOL"]].copy()
    for s in ["CORE_Z", "FULL_Z"]:
        pool[f"RANK_{s}"] = pool.groupby("SEASON_START")[s].rank(ascending=False)
    cols = ["PLAYER_ID", "SEASON_START", "PLAYER", "DECADE", "RANK_CORE_Z", "RANK_FULL_Z"]
    out = linked[["PLAYER_ID", "SEASON_START"]].dropna().merge(pool[cols], on=["PLAYER_ID", "SEASON_START"],
                                                                how="left")
    missing = len(mvp) - out["RANK_CORE_Z"].notna().sum()
    print(f"MVP winners: {len(mvp)}, scored: {out['RANK_CORE_Z'].notna().sum()} ({missing} unlinked or not in pool)")
    return out


def spread(d: pd.DataFrame) -> pd.DataFrame:
    """Coefficient of variation of each per-36 stat in the pool, and the season's best score."""
    pool = d[d["IN_POOL"]]
    rows = []
    for season, g in pool.groupby("SEASON_START"):
        r = {"SEASON_START": season, "DECADE": season // 10 * 10, "POOL": len(g)}
        for c in ["PTS36", "REB36", "AST36"]:
            r[f"CV_{c}"] = g[c].std(ddof=0) / g[c].mean()
        r["BEST_CORE_Z"] = g["CORE_Z"].max()
        r["BEST_CORE_T"] = g["CORE_T"].max()
        rows.append(r)
    return pd.DataFrame(rows)


def todays_stars(d: pd.DataFrame, score: str, n: int) -> pd.DataFrame:
    """For the top n of 2025-26, peak-through-current-age rank among every player at that age."""
    now = d[(d["SEASON_START"] == REF_SEASON) & d["IN_POOL"]].nlargest(n, score)
    aged = d[d["AGE"].notna()]
    rows = []
    for _, s in now.iterrows():
        age = d.loc[(d["PLAYER_ID"] == s["PLAYER_ID"]) & d["AGE"].notna(), "AGE"].max()
        pk = peaks(aged[aged["AGE"] <= age], score)
        pk = pk[pk["N_SEASONS"] >= 2].reset_index(drop=True)
        me = pk.index[pk["PLAYER_ID"] == s["PLAYER_ID"]]
        if len(me) == 0:
            continue
        i = int(me[0])
        rows.append({"PLAYER": s["PLAYER"], "AGE": int(age), "PEAK": pk.loc[i, "PEAK"],
                     "RANK_AT_AGE": i + 1, "OF": len(pk),
                     "AHEAD": "; ".join(pk.loc[: min(i, 5) - 1, "PLAYER"]) if i else ""})
    return pd.DataFrame(rows)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--top", type=int, default=25, help="peaks to print")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    d = load()
    d.to_parquet(OUT / "season_scores.parquet", index=False)
    print(f"{len(d)} player-seasons, {int(d['IN_POOL'].sum())} in pools; ages for "
          f"{int((d['IN_POOL'] & d['AGE'].notna()).sum())} pool seasons")

    pk = {s: peaks(d, s) for s in SCORES}
    for s, p in pk.items():
        p.head(100).to_csv(OUT / f"peaks_{s.lower()}.csv", index=False)
        print(f"\nTop {args.top} peaks, {s} (3 consecutive seasons):")
        print(p.head(args.top)[["PLAYER", "PEAK", "PEAK_START", "PARTIAL"]].to_string())

    agree = []
    for a, b in [("CORE_Z", "CORE_T"), ("FULL_Z", "FULL_T"), ("CORE_Z", "FULL_Z")]:
        m = pk[a][["PLAYER_ID", "PEAK"]].merge(pk[b][["PLAYER_ID", "PEAK"]], on="PLAYER_ID")
        top_ids = set(pk[a].head(100)["PLAYER_ID"]) | set(pk[b].head(100)["PLAYER_ID"])
        m = m[m["PLAYER_ID"].isin(top_ids)]
        rho = spearmanr(m["PEAK_x"], m["PEAK_y"]).statistic
        overlap = len(set(pk[a].head(25)["PLAYER_ID"]) & set(pk[b].head(25)["PLAYER_ID"]))
        agree.append({"a": a, "b": b, "spearman_top100": rho, "top25_overlap": overlap})
    agree = pd.DataFrame(agree)
    agree.to_csv(OUT / "method_agreement.csv", index=False)
    print("\nMethod agreement:\n", agree.to_string(index=False))

    bias = []
    for s in SCORES:
        t, p = era_bias(d, s)
        bias.append(t.assign(score=s, chi2_p=p))
        print(f"\nEra bias, {s}: chi-square p = {p:.3g}\n", t.round(2).to_string(index=False))
    pd.concat(bias).to_csv(OUT / "era_bias.csv", index=False)

    m = mvp_ranks(d)
    m.to_csv(OUT / "mvp_ranks.csv", index=False)
    print("\nMVP winner's rank in his season, by decade:")
    print(m.groupby("DECADE").agg(winners=("PLAYER", "size"),
                                  median_core=("RANK_CORE_Z", "median"),
                                  top3_core=("RANK_CORE_Z", lambda r: (r <= 3).mean()),
                                  median_full=("RANK_FULL_Z", "median")).round(2).to_string())

    sp = spread(d)
    sp.to_csv(OUT / "spread_by_decade.csv", index=False)
    print("\nSpread and best score by decade (means):")
    print(sp.groupby("DECADE")[["POOL", "CV_PTS36", "CV_REB36", "CV_AST36",
                                "BEST_CORE_Z", "BEST_CORE_T"]].mean().round(2).to_string())

    frames = []
    for s in ["CORE_Z", "FULL_Z"]:
        ts = todays_stars(d, s, 15).assign(score=s)
        frames.append(ts)
        print(f"\nToday's stars (top 15 of 2025-26, {s}): peak through current age vs every player at that age")
        print(ts.round(2).to_string(index=False))
    pd.concat(frames).to_csv(OUT / "todays_stars.csv", index=False)


if __name__ == "__main__":
    main()
