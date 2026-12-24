# How much is an early award leader worth?

## Result (2026-12-24)

**Early leaders win far less often than the models claimed.** At the 25-game mark, leaders
given 90 % or more by the old formula won 9 of 13 races. The dashboard now shows tested odds.

How often the leader went on to win (seasons to 2019-20; the model never saw the season):

| Award | Rule, 25 games | Model, 25 | Refit, 25 | Winner in model's top 3, 25 | Rule, 41 | Model, 41 | Refit, 41 |
|---|---|---|---|---|---|---|---|
| MVP | 38 % | 46 % | **42 %** | 75 % | 63 % | 63 % | **54 %** |
| ROY | 57 % | **61 %** | 65 % | 83 % | 65 % | **83 %** | 83 % |
| MIP | 13 % | **26 %** | 26 % | 43 % | 17 % | **30 %** | 30 % |
| DPOY | 38 % | **33 %** | 42 % | 71 % | 42 % | **33 %** | 46 % |

Bold is the scorer the decision rule picked. It goes by log loss (how much probability the
eventual winner got), not by how often the leader won, so the two can disagree.

**Did the odds match reality?** (model, four awards, both marks, 188 races)

| Old odds | Races | Said | Won | | Tested odds | Races | Said | Won |
|---|---|---|---|---|---|---|---|---|
| up to 50 % | 79 | 35 % | 25 % | | up to 25 % | 36 | 19 % | 17 % |
| 50-70 % | 45 | 60 % | 58 % | | 25-40 % | 52 | 32 % | 38 % |
| 70-90 % | 40 | 80 % | 62 % | | 40-55 % | 39 | 48 % | 56 % |
| 90 % + | 24 | 95 % | 71 % | | 55 % + | 61 | 73 % | 66 % |

- **Decision 1:** tested odds win, narrowly (pooled Brier 0.217 vs 0.228), so the dashboard
  uses them. At the 41-game mark alone they are better only for DPOY.
- **Decision 2:** `refit` is used for MVP only (log loss 1.87 vs 1.89 and 1.49 vs 1.53).
- **The models add little early on.** Only MIP clearly beats its simple rule (16 seasons better,
  2 worse at 25 games, Holm p = 0.003; 15 and 3 at 41, p = 0.015).

**2026-27, about 25 games in**

| Award | Leader | Old odds | Tested odds | Next |
|---|---|---|---|---|
| MVP | Wembanyama | 95 % | 46 % | Dončić 34 % |
| ROY | Acuff | 65 % | 48 % | Boozer 22 % |
| MIP | Barnes | 33 % | 24 % | Davion Mitchell 16 % |
| DPOY | Wembanyama | > 99 % | 95 %, shown as "80%+" | nobody above 1 % |

**Cautions**

- **The MVP number depends on the scorer.** The two are nearly tied on past seasons, but give
  Wembanyama 46 % (refit) and 83 % (model). Read it as "clear favourite, size uncertain".
  ROY splits too: refit has Boozer ahead of Acuff, 40 % to 31 %.
- **Above 80 % is barely tested:** 6 past leaders at 25 games, 4 of whom won. The "80%+" display
  was added after seeing this, and it only makes the claim weaker.
- One temperature per award from 23-24 races is a rough correction. Each season's temperature
  was fitted on the other seasons' held-out scores.
- The scorers were chosen on these same seasons, so the error scores are slightly flattering. The
  locked seasons (2020-21 to 2025-26) are unused, and their early-season data isn't pulled.
- The 65-game rule started in 2023-24, after the test seasons, so its effect isn't tested.

Reproduce: `scripts/2026-12-24_pull_checkpoint_seasons.py`, then
`scripts/2026-12-24_replay_early_races.py`. Code: `src/nba_fantasy/early_races.py`.

**Question:** the dashboard shows award "win chances" about a quarter of the way through the
season (Wembanyama near 95 % for MVP). When past seasons looked like that, how often did the
leader go on to win, and what odds would have been honest?

## Method (written 2026-12-24, before any results)

- **Seasons:** outcome seasons to 2019-20 only (`holdout_protocol.md`). 2020-21 to 2025-26
  stay locked and their early-season data is not pulled.
- **Checkpoints:** the first date by which the median team has played 25/82 or 41/82 of the
  scheduled season (82 games; 50 in 1998-99, 66 in 2011-12). Called the 25- and 41-game marks.
- **Snapshots:** NBA.com player totals and advanced stats from the season's start to that date.
  Earlier seasons are complete; nothing after the date is used except who won.
- **Three scorers per award**, each tested leave-one-season-out:
  1. `rule`: the award's simple rule on early stats (MVP best PIE; ROY top scorer among
     rookies with 50/82 of the games so far; MIP biggest points jump; DPOY most blocks +
     steals on a top-10 defence).
  2. `model`: today's method. Fitted on end-of-season stats, applied to early stats.
  3. `refit`: the same features, fitted on early snapshots of the other seasons.
- **A winner who isn't yet a candidate** at the checkpoint (too few games) counts as a miss.
- **Odds:** `raw` is today's formula, a softmax of the model's scores. `tested` divides the
  scores by a "temperature" fitted on the other seasons (above 1 flattens the odds), then
  multiplies by how often the winner was a candidate at that point.
- **Reported:** how often the leader won, winner in the top 3, the leader's average stated
  odds against his actual win rate, and the Brier score of the leader's odds (lower is better).

**Decision rules, fixed now**

- The dashboard switches to `tested` odds if their Brier score, pooled over the four awards and
  both marks, beats `raw`.
- It uses `refit` instead of `model` for an award only if refit's tested odds have a lower
  log loss at **both** marks.
- Registered comparisons per award and mark: `model` vs `rule`, and `refit` vs `model`.
