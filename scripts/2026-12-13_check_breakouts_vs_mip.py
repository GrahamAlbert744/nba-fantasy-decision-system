"""External check of the breakout definitions: do they flag Most Improved Player winners?

Purpose : the workshop's open item. MIP voters judge "improvement" independently of our
          formulas, so a good breakout label should flag most MIP winners and top vote-getters.
          Date: 2026-12-13.
Inputs  : data/processed/award_votes.parquet (2026-12-13_pull_bbref_awards.py);
          data/processed/player_seasons.parquet; references/breakout_definitions.yml
Outputs : data/outputs/breakout_defs/mip_check.csv (per definition), mip_winners.csv
          (each winner and which definitions flag him); printed summary
Run     : .venv/Scripts/python scripts/2026-12-13_check_breakouts_vs_mip.py
Notes   : the MIP for the season starting S is the jump from S-1 to S, i.e. the label row
          with SEASON_START = S-1. Winners outside the workshop sample (under 500 minutes
          the year before, or careers begun before 1996-97) are counted as "not eligible".
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from nba_fantasy.analytics import add_rates  # noqa: E402
from nba_fantasy.awards import link_to_nba  # noqa: E402
from nba_fantasy.breakout_labels import label_all, load_definitions, tracked_definitions  # noqa: E402

OUT = ROOT / "data" / "outputs" / "breakout_defs"


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--top", type=int, default=3, help="vote-getters per season counted as 'top'")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    cfg = load_definitions()
    names = list(cfg["definitions"])
    tracked = tracked_definitions(cfg)

    seasons = pd.read_parquet(ROOT / "data" / "processed" / "player_seasons.parquet")
    votes = pd.read_parquet(ROOT / "data" / "processed" / "award_votes.parquet")
    mip = link_to_nba(votes[votes["award"] == "MIP"], seasons)
    unmatched = mip[mip["PLAYER_ID"].isna()]
    print(f"MIP vote rows: {len(mip)}; linked to NBA.com ids: {mip.PLAYER_ID.notna().sum()}")
    if len(unmatched):
        print("  unlinked:", ", ".join(f"{r.player} ({r.season_end})" for r in unmatched.itertuples()))

    lab = label_all(add_rates(seasons), cfg)
    lab = lab[["PLAYER_ID", "SEASON_START", *[f"BO_{n}" for n in names]]].copy()
    lab["SEASON_START"] += 1  # key by the season the improvement shows up in
    mip["vote_rank"] = mip.groupby("season_end")["points_won"].rank(ascending=False, method="min")
    m = mip.merge(lab, on=["PLAYER_ID", "SEASON_START"], how="left", indicator=True)
    m["eligible"] = m["_merge"].eq("both")

    base = label_all(add_rates(seasons), cfg)
    rows = []
    for n in names:
        col = f"BO_{n}"
        win = m[m["won"]]
        top = m[m["vote_rank"] <= args.top]
        rows.append({
            "definition": n, "tracked": n in tracked,
            "winners_flagged": int(win[col].fillna(False).astype(bool).sum()),
            "winners_eligible": int(win["eligible"].sum()), "winners_total": len(win),
            "winner_hit_rate": win.loc[win.eligible, col].astype(bool).mean(),
            f"top{args.top}_hit_rate": top.loc[top.eligible, col].astype(bool).mean(),
            "all_votegetters_hit_rate": m.loc[m.eligible, col].astype(bool).mean(),
            "base_rate_all_players": base[col].mean(),
        })
    res = pd.DataFrame(rows)
    res["lift_winners"] = res["winner_hit_rate"] / res["base_rate_all_players"]
    res.to_csv(OUT / "mip_check.csv", index=False)
    print("\n== How often each definition flags MIP winners and vote-getters ==")
    print(res.round(3).to_string(index=False))

    w = m[m["won"]].sort_values("season_end")
    cols = ["season_end", "player", "award_share", "eligible", *[f"BO_{n}" for n in names]]
    w[cols].to_csv(OUT / "mip_winners.csv", index=False)
    print("\n== MIP winners and the definitions that flag them ==")
    print(w[cols].to_string(index=False))
    miss = w[w.eligible & ~w[[f"BO_{t}" for t in tracked]].fillna(False).astype(bool).any(axis=1)]
    print(f"\nEligible winners flagged by neither tracked label ({len(miss)}):",
          ", ".join(f"{r.player} ({r.season_end})" for r in miss.itertuples()) or "none")


if __name__ == "__main__":
    main()
