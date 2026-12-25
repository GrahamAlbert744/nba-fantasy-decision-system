# Aim 2 results: today's stars vs past stars (2026-12-19)

- **Method (fixed before results):** `era_comparison_method.md`
- **Code:** `src/nba_fantasy/eras.py`; run `scripts/2026-12-19_compare_eras.py` → `data/outputs/eras/`
- **Data:** NBA.com player totals 1951-52 to 2026-27 (25,053 player-seasons; 13,552 in the
  seasons' rotation pools); ages from our player table and, for 139 pre-1996 stars, NBA.com
  career pages; MVP voting from Basketball-Reference (62 seasons; 1967-68 to 1975-76 missing,
  those pages hold two MVP tables, NBA and ABA, and the parser doesn't read them yet).

## v3 (2026-12-24): how far can the rankings be trusted?

Plan written before running: `era_comparison_method.md`, "v3 robustness". Run
`scripts/2026-12-24_era_v3_robustness.py` → `data/outputs/eras_v3/`. This section replaces
v2's single ranks and its choice of headline.

**1. The headline score changes to Core, C + R** (points, rebounds, assists, shooting
efficiency, equal weights, 1951-52 on). On 1996-97 to 2019-20 it puts the MVP in its season's
top 3 in 18 of 24 seasons, against 16 for Full, V, and both pass the bias check. That is a
two-season gap, so the choice is close, and the v2 results were already known. Full, V stays
as the companion: its vote weights still beat equal weights on the full score (14 seasons
better, 0 worse), but that lifts it to second, not first.

**2. League strength matters, in both directions.**
- **Expansion flatters stars.** In seasons when the league added teams, returning rotation
  players' scores rose (slope 0.72 per unit of log growth, about +0.07 s.d. for 10 % more
  teams; p < 0.001, 67 season pairs). Part of this is built in: more teams means a deeper pool.
- **The ABA merger did the opposite.** In 1976-77 the league grew by four teams, yet returning
  players' scores fell 0.23 s.d., against 0.02 in an ordinary year: the largest drop of all
  68 pairs. The pre-merger NBA was missing real talent, so 1967-76 seasons are flattered by
  about 0.2 s.d. That discount is in half of the draws below.

**3. Rank ranges** (5th to 95th percentile of 1,000 draws)

| Headline (Core, C + R) | Published | Likely rank | Ranked #1 | | Wider (Full, V) | Published | Likely rank | Ranked #1 |
|---|---|---|---|---|---|---|---|---|
| Nikola Jokić | 1 | 1-4 | 58 % | | David Robinson | 1 | 1-6 | 22 % |
| Shaquille O'Neal | 2 | 1-11 | 13 % | | Nikola Jokić | 2 | 1-5 | 42 % |
| Kareem Abdul-Jabbar | 3 | 2-14 | 5 % | | Michael Jordan | 3 | 1-5 | 24 % |
| Karl Malone | 4 | 3-15 | 0 % | | Shaquille O'Neal | 4 | 1-8 | 11 % |
| Giannis Antetokounmpo | 5 | 3-12 | 0 % | | LeBron James | 5 | 3-9 | 0 % |
| LeBron James | 6 | 2-14 | 1 % | | Kareem Abdul-Jabbar | 6 | 3-10 | 1 % |
| Michael Jordan | 7 | 6-33 | 0 % | | Kevin Garnett | 7 | 4-11 | 0 % |
| Wilt Chamberlain | 10 | 1-17 | 7 % | | *starts in 1977-78* | | | |
| Oscar Robertson | 14 | 1-28 | 14 % | | | | | |

- **Jokić's place is the solid finding:** top 5 in 98-99 % of draws on both scores. On the headline
  score he beats every other top-15 player in at least 90 % of draws except O'Neal (81 %),
  Robertson (84 %) and Chamberlain (85 %). So "#1" is likely, not settled.
- **Most other orderings aren't settled:** only 25 of 105 pairs in the headline top 15 hold in
  90 % of draws (66 of 105 on the wider score). Don't quote exact ranks past Jokić.
- **Robinson, Jokić, Jordan and O'Neal can't be separated** on the wider score.
- **Which stats you count matters most.** Robinson is 1st on one score and 16th on the other;
  Jordan 3rd and 7th; Olajuwon 9th and 38th. Peak length, cap and pool size mostly move a top-6
  player by a few places, though Jordan falls from 7th to 18th on the headline score with a
  fixed pool.

**Today's stars at the same age** (headline score, complete seasons)

| Player | Age | Published | Likely rank |
|---|---|---|---|
| Nikola Jokić | 31 | 1st | 1-4 |
| Victor Wembanyama | 22 | 9th | 2-16 |
| Jalen Duren | 22 | 8th | 3-27 |
| Stephen Curry | 38 | 9th | 4-35 |
| Joel Embiid | 32 | 14th | 7-26 |
| Luka Dončić | 27 | 18th | 8-36 |
| Shai Gilgeous-Alexander | 27 | 21st | 13-69 |

Wembanyama is 3rd at his age (range 2-4) on the wider score, which counts blocks. Quote both.

**Limits:** the ranges cover the choices listed, not what the box score misses (defence,
playoffs, teammates). Luck is measured on 1996-2020 game logs and assumed the same earlier.
ABA seasons themselves aren't counted, so Julius Erving and Artis Gilmore are under-rated.
The 1977-78 pair also shows a large drop (−0.14), so the merger effect may be bigger than the
discount used.

## v2 (2026-12-20): the fixed score passes the era-bias check

> **Correction (2026-12-21, after an independent review):** the first v2 run let the
> season under way (2026-27, about 25 games) into the bias check, the peaks and the
> same-age ranks. A quarter-season per-36 line is too noisy to rank against full careers,
> and it was carrying one headline: Wembanyama's 27-game 2026-27 score (4.31) made his
> peak 3.44, #10 all-time and "1st through age 22". On complete seasons only (through
> 2025-26) his peak is 2.75, about 30th, and he is **3rd** through 22, behind Shaquille
> O'Neal and Magic Johnson. The tables below are the corrected run; the headline variant,
> the all-history top 15 and Jokić's place did not change. The 2026-27 season now appears
> only as a "so far" column, unranked.

Three fixes, written into `era_comparison_method.md` before running
(`scripts/2026-12-20_compare_era_fixes.py` → `data/outputs/eras_v2/`): cap each stat's
z-score at 3 (C), re-standardise each season's composite (R), and weight the stats by how
well they predicted MVP voting **before 1996-97** (V).

| Variant | χ² p | Worst decade (× its share) | Passes bias check | MVP winner in top 3 |
|---|---|---|---|---|
| Core, v1 | < 0.001 | 2020s, 2.03 | no | 69 % (62 seasons) |
| Core, capped (C) | < 0.001 | 2020s, 2.13 | no | 69 % |
| **Core, C + R** | 0.06 | 1960s, 1.78 | **yes** | 69 % |
| Core, vote weights (V) | 0.02 | 1960s, 2.10 | no (and fails its held-out test) | 69 % |
| Full, v1 | < 0.001 | 2020s, 2.04 | no | 57 % (49 seasons) |
| Full, C | 0.02 | 2020s, 1.74 | yes | 57 % |
| Full, C + R | 0.33 | 1990s, 1.36 | yes | 57 % |
| **Full, V** | 0.12 | 1990s, 1.46 | **yes** | **71 %** |

The MVP top-3 rates cover every voted season, including the pre-1996 seasons the vote
weights were fitted on, so the 71 % flatters Full, V; the fair comparison is the held-out
test below. The bias check is also gentler than it looks: re-standardising gives every
season the same mean and spread, so passing it partly reflects that choice (it assumes
talent is spread the same way in every era), and the same players fill many of the top-100
seasons, which the chi-square treats as independent. Read "passes" as "no decade stands
out", not as proof the score is era-neutral.

- **Re-standardising fixed the era bias.** The 2020s drop from 2.0× to 1.3× their share of
  the top-100 seasons. Re-standardising is a straight-line change within each season, so it
  can't change who ranks where *inside* a season (the MVP column doesn't move). It only
  changes how seasons compare with each other. Most of v1's tilt toward recent seasons came
  from stats moving together: today's stars score, rebound and pass at once, so their *sum*
  of z-scores grows even though no single stat spread out.
- **Vote weights help the full score and hurt the core one,** tested on 1996-97 to 2025-26,
  seasons the weights never saw. Full: the MVP winner ranks higher than under equal weights
  in 16 seasons and lower in 1 (p < 0.001), top-3 rate 73 % vs 57 %. Core: 6 better, 9
  worse, so V is dropped for the core score, as the rule said in advance.
- **The weights** (rescaled to sum to the number of stats; full score): points 1.68,
  assists 1.52, rebounds 1.32, blocks 0.73, avoiding turnovers 0.72, steals 0.55, shooting
  efficiency 0.49. Voters care most about volume, least about efficiency. So the headline
  score partly means "what MVP voters value", a choice to keep in mind.
- **Headline by the rule fixed in advance: Full, V** (passes the bias check, best MVP top-3
  rate). It starts in 1977-78, when steals, blocks and turnovers begin. **Core, C + R**
  covers the whole history and is the companion for players before 1977-78.

### Peaks (best 3 consecutive seasons), fixed scores

| # | Full, V (1977-78 on) | Peak | Core, C + R (1951-52 on) | Peak |
|---|---|---|---|---|
| 1 | David Robinson (1993-96) | 4.19 | Nikola Jokić (2023-26) | 4.23 |
| 2 | Nikola Jokić (2023-26) | 4.08 | Shaquille O'Neal (1999-2002) | 3.93 |
| 3 | Michael Jordan (1988-91) | 4.02 | Kareem Abdul-Jabbar (1970-73) | 3.77 |
| 4 | Shaquille O'Neal (1999-2002) | 3.95 | Karl Malone (1996-99) | 3.72 |
| 5 | LeBron James (2007-10) | 3.88 | Giannis Antetokounmpo (2018-21) | 3.70 |
| 6 | Kareem Abdul-Jabbar (1977-80) | 3.74 | LeBron James (2011-14) | 3.68 |
| 7 | Kevin Garnett (2002-05) | 3.67 | Michael Jordan (1988-91) | 3.47 |
| 8 | Giannis Antetokounmpo (2019-22) | 3.59 | Kevin Durant (2012-15) | 3.46 |
| 9 | Hakeem Olajuwon (1992-95) | 3.58 | Stephen Curry (2013-16) | 3.43 |
| 10 | Karl Malone (1995-98) | 3.40 | Wilt Chamberlain (1965-68) | 3.43 |

Scores are now in standard deviations above the season's average rotation player. Jordan
moves from 16th (v1) to 3rd on the headline score; Curry falls from 3rd to 21st, because
the vote weights value his efficiency least. Jokić is in the top 2 on both scores.

### Today's stars at the same age, headline score (Full, V)

Complete seasons through 2025-26; age is the player's age in 2025-26. "So far" is his
2026-27 score after about 25 games, shown for interest and not ranked.

| Player | Age | Rank at that age | Ahead of him | 2026-27 so far |
|---|---|---|---|---|
| Nikola Jokić | 31 | **2nd** of 1,093 | David Robinson | 2.63 (25 games) |
| Victor Wembanyama | 22 | **3rd** of 279 | O'Neal, Magic Johnson | 4.31 (27 games) |
| Shai Gilgeous-Alexander | 27 | 10th | Jordan, James, O'Neal, Antetokounmpo, Robinson… | 1.73 |
| Joel Embiid | 32 | 11th | Robinson, Jokić, Jordan, O'Neal, Abdul-Jabbar… | 1.22 |
| Luka Dončić | 27 | 17th | Jordan, James, O'Neal, Antetokounmpo, Robinson… | 2.56 |

**Verdict v2:** with the era bias removed, Jokić still ranks with the greatest: his peak is
2nd of all time on the headline score (1st on the core score). Wembanyama is 3rd through
age 22 on complete seasons, and his start to 2026-27 is the best single-season pace on the
board, but a quarter-season can't carry an all-time claim; check again after the season.
The rest of today's stars are very good but not yet historic. What still isn't measured: defence beyond steals and
blocks, playoffs, and team context.

---

## v1 (2026-12-19), kept for the record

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

Peak through the player's current age, ranked against every player at that age. (v1 counted
the partial 2026-27 season; see the correction at the top. Superseded by v2.)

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
