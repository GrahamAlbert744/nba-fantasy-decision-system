# Breakout definition workshop (2026-12-12/13)

Aim 1 of `research_plan.md`: decide what "breakout" means before modelling it further.
Four definitions were computed on **one common sample** so that differences come from the
definitions, not from different players.

- **Code:** `src/nba_fantasy/breakout_labels.py`; thresholds in `breakout_definitions.yml`
- **Run:** `.venv\Scripts\python scripts\2026-12-12_compare_breakout_definitions.py`
  → `data/outputs/breakout_defs/`; page files via
  `scripts/2026-12-13_export_breakout_workshop_page.py`
- **Comparison page (private Artifact):** https://claude.ai/artifact/VirTnKJgTWy54HtNxkgR5K
  (page source: `breakout_workshop_page.html`)

## Sample

6,227 player-seasons (t = 1996-97 … 2024-25), 1,179 players. Season t has 500+ minutes and
t+1 has 40+ games, so this is **descriptive**, not a prediction target (the H1 model's
target counts injuries and exits as "no"). Careers that started before 1996-97 are left out,
because their earlier peaks are unknown (needed for "new career high").

## The four definitions

Each changes one thing from Production, so a difference between two has a single cause.

| Definition | Rule (t → t+1) |
|---|---|
| Production (v1) | FPG +25 % and +5 |
| New career high | FPG +25 % and +5 **over the best earlier season** (500+ min) |
| Skill | FP36 +20 % and +5, MPG moves ≤ 4, 1,000+ min both seasons |
| Impact | PIE +0.025, 1,000+ min both seasons |

## Results

| Definition | Flags | Rate | Median age | Minutes-driven (MPG +6) | Bounce-back | Keeps half the gain in t+2 |
|---|---|---|---|---|---|---|
| Production | 926 | 14.9 % | 24 | 67 % | 13 % | 71 % |
| New career high | 625 | 10.0 % | 23 | 72 % | 0 % | 75 % |
| Skill | 122 | 2.0 % | 24 | 0 % | 30 % | 71 % |
| Impact | 359 | 5.8 % | 24 | 24 % | 23 % | 69 % |

**Rate by age (%)**

| Age | Production | New high | Skill | Impact |
|---|---|---|---|---|
| ≤21 | 33.4 | 31.9 | 4.2 | 13.4 |
| 22–23 | 22.5 | 19.1 | 1.8 | 7.6 |
| 24–25 | 17.5 | 11.6 | 2.6 | 6.7 |
| 26–27 | 11.1 | 4.8 | 1.2 | 4.4 |
| 28–30 | 7.9 | 1.5 | 1.5 | 2.8 |
| 31+ | 3.2 | 0.1 | 1.4 | 2.6 |

**Overlap (Jaccard: flagged by both / flagged by either):** Production–New high 0.67;
Skill–Impact 0.19; Production–Impact 0.18; Production–Skill 0.07; New high–Skill 0.06.
5,115 seasons flagged by none, 387 by one, 561 by two, 133 by three, 31 by all four.

**By era (%), age-standardized** (each era re-weighted to the whole sample's age mix):

| Era | Production | New high | Skill | Impact |
|---|---|---|---|---|
| 1996–2004 | 17.5 | 12.5 | 0.8 | 6.9 |
| 2005–12 | 15.7 | 10.6 | 1.4 | 6.0 |
| 2013–18 | 13.7 | 9.4 | 3.1 | 6.4 |
| 2019–24 | 13.3 | 8.5 | 2.3 | 3.8 |

Raw rates fall further (Production 20.9 % → 13.3 %) because 1996–2004 had more young
players (34 % aged ≤ 23, vs 23–29 % later). The age adjustment explains part of the decline,
not all of it.

**All four definitions, 2024-25 → 2025-26:** Kyshawn George, Keyonte George, Andrew Nembhard,
Cody Williams. Rollins, Sheppard, Queta, Buzelis and Alexander-Walker are Production + New
high only: more minutes, not better per minute.

## What it means

1. **"Breakout" as usually measured is mostly opportunity.** Two-thirds of Production
   breakouts came with 6+ more minutes a game. That matches the H1 model, where open
   minutes on the team helped.
2. **Production and New career high are nearly the same label** (0.67 overlap); the new-high
   version removes the 13 % bounce-backs from injury and keeps its gains slightly more often.
3. **Skill breakouts are a different phenomenon:** rare (2 %), hardly age-dependent, little
   overlap with the others, and up since the mid-2000s. 30 % of them are recoveries to an
   earlier level, so a "new per-minute high" variant may be worth adding.
4. **Impact (PIE) has fallen most in recent years** (3.8 %), which may reflect how PIE is
   distributed in today's game rather than fewer real improvements. Check before using.

## Decision (2026-12-13, Graham)

**Tracked labels: New career high and Skill**, recorded as `tracked: [new_high, skill]` in
`breakout_definitions.yml` and read by `tracked_definitions()`. Production is kept only to
compare with the H1 model. The recommendation it follows:

Track two labels rather than one:
- **New career high** as the headline "breakout" (what fans and fantasy players mean,
  without injury bounce-backs).
- **Skill** as "got better", the rarer and more interesting improvement label.

Keep Production for continuity with H1. Validate all of them against **Most Improved Player
winners** once award data is pulled.

## External check: Most Improved Player winners (2026-12-13)

`scripts/2026-12-13_check_breakouts_vs_mip.py`, with MIP voting from Basketball-Reference
(all 712 vote rows linked to NBA.com ids). 26 of the 30 winners (1996-97 to 2025-26) are in
the workshop sample; the 4 earliest are not (under 500 minutes the year before, or careers
begun before 1996-97).

| Definition | Winners flagged | Top-3 vote-getters flagged | All vote-getters | All players | Lift for winners |
|---|---|---|---|---|---|
| Production | 23 / 26 (88 %) | 83 % | 55 % | 14.9 % | 5.9× |
| **New career high** | 21 / 26 (81 %) | 79 % | 45 % | 10.0 % | 8.0× |
| **Skill** | 7 / 26 (27 %) | 18 % | 7 % | 2.0 % | 13.7× |
| Impact | 13 / 26 (50 %) | 50 % | 28 % | 5.8 % | 8.7× |

- **Voters reward opportunity.** Most winners are New-career-high breakouts; only about a
  quarter got better per minute at the same playing time. Skill has the highest lift, so
  when it fires on a vote-getter it is a strong signal, but it misses most winners by design.
- **Missed by both tracked labels:** Jermaine O'Neal (2002), Danny Granger (2009), Goran
  Dragić (2014), Julius Randle (2021): big jumps from an already-solid level, under the 25 %
  bar. Julius Randle is flagged by Production but not New high, because his earlier best was
  close.
- **Verdict:** the tracked pair holds up. New career high matches what voters mean by
  "improved"; Skill is a separate, rarer signal. No threshold was tuned to this check.

## Limits

- FPG is NBA.com fantasy points, a fantasy-flavoured box-score summary; defence is thin.
- The 40+ games rule in t+1 uses future information; fine for describing, not for predicting.
- Thresholds were chosen by judgement, not tuned. Changing them changes the rates, so the
  comparison between definitions matters more than any one rate.
