"""Phase 1 exploration: most-average player, breakout base rates, aging curve, transcript mentions.

Purpose : first look at the player-season table and the transcript pilot. Date: 2026-12-09.
Inputs  : data/processed/player_seasons.parquet (scripts/2026-12-09_pull_player_seasons.py)
          data/raw/youtube/*/*/*.json            (scripts/2026-12-09_pull_transcript_pilot.py)
Outputs : data/outputs/phase1/*.csv and a printed summary (git-ignored; derived numbers go
          into references/phase1_findings.md by hand)
Run     : .venv/Scripts/python scripts/2026-12-09_explore_phase1.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from nba_fantasy.analytics import (  # noqa: E402
    PROFILE_COLS, add_rates, aging_deltas, averageness, label_breakouts, next_season_pairs,
)
from nba_fantasy.text_sources import build_name_index, tag_mentions  # noqa: E402

OUT = ROOT / "data" / "outputs" / "phase1"
pd.set_option("display.width", 160)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    df = add_rates(pd.read_parquet(ROOT / "data" / "processed" / "player_seasons.parquet"))
    cur = df["SEASON_START"].max()
    print(f"Table: {len(df)} player-seasons, {df.PLAYER_ID.nunique()} players, "
          f"{df.SEASON.min()} to {df.SEASON.max()}\n")

    # 1. Most average player
    avg = averageness(df)
    for start in (cur - 1, cur):
        s = avg[avg.SEASON_START == start].sort_values("AVG_DIST")
        s.to_csv(OUT / f"most_average_{s.SEASON.iloc[0]}.csv", index=False)
        print(f"== Most average qualified players, {s.SEASON.iloc[0]} (n={len(s)}) ==")
        print(s[["PLAYER_NAME", "TEAM_ABBREVIATION", "AGE", "MPG", "AVG_DIST"] + PROFILE_COLS[:3]]
              .head(8).round(2).to_string(index=False))
        print("   least average:", ", ".join(s.tail(3).PLAYER_NAME), "\n")

    # 2. Breakouts v1 (exclude pairs ending in the in-progress season)
    pairs = next_season_pairs(df)
    b = label_breakouts(pairs[pairs.SEASON_START < cur - 0])
    b = b[b.SEASON_START <= cur - 2]  # t+1 must be a completed season
    b.to_csv(OUT / "breakout_pairs_v1.csv", index=False)
    print(f"== Breakout v1: {b.BREAKOUT.sum()} of {len(b)} eligible pairs = {b.BREAKOUT.mean():.1%} ==")
    by_age = (b.groupby(pd.cut(b.AGE, [18, 21, 23, 25, 27, 30, 40]), observed=True)["BREAKOUT"]
              .agg(["size", "mean"]).rename(columns={"size": "n", "mean": "rate"}))
    by_age.to_csv(OUT / "breakout_rate_by_age.csv")
    print(by_age.assign(rate=lambda x: (x.rate * 100).round(1)).to_string(), "\n")
    last = b[(b.SEASON_START == cur - 2) & b.BREAKOUT].sort_values("FPG_DELTA", ascending=False)
    print(f"Breakouts into {cur - 1}-{str(cur)[-2:]}:")
    print(last[["PLAYER_NAME", "AGE", "FPG", "FPG_NEXT", "MPG", "MPG_NEXT", "USG_PCT", "USG_PCT_NEXT"]]
          .head(12).round(3).to_string(index=False), "\n")
    # Simple signal check: do breakouts come with minutes/usage jumps (same season, so descriptive)?
    b["MPG_DELTA"] = b.MPG_NEXT - b.MPG
    print("Mean MPG change, breakout vs not:",
          b.groupby("BREAKOUT")["MPG_DELTA"].mean().round(1).to_dict(), "\n")

    # 3. Aging curve (delta method, fantasy points per game)
    ag = aging_deltas(pairs[pairs.SEASON_START <= cur - 2])
    ag = ag[ag.n >= 30]
    ag.to_csv(OUT / "aging_deltas_fpg.csv", index=False)
    print("== Aging: mean FPG change from age a to a+1 (n>=30) ==")
    print(ag.round(2).to_string(index=False), "\n")

    # 4. Transcript pilot: player mentions
    recent = df[df.SEASON_START >= cur - 1]
    roster = recent.sort_values("SEASON_START").drop_duplicates("PLAYER_ID", keep="last")
    index = build_name_index(list(zip(roster.PLAYER_ID, roster.PLAYER_NAME)))
    rows = []
    for f in sorted((ROOT / "data" / "raw" / "youtube").glob("*/*/*.json")):
        v = json.loads(f.read_text(encoding="utf-8"))
        if v["status"] != "ok":
            continue
        text = " ".join(s["text"] for s in v["snippets"])
        for pid, n in tag_mentions(text, index).items():
            rows.append({"channel": v["channel"], "video_id": v["video_id"], "title": v["title"],
                         "PLAYER_ID": pid, "mentions": n})
    m = pd.DataFrame(rows)
    m.to_csv(OUT / "transcript_mentions_pilot.csv", index=False)
    tot = (m.groupby("PLAYER_ID").agg(mentions=("mentions", "sum"), videos=("video_id", "nunique"),
                                      channels=("channel", "nunique"))
           .join(roster.set_index("PLAYER_ID")[["PLAYER_NAME", "AGE", "FPG", "SEASON"]])
           .sort_values("mentions", ascending=False))
    tot.to_csv(OUT / "transcript_mentions_by_player.csv")
    print(f"== Transcript pilot: {m.video_id.nunique()} videos, {len(tot)} players mentioned, "
          f"{m.mentions.sum()} mentions ==")
    print(tot.head(15).round(1).to_string())


if __name__ == "__main__":
    main()
