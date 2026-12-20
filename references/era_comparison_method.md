# Aim 2 method: comparing stars across eras (written 2026-12-19, before any results)

The rule for this project is to define the target in writing before looking at results.
This file fixes the definitions for Aim 2. Results go in `era_comparison.md`.

## Question

Where do today's top players rank among the stars of past decades, once the era's pace,
scoring level, league size and rules are taken out?

## Data

- **Source:** NBA.com `leagueleaders` (regular-season totals, one row per player-season),
  1951-52 to now, pulled once through `nba_api` and cached
  (`scripts/2026-12-19_pull_league_history.py`). Basketball-Reference's terms rule out a
  bulk pull (`data_sources.yaml`), and NBA.com has the full history.
- **Box-score gaps:** steals and blocks start in 1973-74, turnovers in 1977-78. Hence two
  scores (below).
- **Ages** come from our 1996-97+ player table and, for earlier players who reach the star
  list, from NBA.com `playercareerstats` (one call per player).

## Who is compared: the season pool

- Each season's **pool is its rotation players**: the top 8 × (number of teams) players by
  minutes. A star is measured against the league's rotation players in every era, and the
  pool grows with expansion (8 teams in 1960 → 30 today). This controls league size: a
  1960s star is not compared with a small pool of mostly starters, nor a 2020s star with
  450 players including deep bench.
- Players need **500+ minutes** to be in the pool at all.
- The season under way (2026-27) is included, flagged as partial.

## What is measured: two era adjustments

Per-36-minute rates, so the minutes load of each era (stars played 45 a game in the 1960s)
doesn't count. Minutes and games are reported separately as availability.

Scoring efficiency enters as **true-shooting points added**: (player TS% − pool TS%) ×
2 × shot attempts per 36, i.e. points above what an average pool shooter would score on
the same shots. TS% = PTS / (2 × (FGA + 0.44 × FTA)).

**Method 1, dominance over peers (z-score):** each stat as a z-score within the season's
pool; the score is the sum of the components.
- **Core score (all seasons, 1951-52+):** points, rebounds, assists, true-shooting points added.
- **Full score (1977-78+):** core plus steals, blocks and minus turnovers.

**Method 2, era translation (ratio to league):** each per-36 stat divided by the pool
average that season and multiplied by the 2025-26 pool average, i.e. the player's line
restated in today's environment (like baseball's OPS+). The translated line is then scored
against the 2025-26 pool's distribution with the Method 1 formula.

Method 1 measures distance from peers in units of that season's spread; Method 2 in units
of that season's average. They differ when the spread changes. If talent gets deeper over
time (the "talent compression" argument), the spread shrinks and modern stars look less
dominant under Method 1 than under Method 2. **A ranking that holds under both is a
finding; one that flips is a factoid.**

## Star summaries (fixed in advance)

- **Star season:** top 10 in its season on the score.
- **Peak:** the mean of a player's best 3 consecutive seasons (at least 2 for active players
  with fewer seasons, flagged).
- **Age-matched:** a player's mean score through a given age. Today's stars are compared
  with past stars **at the same age**, never with a past star's whole career.

## Checks (pass/fail written before running)

1. **Era-bias check.** If the adjustment works, each decade's share of the all-time top-100
   seasons should be roughly its share of pool player-seasons. A chi-square test with
   p < 0.01, or one decade at more than double its share, means the score still favours an era.
2. **Validity across eras.** The MVP winner's rank on the score within his season should be
   similar in every decade (MVP voting from Basketball-Reference award pages, a small
   one-off pull of the kind its terms allow). A decade where winners rank much lower means
   the score misses something voters saw then.
3. **Both methods.** Report the top 25 peaks under each and the rank correlation between them.

## Known limits

- Box-score composite: defence beyond steals and blocks, spacing and playmaking quality are
  invisible. Equal weights, as in 9-category fantasy, are a choice, not a truth.
- Rebound totals before 1973-74 aren't split into offensive and defensive.
- Regular season only; playoffs aren't scored.
- Teammates and system effects are not removed.
