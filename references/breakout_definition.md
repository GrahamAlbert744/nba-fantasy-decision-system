# Breakout: working definition (v1, 2026-12-09)

Code: `src/nba_fantasy/analytics.py::label_breakouts`. Change this file and the code together,
and bump the version.

## v1: production breakout (fantasy-flavoured)

A player-season pair *t → t+1* is a **breakout** when:

| Rule | Value | Why |
|---|---|---|
| Eligible in *t* | ≥ 500 minutes | Rules out end-of-bench noise and tiny samples |
| Eligible in *t+1* | ≥ 40 games | A breakout has to last most of a season |
| Relative jump | fantasy points per game (FPG) up ≥ 25 % | Big for this player |
| Absolute jump | FPG up ≥ 5.0 | Big in league terms (blocks 4 → 8 FPG "doublings") |

FPG uses NBA.com's fantasy formula (PTS + 1.2 REB + 1.5 AST + 3 STL + 3 BLK − TOV), which
is not our league's scoring. It is a convenient all-in-one production number.

**Base rate (1996-97 → 2025-26):** 1,050 of 7,522 eligible pairs = **14.0 %**.

## Known weaknesses (each one is a test for later)

1. **It is mostly opportunity.** Breakout pairs gain +8.1 minutes per game on average, while
   non-breakouts lose 1.6. v1 is largely a "minutes breakout" label.
2. **Injury bounce-backs count.** A player hurt or limited in *t* who returns to normal in
   *t+1* is labelled a breakout. A planned filter: compare *t+1* with the player's best prior
   season, not only with *t*.
3. **The current season is excluded** until it finishes, so *t+1* is always a completed season.

## Candidate variants to compare in Phase 2

- **v2 skill breakout:** a per-36 or per-100-possession jump at stable minutes (±3 MPG).
- **v3 status breakout:** first All-Star or All-NBA selection (needs awards data).
- **v4 value breakout:** a jump in an impact metric (PIE, or DARKO/EPM if licensed).

A model should be judged against the **age-only baseline** (rate by age bucket, below)
before anything else.

| Age in *t* | Pairs | Breakout rate |
|---|---|---|
| 19–21 | 596 | 33.4 % |
| 22–23 | 1,111 | 22.8 % |
| 24–25 | 1,424 | 17.7 % |
| 26–27 | 1,337 | 11.7 % |
| 28–30 | 1,567 | 8.9 % |
| 31+ | 1,484 | 3.4 % |

**Update 2026-12-13:** the four definitions above (production, new career high, skill,
impact) were compared on one sample in `breakout_definition_workshop.md`. Thresholds now
live in `breakout_definitions.yml`.
