# Research plan (2026-12-12)

The plan behind `intent.md`. One section per aim: the question, the target, the confounders
to control, the data (have / need), the model and baseline, and how it is evaluated.
Status markers: **done**, **next**, **later**.

---

## Shared rules for every model

- **Which seasons may be used (since 2026-12-23):** `holdout_protocol.md` overrides the 80/20
  split below. Compare variants on seasons to 2019-20, take one logged look at 2020-21 to
  2025-26, and treat 2026-27 onward as the real test. Report two-sided, Holm-corrected p-values.
- **The split is by season, never by row.** Award winners are a within-season contest
  (exactly one per season), and breakouts share a season's league context. A random
  player-season split lets the model see other players from the test season and leaks.
- **80/20 by season, in time order.** About 30 seasons with labels (1996-97 → 2025-26). The
  first ~24 train and the last ~6 test, which is how the model would actually be used:
  learn from the past, predict the future.
- **Small-sample warning.** 6 test seasons = 6 winners per award. 5/6 vs 4/6 correct is
  noise. So each model is also scored with:
  - **leave-one-season-out** cross-validation over all ~30 seasons (30 test winners);
  - **the winner's predicted rank** and **top-3 hit rate**, not just "picked the winner";
  - **vote-share error** across all candidates, if vote shares are available (the best target).
- **Every model has a baseline** that a smart fan would use, and must beat it.
- **Ablations:** remove one feature group at a time to show what actually carries the model.
  That is how "insight" is separated from "fit".

---

## Aim 1: breakouts

**Status:** label v1 + H1 backtest **done**; definition workshop **next**.

**What "breakout" could mean.** Each is a different question, and we should pick on purpose:

| Label | Definition | Measures | Weak spot |
|---|---|---|---|
| v1 production (current) | FPG up ≥ 25 % and ≥ 5, ≥ 40 games | Fantasy-style output | Mostly minutes; injury bounce-backs count |
| v2 skill | Per-36 or per-100 impact up ≥ X at stable minutes (±3 MPG) | Got *better*, not just more minutes | Noisy for low-minute players |
| v3 status | First All-Star or All-NBA selection | What the league recognises | Rare; conference and fame bias |
| v4 new high | Beats his *career-best* season by ≥ X (not just last season) | True new level; removes bounce-backs | Needs career history before 1996 for veterans |
| v5 impact | Jump in an all-in-one impact metric (PIE now; DARKO/EPM if licensed) | Value to winning | Metric choice drives results |

**External check: Most Improved Player.** MIP is the league's own vote on "breakout". For
each definition, measure how often the MIP winner is flagged and where he ranks. A
definition that never flags the MIP winner is measuring something else. That is also a
good factoid either way.

**Confounders to control:** age, minutes/opportunity (done: vacated minutes), injury
bounce-back (v4 fixes), regression to the mean (players coming off a hot year), team change,
usage change, sample size (minimum minutes), era (pace).

**Decision Graham makes:** which label (or two) becomes "the" breakout for tracking.

---

## Aim 2: today's stars vs past stars

**Status:** v1 2026-12-19 failed the era-bias check; v2 2026-12-20 passes it (capped, re-standardised, vote-weighted scores). See `era_comparison_method.md` and `era_comparison.md`.

**Question:** where do today's top players rank among stars of past decades once era
effects are removed?

**Confounders and how each is handled:**

| Confounder | Why it matters | Control |
|---|---|---|
| Pace | 2020s teams have ~10 % more possessions than the 2000s | Per-100-possession stats |
| Scoring environment | League efficiency rose sharply | Relative TS% (player TS minus league TS that season); z-scores within season |
| Three-point revolution | 3PA rate roughly tripled since 1996 | Compare against the same season's distribution, not raw totals |
| Rule changes | 2001 zone defence, 2004 hand-checking ban, freedom-of-movement emphasis 2018 | Within-season standardisation; check results across eras |
| Games and minutes load | Load management cuts games | Rate stats plus availability, reported separately |
| Age and career stage | Peaks vs whole careers | Compare *peak 3-season windows* and *age-matched* seasons |
| Teammates and team quality | Stars on stacked teams | On/off and team context, flagged as a limit |
| Survivorship | Only long careers produce many star seasons | Compare peaks, not totals |

**Method:** two independent era adjustments, so the result can't hinge on one choice:
1. **Dominance over peers:** each season's stats as z-scores (or percentiles) within that
   season's qualified players.
2. **Era-neutral translation:** per-100 stats rescaled to a reference league environment.

A ranking that holds under both is a finding; one that flips is itself a factoid.

**Data:** have 1996-97 onward (NBA.com). "Past decades" before 1996 (Jordan, Magic, Bird)
needs Basketball-Reference season pages, either as manual exports or a polite, slow pull
(see the data decision below).

---

## Aim 3: award models

**Status:** next (needs award labels).

One model per award. Each is framed as **ranking the candidates within a season**: predict
a score per player, and the top score is the predicted winner. If vote shares are
available, predict the vote share directly (more signal than winner / not winner).

| Award | Candidates | Main features | Baseline to beat | Special confounders |
|---|---|---|---|---|
| **MVP** | Qualified players | Team wins/seed, impact (PIE, net rating), scoring, availability | "Best player (by PIE) on a top-3 team" | Team success dominates voting; voter fatigue; **65-game rule since 2023-24** (a structural break) |
| **DPOY** | Qualified players | BLK, STL, DREB, defensive rating, team defensive rank, position | "Most blocks + steals per game on a top-10 defence" | Big-man bias; tracking stats only from about 2013-14 |
| **MIP** | Non-rookies with a prior season | Jumps in PPG, minutes, usage, role; age; prior-year level | "Largest PPG increase among regular rotation players" | Voters reward scoring and new roles; tie it to the breakout definitions (Aim 1) |
| **ROY** | Rookies only | PPG, minutes, games, team wins, draft slot | "Highest-scoring rookie with 50+ games" | Draft slot and hype; strong rookie classes vs weak ones |

**Evaluation:** time-ordered 80/20 by season, plus leave-one-season-out, the winner's rank,
top-3 hit rate and vote-share error (see the shared rules). Then a **live forecast** for
2026-27 at the All-Star break, scored after the season: the real out-of-sample test.

**Suggested order:** ROY first (cleanest: rookies only, few confounders). Then MIP (links to
Aim 1), then MVP, then DPOY (the hardest, because defence is poorly measured).

---

## Aim 4: factoids

A running log in `references/factoids.md`. Each entry has the claim, the number, how it was
computed (script), what was controlled, a caveat, and a status (**solid** or **tentative**).
Good factoids come out of Aims 1–3 as by-products. Ablations, era flips and "the model
disagrees with the voters" cases are the richest source.

---

## Data decision: award labels and pre-1996 history

**Decided 2026-12-13 (Graham): Option A.** Pulled with
`scripts/2026-12-13_pull_bbref_awards.py` (30 pages, 1996-97 to 2025-26, 4 s apart,
robots.txt checked per URL) → `data/processed/award_votes.parquet` (2,290 vote rows: MVP,
ROY, DPOY, SMOY, MIP, Clutch). Pre-1996 history is not pulled yet.

| Option | Gives | Cost |
|---|---|---|
| **A. Basketball-Reference award pages** (`/awards/awards_<year>.html`, one page per season holds MVP, ROY, DPOY, MIP and more voting tables) | Winners **and full vote shares**, back to the 1950s | ~30 pages for 1996-2025 (more for earlier history). Either Graham exports each table manually, or a polite script pulls the pages at ≥ 3 s each (the `/awards/` path is not blocked by robots.txt). Personal, non-commercial use only, never committed |
| **B. NBA.com via `nba_api` PlayerAwards** | Winners only, no vote shares | Hundreds of per-player calls, already allowed for our use |

**Recommendation:** A, because vote shares turn 30 data points per award into hundreds.
Pull politely, keep the files in git-ignored `data/raw/`, and cite the source. B remains
the fallback.

## Supporting work (kept, lower priority)

- **YouTube transcript track:** later as a "narrative" feature for MVP (does pundit attention
  predict votes beyond stats?) and for H4 (does hype lead breakouts?).
- **Fantasy track:** parked; the breakout watch list doubles as a fantasy tool.
