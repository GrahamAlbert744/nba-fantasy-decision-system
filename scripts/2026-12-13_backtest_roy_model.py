"""Rookie of the Year model: season-level backtest against a points-per-game baseline.

Purpose : Aim 3, first award model. Date: 2026-12-13.
Design  : candidates are every rookie (first season in the data, 1997-98 onward). Features are
          end-of-season stats z-scored within each rookie class (award_models.ROY_FEATURES).
          Split by SEASON, never by row:
            (1) time-ordered 80/20: train on the first 23 seasons, test on the last 6;
            (2) leave-one-season-out (LOSO) over all 29 voted seasons.
          Baseline: highest points per game among rookies with 50+ games.
          Models: logistic regression on "won", ridge regression on vote share.
          Ablation: logistic without team win % (W_PCT), to see how much winning matters.
Inputs  : data/processed/player_seasons.parquet; data/processed/award_votes.parquet
Outputs : data/outputs/roy/ summary.csv, per_season.csv, coefficients.csv,
          race_<season>.csv (current season, "if it ended today"); printed summary
Run     : .venv/Scripts/python scripts/2026-12-13_backtest_roy_model.py
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression, Ridge

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from nba_fantasy.award_models import (  # noqa: E402
    ROY_FEATURES, ppg_baseline, rookie_table, season_ranks, summarize_ranks)
from nba_fantasy.awards import link_to_nba  # noqa: E402

OUT = ROOT / "data" / "outputs" / "roy"
pd.set_option("display.width", 160)


def fit_score(train: pd.DataFrame, test: pd.DataFrame, kind: str, feats: list[str]) -> np.ndarray:
    if kind == "logit":
        m = LogisticRegression(max_iter=5000).fit(train[feats], train["won"].astype(int))
        return m.decision_function(test[feats])
    m = Ridge(alpha=1.0).fit(train[feats], train["award_share"])
    return m.predict(test[feats])


MODELS = {
    "logit": ("logit", ROY_FEATURES),
    "ridge_share": ("ridge", ROY_FEATURES),
    "logit_no_winpct": ("logit", [f for f in ROY_FEATURES if f != "Z_W_PCT"]),
}


def score_split(df: pd.DataFrame, train_seasons, test_seasons) -> pd.DataFrame:
    tr = df[df.SEASON_START.isin(train_seasons)]
    te = df[df.SEASON_START.isin(test_seasons)].copy()
    te["baseline"] = ppg_baseline(te)
    for name, (kind, feats) in MODELS.items():
        te[name] = fit_score(tr, te, kind, feats)
    return te


def evaluate(scored: pd.DataFrame, label: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows, per = [], []
    for name in ["baseline", *MODELS]:
        r = season_ranks(scored, name)
        rows.append({"split": label, "model": name, **summarize_ranks(r)})
        per.append(r.assign(model=name, split=label))
    return pd.DataFrame(rows), pd.concat(per)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--test-seasons", type=int, default=6, help="last N voted seasons held out")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    seasons = pd.read_parquet(ROOT / "data" / "processed" / "player_seasons.parquet")
    votes = pd.read_parquet(ROOT / "data" / "processed" / "award_votes.parquet")
    roy = link_to_nba(votes[votes.award == "ROY"], seasons)
    print(f"ROY vote rows {len(roy)}, linked {roy.PLAYER_ID.notna().sum()}; unlinked:",
          ", ".join(f"{r.player} ({r.season_end})" for r in roy[roy.PLAYER_ID.isna()].itertuples()) or "none")
    df = rookie_table(seasons, roy)
    voted = sorted(df.loc[df.won.notna(), "SEASON_START"].unique())
    print(f"Rookie seasons: {len(df)}; voted seasons: {len(voted)} "
          f"({voted[0]}-{str(voted[0] + 1)[-2:]} to {voted[-1]}-{str(voted[-1] + 1)[-2:]})")
    lab = df[df.won.notna()].copy()
    lab["won"] = lab["won"].astype(bool)
    missing_winner = set(voted) - set(lab.loc[lab.won, "SEASON_START"])
    if missing_winner:
        print("  WARNING: seasons whose winner is not in the rookie table:", sorted(missing_winner))

    train_s, test_s = voted[:-args.test_seasons], voted[-args.test_seasons:]
    s1, p1 = evaluate(score_split(lab, train_s, test_s), "time_80_20")
    loso = pd.concat([score_split(lab, [s for s in voted if s != t], [t]) for t in voted])
    s2, p2 = evaluate(loso, "loso")
    summary = pd.concat([s1, s2])
    summary.to_csv(OUT / "summary.csv", index=False)
    print("\n== Winner's rank among all rookies (1 = model's top pick) ==")
    print(summary.round(3).to_string(index=False))

    pd.concat([p1, p2]).to_csv(OUT / "per_season.csv")
    view = p1[p1.model.isin(["baseline", "logit"])].reset_index().pivot(
        index="SEASON_START", columns="model", values=["winner_rank", "predicted"])
    winners = lab[lab.won].groupby("SEASON_START")["PLAYER_NAME"].agg(" / ".join)
    view[("actual", "winner")] = winners
    print("\n== Held-out seasons (time split) ==")
    print(view.to_string())

    paired = p2.reset_index().pivot_table(index="SEASON_START", columns="model", values="winner_rank")
    better = (paired["logit"] < paired["baseline"]).sum()
    worse = (paired["logit"] > paired["baseline"]).sum()
    print(f"\nLOSO, logit vs baseline: better in {better}, worse in {worse}, "
          f"tied in {len(paired) - better - worse} seasons")
    misses = paired[paired["logit"] > 1].join(winners.rename("winner"))
    print("LOSO seasons the logit's top pick missed:\n", misses[["logit", "baseline", "winner"]].to_string())

    full = LogisticRegression(max_iter=5000).fit(lab[ROY_FEATURES], lab["won"].astype(int))
    coef = pd.Series(full.coef_[0], index=ROY_FEATURES).sort_values(key=abs, ascending=False)
    coef.to_csv(OUT / "coefficients.csv", header=["coef"])
    print("\n== Logit coefficients (all voted seasons; z-scored within class) ==")
    print(coef.round(2).to_string())

    cur = df[df.won.isna()]
    if len(cur):
        s = int(cur.SEASON_START.max())
        c = cur[cur.SEASON_START == s].copy()
        c["score"] = full.decision_function(c[ROY_FEATURES])
        c["win_chance"] = np.exp(c.score) / np.exp(c.score).sum()  # softmax within the class
        cols = ["PLAYER_NAME", "GP", "PPG", "RPG", "APG", "MPG", "PIE", "W_PCT", "win_chance"]
        top = c.sort_values("score", ascending=False)[cols].head(10)
        top.to_csv(OUT / f"race_{s}.csv", index=False)
        print(f"\n== {s}-{str(s + 1)[-2:]} race if the season ended today (games so far: "
              f"{int(c.GP.max())}) ==")
        print(top.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
