# Holdout protocol (set 2026-12-23, after the independent review)

**Problem.** Every new feature and model variant so far was judged on the same test seasons.
Try enough variants and one looks good by luck. Settings: `holdout_protocol.yml`. Code:
`src/nba_fantasy/holdout.py`.

## Three groups of seasons

A season here is the outcome season: the award season, or the season a breakout happens in.

| Group | Seasons | Use |
|---|---|---|
| **Development** | up to 2019-20 | Build, compare and choose variants, as often as needed |
| **Locked** | 2020-21 to 2025-26 | One look per question, after the choice is made |
| **Prospective** | 2026-27 onward | The real test: nobody has seen the outcomes |

**The locked seasons are not clean.** All existing models were already scored on them, and
those scores are published in the write-ups. Locking them stops further tuning; it doesn't
undo what was seen. Only 2026-27 onward is an untouched test.

**Six locked seasons can't prove much for an award.** With one winner a season, a model must
beat the rule in all six for a two-sided sign test to reach p = 0.03; five of six gives 0.22.
Read the locked look as a check that nothing collapses. The breakout model has hundreds of
players a season, so its AUC there is more informative.

## Rules

1. Backtests compare variants on development seasons by default and write to
   `data/outputs/<model>/dev/`.
2. `--final-look "reason"` scores the locked seasons once per question, trained on earlier
   seasons only, and logs it in `holdout_looks.csv`. A second look is refused. None has been
   used yet. Choose the variant first, and write the pass mark into the reason.
3. Every comparison goes into `variant_register.csv` automatically, including the ones that
   failed. Don't delete rows.
4. **All sign tests are two-sided**, ties dropped. Report the Holm-adjusted p (`p_holm`),
   which corrects for every comparison tried on that question and group of seasons.
5. Models used for live predictions (the race tables and the watch list) are still fitted on
   every finished season. That is prediction, not evaluation.
6. Era score v3 follows the same split: choose its headline variant on seasons to 2019-20.
   The v2 script is a closed analysis and wasn't changed.

The register sees only what the scripts compare. Ideas tried by hand and dropped before
2026-12-13 may be missing, so treat `p_holm` as a floor.

## What the correction changes

"Published" rows are the original results on all seasons.

| Question | Comparison | Better / worse | p (two-sided) | p (Holm) | Reading |
|---|---|---|---|---|---|
| Breakout | Logistic vs age only | 17 / 0 | < 0.001 | < 0.001 | Holds |
| Breakout | Adding team opportunity | 13 / 4 | 0.049 | 0.098 | **Suggestive, not settled** (was "p = 0.025", one-sided) |
| DPOY | Model vs blocks + steals | 19 / 3 | < 0.001 | 0.003 | Holds |
| DPOY | Model vs the same on a top-10 defence | 16 / 4 | 0.012 | 0.036 | Holds |
| MIP | Model vs biggest points jump | 18 / 4 | 0.004 | 0.013 | Holds; on development seasons alone 14 / 4, Holm 0.093 |
| MVP | Model vs best PIE | 10 / 3 | 0.092 | 0.46 | Not shown |
| ROY | Model vs top scorer | 4 / 2 | 0.69 | 1.0 | Not shown |
| Era weights | Vote weights vs equal, full score | 16 / 1 | < 0.001 | < 0.001 | Holds |

On development seasons, the MVP model picks *fewer* winners than best PIE (62 % vs 71 %),
though its top-3 rate is higher (88 % vs 71 %).

## Predictions frozen for 2026-27

- **Breakouts:** `predictions/2026-27_breakouts.csv`, 378 players, from the 2026-12-12 run.
  Features are 2025-26 stats plus opening-night teams, so this season's stats are not in it.
  One small leak: players who hadn't appeared by 2026-12-12 count as absent from their team.
  **Score it in April 2027:** AUC and precision@20 of `p_blend` against `p_age_baseline`,
  using the production label in `h1_breakout_backtest.md`. Pass: `p_blend` wins on both.
- **Tracked breakouts:** `predictions/2026-27_tracked_breakouts.csv` (2026-12-24), New career high and
  Skill. Score in April 2027: AUC and precision at 20 / 10 of `chance` against `p_age`.
- **Awards:** the features and settings in the four backtest scripts are fixed as of the
  2026-12-23 commit. When voting is out, fit on seasons to 2025-26, score 2026-27, and
  record the winner's rank under the model and the simple rule. One season is one data
  point, so this builds up over years.
