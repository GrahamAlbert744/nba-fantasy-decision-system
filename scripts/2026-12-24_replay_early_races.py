"""Replay past award races as they stood at the 25- and 41-game marks, and set honest odds.

Purpose : how often does the early leader win, and what odds should the dashboard show?
          Method and decision rules: references/early_races.md. Date: 2026-12-24.
Inputs  : data/processed/{player_seasons,player_checkpoints,award_votes}.parquet,
          references/breakout_definitions.yml, data/outputs/<award>/race_2026.csv
Outputs : data/outputs/early/summary.csv, per_season.csv, decision.csv, race_odds_2026.csv;
          comparisons added to references/variant_register.csv
Run     : .venv/Scripts/python scripts/2026-12-24_replay_early_races.py   (about a minute)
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
    DPOY_FEATURES, MVP_FEATURES, ROY_FEATURES, dpoy_baseline, dpoy_table, mip_features,
    mip_table, mvp_table, ppg_baseline, rookie_table)
from nba_fantasy.awards import link_to_nba  # noqa: E402
from nba_fantasy.breakout_labels import load_definitions  # noqa: E402
from nba_fantasy.early_races import (  # noqa: E402
    MARKS, SCHEDULED, as_of, fit_temperature, in_pool_rate, race_results, softmax, summarize)
from nba_fantasy.holdout import compare, load_protocol, register, seasons_in  # noqa: E402

OUT = ROOT / "data" / "outputs" / "early"
AWARDS = ("MVP", "ROY", "MIP", "DPOY")
CFG = load_definitions()
FEATURES = {"MVP": MVP_FEATURES, "ROY": ROY_FEATURES, "MIP": mip_features(CFG),
            "DPOY": DPOY_FEATURES}
pd.set_option("display.width", 190)
pd.set_option("display.max_columns", 30)


def table(award: str, seasons: pd.DataFrame, linked: pd.DataFrame) -> pd.DataFrame:
    if award == "MVP":
        return mvp_table(seasons, linked)
    if award == "DPOY":
        return dpoy_table(seasons, linked)
    votes = linked[linked.award == award]
    return rookie_table(seasons, votes) if award == "ROY" else mip_table(seasons, votes, CFG)


def rule(award: str, d: pd.DataFrame, season: int, mark: int) -> pd.Series:
    if award == "MVP":
        return d["PIE"].fillna(0)
    if award == "ROY":
        return ppg_baseline(d, min_gp=50 / 82 * mark * SCHEDULED.get(season, 82) / 82)
    return d["D_PPG"] if award == "MIP" else dpoy_baseline(d)


def fit(d: pd.DataFrame, feats: list[str]) -> LogisticRegression:
    return LogisticRegression(max_iter=5000).fit(d[feats], d["won"].astype(bool).astype(int))


def replay(award: str, mark: int, final: pd.DataFrame, early: pd.DataFrame) -> pd.DataFrame:
    """Leave-one-season-out scores on early stats. final / early: labelled candidate tables."""
    f, parts = FEATURES[award], []
    for s, d in early.groupby("SEASON_START"):
        d = d.copy()
        d["rule"] = rule(award, d, int(s), mark)
        d["model"] = fit(final[final.SEASON_START != s], f).decision_function(d[f])
        d["refit"] = fit(early[early.SEASON_START != s], f).decision_function(d[f])
        parts.append(d[["SEASON_START", "PLAYER_NAME", "won", "rule", "model", "refit"]])
    return pd.concat(parts)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    proc = ROOT / "data" / "processed"
    seasons = pd.read_parquet(proc / "player_seasons.parquet")
    snaps = pd.read_parquet(proc / "player_checkpoints.parquet")
    linked = link_to_nba(pd.read_parquet(proc / "award_votes.parquet"), seasons)
    cfg = load_protocol()
    snaps = snaps[snaps.SEASON_START.isin(seasons_in(snaps.SEASON_START, "dev", cfg))]
    past = seasons[seasons.SEASON_START <= cfg["locked_first"] - 1]

    # Season tables as they stood at each mark, built once and shared by the four awards
    views = {(m, s): as_of(seasons, snaps[snaps.MARK == m], s)
             for m in MARKS for s in sorted(snaps.SEASON_START.unique())}
    summary, per, regs, early_tables, replays = [], [], [], {}, {}
    for award in AWARDS:
        final = table(award, past, linked).dropna(subset=["won"])
        winners = linked[(linked.award == award) & linked.won].groupby("SEASON_START").player.first()
        for mark in MARKS:
            early = pd.concat([t[t.SEASON_START == s] for (m, s), v in views.items() if m == mark
                               for t in [table(award, v, linked)]]).dropna(subset=["won"])
            early["won"] = early["won"].astype(bool)
            early_tables[award, mark] = early
            scored = replays[award, mark] = replay(award, mark, final, early)
            ranks = {}
            for name in ("rule", "model", "refit"):
                r = race_results(scored, name)
                ranks[name] = r.winner_rank
                row = {"award": award, "mark": mark, "scorer": name, **summarize(r)}
                if name == "rule":  # the rule gives a ranking, not odds
                    row = {k: v for k, v in row.items() if k not in
                           ("raw_odds", "tested_odds", "brier_raw", "brier_tested", "log_loss")}
                summary.append(row)
                per.append(r.assign(award=award, mark=mark, scorer=name, winner=winners))
            regs.append(compare(pd.DataFrame(ranks), [("model", "rule"), ("refit", "model")],
                                f"{award} at {mark} games", "dev", "winner rank"))
    summary, per = pd.DataFrame(summary), pd.concat(per)
    summary.to_csv(OUT / "summary.csv", index=False)
    per.to_csv(OUT / "per_season.csv")
    print("== Early leaders, leave-one-season-out ==")
    print(summary.round(3).to_string(index=False))
    reg = register(pd.concat(regs), ROOT / cfg["register"])
    print("\n== Registered comparisons ==")
    print(reg[reg.question.str.contains(" games")][
        ["question", "variant", "compared_with", "better", "worse", "tied", "p_two_sided",
         "p_holm"]].round(3).to_string(index=False))

    # Decision rules from the method doc
    m = per[per.scorer == "model"]
    hit = m.leader_won.astype(float)
    print(f"\nPooled Brier, leader's odds: raw {((m.raw_odds - hit) ** 2).mean():.3f}, "
          f"tested {((m.tested_odds - hit) ** 2).mean():.3f}")
    print("\n== Did leaders win as often as the odds said? (model, both marks, four awards) ==")
    for col, cuts in (("raw_odds", [0, .5, .7, .9, 1]), ("tested_odds", [0, .25, .4, .55, 1])):
        g = m.groupby(pd.cut(m[col], cuts), observed=True)
        print(g.agg(races=("leader_won", "size"), said=(col, "mean"), won=("leader_won", "mean"))
              .round(2).to_string(), "\n")
    ll = summary.pivot(index=["award", "mark"], columns="scorer", values="log_loss")
    use = {a: "refit" if (ll.loc[a].refit < ll.loc[a].model).all() else "model" for a in AWARDS}
    print("Scorer chosen per award:", use)

    # This season: stats so far are at about the 25-game mark
    cur = int(seasons.SEASON_START.max())
    rows, choice = [], []
    for award in AWARDS:
        early, f = early_tables[award, 25], FEATURES[award]
        t = table(award, seasons, linked)
        now = t[(t.SEASON_START == cur)].copy()
        # temperature and in-pool rate come from the out-of-fold scores of every dev season
        for name, train in (("model", t.dropna(subset=["won"])), ("refit", early)):
            races = [(g[name].to_numpy(float), g.won.to_numpy(bool))
                     for _, g in replays[award, 25].groupby("SEASON_START")]
            temp, rate = fit_temperature(races), in_pool_rate(races)
            x = fit(train, f).decision_function(now[f])
            now[f"raw_{name}"], now[f"tested_{name}"] = softmax(x), softmax(x, temp) * rate
            choice.append({"award": award, "scorer": name, "used": name == use[award],
                           "temperature": temp, "in_pool_rate": rate})
        now["award"], now["tested_odds"] = award, now[f"tested_{use[award]}"]
        rows.append(now.sort_values("tested_odds", ascending=False)
                    [["award", "PLAYER_NAME", "tested_odds", "tested_model", "tested_refit",
                      "raw_model", "raw_refit"]])
    odds = pd.concat(rows)
    odds.to_csv(OUT / f"race_odds_{cur}.csv", index=False)
    pd.DataFrame(choice).to_csv(OUT / "decision.csv", index=False)
    print(pd.DataFrame(choice).round(2).to_string(index=False))
    games = seasons[seasons.SEASON_START == cur].GP.max()
    print(f"\n== {cur}-{str(cur + 1)[-2:]} races (most games played: {games}) ==")
    print(odds.groupby("award", sort=False).head(5).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
