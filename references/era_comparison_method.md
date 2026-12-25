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
  **Changed 2026-12-21 (independent review):** it is now kept out of the era-bias check,
  the peaks and the same-age ranks (`through_season` in `eras.py`, `LAST_COMPLETE` in the
  v2 script) and shown only as an unranked "so far" score. Reason: a 25-game per-36 line
  is too noisy to rank against full careers, and it was deciding a headline. This is a
  correction of an oversight, not a change made to improve a result: it lowered the most
  quoted claim.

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

## v2 fixes (written 2026-12-20, after the v1 results, before running any fix)

v1 failed the era-bias check, and the full score let shot-blockers swamp it. One look at the
data was taken before writing this: the four core stats became more correlated within the
pool (mean pairwise correlation −0.04 in the 1980s, 0.12 in the 2020s), so the *sum* of
z-scores spreads more in recent seasons (s.d. 1.86 → 2.34) even though no single stat's
spread changed. That diagnostic is the reason for fix 2.

Three fixes, applied in order and each reported on its own:

1. **Cap (C):** each component's z-score is capped at ±3 before summing. One skewed stat
   (blocks) can then add at most 3.
2. **Re-standardise (R):** after capping, the season's composite is itself turned into a
   z-score within the pool (mean 0, s.d. 1 every season). This removes the spread that
   comes from stats moving together. It also removes any real change in how far the best
   player sits above the rest, so it is the conservative reading.
3. **Vote weights (V):** instead of equal weights, the components are weighted by how well
   they predict MVP vote share, fitted with ridge regression on the capped z-scores of
   pool players in **training seasons before 1996-97 only** (core: 1955-56 to 1995-96, with
   the ABA-era gap; full: 1977-78 to 1995-96). Weights are then fixed and applied to every
   season; the composite is re-standardised as in fix 2.

**Checks, unchanged, plus one:**
- Era bias, MVP validity (by decade) and the agreement between adjustments, as in v1.
- **Held-out vote-weight test:** on 1996-97 to 2025-26 (never used to fit the weights), the
  MVP winner's rank under V vs under C+R with equal weights; sign test on seasons where
  they differ. V is kept only if it is not worse (fewer worse seasons than better).

**Choosing the headline (fixed now):** the variant that passes the era-bias check
(χ² p ≥ 0.01 and no decade above double its share) with the best MVP top-3 rate. If none
passes, keep the core score and report every variant's result.

## Known limits

- Box-score composite: defence beyond steals and blocks, spacing and playmaking quality are
  invisible. Equal weights, as in 9-category fantasy, are a choice, not a truth.
- Rebound totals before 1973-74 aren't split into offensive and defensive.
- Regular season only; playoffs aren't scored.
- Teammates and system effects are not removed.

## v3 robustness (written 2026-12-24, before running any of it)

v2 gives single ranks ("Jokić 2nd"). v3 asks how far those ranks can be trusted. The v2
results were already known when this was written, so step 1 can confirm a choice, not
discover one.

**1. Headline chosen on development seasons only** (`holdout_protocol.md`, rule 6). Same rule
as v2, with narrower evidence: the bias check uses seasons to 2019-20, and the MVP top-3 rate
uses 1996-97 to 2019-20 only (the vote weights never saw these; 2020-21 on is locked). V is a
candidate only if it has at least as many better as worse seasons than equal weights there.
Ties go to the higher bias-check p. If the winner differs from v2, the headline changes.

**2. League strength.** A z-score against a weak league flatters its stars. Two tests on
players in the rotation pool in both of two consecutive seasons, using the core score:
- **Expansion:** their mean score change, regressed on the log growth in teams (every pair of
  seasons to 2019-20 except the 1976 merger). If expansion dilutes the pool, the slope is
  positive. Two-sided p from shuffling the growth values across season pairs.
- **ABA merger (1976-77):** four ABA teams joined. If the league had been missing real talent,
  NBA players' scores fell more than in an ordinary pair of seasons. The drop counts as shown
  if it is below the 5th percentile of all other pairs. If shown, 1967-68 to 1975-76
  seasons get that extra drop as a discount in half of the draws in step 3. If not, no
  discount, and those seasons are flagged as unadjusted.

**3. Rank ranges.** 1,000 draws; each one re-ranks everybody after changing all of these:
- **Luck in the stats:** each season score gets random noise of the size implied by splitting
  1996-97 to 2019-20 seasons into odd and even games, shrinking with minutes played. The game
  logs have no shot attempts, so the noise in shooting efficiency is calculated (1.1 points
  per attempt, correlated with points scored).
- **Pool:** grows with the league (as now), or a fixed size in every season (the 176 players
  of the 22-team league for the full score, 64 for the core score). The fixed pool assumes
  the supply of talent never grew, the opposite extreme.
- **Cap:** 2.5, 3 or 3.5.
- **Weights:** vote weights refitted on resampled training seasons (V), or each equal weight
  multiplied by a random 0.5 to 1.5 (CR).
- **Peak length:** best 3, 4 or 5 consecutive seasons.

Reported: the 5th to 95th percentile of each player's rank, and how often they are #1, top 5 and
top 10. **Wording rule:** "A ranks above B" is claimed only if it holds in 90 % of draws. Same
ranges for today's stars at the same age. A separate table changes one choice at a time,
including equal weights and the core score, to show which choice matters most.

The ranges cover the choices listed, not what the box score misses (defence, playoffs, team).
