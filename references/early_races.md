# How much is an early award leader worth?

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
