"""H1 backtest: can stats known at the end of season t predict a breakout in t+1 better than age alone?

Purpose : Phase 2, hypothesis H1 (references/phase1_findings.md). Date: 2026-12-09.
Inputs  : data/processed/player_seasons.parquet
Outputs : data/outputs/h1/backtest_predictions.csv, metrics.csv, calibration.csv,
          logit_coefficients.csv, watchlist_2026-27.csv; printed summary
Run     : .venv/Scripts/python scripts/2026-12-09_backtest_breakout_model.py [--first-test 2008] [--k 20] [--final-look REASON]
Method  : rolling origin. For each test season t (2008-09 ... 2024-25), train only on pairs
          whose outcome season ended by t (SEASON_START <= t-1); predict breakouts into t+1.
          Models: age-only baseline (smoothed rate by age), logistic regression, gradient
          boosting. Metrics: AUC, Brier, log loss, precision@k per season.
Update  : 2026-12-12. Each model runs on two feature sets: v1 (13 stats known at the end of
          t) and v2 (v1 + team opportunity on the opening-night team: vacated / incoming
          minutes, team change). v2 needs data/processed/player_games.parquet
          (scripts/2026-12-12_pull_player_game_logs.py). The watch list uses v2.
          2026-12-23. Compares models on outcome seasons to 2019-20 only (written to h1/dev);
          rules in references/holdout_protocol.md. Coefficients and watch list still use
          every known season.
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
    FEATURES, FEATURES_V2, age_baseline, build_features, build_targets, precision_at_k,
    team_opportunity,
)
from nba_fantasy.holdout import (  # noqa: E402
    compare, load_protocol, open_locked, register, show, split_of)

OUT = ROOT / "data" / "outputs" / "h1"
FEATURE_SETS = {"v1": FEATURES, "v2": FEATURES_V2}
pd.set_option("display.width", 170)


def fit_predict(train: pd.DataFrame, test: pd.DataFrame) -> tuple[dict[str, np.ndarray], dict]:
    """Age baseline plus logistic and boosting on each feature set. Returns predictions
    keyed '<model>_<set>' and the fitted logistic pipelines keyed by set."""
    y = train["BREAKOUT"].astype(int)
    preds = {"age_baseline": age_baseline(train, test)}
    logits = {}
    for tag, feats in FEATURE_SETS.items():
        med = train[feats].median()
        Xtr, Xte = train[feats].fillna(med), test[feats].fillna(med)
        # default L2 strength (C=1); passing C explicitly is deprecated in sklearn 1.10
        logit = make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000))
        logit.fit(Xtr, y)
        gbm = HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=300,
                                             min_samples_leaf=40, random_state=0)
        gbm.fit(Xtr, y)
        preds[f"logistic_{tag}"] = logit.predict_proba(Xte)[:, 1]
        preds[f"gbm_{tag}"] = gbm.predict_proba(Xte)[:, 1]
        logits[tag] = logit
    return preds, logits


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--first-test", type=int, default=2008)
    ap.add_argument("--k", type=int, default=20, help="watch-list size for precision@k")
    ap.add_argument("--final-look", metavar="REASON",
                    help="use the one look at the locked seasons (holdout_protocol.md)")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    raw = pd.read_parquet(ROOT / "data" / "processed" / "player_seasons.parquet")
    cur = int(raw["SEASON_START"].max())          # in-progress season
    last_complete = cur - 1
    feat = build_features(add_rates(raw))
    games = pd.read_parquet(ROOT / "data" / "processed" / "player_games.parquet")
    opp = team_opportunity(games)
    feat = feat.merge(opp, on=["PLAYER_ID", "SEASON_START"], how="left", validate="one_to_one")
    tgt = build_targets(feat, last_complete=last_complete)
    tgt = tgt[tgt["SEASON_START"] >= 1997]        # need a previous season in the data
    known = tgt[tgt["BREAKOUT"].notna()]
    print(f"Eligible player-seasons with known outcome: {len(known)}; "
          f"breakout rate {known.BREAKOUT.mean():.1%} (realistic target: injuries/exits count as no)\n")

    # Outcome season is t+1: dev outcomes by default, the locked ones on a final look
    cfg = load_protocol()
    scope = "dev" if args.final_look is None else "locked"
    if scope == "locked":
        open_locked("breakout", "logistic_v2", args.final_look, ROOT / cfg["looks"])
    ev = OUT / ("dev" if scope == "dev" else "final")
    ev.mkdir(parents=True, exist_ok=True)
    preds = []
    for t in range(args.first_test, last_complete):
        if split_of(t + 1, cfg) != scope:
            continue
        train = known[known.SEASON_START <= t - 1]
        test = known[known.SEASON_START == t].copy()
        p, _ = fit_predict(train, test)
        for name, v in p.items():
            test[f"p_{name}"] = v
        preds.append(test)
    pr = pd.concat(preds, ignore_index=True)
    models = ["age_baseline"] + [f"{m}_{t}" for t in FEATURE_SETS for m in ("logistic", "gbm")]
    pr[["SEASON", "PLAYER_NAME", "AGE", "MPG", "FPG", "NET_OPEN_MPG", "CHANGED_TEAM", "BREAKOUT"]
       + [f"p_{m}" for m in models]].to_csv(ev / "backtest_predictions.csv", index=False)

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
    by_name = {r["model"]: r["_per"] for r in rows}
    for r in rows:
        r["seasons_beating_baseline_auc"] = int((r["_per"].auc > base_per.auc).sum())
        v1 = r["model"].replace("_v2", "_v1")
        r["seasons_v2_beats_v1_auc"] = (int((r["_per"].auc > by_name[v1].auc).sum())
                                        if r["model"].endswith("_v2") else None)
    n_seasons = len(base_per)
    met = pd.DataFrame([{k: v for k, v in r.items() if k != "_per"} for r in rows])
    met.to_csv(ev / "metrics.csv", index=False)
    print(f"== Backtest: {n_seasons} test seasons ({pr.SEASON.min()} ... {pr.SEASON.max()}), "
          f"{len(pr)} player-seasons, base rate {y.mean():.1%} ==")
    print(met.round(3).to_string(index=False), "\n")
    print(f"(Brier of always predicting the base rate: {brier_score_loss(y, np.full_like(y, y.mean())):.4f})\n")

    # Paired checks by season, registered; plus the mean AUC gain from opportunity
    per_auc = pd.DataFrame({m: by_name[m].auc for m in models})
    per_auc.to_csv(ev / "per_season_auc.csv")
    pairs = [(m, "age_baseline") for m in models[1:]]
    pairs += [(f"{m}_v2", f"{m}_v1") for m in ("logistic", "gbm")]
    reg = register(compare(per_auc, pairs, "breakout", scope, "AUC", lower_is_better=False),
                   ROOT / cfg["register"])
    show(reg, "breakout", scope)
    for m in ("logistic", "gbm"):
        d = per_auc[f"{m}_v2"] - per_auc[f"{m}_v1"]
        print(f"{m}: v2 - v1 AUC by season: mean {d.mean():+.4f}, "
              f"SE {d.std(ddof=1) / len(d) ** 0.5:.4f}")
    print()

    # Opportunity, descriptively: breakout rate by net open minutes on the context team
    q = pd.qcut(pr.NET_OPEN_MPG, 5)
    print("== Breakout rate by net open minutes (quintiles, team MPG) ==")
    print(pr.groupby(q, observed=True)["BREAKOUT"].agg(["size", "mean"]).round(3).to_string())
    print("by team change:", pr.groupby("CHANGED_TEAM")["BREAKOUT"].mean().round(3).to_dict(), "\n")

    # Calibration of the v2 logistic model by decile
    pr["decile"] = pd.qcut(pr.p_logistic_v2, 10, labels=False, duplicates="drop")
    cal = pr.groupby("decile").agg(n=("BREAKOUT", "size"), predicted=("p_logistic_v2", "mean"),
                                   actual=("BREAKOUT", "mean"))
    cal.to_csv(ev / "calibration.csv")
    print("== Logistic v2 calibration by decile ==")
    print(cal.round(3).to_string(), "\n")

    # Final fit on everything known; coefficients + watch list for the in-progress season
    final_test = tgt[tgt.SEASON_START == last_complete].copy()
    p, logits = fit_predict(known, final_test)
    coefs = pd.Series(logits["v2"][-1].coef_[0], index=FEATURES_V2).sort_values(key=abs, ascending=False)
    coefs.rename("std_coef").to_csv(OUT / "logit_coefficients.csv")
    print("== Logistic v2 coefficients (standardized; + = more likely to break out) ==")
    print(coefs.round(2).to_string(), "\n")

    for name, v in p.items():
        final_test[f"p_{name}"] = v
    final_test["p_blend"] = (final_test.p_logistic_v2 + final_test.p_gbm_v2) / 2
    final_test["p_blend_v1"] = (final_test.p_logistic_v1 + final_test.p_gbm_v1) / 2
    now = add_rates(raw[raw.SEASON_START == cur])[["PLAYER_ID", "GP", "MPG", "FPG"]]
    wl = final_test.merge(now, on="PLAYER_ID", how="left", suffixes=("", "_NOW"))
    wl["ON_PACE"] = ((wl.FPG_NOW - wl.FPG >= 5) & (wl.FPG_NOW >= 1.25 * wl.FPG))
    wl = wl.sort_values("p_blend", ascending=False)
    cols = ["PLAYER_NAME", "TEAM_ABBREVIATION", "AGE", "MPG", "FPG", "NET_OPEN_MPG",
            "CHANGED_TEAM", "p_age_baseline", "p_blend_v1", "p_blend", "GP_NOW", "MPG_NOW",
            "FPG_NOW", "ON_PACE"]
    wl[cols].to_csv(OUT / f"watchlist_{cur}-{str(cur + 1)[-2:]}.csv", index=False)
    print(f"== Watch list: most likely breakouts in {cur}-{str(cur + 1)[-2:]} "
          f"(features from {last_complete}-{str(cur)[-2:]}); NOW = this season so far ==")
    print(wl[cols].head(25).round(2).to_string(index=False))
    top = wl.head(args.k)
    print(f"\nTop {args.k}: {int(top.ON_PACE.sum())} currently on pace for a breakout "
          f"({int(top.GP_NOW.notna().sum())} have played this season). Early-season, not a test.")
    wl["v2_minus_v1"] = wl.p_blend - wl.p_blend_v1
    print("\n== Biggest moves from adding opportunity (v2 - v1 blend) ==")
    mv = wl.reindex(wl.v2_minus_v1.abs().sort_values(ascending=False).index).head(10)
    print(mv[["PLAYER_NAME", "TEAM_ABBREVIATION", "AGE", "NET_OPEN_MPG", "CHANGED_TEAM",
              "p_blend_v1", "p_blend", "FPG", "FPG_NOW"]].round(2).to_string(index=False))


if __name__ == "__main__":
    main()
