# Aim 2 results: today's stars vs past stars (2026-12-19)

- **Method (fixed before results):** `era_comparison_method.md`
- **Code:** `src/nba_fantasy/eras.py`; run `scripts/2026-12-19_compare_eras.py` → `data/outputs/eras/`
- **Data:** NBA.com player totals 1951-52 to 2026-27 (25,053 player-seasons; 13,552 in the
  seasons' rotation pools); ages from our player table and, for 139 pre-1996 stars, NBA.com
  career pages; MVP voting from Basketball-Reference (62 seasons; 1967-68 to 1975-76 missing,
  those pages hold two MVP tables, NBA and ABA, and the parser doesn't read them yet).

## Verdict first

The two era adjustments agree with each other, but **neither passes the era-bias check**:
both still put far more recent seasons in the all-time top 100 than chance allows. So the
rankings below are honest about who dominated his peers most, but they can't settle "best
ever": recent stars sit further above the league's rotation than past stars did, and box
scores can't tell whether that's because they're better or because of how the modern game
uses them.

## The checks set in advance

**1. Era bias: fails.** Each decade's share of the all-time top-100 seasons vs its share of
pool seasons (ratio 1 = fair):

| Decade | 1950s | 1960s | 1970s | 1980s | 1990s | 2000s | 2010s | 2020s | χ² p |
|---|---|---|---|---|---|---|---|---|---|
| Core, z-score | 0.0 | 1.8 | 0.6 | 0.5 | 0.7 | 0.6 | 1.6 | **2.1** | < 0.001 |
| Core, translated | 0.0 | 1.6 | 0.5 | 0.7 | 0.5 | 0.7 | 1.5 | **2.1** | < 0.001 |
| Full, z-score | | | 0.6 | 0.5 | 1.0 | 0.7 | 1.2 | 1.9 | < 0.001 |
| Full, translated | | | 0.6 | 0.7 | 1.0 | 0.8 | 1.1 | 1.7 | 0.07 |

The per-stat spreads of the rotation barely changed (coefficient of variation of points per
36: 0.25-0.30 in every decade), but **the season's best score rose**: about 7 in the 1990s
and 2000s, 8.6 in the 2010s and 9.7 in the 2020s (core z). The top of the league pulled away
while the middle stayed put. That is the opposite of the "talent compression" idea (deeper
talent should make dominance harder). Two explanations fit and the box score can't separate
them: modern stars really are further ahead, or offences now funnel the ball through one
player (heliocentric offence), which inflates his per-minute numbers.

**2. Validity across eras: mostly passes for the core score.** Share of MVP winners in the
top 3 of their season on the core score: 1950s 60 %, 1960s 43 %, 1970s 100 % (4 seasons),
1980s 50 %, 1990s 70 %, 2000s 60 %, 2010s 90 %, 2020s 100 %. The full score does worse
(median MVP rank 7 in the 2000s). The misses are the known blind spots: Bill Russell (5th,
18th, 9th, 12th, 8th in his five MVP seasons; his value was defence), Allen Iverson
(2000-01, 29th), Derrick Rose (2010-11, 13th).

**3. The two adjustments agree.** Rank correlation of peaks between Method 1 (z-score) and
Method 2 (translation to 2025-26): 0.94 for the core score, 0.93 for the full score; 23 of
the core top 25 are the same. **Which stats count matters far more than how the era is
removed:** the core and full scores correlate only 0.23.

## Why the full score is not used for rankings

Adding steals, blocks and turnovers with equal weight lets shot-blocking centres swamp the
list: Mitchell Robinson, Daniel Gafford and Hassan Whiteside make the full top 25, and
Jalen Duren and Kel'el Ware make "today's stars". Blocks are heavily skewed, so an elite
shot-blocker gets an enormous z-score from one stat. The core score passes the MVP check
better, so it is the headline measure. Down-weighting or capping skewed stats is a fix to
test, not to slip in after seeing results.

## Peaks: best 3 consecutive seasons, core score

| # | z-score (Method 1) | Peak | Translated (Method 2) | Peak |
|---|---|---|---|---|
| 1 | Nikola Jokić (2023-26) | 9.99 | Nikola Jokić | 10.42 |
| 2 | Giannis Antetokounmpo (2018-21) | 8.86 | Giannis Antetokounmpo | 9.58 |
| 3 | Stephen Curry (2013-16) | 8.34 | James Harden | 8.80 |
| 4 | James Harden (2016-19) | 8.16 | Stephen Curry | 8.80 |
| 5 | Kevin Durant (2012-15) | 8.09 | Wilt Chamberlain | 8.44 |
| 6 | Joel Embiid (2021-24) | 8.04 | Joel Embiid | 8.43 |
| 7 | Kareem Abdul-Jabbar (1970-73) | 7.94 | LeBron James | 8.34 |
| 8 | LeBron James (2011-14) | 7.91 | Kevin Durant | 8.25 |
| 9 | Shaquille O'Neal (1997-2000) | 7.89 | Kareem Abdul-Jabbar | 8.04 |
| 10 | Wilt Chamberlain (1961-64) | 7.86 | Magic Johnson | 7.94 |

Michael Jordan is 16th on the core z-score (15th translated) and 5th on the full score.
His steals and his 1980s scoring against a deep league count for less in a composite that
rewards rebounds and assists as much as points. Larry Bird is 28th, Tim Duncan 35th.

## Today's stars, compared at the same age (core score)

Peak through the player's current age, ranked against every player at that age:

| Player | Age | Rank at that age | Ahead of him |
|---|---|---|---|
| Nikola Jokić | 31 | **1st** of 1,190 | none |
| Victor Wembanyama | 22 | **1st** of 297 | none |
| Stephen Curry | 38 | 3rd of 1,249 | Jokić, Antetokounmpo |
| Joel Embiid | 32 | 6th | Jokić, Antetokounmpo, Curry, Harden, Durant |
| Luka Dončić | 27 | 12th | Antetokounmpo, Durant, Jokić, Abdul-Jabbar, Chamberlain… |
| Shai Gilgeous-Alexander | 28 | 15th | Jokić, Antetokounmpo, Curry, Durant, Abdul-Jabbar… |

Given check 1, read these as "among the most dominant ever at that age", not "the best".
Wembanyama is 1st at 22 on both scores.

## What next

- **Fix the full score honestly:** cap each component's z-score (e.g. at 3) or weight
  components by how well they predict MVP voting, chosen on old seasons and tested on recent
  ones, then re-run all three checks.
- **Separate dominance from usage:** add usage (share of team plays) to see whether modern
  stars' margin is efficiency at high volume or volume alone.
- **Read the ABA-era MVP pages** (1967-68 to 1975-76) so the validity check has no gap.
