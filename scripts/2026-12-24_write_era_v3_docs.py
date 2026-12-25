"""One-off: add the era v3 results to the write-up, factoids, CLAUDE.md, README and CONTEXT files.

Date: 2026-12-24. Inputs / outputs: those files, edited in place (each text must match once,
or nothing is written). Run: .venv/Scripts/python scripts/2026-12-24_write_era_v3_docs.py
(already applied).
"""
from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

RESULT = """## v3 (2026-12-24): how far can the rankings be trusted?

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

"""

FACTOIDS = """| 26 | 2026-12-24 | Nikola Jokić's 3-season peak is top 5 of all time however you count it | Top 5 in 98-99 % of 1,000 re-rankings on two different scores, and #1 in 58 % (four core stats, 1951-52 on) or 42 % (wider score, 1977-78 on); no other player's lead is as firm | `2026-12-24_era_v3_robustness.py` | Era-adjusted within season; draws vary luck, pool, cap, weights and peak length, and discount 1967-76 seasons | Regular-season box score only; O'Neal, Chamberlain and Robertson still beat him in 15-19 % of draws | solid |
| 25 | 2026-12-24 | The ABA merger was the one expansion that made the NBA harder | Returning rotation players' scores usually rise when teams are added (p < 0.001), but fell 0.23 s.d. in 1976-77, the biggest drop of 68 season pairs (usual change −0.02) | same | Same players before and after; scores relative to each season's rotation | One event; ageing isn't modelled, though it applies to every season pair | solid |
"""

EDITS = {
    "references/era_comparison.md": [("## v2 (2026-12-20): the fixed score", RESULT + "## v2 (2026-12-20): the fixed score")],
    "references/factoids.md": [("| 24 | 2026-12-24 |", FACTOIDS + "| 24 | 2026-12-24 |")],
    "CLAUDE.md": [
        ("**Lab dashboard (2026-12-14):**",
         "**Aim 2 v3 (2026-12-24), supersedes v2's headline and single ranks:** `era_robust.py` + "
         "`scripts/2026-12-24_era_v3_robustness.py` → `data/outputs/eras_v3/`. Headline chosen on seasons to "
         "2019-20 = **Core, capped + re-standardised** (MVP top-3 in 18 of 24 seasons vs 16 for Full, V: close, so "
         "show both). 1,000 re-rankings give each rank a range: **quote the range, and say \"A above B\" only if it "
         "holds in 90 % of draws** (`pairs.csv`). Jokić 1st (range 1-4; #1 in 58 %); Wembanyama at age 22: 9th (2-16) "
         "on the headline, 3rd (2-4) on the wider score. Expansion inflates scores; the ABA merger lowered them "
         "0.23 s.d., so 1967-76 seasons are flattered.\n\n**Lab dashboard (2026-12-14):**"),
        ("rerun the backtests and `2026-12-20_compare_era_fixes.py`, then",
         "rerun the backtests, `2026-12-20_compare_era_fixes.py` and `2026-12-24_era_v3_robustness.py`, then"),
        (".venv\\Scripts\\python scripts\\2026-12-20_pull_espn_news.py",
         ".venv\\Scripts\\python scripts\\2026-12-24_era_v3_robustness.py                # Aim 2 v3: rank ranges, "
         "league strength (about 1 min; run after v2) -> data/outputs/eras_v3/\n"
         ".venv\\Scripts\\python scripts\\2026-12-20_pull_espn_news.py"),
    ],
    "README.md": [
        ("after fixing the era bias (v2), Jokić's 3-season peak is 2nd of all time on the headline score (behind "
         "David Robinson, ahead of Jordan) and 1st on the all-history score. Wembanyama is 3rd through age 22 on "
         "complete seasons (corrected 2026-12-21: an earlier run counted the partial 2026-27 season and ranked him 1st).",
         "Jokić's 3-season peak is top 5 of all time in 98-99 % of 1,000 re-rankings, and most likely 1st (58 %, on "
         "points, rebounds, assists and efficiency since 1951-52). Most other all-time orderings are too close to "
         "call. Wembanyama is 9th through age 22 on that score (likely 2nd-16th) and 3rd on one that counts blocks.")],
    "references/CONTEXT.md": [
        ("- `era_comparison.md`: Aim 2 results: checks, peaks,",
         "- `era_comparison.md`: Aim 2 results: rank ranges and league strength (v3), checks, peaks,")],
    "src/CONTEXT.md": [
        ("- `nba_fantasy/early_races.py`:",
         "- `nba_fantasy/era_robust.py`: era v3: expansion and merger tests, luck in a season score, rank ranges\n"
         "- `nba_fantasy/early_races.py`:")],
    "scripts/CONTEXT.md": [
        ("- `2026-12-24_pull_checkpoint_seasons.py`:",
         "- `2026-12-24_era_v3_robustness.py`: era score v3: headline choice, league strength, rank ranges → `data/outputs/eras_v3/`\n"
         "- `2026-12-24_apply_era_v3_edits.py`, `2026-12-24_write_era_v3_docs.py`: one-off edits (already applied)\n"
         "- `2026-12-24_pull_checkpoint_seasons.py`:")],
}


def main() -> None:
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args()
    done = {}
    for name, edits in EDITS.items():
        t = (ROOT / name).read_text(encoding="utf-8")
        for old, new in edits:
            if t.count(old) != 1:
                raise SystemExit(f"{name}: {t.count(old)} matches for {old[:60]!r}")
            t = t.replace(old, new)
        done[name] = t
    for name, t in done.items():
        (ROOT / name).write_text(t, encoding="utf-8")
        print("edited", name)


if __name__ == "__main__":
    main()
