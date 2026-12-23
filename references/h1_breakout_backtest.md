# H1: breakout model vs the age-only baseline (backtest, 2026-12-09; opportunity update 2026-12-12)

**Question:** using what is known before season *t+1* starts, can a model pick next season's
breakouts better than "young players break out more"?

**Verdict: yes, modestly. Team opportunity probably adds a little more (suggestive, not settled).**
- All four models beat the age baseline in 16–17 of 17 test seasons. About one in three
  players on a top-20 list breaks out, against one in ten at random and a bit over one in
  four for age alone.
- Adding **opportunity on the opening-night team** (minutes vacated vs brought in) lifts
  logistic AUC from 0.786 to 0.794. It improves 13 of 17 seasons (+0.0075 AUC per season,
  SE 0.0024). The two-sided sign test gives p = 0.049, or 0.098 after correcting for the six
  comparisons tried. *(Corrected 2026-12-23: this said "p = 0.025", a one-sided value that
  wasn't labelled. See `holdout_protocol.md`.)*
- H1 said breakouts are "mainly a minutes story". Opportunity matters: the breakout rate is
  6 % on teams with the fewest open minutes and 15 % on teams with the most. But it adds less
  than player age and per-minute impact.

Reproduce:

```powershell
.venv\Scripts\python scripts\2026-12-12_pull_player_game_logs.py --start 1996
.venv\Scripts\python scripts\2026-12-09_backtest_breakout_model.py
```

Outputs go to git-ignored `data/outputs/h1/`. Code: `src/nba_fantasy/breakout_model.py`.

## Setup

- **Sample:** every player-season with ≥ 500 minutes, 1997-98 onward. 9,442 have a known outcome.
- **Target (label v1, predictive):** in *t+1*, fantasy points per game (FPG, NBA.com
  formula) rise ≥ 25 % **and** ≥ 5, with ≥ 40 games. Unlike the Phase 1 descriptive rate
  (14.0 %), players who get hurt, play < 40 games or leave the league count as **no**, since
  that is unknown at prediction time. Base rate **10.7 %**.
- **Feature set "stats" (13, from season *t* or earlier):** age, years in league, MPG,
  share of games played, FPG, fantasy points per 36, usage, TS%, PIE, has-previous-season
  flag, MPG and FPG trend from *t−1*, and the bounce-back gap (best earlier FPG minus FPG now).
- **Feature set "stats + opportunity" (17; added 2026-12-12):** the 13 above plus four
  features about the player's **opening-night team in *t+1*** (his last team in *t* if he
  doesn't play in *t+1*), built from 744,294 player-game logs:
  - `VACATED_MPG`: minutes other players logged for that team in *t* but who don't open
    *t+1* with it, per team game.
  - `INCOMING_MPG`: last-season minutes of players newly arrived on that team.
  - `NET_OPEN_MPG`: vacated minus incoming.
  - `CHANGED_TEAM`: he opens *t+1* on a new team.

  The prediction point therefore moves to **opening night** (offseason moves known).
- **Backtest:** rolling origin. For each test season 2008-09 … 2024-25, train only on
  seasons whose outcome was already known. No tuning on test seasons; default settings.

## Results (17 test seasons, 5,973 player-seasons, base rate 10.2 %)

| Model | AUC (pooled) | AUC (mean by season) | Beats age baseline | Beats same model without opportunity | Brier | Log loss | Precision@20 |
|---|---|---|---|---|---|---|---|
| Always the base rate | 0.500 | – | – | – | 0.0916 | – | 0.10 |
| **Age only** (baseline) | 0.711 | 0.717 | – | – | 0.087 | 0.304 | 0.27 |
| Logistic, stats | 0.786 | 0.788 | 17 / 17 | – | 0.083 | 0.281 | 0.34 |
| Boosting, stats | 0.772 | 0.773 | 17 / 17 | – | 0.084 | 0.286 | 0.35 |
| **Logistic, stats + opportunity** | **0.794** | **0.796** | **17 / 17** | **13 / 17** (two-sided p = 0.049; corrected 0.098) | **0.082** | **0.278** | **0.35** |
| Boosting, stats + opportunity | 0.782 | 0.783 | 16 / 17 | 12 / 17 (two-sided p = 0.14; corrected 0.14) | 0.083 | 0.282 | 0.35 |

**Breakout rate by net open minutes** (quintiles of team minutes per game opened up):
6.3 % → 9.0 % → 10.3 % → 10.4 % → **15.0 %**. Changing teams by itself doesn't help
(9.3 % vs 10.5 % for players who stay).

**Calibration (logistic with opportunity, by decile):** close through the 8th decile. The
top decile is still **overconfident**: it predicts 40 % and 33 % actually break out. Shrink
the top probabilities before showing them as odds.

## What drives it (logistic with opportunity, standardized coefficients; correlated features, so read as patterns, not causes)

| Feature | Coef | Reading |
|---|---|---|
| FPG (current production) | −1.35 | Room to grow: low current output makes a +25 % / +5 jump reachable |
| Age | −1.03 | Younger → more likely |
| PIE (all-round impact per minute) | +0.67 | Efficient in a small role → likely to earn more |
| FPG trend from *t−1* | −0.35 | A player who *just* jumped tends to regress, not jump again |
| Years in league | −0.30 | Early-career, beyond age alone |
| Games share, bounce-back gap | +0.2 each | Availability; injury bounce-backs do count |
| **Net open minutes, vacated minutes** | **+0.17, +0.13** | **Opportunity: minutes left behind on his team** |

So the profile is: **young, productive per minute, not yet given the minutes, on a team
that just lost rotation minutes.**

## 2026-27 watch list (fit on all known seasons; features from 2025-26 + opening night 2026-27)

Top of the blended (logistic + boosting, with opportunity) ranking: Gradey Dick, Mohamed
Diawara, Jase Richardson, Jared McCain, Hugo González, Jamison Battle, Carter Bryant,
Tidjane Salaün, Tyrese Proctor, Will Riley.

Opportunity moved some names: Terrence Shannon Jr. (58 open minutes in MIN) and Jaylen
Clark rose; Justin Edwards and Jabari Walker (PHI added minutes, −19) fell.

**Early look, not a test** (about 20 games in): **5 of the top 20** are already on pace by
the label rule (Jared McCain, Jamison Battle, Tyrese Proctor, Ja'Kobe Walter, Terrence
Shannon Jr.). The backtest implies about 7 by season's end. Re-check at the All-Star break.
Full list: `data/outputs/h1/watchlist_2026-27.csv`.

## Limits

- **Opportunity leaks a little.** A player counts as "vacated" if he misses all of *t+1*,
  and "opening-night team" is his first game, which can be later than opening night for an
  injured player. Season-long injuries are often, not always, known before the season.
- Rookies arriving bring 0 incoming minutes (the draft isn't modelled yet). That overstates
  open minutes on teams with high picks.
- The label is fantasy-flavoured (NBA.com FPG) and minutes-driven. A "skill" breakout (per-36
  at stable minutes) is a separate question (H2).
- Years in league is left-censored before about 2000 (the data starts in 1996-97).

## Next (in order of expected value)

1. **Draft slot** (nba_api `DraftHistory`): a talent prior for young players. It also fixes
   the rookie gap in incoming minutes (assign rookies minutes by pick).
2. **Position-aware opportunity:** vacated minutes at the player's position, not team-wide.
3. Shrink the top-decile probabilities (Platt or isotonic calibration inside the rolling fit).
4. Compare with the **label v2 skill breakout** (H2).
