"""Aim 2 v2: test the three era-score fixes (cap, re-standardise, vote weights) on the v1 checks.

Purpose : runs the v2 plan in references/era_comparison_method.md ("v2 fixes"), written
          before this ran. For the core and full scores, builds v1 (equal weights, uncapped),
          C (z capped at 3), CR (capped, composite re-standardised within season) and V
          (capped, MVP-vote ridge weights fitted on seasons before 1996-97, re-standardised).
          Reports era bias, MVP validity by decade, the held-out vote-weight test (1996-97+),
          peaks, and picks the headline variant by the rule fixed in advance.
          Date: 2026-12-20.
Inputs  : data/processed/league_player_seasons.parquet, player_seasons.parquet,
          star_ages.parquet, award_votes.parquet
Outputs : data/outputs/eras_v2/ checks.csv, era_bias.csv, mvp_by_decade.csv,
          heldout_votes.csv, weights.csv, peaks_<variant>.csv, todays_stars.csv,
          season_scores.parquet
Run     : .venv/Scripts/python scripts/2026-12-20_compare_era_fixes.py
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from nba_fantasy.award_models import sign_test_p  # noqa: E402
from nba_fantasy.awards import link_to_nba  # noqa: E402
from nba_fantasy.eras import (CORE, FULL, FULL_FROM, add_rates, component_z, composite,  # noqa: E402
                              era_bias, peaks, rank_at_age, season_pool, vote_weights)

PROC = ROOT / "data" / "processed"
OUT = ROOT / "data" / "outputs" / "eras_v2"
CAP = 3.0
TRAIN_BEFORE = 1996  # vote weights see only seasons that started before 1996-97
REF_SEASON = 2025
# Last complete season. The season under way is kept out of the bias check, peaks and
# same-age ranks, and shown separately as "so far" (independent review, 2026-12-21: a
# 27-game 2026-27 line was carrying Wembanyama's "best ever through 22").
LAST_COMPLETE = 2025


def load() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    d = add_rates(pd.read_parquet(PROC / "league_player_seasons.parquet"))
    pool = season_pool(d)
    raw = component_z(d, pool)
    capped = component_z(d, pool, cap=CAP)
    ages = pd.concat([pd.read_parquet(PROC / "player_seasons.parquet")[["PLAYER_ID", "SEASON_START", "AGE"]],
                      pd.read_parquet(PROC / "star_ages.parquet")]).dropna()
    ages = ages.drop_duplicates(["PLAYER_ID", "SEASON_START"])
    votes = pd.read_parquet(PROC / "award_votes.parquet")
    mvp = link_to_nba(votes[votes["award"] == "MVP"], d.rename(columns={"PLAYER": "PLAYER_NAME"}))
    mvp = mvp.dropna(subset=["PLAYER_ID"]).astype({"PLAYER_ID": int})
    out = capped.drop(columns=[c for c in capped.columns if c.startswith("Z_")]).copy()
    weights = {}
    for kind, comps, start in [("CORE", CORE, None), ("FULL", FULL, FULL_FROM)]:
        out[f"{kind}_V1"] = composite(raw, comps, from_season=start)
        out[f"{kind}_C"] = composite(capped, comps, from_season=start)
        out[f"{kind}_CR"] = composite(capped, comps, restd=True, from_season=start)
        w = vote_weights(capped, mvp, comps, train_before=TRAIN_BEFORE)
        out[f"{kind}_V"] = composite(capped, comps, weights=w, restd=True, from_season=start)
        weights[kind] = w
    out = out.merge(ages, on=["PLAYER_ID", "SEASON_START"], how="left")
    out["DECADE"] = out["SEASON_START"] // 10 * 10
    return out, mvp, weights


def winner_ranks(d: pd.DataFrame, mvp: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    pool = d[d["IN_POOL"]].copy()
    for c in cols:
        pool[f"R_{c}"] = pool.groupby("SEASON_START")[c].rank(ascending=False)
    won = mvp[mvp["won"]][["PLAYER_ID", "SEASON_START"]]
    return won.merge(pool[["PLAYER_ID", "SEASON_START", "PLAYER", "DECADE"] + [f"R_{c}" for c in cols]],
                     on=["PLAYER_ID", "SEASON_START"], how="inner")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--top", type=int, default=15, help="peaks to print per variant")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    d, mvp, weights = load()
    d.to_parquet(OUT / "season_scores.parquet", index=False)
    variants = [f"{k}_{v}" for k in ["CORE", "FULL"] for v in ["V1", "C", "CR", "V"]]

    wts = pd.DataFrame([{"score": k, **w} for k, w in weights.items()])
    wts.to_csv(OUT / "weights.csv", index=False)
    print("Vote weights (fitted on seasons before 1996-97; sum = number of components):")
    print(wts.round(2).to_string(index=False))

    ranks = winner_ranks(d, mvp, variants)
    checks, bias_rows, decade_rows = [], [], []
    for v in variants:
        t, p = era_bias(d, v, through_season=LAST_COMPLETE)
        bias_rows.append(t.assign(variant=v, chi2_p=p))
        r = ranks[f"R_{v}"].dropna()
        checks.append({"variant": v, "chi2_p": p, "max_ratio": t["ratio"].max(),
                       "worst_decade": int(t.loc[t["ratio"].idxmax(), "DECADE"]),
                       "passes_bias": bool(p >= 0.01 and t["ratio"].max() <= 2.0),
                       "mvp_seasons": len(r), "mvp_top3": (r <= 3).mean(), "mvp_median_rank": r.median()})
        by = ranks.dropna(subset=[f"R_{v}"]).groupby("DECADE")[f"R_{v}"]
        decade_rows.append(by.apply(lambda x: (x <= 3).mean()).rename(v))
    checks = pd.DataFrame(checks)
    checks.to_csv(OUT / "checks.csv", index=False)
    pd.concat(bias_rows).to_csv(OUT / "era_bias.csv", index=False)
    dec = pd.concat(decade_rows, axis=1)
    dec.to_csv(OUT / "mvp_by_decade.csv")
    print("\nChecks (era bias: pass needs chi-square p >= 0.01 and no decade above 2x its share):")
    print(checks.round(3).to_string(index=False))
    print("\nMVP winners in their season's top 3, by decade:")
    print(dec.round(2).to_string())
    print("\nEra-bias ratios by decade (1 = fair share of the top-100 seasons):")
    eb = pd.concat(bias_rows).pivot(index="DECADE", columns="variant", values="ratio")[variants]
    print(eb.round(2).to_string())

    held = []
    for k in ["CORE", "FULL"]:
        h = ranks[ranks["SEASON_START"] >= TRAIN_BEFORE].dropna(subset=[f"R_{k}_V", f"R_{k}_CR"])
        better = int((h[f"R_{k}_V"] < h[f"R_{k}_CR"]).sum())
        worse = int((h[f"R_{k}_V"] > h[f"R_{k}_CR"]).sum())
        held.append({"score": k, "seasons": len(h), "top3_V": (h[f"R_{k}_V"] <= 3).mean(),
                     "top3_CR": (h[f"R_{k}_CR"] <= 3).mean(), "V_better": better, "V_worse": worse,
                     "sign_p": sign_test_p(better, worse), "keep_V": better >= worse})
    held = pd.DataFrame(held)
    held.to_csv(OUT / "heldout_votes.csv", index=False)
    print("\nHeld-out test, 1996-97 onward (weights never saw these seasons):")
    print(held.round(3).to_string(index=False))

    # headline rule fixed in advance: passes the bias check, best MVP top-3 rate; V only if kept
    keep_v = dict(zip(held["score"], held["keep_V"], strict=True))
    eligible = checks[checks["passes_bias"] & checks["variant"].map(
        lambda v: not v.endswith("_V") or keep_v[v.split("_")[0]])]
    if len(eligible):
        head = eligible.sort_values(["mvp_top3", "chi2_p"], ascending=False).iloc[0]["variant"]
        print(f"\nHeadline variant (passes the bias check, best MVP top-3): {head}")
    else:
        head = "CORE_V1"
        print("\nNo variant passes the era-bias check; headline stays CORE_V1.")

    for v in variants:
        pk = peaks(d, v, through_season=LAST_COMPLETE)
        pk.head(100).to_csv(OUT / f"peaks_{v.lower()}.csv", index=False)
    pk = peaks(d, head, through_season=LAST_COMPLETE)
    print(f"\nTop {args.top} peaks, {head} (complete seasons through {LAST_COMPLETE}):")
    print(pk.head(args.top)[["PLAYER", "PEAK", "PEAK_START"]].round(2).to_string())
    ts = rank_at_age(d, head, REF_SEASON, 12, through_season=LAST_COMPLETE)
    now = d[(d["SEASON_START"] == LAST_COMPLETE + 1) & d["IN_POOL"]]
    so_far = now.set_index("PLAYER")[[head, "GP"]].rename(columns={head: "SO_FAR", "GP": "GP_SO_FAR"})
    ts = ts.join(so_far, on="PLAYER")
    ts.assign(variant=head).to_csv(OUT / "todays_stars.csv", index=False)
    print(f"\nToday's stars, {head}: peak through current age vs every player at that age;"
          f" SO_FAR = the {LAST_COMPLETE + 1} season under way (not ranked)")
    print(ts.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
