# Defensive Player of the Year model (Aim 3) — 2026-12-14

> **Testing note (2026-12-23):** sign tests here are two-sided, on all voted seasons, before
> the holdout protocol. Corrected for the four comparisons tried, the model's
> edge is p = 0.003 over blocks + steals and p = 0.036 over the top-10-defence rule.
> New variants are compared on seasons to 2019-20 only: `holdout_protocol.md`.
> The current-race win chances below are untested and too confident: use `early_races.md`.

- **Code:** `dpoy_table()`, `team_defense()`, `dpoy_baseline()` in `src/nba_fantasy/award_models.py`
- **Run:** `.venv\Scripts\python scripts\2026-12-14_backtest_dpoy_model.py` → `data/outputs/dpoy/`
- **Data:** NBA.com player seasons; DPOY voting 1996-97 to 2025-26 from Basketball-Reference
  (all 475 vote rows linked)

## Target and candidates

- **Candidates:** half a season or more at 20+ minutes a game. From 2023-24 on, also the
  65-game rule, applied leniently at 62 games (see below). About 210 a season, 6,404 in all;
  all 30 winners are in the pool.
- **Features**, z-scored within each season: blocks, steals and defensive rebounds per game,
  defensive-rebound share, the player's on-court defensive rating, his team's defensive
  rating, fouls, minutes, share of games played, points, team win %; plus a top-5-defence
  flag and last season's DPOY vote share and win.
- **Team defensive rating** is the minutes-weighted mean of the team's players' on-court
  defensive ratings (players traded mid-season left out). Lower is better.
- **Missing:** position, height and tracking data (rim protection, matchups). The model
  finds big men only through their blocks and rebounds.
- **Baselines:** the research plan's "most blocks + steals per game on a top-10 defence",
  and simply the most blocks + steals.

## The 65-game rule fix

The first run left out a real winner: Victor Wembanyama won DPOY in 2025-26 with 64 games.
The real rule counts games of 20+ minutes, allows two of 15-20 minutes, and protects players
with 62+ games and a season-ending injury, so a strict 65 cut was wrong. All award tables now
use 62 from 2023-24 on. MVP results moved only in its weaker baseline (below).

## Evaluation (split by season)

| Split | Model | Seasons | Top-1 | Top-3 | Mean winner rank |
|---|---|---|---|---|---|
| Time 80/20 (test 2020-21 to 2025-26) | Blocks + steals on a top-10 defence | 6 | 33 % | 67 % | 4.7 |
| | Most blocks + steals | 6 | 33 % | 50 % | 10.7 |
| | **Logistic** | 6 | **67 %** | 67 % | 4.3 |
| Leave-one-season-out | Blocks + steals on a top-10 defence | 30 | 40 % | 63 % | 8.4 |
| | Most blocks + steals | 30 | 30 % | 47 % | 7.7 |
| | **Logistic** | 30 | **60 %** | **77 %** | **2.8** |
| | Logistic without team defence | 30 | 60 % | 77 % | 2.8 |
| | Logistic without last season's votes | 30 | 50 % | 73 % | 3.2 |

- **The model clearly beats both box-score rules:** better than the research plan's rule in 16
  seasons, worse in 4 (p = 0.012); better than plain blocks + steals in 19, worse in 3
  (p = 0.001).
- **Team defence adds nothing once the player's own on-court rating is in** (7 better,
  5 worse). The on-court rating already carries the team's defence.
- **Last season's votes help a little** (10 better, 5 worse, p = 0.30): voters return to
  known defenders.
- **Held-out seasons:** right on Gobert (2020-21, 2023-24), Jaren Jackson Jr. and
  Wembanyama; badly wrong on Marcus Smart (2021-22, 12th) and Evan Mobley (2024-25, 10th).
- **Misses are perimeter defenders and narrative picks:** Smart, Metta World Peace
  (2003-04), Kawhi Leonard (2014-15, 2015-16), Tyson Chandler (2011-12). Those are the cases
  where box-score defence says least.

## What voters reward (logistic, all seasons)

- **A strong on-court defensive rating (−1.10) and blocks (+1.01)** come first, then steals
  (+0.87) and a strong team defence (−0.85). A negative weight on a rating means a lower,
  better rating raises the odds.
- **Minutes (+0.77) and team win % (+0.60)**: voters notice defenders who play a lot on
  good teams.
- **Scoring counts against (−0.37):** with defence equal, the lower scorer is more likely to
  win. Voters seem to separate the defensive specialist from the all-round star.
- **Voter fatigue again:** the previous winner is marked down (−0.58), as with MVP.

## 2026-27 race "if the season ended today" (about 24 games in)

Victor Wembanyama is far ahead (3.7 blocks, 1.4 steals, on-court rating 97.6; model above
99 %), then Dyson Daniels (2.8 steals). The 99 % is far too confident a quarter of the way in.
List: `data/outputs/dpoy/race_2026.csv`.

## Verdict

DPOY is predictable well beyond the box-score rules: the winner is the model's pick in 60 %
of seasons and in its top 3 in 77 %. What the model can't see (perimeter defence, matchups,
reputation) explains its misses. Tracking data from 2013-14 (rim protection, matchup
difficulty) is the natural next feature if this award gets more work.
