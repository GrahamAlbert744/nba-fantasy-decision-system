# H1: breakout model vs the age-only baseline (backtest, 2026-12-09)

**Question:** using only what is known at the end of season *t*, can a model pick next
season's breakouts better than "young players break out more"?

**Verdict: yes, modestly.** Both models beat the age baseline in **all 17** test seasons.
About one in three players on a top-20 list breaks out, against one in ten at random and a
bit over one in four for age alone. H1 as written ("a *projected minutes* jump predicts
breakouts") is only partly tested, because we have no minutes projections yet; see "Next".

Reproduce: `.venv\Scripts\python scripts\2026-12-09_backtest_breakout_model.py`
(outputs in git-ignored `data/outputs/h1/`). Code: `src/nba_fantasy/breakout_model.py`.

## Setup

- **Sample:** every player-season with ≥ 500 minutes, 1997-98 onward. 9,442 have a known outcome.
- **Target (v1-predictive):** in *t+1*, fantasy points per game (FPG, NBA.com formula) rise
  ≥ 25 % **and** ≥ 5, with ≥ 40 games. Unlike the Phase 1 descriptive rate (14.0 %), players
  who get hurt, play < 40 games or leave the league count as **no**, since that is unknown
  at prediction time. Base rate **10.7 %**.
- **Features (13, all from season *t* or earlier):** age, years in league, MPG, share of
  games played, FPG, fantasy points per 36, usage, TS%, PIE, has-previous-season flag,
  MPG and FPG trend from *t−1*, and the bounce-back gap (best earlier FPG minus FPG now).
- **Backtest:** rolling origin. For each test season 2008-09 … 2024-25, train only on
  seasons whose outcome was already known. No tuning on test seasons; default settings.

## Results (17 test seasons, 5,973 player-seasons, base rate 10.2 %)

| Model | AUC (pooled) | AUC (mean by season) | Beats baseline AUC | Brier | Log loss | Precision@20 |
|---|---|---|---|---|---|---|
| Always the base rate | 0.500 | – | – | 0.0916 | – | 0.10 |
| **Age only** (baseline) | 0.711 | 0.717 | – | 0.087 | 0.304 | 0.27 |
| **Logistic regression** | **0.786** | **0.788** | **17 / 17** | **0.083** | **0.281** | 0.34 |
| Gradient boosting | 0.772 | 0.773 | 17 / 17 | 0.084 | 0.286 | **0.35** |

**Calibration (logistic, by decile):** close through the 8th decile. The top decile is
**overconfident**: it predicts 38 % and 32 % actually break out. Shrink the top probabilities
before showing them as odds.

## What drives it (logistic, standardized coefficients; correlated features, so read as patterns, not causes)

| Feature | Coef | Reading |
|---|---|---|
| FPG (current production) | −1.41 | Room to grow: low current output makes a +25 % / +5 jump reachable |
| Age | −1.03 | Younger → more likely |
| PIE (all-round impact per minute) | +0.65 | Efficient in a small role → likely to earn more |
| FPG trend from *t−1* | −0.33 | A player who *just* jumped tends to regress, not jump again |
| Years in league | −0.29 | Early-career, beyond age alone |
| MPG, games share, bounce-back gap | +0.2 each | Some opportunity signal; injury bounce-backs do count |

So the profile is: **young, productive per minute, and not yet given the minutes.**
Phase 1 found breakouts gain +8 minutes per game. The model can only see the conditions for
that, not the minutes themselves.

## 2026-27 watch list (fit on all known seasons; features from 2025-26)

Top of the blended (logistic + boosting) ranking: Jase Richardson, Mohamed Diawara, Gradey
Dick, Carter Bryant, Hugo González, Jamison Battle, Jared McCain, Justin Edwards, Ronald
Holland II, Tidjane Salaün.

**Early look, not a test** (about 20 games in): Jamison Battle, Jared McCain, Ja'Kobe Walter
and Tyrese Proctor are already on pace by the v1 rule, and Dylan Harper (#23) is too. Four of
the top 20 are on pace now, against the roughly 7 that the backtest precision implies by
season's end. Re-check at the All-Star break. Full list: `data/outputs/h1/watchlist_2026-27.csv`.

## Limits

- No minutes **projection**, team context (minutes vacated by trades or free agency), draft
  slot or injury detail. These are the most likely sources of the next gain.
- The breakout label is fantasy-flavoured (NBA.com FPG) and minutes-driven. A "skill"
  breakout (per-36 at stable minutes) is a separate question (H2).
- Years in league is left-censored before about 2000 (the data starts in 1996-97).

## Next (in order of expected value)

1. **Vacated-minutes feature:** a team's MPG from players who left before *t+1* (needs
   rosters by season, which `nba_api` has). This tests the "opportunity" story directly.
2. **Draft slot** (nba_api `DraftHistory`): a prior on talent for young players.
3. Shrink the top-decile probabilities (Platt or isotonic calibration inside the rolling fit).
4. Compare with the **v2 skill-breakout** label (H2).
