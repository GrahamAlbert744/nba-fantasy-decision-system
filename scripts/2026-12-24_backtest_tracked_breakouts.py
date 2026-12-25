"""Backtest and 2026-27 watch lists for New career high and Skill breakouts.

Purpose : runs references/tracked_breakout_models.md (written before this ran). Date: 2026-12-24.
Inputs  : data/processed/ player_seasons, player_games, draft_history (parquet)
Outputs : data/outputs/tracked/ metrics.csv, per_season.csv, calibration.csv, coefficients.csv,
          watchlist_<label>.csv; rows in references/variant_register.csv; with --freeze (once),
          references/predictions/2026-27_tracked_breakouts.csv
Run     : .venv/Scripts/python scripts/2026-12-24_backtest_tracked_breakouts.py [--freeze]
          Outcome seasons to 2019-20 only; the locked seasons are never scored here.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import brier_score_loss, roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from nba_fantasy.analytics import add_rates  # noqa: E402
from nba_fantasy.breakout_labels import load_definitions, tracked_definitions  # noqa: E402
from nba_fantasy.breakout_model import (FEATURES_V2, age_baseline, build_features,  # noqa: E402
                                        build_targets, precision_at_k, team_opportunity)
from nba_fantasy.holdout import compare, load_protocol, register, show, split_of  # noqa: E402
from nba_fantasy.tracked_breakouts import (DRAFT, STATS, add_draft, fit_logit, platt,  # noqa: E402
                                           rookie_minutes_arriving, tracked_sample)

PROC, OUT = ROOT / "data" / "processed", ROOT / "data" / "outputs" / "tracked"
FROZEN = ROOT / "references" / "predictions" / "2026-27_tracked_breakouts.csv"
FIRST_TEST = 2008
K = {"new_high": 20, "skill": 10}
SETS = {"stats": STATS, "stats_draft": STATS + DRAFT}
# Added after the first run (post hoc): age plus the one number each definition turns on, the
# jump needed for a new career high or last season's drop per minute. A tougher simple rule.
TWO_NUMBERS = {"new_high": ["AGE", "JUMP_NEEDED"], "skill": ["AGE", "FP36_TREND"]}


def rolling(s: pd.DataFrame, prod: pd.DataFrame, cfg: dict, two: list[str]) -> pd.DataFrame:
    """Out-of-sample scores for every development test season (higher = more likely)."""
    out = []
    for t in sorted(s["SEASON_START"].unique()):
        if t < FIRST_TEST or split_of(t + 1, cfg) != "dev":
            continue
        train, test = s[s["SEASON_START"] < t], s[s["SEASON_START"] == t].copy()
        test["age_only"] = age_baseline(train, test)
        test["bounce_back"] = -test["FP36_TREND"]
        test["h1_production"] = fit_logit(prod[prod["SEASON_START"] < t], FEATURES_V2)(test)
        test["two_numbers"] = fit_logit(train, two)(test)
        for name, feats in SETS.items():
            test[name] = fit_logit(train, feats)(test)
        out.append(test)
    return pd.concat(out)


def evaluate(pr: pd.DataFrame, models: list[str], k: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows, per = [], {}
    for m in models:
        by = pr.groupby("SEASON_START")
        per[m] = by[["BREAKOUT", m]].apply(lambda g, m=m: roc_auc_score(g["BREAKOUT"], g[m]))
        prec = by[["BREAKOUT", m]].apply(
            lambda g, m=m: precision_at_k(g["BREAKOUT"].to_numpy(), g[m].to_numpy(), k))
        rows.append({"model": m, "auc": per[m].mean(), "k": k, "precision_at_k": prec.mean()})
    return pd.DataFrame(rows), pd.DataFrame(per)


def on_pace(w: pd.DataFrame, now: pd.DataFrame, spec: dict) -> pd.DataFrame:
    """Join this season so far, and whether it clears the label's bar."""
    w = w.merge(now, on="PLAYER_ID", how="left", suffixes=("", "_NOW"))
    ref = w["CAREER_BEST_FPG"] if spec["reference"] == "career_best" else w[spec["metric"]]
    cur = w[f"{spec['metric']}_NOW"]
    w["ON_PACE"] = (cur - ref >= spec["abs_jump"]) & (cur >= ref * (1 + spec["rel_jump"]))
    if "max_mpg_change" in spec:
        w["ON_PACE"] &= (w["MPG_NOW"] - w["MPG"]).abs() <= spec["max_mpg_change"]
    return w


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--freeze", action="store_true", help="write the 2026-27 predictions, once")
    args = ap.parse_args()
    if args.freeze and FROZEN.exists():
        raise SystemExit(f"{FROZEN.name} is already frozen; it must not change")
    OUT.mkdir(parents=True, exist_ok=True)
    cfg, defs = load_protocol(), load_definitions()
    raw = pd.read_parquet(PROC / "player_seasons.parquet")
    games = pd.read_parquet(PROC / "player_games.parquet")
    draft = pd.read_parquet(PROC / "draft_history.parquet")
    cur = int(raw["SEASON_START"].max())
    rates, keys = add_rates(raw), ["PLAYER_ID", "SEASON_START"]
    feat = add_draft(build_features(rates), draft)
    feat = feat.merge(team_opportunity(games), on=keys, how="left", validate="one_to_one")
    feat = feat.merge(rookie_minutes_arriving(games, draft), on=keys, how="left", validate="one_to_one")
    prod = build_targets(feat, last_complete=cur - 1)
    prod = prod[prod["BREAKOUT"].notna() & (prod["SEASON_START"] >= 1997)]
    now = feat.loc[feat["SEASON_START"] == cur, ["PLAYER_ID", "GP", "MPG", "FPG", "FP36"]]

    metrics, seasons, cals, coefs, frozen = [], [], [], [], []
    for label in tracked_definitions(defs):
        spec, question = defs["definitions"][label], f"breakout {label}"
        s = tracked_sample(rates, feat, defs, label, cur - 1)
        best_fpg = s["CAREER_BEST_FPG"]
        s["JUMP_NEEDED"] = np.maximum(best_fpg * 1.25, best_fpg + 5) - s["FPG"]
        known = s[s["BREAKOUT"].notna()]
        pr = rolling(known, prod, cfg, TWO_NUMBERS[label])
        simple = ["age_only"] + (["bounce_back"] if label == "skill" else [])
        models = [*simple, "two_numbers", "h1_production", *SETS]
        met, per = evaluate(pr, models, K[label])
        pairs = [(m, b) for m in SETS for b in [*simple, "h1_production"]] + [("stats_draft", "stats"),
                                                                              ("stats", "two_numbers")]
        reg = register(compare(per, pairs, question, "dev", "AUC", lower_is_better=False),
                       ROOT / cfg["register"])
        print(f"\n===== {spec['label']}: {len(known)} player-seasons, {known.BREAKOUT.mean():.1%} break "
              f"out; test {len(per)} seasons, {int(pr.BREAKOUT.sum())} breakouts in {len(pr)} =====")
        print(met.round(3).to_string(index=False))
        show(reg, question, "dev")
        gain = per["stats_draft"] - per["stats"]
        best = "stats_draft" if (gain > 0).sum() >= (gain < 0).sum() and gain.mean() > 0 else "stats"
        beats = {b: int((per[best] > per[b]).sum()) for b in simple}
        publish = all(2 * v > len(per) for v in beats.values())
        print(f"draft features: mean AUC {gain.mean():+.4f}; model used: {best}; seasons beating {beats}; "
              f"watch list {'published' if publish else 'NOT published'}")

        fix = platt(pr[best], pr["BREAKOUT"].astype(int))
        pr["raw"], pr["chance"] = 1 / (1 + np.exp(-pr[best])), fix(pr[best])
        pr["bin"] = pd.qcut(pr[best].rank(method="first"), 10, labels=False)
        cal = pr.groupby("bin").agg(n=("BREAKOUT", "size"), raw=("raw", "mean"),
                                    chance=("chance", "mean"), actual=("BREAKOUT", "mean")).reset_index()
        print("Calibration, top tenths:\n" + cal.tail(4).round(3).to_string(index=False))
        print(f"Brier raw {brier_score_loss(pr.BREAKOUT, pr.raw):.4f}, base rate "
              f"{brier_score_loss(pr.BREAKOUT, np.full(len(pr), pr.BREAKOUT.mean())):.4f}")

        final = fit_logit(known, SETS[best])
        coef = final.coef.sort_values(key=abs, ascending=False)
        print("Strongest features:", coef.head(8).round(2).to_dict())
        w = s[s["SEASON_START"] == cur - 1].copy()
        w["CHANCE"], w["P_AGE"] = fix(final(w)), age_baseline(known, w)
        w = on_pace(w.sort_values("CHANCE", ascending=False), now, spec)
        w.insert(0, "RANK", range(1, len(w) + 1))
        w["PICK"] = w["PLAYER_ID"].map(draft.set_index("PLAYER_ID")["OVERALL_PICK"])
        cols = ["RANK", "PLAYER_NAME", "TEAM_ABBREVIATION", "AGE", "PICK", "CHANCE", "P_AGE", "MPG",
                "FPG", "CAREER_BEST_FPG", "FP36", "FP36_TREND", "GP_NOW", "MPG_NOW", "FPG_NOW",
                "FP36_NOW", "ON_PACE"]
        if publish:
            w[cols].to_csv(OUT / f"watchlist_{label}.csv", index=False)
            print(w[cols].head(20).round(2).to_string(index=False))
            print("On pace now:", ", ".join(f"{r.PLAYER_NAME} (#{r.RANK})" for r in w[w.ON_PACE].itertuples()))
            frozen.append(w[["RANK", "PLAYER_NAME", "TEAM_ABBREVIATION", "CHANCE", "P_AGE"]]
                          .assign(label=label))
        metrics.append(met.assign(label=label, used=met["model"] == best, seasons=len(per)))
        seasons.append(per.reset_index().assign(label=label))
        cals.append(cal.assign(label=label))
        coefs.append(coef.rename("std_coef").rename_axis("feature").reset_index().assign(label=label))
    for name, parts in (("metrics", metrics), ("per_season", seasons), ("calibration", cals),
                        ("coefficients", coefs)):
        pd.concat(parts).to_csv(OUT / f"{name}.csv", index=False)
    if args.freeze:
        f = pd.concat(frozen).rename(columns=str.lower)
        f[["label", "rank", "player_name", "team_abbreviation", "chance", "p_age"]].round(4).to_csv(
            FROZEN, index=False, lineterminator="\n")
        print(f"\nfroze {len(f)} predictions in {FROZEN.name}")


if __name__ == "__main__":
    main()
