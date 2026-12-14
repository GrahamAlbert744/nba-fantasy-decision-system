"""MVP model: season-level backtest against "best player on a top-3 team" baselines.

Purpose : Aim 3, third award model. Date: 2026-12-13.
Design  : candidates = half a season or more at 25+ minutes a game; from 2023-24 on, the
          65-game rule as well (award_models.mvp_table). Features z-scored within season:
          per-game box score, minutes, games share, PIE, true shooting, usage, on-court net
          rating, plus-minus per game, team win %, top-3 team, last season's MVP share/win.
          Split by SEASON: time-ordered 80/20 (last 6 voted seasons) and leave-one-season-out.
          Baselines: best PIE on a top-3 team (research plan); best PIE overall.
          Models: logistic on "won"; ablations without team success and without last
          season's MVP votes; ridge on vote share (MVP votes are spread over ~12 players).
Inputs  : data/processed/player_seasons.parquet; data/processed/award_votes.parquet
Outputs : data/outputs/mvp/ summary.csv, per_season.csv, coefficients.csv, race_<season>.csv
Run     : .venv/Scripts/python scripts/2026-12-13_backtest_mvp_model.py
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
    MVP_FEATURES, mvp_baseline, mvp_table, season_ranks, sign_test_p, summarize_ranks)
from nba_fantasy.awards import link_to_nba  # noqa: E402

OUT = ROOT / "data" / "outputs" / "mvp"
TEAM = ["Z_TEAM_WPCT", "TEAM_TOP3", "Z_NET_RATING", "Z_PM_PG"]
PREV = ["Z_PREV_MVP_SHARE", "PREV_MVP_WON"]
MODELS = {
    "logit": ("logit", MVP_FEATURES),
    "logit_no_team": ("logit", [f for f in MVP_FEATURES if f not in TEAM]),
    "logit_no_prev": ("logit", [f for f in MVP_FEATURES if f not in PREV]),
    "ridge_share": ("ridge", MVP_FEATURES),
}
pd.set_option("display.width", 170)


def score(train: pd.DataFrame, test: pd.DataFrame) -> pd.DataFrame:
    test = test.copy()
    test["baseline_top3_pie"] = mvp_baseline(test)
    test["baseline_pie"] = test["PIE"]
    for name, (kind, f) in MODELS.items():
        if kind == "logit":
            m = LogisticRegression(max_iter=5000).fit(train[f], train["won"].astype(int))
            test[name] = m.decision_function(test[f])
        else:
            test[name] = Ridge(alpha=1.0).fit(train[f], train["award_share"]).predict(test[f])
    return test


def evaluate(scored: pd.DataFrame, split: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows, per = [], []
    for name in ["baseline_top3_pie", "baseline_pie", *MODELS]:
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
    mv = linked[linked.award == "MVP"]
    print(f"MVP vote rows {len(mv)}, linked {mv.PLAYER_ID.notna().sum()}")
    df = mvp_table(seasons, linked)
    lab = df[df.won.notna()].copy()
    lab["won"] = lab.won.astype(bool)
    found = set(lab.loc[lab.won, "SEASON_START"])
    winners_all = mv[mv.won]
    out_pool = winners_all[~winners_all.SEASON_START.isin(found)]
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
    view = p1[p1.model.isin(["baseline_top3_pie", "logit"])].reset_index().pivot(
        index="SEASON_START", columns="model", values=["winner_rank", "predicted"])
    view[("actual", "winner")] = winners
    print("\n== Held-out seasons (time split) ==")
    print(view.to_string())

    paired = p2.reset_index().pivot_table(index="SEASON_START", columns="model", values="winner_rank")
    for a, b in [("logit", "baseline_top3_pie"), ("logit", "baseline_pie"),
                 ("logit", "logit_no_team"), ("logit", "logit_no_prev")]:
        bt, wr = int((paired[a] < paired[b]).sum()), int((paired[a] > paired[b]).sum())
        print(f"LOSO {a} vs {b}: better {bt}, worse {wr}, tied {len(paired) - bt - wr}; "
              f"sign test p = {sign_test_p(bt, wr):.3f}")
    miss = paired[paired.logit > 1][["logit", "baseline_top3_pie"]].join(winners)
    top_pick = p2[(p2.model == "logit")]["predicted"]
    print("LOSO seasons where the logit's top pick missed:")
    print(miss.join(top_pick.rename("logit_pick")).to_string())

    full = LogisticRegression(max_iter=5000).fit(lab[MVP_FEATURES], lab.won.astype(int))
    coef = pd.Series(full.coef_[0], index=MVP_FEATURES).sort_values(key=abs, ascending=False)
    coef.to_csv(OUT / "coefficients.csv", header=["coef"])
    print("\n== Logit coefficients (all seasons) ==")
    print(coef.round(2).to_string())

    cur = df[df.won.isna()]
    if len(cur):
        s = int(cur.SEASON_START.max())
        c = cur[cur.SEASON_START == s].copy()
        c["score"] = full.decision_function(c[MVP_FEATURES])
        c["win_chance"] = np.exp(c.score) / np.exp(c.score).sum()
        cols = ["PLAYER_NAME", "TEAM_ABBREVIATION", "GP", "PPG", "RPG", "APG", "PIE",
                "TEAM_WPCT", "PREV_MVP_SHARE", "win_chance"]
        top = c.sort_values("score", ascending=False)[cols].head(10)
        top.to_csv(OUT / f"race_{s}.csv", index=False)
        print(f"\n== {s}-{str(s + 1)[-2:]} race if the season ended today "
              f"({len(c)} candidates meet the scaled games rule) ==")
        print(top.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
