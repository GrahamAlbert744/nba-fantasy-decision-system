"""Most Improved Player model: season-level backtest against a points-jump baseline.

Purpose : Aim 3, second award model; also tests whether the tracked breakout labels (New
          career high, Skill) add information about what voters call "improved".
          Date: 2026-12-13.
Design  : candidates = players with a prior season (200+ minutes) who played at least half
          the award season (award_models.mip_table). Features: changes from the prior season
          z-scored within the award season, plus the tracked labels as 0/1.
          Split by SEASON, never by row: time-ordered 80/20 (last 6 voted seasons held out)
          and leave-one-season-out (LOSO).
          Baseline: the biggest rise in points per game.
          Models: logistic on "won"; the same without the breakout labels (ablation);
          the labels plus the baseline jump only (is the label enough?).
Inputs  : data/processed/player_seasons.parquet; data/processed/award_votes.parquet;
          references/breakout_definitions.yml
Outputs : data/outputs/mip/{dev,final}/{summary,per_season}.csv; one level up: coefficients.csv, race_<season>.csv
Run     : .venv/Scripts/python scripts/2026-12-13_backtest_mip_model.py [--final-look REASON]
Update  : 2026-12-23. Compares models on development seasons only (to 2019-20);
          rules in references/holdout_protocol.md. Coefficients and the race still
          come from a fit on every voted season.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from nba_fantasy.award_models import (  # noqa: E402
    mip_features, mip_table, season_ranks, summarize_ranks)
from nba_fantasy.awards import link_to_nba  # noqa: E402
from nba_fantasy.breakout_labels import load_definitions, tracked_definitions  # noqa: E402
from nba_fantasy.holdout import backtest, report  # noqa: E402

OUT = ROOT / "data" / "outputs" / "mip"
pd.set_option("display.width", 170)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--test-seasons", type=int, default=6)
    ap.add_argument("--final-look", metavar="REASON",
                    help="use the one look at the locked seasons (holdout_protocol.md)")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    cfg = load_definitions()
    labels = [f"BO_{t}" for t in tracked_definitions(cfg)]
    feats = mip_features(cfg)
    models = {
        "logit": feats,
        "logit_no_labels": [f for f in feats if f not in labels],
        "labels_plus_ppg_jump": [*labels, "Z_D_PPG"],
    }

    seasons = pd.read_parquet(ROOT / "data" / "processed" / "player_seasons.parquet")
    votes = pd.read_parquet(ROOT / "data" / "processed" / "award_votes.parquet")
    mip = link_to_nba(votes[votes.award == "MIP"], seasons)
    df = mip_table(seasons, mip, cfg)
    lab = df[df.won.notna()].copy()
    lab["won"] = lab.won.astype(bool)
    voted = sorted(lab.SEASON_START.unique())
    found = set(lab.loc[lab.won, "SEASON_START"])
    print(f"Candidates: {len(df)} rows; voted seasons {len(voted)}; "
          f"seasons whose winner is a candidate: {len(found)}")
    winners_all = mip[mip.won].assign(SEASON_START=lambda x: x.season_end - 1)
    out_of_pool = winners_all[~winners_all.SEASON_START.isin(found)]
    print("  winners outside the candidate pool:",
          ", ".join(f"{r.player} ({r.season_end})" for r in out_of_pool.itertuples()) or "none")
    lab = lab[lab.SEASON_START.isin(found)]  # rank only seasons where the winner is in the pool
    voted = sorted(found)

    def score(train, test):
        test = test.copy()
        test["baseline"] = test["D_PPG"]
        for name, f in models.items():
            m = LogisticRegression(max_iter=5000).fit(train[f], train["won"].astype(int))
            test[name] = m.decision_function(test[f])
        return test

    def evaluate(scored, split):
        rows, per = [], []
        for name in ["baseline", *models]:
            r = season_ranks(scored, name)
            rows.append({"split": split, "model": name, **summarize_ranks(r)})
            per.append(r.assign(model=name, split=split))
        return pd.DataFrame(rows), pd.concat(per)

    summary, p1, p2, scope = backtest(
        lab, score, evaluate, "MIP", OUT, final_look=args.final_look,
        test_seasons=args.test_seasons)
    print("\n== Winner's rank among all candidates (1 = model's top pick) ==")
    print(summary.round(3).to_string(index=False))

    winners = lab[lab.won].groupby("SEASON_START")["PLAYER_NAME"].agg(" / ".join)
    view = p1[p1.model.isin(["baseline", "logit"])].reset_index().pivot(
        index="SEASON_START", columns="model", values=["winner_rank", "predicted"])
    view[("actual", "winner")] = winners
    print("\n== Test seasons (time split) ==")
    print(view.to_string())

    paired = report(p2, [("logit", "baseline"), ("labels_plus_ppg_jump", "baseline"),
                          ("logit_no_labels", "logit")], "MIP", scope)
    print("Seasons the logit's top pick missed:")
    print(paired[paired.logit > 1][["logit", "baseline"]].join(winners).to_string())

    full = LogisticRegression(max_iter=5000).fit(lab[feats], lab.won.astype(int))
    coef = pd.Series(full.coef_[0], index=feats).sort_values(key=abs, ascending=False)
    coef.to_csv(OUT / "coefficients.csv", header=["coef"])
    print("\n== Logit coefficients (all seasons; z-scored changes, labels 0/1) ==")
    print(coef.round(2).to_string())

    cur = df[df.won.isna()]
    if len(cur):
        s = int(cur.SEASON_START.max())
        c = cur[cur.SEASON_START == s].copy()
        c["score"] = full.decision_function(c[feats])
        c["win_chance"] = np.exp(c.score) / np.exp(c.score).sum()
        cols = ["PLAYER_NAME", "AGE_N", "GP_N", "PPG", "PPG_N", "MPG", "MPG_N", "FPG", "FPG_N",
                *labels, "win_chance"]
        top = c.sort_values("score", ascending=False)[cols].head(12)
        top.to_csv(OUT / f"race_{s}.csv", index=False)
        print(f"\n== {s}-{str(s + 1)[-2:]} race if the season ended today ==")
        print(top.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
