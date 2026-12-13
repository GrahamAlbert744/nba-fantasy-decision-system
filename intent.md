# Intent: NBA analytics lab

*First written 2026-12-09. Re-centred 2026-12-12 on Graham's four aims. The fantasy tools
and the YouTube text track are now supporting work, not the goal.*

**Purpose.** Find genuinely interesting, defensible facts about the NBA with data science,
and build models that show whether those facts can be used to predict. Every claim has to
survive the obvious confounders. A model counts only if it beats a simple baseline on data
it never saw.

## The four aims

1. **Breakouts: define, track, predict.** Sit down and decide what a "breakout" actually
   is, compare the definitions on real data, then track and predict breakouts season over
   season. (Started: label v1 and the H1 backtest, `references/h1_breakout_backtest.md`.
   Definition chosen 2026-12-13: track New career high and Skill,
   `references/breakout_definition_workshop.md`.)
2. **Today's stars vs past stars.** Place current high performers against stars of past
   decades on an era-adjusted scale: pace, scoring environment, the three-point revolution,
   rule changes, age and minutes all accounted for.
3. **Award models.** One model each for **MVP, Defensive Player of the Year, Most Improved
   Player and Rookie of the Year**. Train on seasons where the winner is known and test on
   held-out seasons (an 80/20 split *by season*, see the plan). Then decide whether the
   models are good enough to predict this season's races.
4. **Factoids.** A running log of findings worth telling someone (`references/factoids.md`),
   each with its number, method, the confounders controlled, and a caveat.

Methods, confounders, data needs and evaluation for each aim are in
`references/research_plan.md`.

## How

Follow `../standards/research-lifecycle.md`: qualitative → hypotheses → quantitative tests →
a shareable artifact. For every aim: define the target in writing, name the confounders
before modelling, set a naive baseline, hold out test data that is never tuned on, and
report the result even when the model loses.

## Success

- **Breakouts:** one written, defended definition, plus a model that beats the age baseline
  out of sample (already true for label v1).
- **Eras:** an era-adjusted ranking of peak seasons that survives at least two different
  adjustment methods.
- **Awards:** each model beats its simple baseline on held-out seasons (e.g. "best player
  on the best team" for MVP), with honest uncertainty given about 30 winners per award.
- **Factoids:** 10+ logged findings, each reproducible from a saved script.

## Never

- Never present a prediction without its baseline and held-out result next to it.
- Never split award data at random by player-season. One winner per season means the split
  is by **season**, or the test leaks.
- Never give live fantasy advice from sample or MOCK data (see `CLAUDE.md`).
- Never commit raw data or transcripts to this **public** repo; they stay git-ignored.
- Never scrape against a site's terms or robots.txt. NBA.com and Sports Reference data are
  for private, non-commercial use only.
- No betting picks. Award odds, if used, are a comparison, not a target.
