# NBA factoids log

Findings worth telling someone. Newest first. Each entry gives the number, the method
(script), what was controlled, a caveat and a status: **solid** (held up under a check) or
**tentative** (single method, needs a second look). Data: NBA.com via `nba_api`, 1996-97
onward, unless stated.

| # | Date | Claim | Number | Method (script) | Controlled for | Caveat | Status |
|---|---|---|---|---|---|---|---|
| 6 | 2026-12-12 | Players on teams that lost the most rotation minutes break out over twice as often | 15.0 % vs 6.3 % (top vs bottom quintile of net open minutes) | `2026-12-09_backtest_breakout_model.py` | Same sample and label; the model gain is tested by season (13/17, p = 0.025) | Descriptive rate; teams with high picks look more open (rookies not counted) | solid |
| 5 | 2026-12-12 | Changing teams by itself doesn't make a breakout more likely | 9.3 % movers vs 10.5 % stayers | same | Same label and sample | Doesn't separate trades from free-agent signings | tentative |
| 4 | 2026-12-09 | A good young player who *just* jumped is less likely to jump again | Negative coefficient on last year's FPG change (−0.35, standardized) | same | Age, minutes, impact, opportunity | Correlated features; a pattern, not a cause | tentative |
| 3 | 2026-12-09 | Fantasy production keeps rising until about 26 and falls from 27 | +5.2 FPG/yr at 19 → +0.2 at 26 → −0.6 at 27 → about −2 to −3.5/yr after 31 | `2026-12-09_explore_phase1.py` (delta method, harmonic-minutes weights) | Survivor bias partly (paired seasons only) | Players who retire early drop out, so the decline is likely understated | tentative |
| 2 | 2026-12-09 | Breakout odds fall tenfold with age | 33 % at 21 or younger vs 3 % at 31+ (label v1, descriptive) | same | Minimum minutes | Label v1 is minutes-driven | solid |
| 1 | 2026-12-09 | Kyle Kuzma is the NBA's most "average" player two seasons running | Top 3 by distance to the league-average profile in 2025-26 and 2026-27 | same | Minutes-weighted, within-season z-scores of 10 per-36 and shooting stats | The 2026-27 season is about 20 games in; profile choice matters | tentative |
