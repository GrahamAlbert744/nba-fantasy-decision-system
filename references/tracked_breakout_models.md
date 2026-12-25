# Predicting the two tracked breakouts: New career high and Skill

## Method (written 2026-12-24, before any model was run)

**Why.** The H1 model predicts the old Production label. The labels tracked since 2026-12-13 are
**New career high** (reached a level never reached before) and **Skill** (better per minute at
stable minutes). Each gets its own model. Thresholds: `breakout_definitions.yml`, unchanged.

**Who is in the sample.** Player-seasons t from 1997-98 with 500+ minutes (New career high) or
1,000+ minutes (Skill, whose definition needs them in both seasons; including the rest would let
the model score by spotting who can't qualify). Careers that began before 1996-97 are left out,
because their earlier best is unknown. The outcome needs 40+ games in t+1. Players who miss
t+1 count as "no", since nobody can know that in advance.

**Prediction point:** opening night of t+1, as in H1 v2.

**Features**
- *Stats:* the 17 H1 v2 features (age, role, production, trend, team opportunity) plus last
  season's change in fantasy points per 36 minutes, since Skill is about that rate.
- *Draft:* log of draft position (undrafted = 61st), an undrafted flag, log position × still in
  the first three seasons, and **rookie minutes arriving** on the player's team: the usual
  rookie-year minutes for each arriving rookie's draft range, from rookie seasons up to
  2007-08 only. H1 counted rookies as zero incoming minutes; this fixes that gap.

**Model:** logistic regression only, default settings. H1 showed boosting no better, and every
extra variant raises the bar for the rest.

**Test:** rolling, as in H1. For each season t from 2008-09, train on earlier outcomes only.
Outcome seasons to 2019-20 only (11 seasons); the locked seasons are not opened.

**Compared with**
1. *Age only* (both labels).
2. *Biggest drop per minute last season* (Skill only): the bounce-back a fan would bet on.
3. *The H1 production model's score*: is a dedicated model worth having?
4. Stats + draft against stats alone.

**Decisions fixed now**
- Draft features stay in a label's model if they win at least as many seasons as they lose **and**
  raise the mean AUC. They are *called an improvement* only if the Holm p is below 0.05.
- Chances shown are recalibrated: a two-number correction (Platt scaling) fitted on the test
  predictions, because H1's top chances ran high.
- If a label's model doesn't beat its simple baselines in most seasons, no watch list is published
  for it.
- The 2026-27 predictions are frozen in `predictions/2026-27_tracked_breakouts.csv` and scored in
  April 2027: AUC and precision at 20 (New career high) or 10 (Skill), against age alone.
