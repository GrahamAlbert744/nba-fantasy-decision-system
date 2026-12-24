# Rookie of the Year model (Aim 3, first award model) — 2026-12-13

> **Testing note (2026-12-23):** sign tests here are two-sided, on all voted seasons, before
> the holdout protocol. No comparison is significant.
> New variants are compared on seasons to 2019-20 only: `holdout_protocol.md`.
> The current-race win chances below are untested and too confident: use `early_races.md`.

- **Code:** `src/nba_fantasy/award_models.py` (rookie table, PPG baseline, season ranking)
- **Run:** `.venv\Scripts\python scripts\2026-12-13_backtest_roy_model.py` → `data/outputs/roy/`
- **Data:** NBA.com player seasons (`nba_api`); ROY voting 1997-98 to 2025-26 from
  Basketball-Reference (212 vote rows, all linked to NBA.com ids)

## Target and candidates

- **Candidates:** every rookie, defined as a player's first season in the data. 1996-97 is
  left out because its first appearances include veterans. 2,481 rookie seasons, 29 voted
  seasons (1997-98 to 2025-26; 1999-00 had co-winners).
- **Target:** won ROY (logistic) or ROY vote share (ridge).
- **Features (end of season, z-scored within each rookie class):** points, rebounds, assists,
  steals + blocks per game; minutes per game; share of games played; PIE; true shooting;
  usage; team win % in his games; age.
- **Baseline:** the highest-scoring rookie with 50+ games.

## Evaluation (split by season, never by row)

Each season's rookies are ranked by the model's score; we report where the real winner
landed.

| Split | Model | Seasons | Top-1 | Top-3 | Mean winner rank | Worst |
|---|---|---|---|---|---|---|
| Time 80/20 (test 2020-21 to 2025-26) | Baseline (PPG, 50+ GP) | 6 | 67 % | 100 % | 1.50 | 3 |
| | **Logistic** | 6 | **83 %** | 100 % | 1.17 | 2 |
| | Ridge on vote share | 6 | 83 % | 83 % | 1.50 | 4 |
| | Logistic without team win % | 6 | 83 % | 100 % | 1.17 | 2 |
| Leave-one-season-out | Baseline | 29 | 72 % | 100 % | 1.38 | 3 |
| | **Logistic** | 29 | **83 %** | 97 % | 1.24 | 4 |
| | Ridge on vote share | 29 | 79 % | 93 % | 1.45 | 5 |
| | Logistic without team win % | 29 | 83 % | 97 % | 1.24 | 4 |

- **Held-out seasons:** the logistic model picks 5 of 6 winners. It gets Scottie Barnes
  (2021-22), whom the baseline ranks third behind Cade Cunningham, and misses LaMelo Ball
  (2020-21), ranking Anthony Edwards first, as the baseline does.
- **Leave-one-season-out:** the model beats the baseline in 4 seasons and loses in 2;
  the other 23 are tied. **That is not a significant edge** (sign test p ≈ 0.69). Its
  misses: Mike Miller (2000-01), Amar'e Stoudemire (2002-03), Emeka Okafor (2004-05,
  which the baseline gets), Malcolm Brogdon (2016-17, rank 4) and LaMelo Ball.
- **Ridge on vote share** is worse than the plain winner model: most rookies get zero votes,
  so it learns to predict "nearly zero".

## What drives the vote (logistic, all seasons, standardized)

Scoring (+1.45) first, then minutes (+1.03), games played (+0.87), PIE (+0.81), and being
**younger** (−0.67 for age). Rebounds and assists add a little. Team win % has a small
positive weight (+0.41), but removing it changes no season's ranking: for ROY, winning barely
matters. Efficiency (true shooting) and usage add nothing beyond scoring.

## 2026-27 race "if the season ended today" (about 24 games in)

Darius Acuff Jr. leads (24.9 points a game; model win chance 65 %), then Cameron Boozer
(21 %), AJ Dybantsa (7 %), Darryn Peterson (3 %) and Yaxel Lendeborg (3 %). Full list:
`data/outputs/roy/race_2026.csv`.

Caveats: a quarter of the season is played, so games-played share and averages will move;
the win chances come from a softmax over one class and are likely overconfident; injuries
(e.g. Caleb Wilson, 10 games) aren't forecast.

## Verdict and next steps

ROY is the most predictable award: "top-scoring rookie who played most of the season" is
already right 72 % of the time and never worse than third. The model's small gain comes
from weighing minutes, games and youth, and it isn't significant over 29 seasons. Useful as
a tracker, not as proof of a better method.

Next: **MIP** (uses the tracked breakout labels as features), then MVP and DPOY, where the
baselines should be much weaker and a model has more room to help.
