# Predicting the two tracked breakouts: New career high and Skill

## Results (2026-12-24)

Tested on outcome seasons 2009-10 to 2019-20 (11 seasons), each predicted from earlier ones.

| Breakout | Method | AUC | Top picks right | Seasons the model wins / loses |
|---|---|---|---|---|
| **New career high** (7.8 % of player-seasons) | Age only | 0.83 | 29 % of 20 | 11 / 0 |
| | H1 production model's score | 0.84 | 25 % | 11 / 0 |
| | *Two numbers: age + jump needed* | 0.88 | 33 % | 9 / 2 |
| | **Model: stats** | **0.89** | **35 %** | |
| | Model: stats + draft | 0.89 | 35 % | 7 / 4 |
| **Skill** (2.0 %) | Age only | 0.58 | 5 % of 10 | 8 / 3 |
| | Biggest drop per minute last season | 0.65 | 6 % | 10 / 1 |
| | H1 production model's score | 0.68 | 5 % | 10 / 1 |
| | *Two numbers: age + that drop* | 0.73 | 5 % | 9 / 2 |
| | **Model: stats** | **0.79** | **9 %** | |
| | Model: stats + draft | 0.78 | 12 % | 6 / 5 |

- **New career highs are predictable, but mostly from two numbers.** The model beats age alone in
  every season (Holm p = 0.006). But the definition rules out anyone far below their old best,
  so I added a two-number rule *after* seeing the first results: age plus the size of the jump
  needed. It gets 0.88 on its own, and the model's extra edge isn't settled (9 / 2, Holm
  p = 0.13). The 0.89 also can't be compared with H1's 0.79: a different, easier label.
- **Skill breakouts are close to a lottery.** The model ranks players better than any simple
  rule in most seasons, but no comparison survives correction (best Holm p = 0.09), and only
  about 1 in 11 of its top ten came true. The test holds just 64 of them. Treat the list as
  names to watch.
- **Draft position adds nothing** to either label (4 seasons better, 7 worse; and 5 and 6), nor does
  counting arriving rookies' minutes. By the time a player has 500 minutes, stats and age
  already carry it. By the rule set in advance, both models use stats only.
- **What drives them.** New career high: young, few years in the league, modest best so far, good
  impact per minute. Skill: young, big minutes, and a weak rate last season against an earlier
  best. So the Skill list is partly bounce-back candidates, which the definition allows.
- **Chances are honest after correction:** New career high's top tenth is given 34 % and 32 % happened;
  Skill's top tenth 8 % and 8 %. (The correction was fitted on these same seasons.)

**2026-27, stats as of December 9** (chance, this season's production so far)

- *New career high:* Diawara 47 %, Bryant 45 %, González 44 %, Proctor 39 % (on pace), Richardson 38 %.
  Also on pace in the top 20: Walter (#12), Harper (#20).
- *Skill:* Braun 19 %, Hachimura 15 % (on pace), Cameron Johnson 14 %, Dick 14 %, Trent Jr. 13 %.

Many top New career high names are playing little: a low best makes the bar easy, but they still
need the minutes.

**Limits:** the locked seasons are unopened. Players who hadn't appeared by 2026-12-12 count as
absent from their team (H1's small leak). Predictions for 657 player-label pairs are frozen in
`predictions/2026-27_tracked_breakouts.csv`; score them in April 2027.

Reproduce: `scripts/2026-12-24_pull_draft_history.py`, then
`scripts/2026-12-24_backtest_tracked_breakouts.py`. Code: `src/nba_fantasy/tracked_breakouts.py`.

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
