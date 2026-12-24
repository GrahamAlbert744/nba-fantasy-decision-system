# Most Improved Player model (Aim 3) — 2026-12-13

> **Testing note (2026-12-23):** sign tests here are two-sided, on all voted seasons, before
> the holdout protocol. Corrected for the three comparisons tried, the model's
> edge over the simple rule is p = 0.013.
> New variants are compared on seasons to 2019-20 only: `holdout_protocol.md`.
> The current-race win chances below are untested and too confident: use `early_races.md`.

- **Code:** `mip_table()` in `src/nba_fantasy/award_models.py`
- **Run:** `.venv\Scripts\python scripts\2026-12-13_backtest_mip_model.py` → `data/outputs/mip/`
- **Data:** NBA.com player seasons; MIP voting 1997-98 to 2025-26 from Basketball-Reference

## Target and candidates

- **Candidates:** a player with a prior season of 200+ minutes who played at least half of
  the award season's games. 8,408 candidate-seasons, about 290 a year. All 29 winners from
  1997-98 to 2025-26 are in the pool (1996-97 has no prior season in the data).
- **Features:** changes from the prior season, z-scored within the award season (points,
  minutes, fantasy points, fantasy points per 36, PIE, usage, true shooting, team win %), plus
  the award-season level (points, games share, age), seasons in the league, the gain over
  the player's career-best fantasy points, and the two **tracked breakout labels** (New career
  high, Skill) as 0/1.
- **Baseline:** the biggest rise in points per game.

## Evaluation (split by season)

| Split | Model | Seasons | Top-1 | Top-3 | Mean winner rank |
|---|---|---|---|---|---|
| Time 80/20 (test 2020-21 to 2025-26) | Baseline (biggest PPG rise) | 6 | 50 % | 50 % | 6.3 |
| | **Logistic** | 6 | **67 %** | **83 %** | **2.0** |
| | Logistic without breakout labels | 6 | 67 % | 67 % | 2.2 |
| Leave-one-season-out | Baseline | 29 | 21 % | 45 % | 7.3 |
| | **Logistic** | 29 | **41 %** | **66 %** | 4.7 |
| | Logistic without breakout labels | 29 | 34 % | 59 % | 4.5 |
| | Labels + PPG rise only | 29 | 41 % | 52 % | 6.9 |

- **The model clearly beats the baseline:** a better winner rank in 18 seasons and worse in
  4, with 7 tied (sign test p = 0.004). MIP is much harder than ROY: the obvious rule picks
  the winner only one year in five.
- **The breakout labels help a little but not significantly:** with them, top-1 rises from
  34 % to 41 % and top-3 from 59 % to 66 %, but the season-by-season comparison is 9 better,
  6 worse (p = 0.61). Most of what they know is already in the change features.
- **Held-out seasons:** right on Morant, Markkanen, Daniels and Alexander-Walker; Maxey 3rd;
  Randle 5th (behind Michael Porter Jr.).
- **Big misses:** Alan Henderson (1997-98, rank 37), Ryan Anderson (2011-12, 15th) and Danny
  Granger (2008-09, 11th): seasons where voters rewarded something the box-score changes don't
  show.

## What voters reward (logistic, all seasons)

- A **jump in scoring** (+1.57) is the main signal; a **new career high** adds to it (+1.04),
  as does the gain over the career best (+0.97).
- **Holding the points jump fixed, more minutes count against a player (−1.01).** Voters
  favour players who scored more without simply playing more, which is why **Skill** gets a
  positive weight (+0.74) even though it rarely fires.
- **Experience helps (+0.63 for seasons in the league):** second-year jumps are expected, so
  voters lean toward players who improved later.
- Team improvement helps a little (+0.62); age adds nothing once experience is in.

## 2026-27 race "if the season ended today" (about 24 games in)

Scottie Barnes leads (18.1 → 29.1 points a game; model 33 %), then Davion Mitchell (20 %),
Victor Wembanyama (18 %), Terrence Shannon Jr. (7 %) and Dylan Harper (5 %). Full list:
`data/outputs/mip/race_2026.csv`.

Caveats: averages after a quarter of the season regress; **the Skill label can't fire yet**
(it needs 1,000 minutes in both seasons), which slightly under-rates per-minute improvers;
voter narratives (a former star's return, the "already good" ceiling) aren't modelled.

## Verdict

MIP is predictable well beyond the obvious rule, and the model learns sensible voter
behaviour: scoring jumps, new highs, improvement that isn't just minutes, and a preference
for players past their second season. The tracked breakout labels point the right way but
add little that the change features don't already carry.

Next: MVP, then DPOY.
