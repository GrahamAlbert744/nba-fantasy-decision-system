# MVP model (Aim 3) — 2026-12-13

> **Testing note (2026-12-23):** sign tests here are two-sided, on all voted seasons, before
> the holdout protocol. Corrected for the five comparisons tried, the model's
> edge over best PIE is p = 0.46, so no edge is shown.
> New variants are compared on seasons to 2019-20 only: `holdout_protocol.md`.
> The current-race win chances below are untested and too confident: use `early_races.md`.

- **Code:** `mvp_table()`, `team_records()`, `mvp_baseline()` in `src/nba_fantasy/award_models.py`
- **Run:** `.venv\Scripts\python scripts\2026-12-13_backtest_mvp_model.py` → `data/outputs/mvp/`
- **Data:** NBA.com player seasons; MVP voting 1996-97 to 2025-26 from Basketball-Reference
  (426 of 428 vote rows linked; the two misses are a "Steve Smith" with 0.1 % of the vote in
  1997 and 1999, left unlinked because the name is ambiguous)

## Target and candidates

- **Candidates:** half a season or more at 25+ minutes a game. From 2023-24 on, also the
  65-game rule, applied leniently at 62 games (updated 2026-12-14, see `dpoy_model.md`), scaled to games played so far for the season under way. About 150 a season,
  4,596 in all; every winner from 1996-97 to 2025-26 is in the pool.
- **Features**, z-scored within each season: points, rebounds, assists, steals + blocks,
  minutes, share of games played, PIE, true shooting, usage, on-court net rating, plus-minus
  per game, team win %; plus a top-3-team flag and last season's MVP vote share and win.
- **Team win %** is the record of the team's player with the most games (players traded
  mid-season use their own games).
- **Baselines:** the research plan's "best PIE on a top-3 team", and simply the best PIE.

## Evaluation (split by season)

| Split | Model | Seasons | Top-1 | Top-3 | Mean winner rank |
|---|---|---|---|---|---|
| Time 80/20 (test 2020-21 to 2025-26) | Best PIE on a top-3 team | 6 | 33 % | 50 % | 9.7 |
| | Best PIE | 6 | 50 % | 100 % | 1.7 |
| | **Logistic** | 6 | **83 %** | **100 %** | **1.3** |
| Leave-one-season-out | Best PIE on a top-3 team | 30 | 57 % | 73 % | 4.8 |
| | Best PIE | 30 | 67 % | 77 % | 3.2 |
| | **Logistic** | 30 | **70 %** | **90 %** | **1.9** |
| | Logistic without team success | 30 | 60 % | 83 % | 2.7 |
| | Logistic without last season's votes | 30 | 73 % | 90 % | 1.8 |
| | Ridge on vote share | 30 | 37 % | 77 % | 2.8 |

- **The research plan's baseline is the weaker one.** Requiring a top-3 team throws out
  winners on 4th- to 8th-best teams (Jokić 2020-21 and 2021-22, Westbrook 2016-17).
  Plain PIE is the tougher bar.
- **The model's edge is real on top-3 and rank, small on top-1:** better than best-PIE in 10
  seasons, worse in 3 (p = 0.09); better than the top-3-team rule in 9, worse in 3 (p = 0.15).
  Its clearest gain is that the winner almost never falls far: worst rank 8, against 22 for
  both baselines.
- **Held-out seasons:** right on Jokić ×3 and Gilgeous-Alexander ×2; Embiid (2022-23) 3rd
  behind Jokić — the season the vote went against the favourite.
- **Misses are the famous "narrative" MVPs:** Nash 2004-05 (8th) and 2005-06 (7th), Iverson
  2000-01 (5th), Westbrook 2016-17 (3rd, behind Curry), Rose 2010-11 (2nd, behind LeBron),
  Kobe 2007-08 (3rd). Voters rewarded a story the box score doesn't carry.

## What voters reward (logistic, all seasons)

- **Team win % (+1.34) and PIE (+1.26)** carry the vote almost equally: the best player on a
  very good team. Taking the team features out costs 10 points of top-1 (p = 0.15).
- **Availability (+0.91 for share of games)** mattered long before the 65-game rule.
- **Assists (+0.67) count more than points (+0.63) and far more than rebounds (+0.15)** once
  PIE is in; defense (steals + blocks) gets nothing.
- **Voter fatigue:** having won last year *lowers* a candidate's odds (−0.83), with everything
  else equal. Last season's votes add nothing to accuracy, though (0 better, 1 worse).

## 2026-27 race "if the season ended today" (about 24 games in)

Victor Wembanyama leads by a distance (31.6 points, 12.3 rebounds, Spurs 80 %; model 96 %),
then Luka Dončić (4 %). Gilgeous-Alexander is 10th because Oklahoma City is at .478.

Caveats: the race uses a quarter-season of stats and team records, which regress; the
softmax win chance is too confident this early; and the 65-game rule is applied pro-rata,
so a player who misses time later can still drop out. List: `data/outputs/mvp/race_2026.csv`.

## Verdict

MVP is the most predictable award on the box score so far (winner in the top 3 in 27 of 30
seasons), but plain PIE already gets two-thirds of winners, so the model's edge is
modest and not yet significant on top-1. Its value is ranking the field sensibly and
describing the vote: elite all-round production, a winning team, availability, and a
penalty for repeat winners. Next: DPOY, where the box score says least.
