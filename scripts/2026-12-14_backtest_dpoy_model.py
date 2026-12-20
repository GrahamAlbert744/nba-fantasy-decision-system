"""Defensive Player of the Year model: season-level backtest against box-score baselines.

Purpose : Aim 3, fourth award model. Date: 2026-12-14.
Design  : candidates = half a season or more at 20+ minutes a game; from 2023-24 on, the
          65-game rule as well (award_models.dpoy_table). Features z-scored within season:
          blocks, steals and defensive rebounds per game, defensive-rebound share, on-court
          and team defensive rating, fouls, minutes, games share, points, team win %, plus a
          top-5-defence flag and last season's DPOY share/win.
          Split by SEASON: time-ordered 80/20 (last 6 voted seasons) and leave-one-season-out.
          Baselines: most blocks + steals on a top-10 defence (research plan); most blocks +
          steals overall.
          Models: logistic on "won"; ablations without team defence and without last
          season's DPOY votes.
Inputs  : data/processed/player_seasons.parquet; data/processed/award_votes.parquet
Outputs : data/outputs/dpoy/ summary.csv, per_season.csv, coefficients.csv, race_<season>.csv
Run     : .venv/Scripts/python scripts/2026-12-14_backtest_dpoy_model.py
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
    DPOY_FEATURES, dpoy_baseline, dpoy_table, season_ranks, sign_test_p, summarize_ranks)
from nba_fantasy.awards import link_to_nba  # noqa: E402

OUT = ROOT / "data" / "outputs" / "dpoy"
TEAM = ["Z_TEAM_DEF_RATING", "TEAM_DEF_TOP5", "Z_TEAM_WPCT"]
PREV = ["Z_PREV_DPOY_SHARE", "PREV_DPOY_WON"]
MODELS = {
    "logit": DPOY_FEATURES,
    "logit_no_team": [f for f in DPOY_FEATURES if f not in TEAM],
    "logit_no_prev": [f for f in DPOY_FEATURES if f not in PREV],
}
BASELINES = ["baseline_stocks_top10", "baseline_stocks"]
pd.set_option("display.width", 170)


def score(train: pd.DataFrame, test: pd.DataFrame) -> pd.DataFrame:
    test = test.copy()
    test["baseline_stocks_top10"] = dpoy_baseline(test)
    test["baseline_stocks"] = test["STOCKS_PG"]
    for name, f in MODELS.items():
        m = LogisticRegression(max_iter=5000).fit(train[f], train["won"].astype(int))
        test[name] = m.decision_function(test[f])
    return test


def evaluate(scored: pd.DataFrame, split: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows, per = [], []
    for name in [*BASELINES, *MODELS]:
        r = season_ranks(scored, name)
        rows.append({"split": split, "model": name, **summarize_ranks(r)})
        per.append(r.assign(model=name, split=split))
    return pd.DataFrame(rows), pd.concat(per)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--test-seasons", type=int, default=6)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    seasons = pd.read_parquet(ROOT / "data" / "processed" / "player_seasons.parquet")
    votes = pd.read_parquet(ROOT / "data" / "processed" / "award_votes.parquet")
    linked = link_to_nba(votes, seasons)
    dv = linked[linked.award == "DPOY"]
    print(f"DPOY vote rows {len(dv)}, linked {dv.PLAYER_ID.notna().sum()}")
    unlinked = dv[dv.PLAYER_ID.isna()]
    if len(unlinked):
        print("  unlinked:", ", ".join(f"{r.player} ({r.season_end}, share {r.award_share:.3f})"
                                       for r in unlinked.itertuples()))
    df = dpoy_table(seasons, linked)
    lab = df[df.won.notna()].copy()
    lab["won"] = lab.won.astype(bool)
    found = set(lab.loc[lab.won, "SEASON_START"])
    out_pool = dv[dv.won & ~dv.SEASON_START.isin(found)]
    print(f"Candidates: {len(df)} rows (~{len(df) / df.SEASON_START.nunique():.0f} a season); "
          f"voted seasons with the winner in the pool: {len(found)}")
    print("  winners outside the pool:",
          ", ".join(f"{r.player} ({r.season_end})" for r in out_pool.itertuples()) or "none")
    voted = sorted(found)
    lab = lab[lab.SEASON_START.isin(found)]

    tr_s, te_s = voted[:-args.test_seasons], voted[-args.test_seasons:]
    s1, p1 = evaluate(score(lab[lab.SEASON_START.isin(tr_s)], lab[lab.SEASON_START.isin(te_s)]),
                      "time_80_20")
    loso = pd.concat([score(lab[lab.SEASON_START != t], lab[lab.SEASON_START == t]) for t in voted])
    s2, p2 = evaluate(loso, "loso")
    summary = pd.concat([s1, s2])
    summary.to_csv(OUT / "summary.csv", index=False)
    pd.concat([p1, p2]).to_csv(OUT / "per_season.csv")
    print("\n== Winner's rank among all candidates (1 = model's top pick) ==")
    print(summary.round(3).to_string(index=False))

    winners = lab[lab.won].groupby("SEASON_START")["PLAYER_NAME"].agg(" / ".join)
    view = p1[p1.model.isin(["baseline_stocks", "logit"])].reset_index().pivot(
        index="SEASON_START", columns="model", values=["winner_rank", "predicted"])
    view[("actual", "winner")] = winners
    print("\n== Held-out seasons (time split) ==")
    print(view.to_string())

    paired = p2.reset_index().pivot_table(index="SEASON_START", columns="model", values="winner_rank")
    for a, b in [("logit", "baseline_stocks_top10"), ("logit", "baseline_stocks"),
                 ("logit", "logit_no_team"), ("logit", "logit_no_prev")]:
        bt, wr = int((paired[a] < paired[b]).sum()), int((paired[a] > paired[b]).sum())
        print(f"LOSO {a} vs {b}: better {bt}, worse {wr}, tied {len(paired) - bt - wr}; "
              f"sign test p = {sign_test_p(bt, wr):.3f}")
    top_pick = p2[p2.model == "logit"]["predicted"]
    miss = paired[paired.logit > 1][["logit", "baseline_stocks"]].join(winners)
    print("LOSO seasons where the logit's top pick missed:")
    print(miss.join(top_pick.rename("logit_pick")).to_string())

    full = LogisticRegression(max_iter=5000).fit(lab[DPOY_FEATURES], lab.won.astype(int))
    coef = pd.Series(full.coef_[0], index=DPOY_FEATURES).sort_values(key=abs, ascending=False)
    coef.to_csv(OUT / "coefficients.csv", header=["coef"])
    print("\n== Logit coefficients (all seasons; ratings: lower is better) ==")
    print(coef.round(2).to_string())

    cur = df[df.won.isna()]
    if len(cur):
        s = int(cur.SEASON_START.max())
        c = cur[cur.SEASON_START == s].copy()
        c["score"] = full.decision_function(c[DPOY_FEATURES])
        c["win_chance"] = np.exp(c.score) / np.exp(c.score).sum()
        cols = ["PLAYER_NAME", "TEAM_ABBREVIATION", "GP", "PPG", "RPG", "APG", "BLK_PG", "STL_PG",
                "DEF_RATING", "TEAM_DEF_RANK", "PREV_DPOY_SHARE", "win_chance"]
        top = c.sort_values("score", ascending=False)[cols].head(10)
        top.to_csv(OUT / f"race_{s}.csv", index=False)
        print(f"\n== {s}-{str(s + 1)[-2:]} race if the season ended today "
              f"({len(c)} candidates meet the scaled games rule) ==")
        print(top.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
