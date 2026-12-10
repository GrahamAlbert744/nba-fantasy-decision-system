# Phase 1 findings (exploration, 2026-12-09)

Derived summaries only. The raw data stays in git-ignored `data/`. Reproduce with:

```powershell
.venv\Scripts\python scripts\2026-12-09_pull_player_seasons.py --start 1996
.venv\Scripts\python scripts\2026-12-09_pull_transcript_pilot.py --per-channel 4 --max-total 10
.venv\Scripts\python scripts\2026-12-09_explore_phase1.py
```

## Data built

- **Player-season table:** 15,061 player-seasons, 2,922 players, 1996-97 to 2026-27
  (the current season is about 20 games in). Source: NBA.com via `nba_api`, base + advanced.
  62 calls, cached.
- **Transcript pilot:** 10 videos (HQE 2, SROS 4, 6Man 4), all fetched, about 41,000 words.
  Most of HQE's latest uploads are Shorts, which the pilot skips.

## 1. Most average player

Method: for qualified players (minutes ≥ 40 % of the season's 90th-percentile minutes),
z-score 10 profile stats (per-36 PTS/REB/AST/STL/BLK/TOV, 3PA rate, FTA rate, TS%, USG%)
against the minutes-weighted league mean. The distance is the root-mean-square z.

| Season | Most average | Next |
|---|---|---|
| 2025-26 | Brandin Podziemski (0.31) | Kyle Kuzma (0.33), Santi Aldama, Cedric Coward, Andrew Wiggins |
| 2026-27 so far | Jonathan Kuminga (0.34) | Kyle Kuzma (0.35), Brandin Podziemski (0.37) |

Least average: Giannis, Wembanyama, Dwight Powell (2025-26); Dončić, Joan Beringer and
Wembanyama (2026-27).

**Observation:** Kuzma and Podziemski are top 3 in both seasons, so "averageness" looks
stable. That is a testable claim: is the year-to-year rank correlation high?

## 2. Breakouts (definition v1, see `breakout_definition.md`)

- The base rate is 14.0 %. It falls steeply with age, from 33 % at 21 or younger to 3 % at 31+.
- Breakouts gain **+8.1 MPG**; non-breakouts lose 1.6. Opportunity drives most of it.
- Breakouts into 2025-26 include Ryan Rollins (13.5 → 34.2 FPG), Reed Sheppard, Neemias Queta,
  Nickeil Alexander-Walker, Matas Buzelis, Ajay Mitchell and Donovan Clingan.

## 3. Aging curve (delta method, FPG, weighted by harmonic-mean minutes)

FPG rises each year until age 26 (+5.2 at 19, +1.1 at 24, +0.2 at 26). It turns negative at
27 (−0.6) and falls about 2–3.5 a year after 31. **Peak ≈ 26**, a little earlier than the
average MVP age of about 28 in student studies.

## 4. Transcript pilot: who pundits talk about

187 active players were tagged, with 713 mentions. Top: Jokić (45 mentions, 4 videos, all 3
channels), Jamal Murray (30, one Nuggets trade video), Trae Young, Stephon Castle (19, from
the "Top 25 under 25" reaction), LaMelo Ball, Kuzma, De'Aaron Fox.

- Mentions cluster around **one video's topic** (a trade-ideas video drives a team's whole
  roster), so counts per video, not raw totals, are the fairer unit.
- **Fixed during the pilot:** the surname "Jordan" tagged DeAndre Jordan for Michael Jordan.
  Legends' surnames are now full-name-only.

## Hypotheses for Phase 2 (draft; each needs a backtest)

| # | Hypothesis | Test |
|---|---|---|
| H1 | Breakouts are mainly a minutes story: a projected minutes jump predicts v1 breakouts better than the age-only baseline | **Tested 2026-12-09** (without minutes projections): AUC 0.79 vs 0.71, beats the baseline in 17/17 seasons. See `h1_breakout_backtest.md` |
| H2 | "Skill" breakouts (v2, per-36 at stable minutes) are rarer and less age-dependent | Compute v2 base rates by age |
| H3 | MVP vote share is mostly explained by team wins + a few impact stats | Needs Basketball-Reference MVP voting export (manual) |
| H4 | Pundit attention to a young player *leads* his stat breakout | Needs a back catalog of transcripts (yt-dlp, 2+ seasons) to get lead time |
| H5 | Averageness is stable year to year | Rank correlation of AVG_DIST across consecutive seasons |

## Caveats

- `AGE` is NBA.com's season age. FPG uses NBA.com's fantasy formula, not our league's scoring.
- Traded players appear once per season (last team), with full-season totals.
- 2026-27 is partial; it is used only for "most average" and the transcript roster.
