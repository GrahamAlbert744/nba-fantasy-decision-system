"""H1 backtest: can stats known at the end of season t predict a breakout in t+1 better than age alone?

Purpose : Phase 2, hypothesis H1 (references/phase1_findings.md). Date: 2026-12-09.
Inputs  : data/processed/player_seasons.parquet
Outputs : data/outputs/h1/backtest_predictions.csv, metrics.csv, calibration.csv,
          logit_coefficients.csv, watchlist_2026-27.csv; printed summary
Run     : .venv/Scripts/python scripts/2026-12-09_backtest_breakout_model.py [--first-test 2008] [--k 20]
Method  : rolling origin. For each test season t (2008-09 ... 2024-25), train only on pairs
          whose outcome season ended by t (SEASON_START <= t-1); predict breakouts into t+1.
          Models: age-only baseline (smoothed rate by age), logistic regression, gradient
          boosting. Metrics: AUC, Brier, log loss, precision@k per season.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from nba_fantasy.analytics import add_rates  # noqa: E402
from nba_fantasy.breakout_model import (  # noqa: E402
    FEATURES, age_baseline, build_features, build_targets, precision_at_k,
)

OUT = ROOT / "data" / "outputs" / "h1"
pd.set_option("display.width", 170)


def fit_predict(train: pd.DataFrame, test: pd.DataFrame) -> dict[str, np.ndarray]:
    med = train[FEATURES].median()
    Xtr, Xte = train[FEATURES].fillna(med), test[FEATURES].fillna(med)
    y = train["BREAKOUT"].astype(int)
    # default L2 strength (C=1); passing C explicitly is deprecated in sklearn 1.10
    logit = make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000))
    logit.fit(Xtr, y)
    gbm = HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=300,
                                         min_samples_leaf=40, random_state=0)
    gbm.fit(Xtr, y)
    return {
        "age_baseline": age_baseline(train, test),
        "logistic": logit.predict_proba(Xte)[:, 1],
        "gbm": gbm.predict_proba(Xte)[:, 1],
    }, logit


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--first-test", type=int, default=2008)
    ap.add_argument("--k", type=int, default=20, help="watch-list size for precision@k")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    raw = pd.read_parquet(ROOT / "data" / "processed" / "player_seasons.parquet")
    cur = int(raw["SEASON_START"].max())          # in-progress season
    last_complete = cur - 1
    feat = build_features(add_rates(raw))
    tgt = build_targets(feat, last_complete=last_complete)
    tgt = tgt[tgt["SEASON_START"] >= 1997]        # need a previous season in the data
    known = tgt[tgt["BREAKOUT"].notna()]
    print(f"Eligible player-seasons with known outcome: {len(known)}; "
          f"breakout rate {known.BREAKOUT.mean():.1%} (realistic target: injuries/exits count as no)\n")

    preds = []
    for t in range(args.first_test, last_complete):
        train = known[known.SEASON_START <= t - 1]
        test = known[known.SEASON_START == t].copy()
        p, _ = fit_predict(train, test)
        for name, v in p.items():
            test[f"p_{name}"] = v
        preds.append(test)
    pr = pd.concat(preds, ignore_index=True)
    pr[["SEASON", "PLAYER_NAME", "AGE", "MPG", "FPG", "BREAKOUT", "p_age_baseline", "p_logistic",
        "p_gbm"]].to_csv(OUT / "backtest_predictions.csv", index=False)

    models = ["age_baseline", "logistic", "gbm"]
    y = pr["BREAKOUT"].to_numpy()
    rows = []
    for m in models:
        p = pr[f"p_{m}"].to_numpy()
        per = pr.groupby("SEASON_START").apply(
            lambda g: pd.Series({
                "auc": roc_auc_score(g.BREAKOUT, g[f"p_{m}"]),
                "prec_k": precision_at_k(g.BREAKOUT.to_numpy(), g[f"p_{m}"].to_numpy(), args.k),
            }), include_groups=False)
        rows.append({"model": m, "auc_pooled": roc_auc_score(y, p),
                     "auc_mean_by_season": per.auc.mean(),
                     "seasons_beating_baseline_auc": None,
                     "brier": brier_score_loss(y, p), "log_loss": log_loss(y, p),
                     f"precision_at_{args.k}": per.prec_k.mean(), "_per": per})
    base_per = rows[0]["_per"]
    for r in rows:
        r["seasons_beating_baseline_auc"] = int((r["_per"].auc > base_per.auc).sum())
    n_seasons = len(base_per)
    met = pd.DataFrame([{k: v for k, v in r.items() if k != "_per"} for r in rows])
    met.to_csv(OUT / "metrics.csv", index=False)
    print(f"== Backtest: {n_seasons} test seasons ({pr.SEASON.min()} ... {pr.SEASON.max()}), "
          f"{len(pr)} player-seasons, base rate {y.mean():.1%} ==")
    print(met.round(3).to_string(index=False), "\n")
    print(f"(Brier of always predicting the base rate: {brier_score_loss(y, np.full_like(y, y.mean())):.4f})\n")

    # Calibration of the logistic model by decile
    pr["decile"] = pd.qcut(pr.p_logistic, 10, labels=False, duplicates="drop")
    cal = pr.groupby("decile").agg(n=("BREAKOUT", "size"), predicted=("p_logistic", "mean"),
                                   actual=("BREAKOUT", "mean"))
    cal.to_csv(OUT / "calibration.csv")
    print("== Logistic calibration by decile ==")
    print(cal.round(3).to_string(), "\n")

    # Final fit on everything known; coefficients + watch list for the in-progress season
    final_test = tgt[tgt.SEASON_START == last_complete].copy()
    p, logit = fit_predict(known, final_test)
    coefs = pd.Series(logit[-1].coef_[0], index=FEATURES).sort_values(key=abs, ascending=False)
    coefs.rename("std_coef").to_csv(OUT / "logit_coefficients.csv")
    print("== Logistic coefficients (standardized; + = more likely to break out) ==")
    print(coefs.round(2).to_string(), "\n")

    for name, v in p.items():
        final_test[f"p_{name}"] = v
    final_test["p_blend"] = (final_test.p_logistic + final_test.p_gbm) / 2
    now = add_rates(raw[raw.SEASON_START == cur])[["PLAYER_ID", "GP", "MPG", "FPG"]]
    wl = final_test.merge(now, on="PLAYER_ID", how="left", suffixes=("", "_NOW"))
    wl["ON_PACE"] = ((wl.FPG_NOW - wl.FPG >= 5) & (wl.FPG_NOW >= 1.25 * wl.FPG))
    wl = wl.sort_values("p_blend", ascending=False)
    cols = ["PLAYER_NAME", "TEAM_ABBREVIATION", "AGE", "MPG", "FPG", "FP36", "p_age_baseline",
            "p_logistic", "p_gbm", "GP_NOW", "MPG_NOW", "FPG_NOW", "ON_PACE"]
    wl[cols].to_csv(OUT / f"watchlist_{cur}-{str(cur + 1)[-2:]}.csv", index=False)
    print(f"== Watch list: most likely breakouts in {cur}-{str(cur + 1)[-2:]} "
          f"(features from {last_complete}-{str(cur)[-2:]}); NOW = this season so far ==")
    print(wl[cols].head(25).round(2).to_string(index=False))
    top = wl.head(args.k)
    print(f"\nTop {args.k}: {int(top.ON_PACE.sum())} currently on pace for a breakout "
          f"({int(top.GP_NOW.notna().sum())} have played this season). Early-season, not a test.")


if __name__ == "__main__":
    main()
