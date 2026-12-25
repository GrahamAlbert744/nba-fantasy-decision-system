"""One-off: show the era v3 results (headline change, rank ranges) on the dashboard.

Purpose : edits the export script and the page's Eras tab. Date: 2026-12-24.
Inputs / outputs : scripts/2026-12-14_export_lab_dashboard.py and
          references/lab_dashboard_page.html, edited in place; each text must match exactly
          once or nothing is written
Run     : .venv/Scripts/python scripts/2026-12-24_apply_era_v3_edits.py   (already applied)
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPORT = ROOT / "scripts" / "2026-12-14_export_lab_dashboard.py"
PAGE = ROOT / "references" / "lab_dashboard_page.html"

ERA_EXPORT = '''def era_tables() -> dict[str, pd.DataFrame]:
    """Aim 2 v3 results (scripts/2026-12-24_era_v3_robustness.py) for the Eras tab."""
    e, v3 = OUTS / "eras_v2", OUTS / "eras_v3"
    c = pd.read_csv(v3 / "headline.csv")
    reg = pd.read_csv(ROOT / "references" / "variant_register.csv")
    held = reg[(reg.question == "era weights") & (reg.scope == "dev")].set_index("variant")
    c["label"] = c.variant.map(ERA_VARIANTS)
    c["passes"] = ((c.chi2_p >= 0.01) & (c.max_ratio <= 2)).map({True: "yes", False: "no"})
    c["worst"] = c.worst_decade.astype(str) + "s, " + c.max_ratio.round(2).astype(str) + "×"
    c["heldout"] = c.variant.map({v: f"{r.better} better, {r.worse} worse"
                                  for v, r in held.iterrows()}).fillna("")
    checks = c[["variant", "label", "chi2_p", "worst", "passes", "mvp_top3", "mvp_seasons", "heldout"]]
    b = pd.read_csv(e / "era_bias.csv")
    b = b[b.variant.isin(["CORE_V1", "CORE_CR", "FULL_V"])].copy()
    b["label"] = b.variant.map(ERA_VARIANTS)
    b["decade"] = b.DECADE.astype(str) + "s"
    b["key"] = b.variant + " " + b.decade
    bias = b[["key", "variant", "label", "decade", "DECADE", "ratio", "top_count", "pool_share"]]
    peaks = []
    for v in ["CORE_CR", "FULL_V"]:
        p = pd.read_csv(e / f"peaks_{v.lower()}.csv").head(20).copy()
        # sorted best first: of two players sharing a name, the star is the one in the top 20
        r = pd.read_csv(v3 / f"ranges_{v.lower()}.csv").drop_duplicates("PLAYER").set_index("PLAYER")
        p.insert(0, "rank", range(1, len(p) + 1))
        p["years"] = p.PEAK_START.map(season_label) + " to " + (p.PEAK_START + 2).map(season_label)
        p["range"] = p.PLAYER.map(rank_range(r))
        p["first"] = p.PLAYER.map(r["first"])
        p["variant"], p["key"] = v, v + " " + p["rank"].astype(str)
        peaks.append(p[["key", "variant", "rank", "PLAYER", "PEAK", "years", "range", "first"]].rename(
            columns={"PLAYER": "player", "PEAK": "peak"}))
    t = pd.read_csv(v3 / "today_ranges.csv")
    t = t[t.variant == "CORE_CR"].copy()
    t["range"] = t.PLAYER.map(rank_range(t.set_index("PLAYER")))
    s = pd.read_parquet(e / "season_scores.parquet")
    s = s[(s.SEASON_START == 2026) & s.IN_POOL].set_index("PLAYER")
    t["so_far"], t["gp_so_far"] = t.PLAYER.map(s.CORE_CR), t.PLAYER.map(s.GP)
    t = t.rename(columns={"PLAYER": "player", "AGE": "age", "published": "rank_at_age"})
    t = t[["player", "age", "rank_at_age", "range", "so_far", "gp_so_far"]]
    w = pd.read_csv(e / "weights.csv").set_index("score").loc["FULL"].dropna()
    weights = pd.DataFrame({"stat": w.index, "label": w.index.map(ERA_STATS), "weight": w.values})
    return {"era_checks": checks, "era_bias": bias, "era_peaks": pd.concat(peaks),
            "era_today": t, "era_weights": weights.sort_values("weight", ascending=False)}


def rank_range(r: pd.DataFrame) -> pd.Series:
    """'1 to 4': the 5th to 95th percentile of each player's rank."""
    return r["low"].astype(int).astype(str) + " to " + r["high"].astype(int).astype(str)


'''

NEW_HEAD = '<thead><tr><th class="num" data-field="rank">#</th><th data-field="player">Player</th><th data-field="years">Seasons</th><th class="num" data-field="peak">Peak</th><th class="num" data-field="range">Likely rank</th><th class="num" data-field="first">Ranked #1</th></tr></thead>'


def card(cid: str, title: str, note: str, variant: str, label: str) -> str:
    return f'''      <div class="lab-card" id="{cid}" data-embeddable>
        <h2>{title}</h2>
        <p class="lab-muted">{note}</p>
        <div class="lab-scroll" data-variant="{variant}"><table data-source="era_peaks" data-row-key="key" aria-label="{label}">
          {NEW_HEAD}
          <tbody data-draw="peaktable"></tbody>
        </table></div>
      </div>
'''


def replace(t: str, pattern: str, new: str) -> str:
    t, n = re.subn(pattern, lambda _: new, t, flags=re.S)
    if n != 1:
        raise SystemExit(f"{n} matches for {pattern[:70]!r}")
    return t


def main() -> None:
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args()
    x = EXPORT.read_text(encoding="utf-8")
    x = replace(x, r"def era_tables\(\).*?(?=def news_tables)", ERA_EXPORT)
    x = replace(x, r'"Core, capped \+ re-standardised"', '"Core, capped + re-standardised (headline)"')
    x = replace(x, r'"Full, vote-weighted \(headline\)"', '"Wider, vote-weighted"')
    x = x.replace('"Full, ', '"Wider, ')
    p = PAGE.read_text(encoding="utf-8")
    p = replace(p, r"(?<=<h2>Today's stars against past stars</h2>\n)    <p>.*?</p>\n",
        '''    <p>Each season, every player is measured against that season's rotation (the top 8 per team by minutes), per 36 minutes, so pace, scoring level and league size drop out. Rankings use complete seasons only, through 2025-26.</p>
    <p>Exact ranks are shakier than they look, so each player now has a <b>likely rank</b>: where they land in 90 % of 1,000 re-rankings that vary the luck in the stats, the size of the comparison pool, the cap on any one stat, the weights, the length of a peak (3 to 5 seasons), and a discount for 1967-76 seasons, when the ABA had part of the talent.</p>
    <p class="lab-muted">The headline score changed on 2026-12-24. Chosen only on seasons to 2019-20, the simpler four-stat score put the real MVP in its season's top 3 slightly more often than the wider one (18 of 24 seasons against 16), so the choice was close. Both are shown, because which stats you count matters more than anything else here: Michael Jordan is 7th on one and 3rd on the other.</p>
''')
    p = replace(p, r'      <div class="lab-card" id="era-peaks-headline".*?(?=    </div>\n    <div class="lab-card" id="era-today")',
        card("era-peaks-headline", "Best 3-season peaks, headline score",
             "From 1951-52: points, rebounds, assists and shooting efficiency, equally weighted. Peak = standard deviations above the season's average rotation player.",
             "CORE_CR", "Top peaks, headline score")
        + card("era-peaks-core", "Best 3-season peaks, wider score",
               "From 1977-78: adds steals, blocks and turnovers, and weights each stat by how much it moved MVP voting before 1996.",
               "FULL_V", "Top peaks, wider score"))
    p = replace(p, r'      <p class="lab-muted">Top 12 of 2025-26 on the headline score\..*?</p>',
        '''      <p class="lab-muted">Top 12 of 2025-26 on the headline score. Each player's peak up to their 2025-26 age, ranked against every player's peak up to that same age, on complete seasons only. "2026-27 so far" is this season's score after about 25 games: shown for interest, not ranked.</p>''')
    p = replace(p, r'<th class="num" data-field="of">Of</th><th data-field="ahead">Ahead of him</th>',
                '<th class="num" data-field="range">Likely rank</th>')
    p = replace(p, r"td\(d3\.format\(','\)\(r\.of\), 'num'\), td\(r\.ahead \|\| '—'\)", "td(r.range, 'num')")
    p = replace(p, r"td\(r\.years\), td\(FMT\.two\(r\.peak\), 'num'\)\)",
                "td(r.years), td(FMT.two(r.peak), 'num'), td(r.range, 'num'), "
                "td(r.first < 0.005 ? '—' : FMT.pct(r.first), 'num'))")
    p = replace(p, r'Fixed, all history</span>', 'Headline</span>')
    p = replace(p, r'data-sw="1"></span>Headline</span></div>\n        <div class="lab-chart" data-draw="biaschart"',
                'data-sw="1"></span>Wider</span></div>\n        <div class="lab-chart" data-draw="biaschart"')
    p = replace(p, r"Headline score weights, fitted", "Weights in the wider score, fitted")
    p = replace(p, r"The held-out test compares vote weights with equal weights on 1996-97 to 2025-26, seasons the weights never saw\.",
                "MVP in top 3 and the held-out vote test use 1996-97 to 2019-20, which the weights never saw. The version that passes and has the best MVP rate is the headline.")
    p = replace(p, r"r\.variant === 'FULL_V' \|\| r\.variant === 'CORE_CR'", "r.variant === 'CORE_CR'")
    EXPORT.write_text(x, encoding="utf-8")
    PAGE.write_text(p, encoding="utf-8")
    print("edited", EXPORT.name, PAGE.name)


if __name__ == "__main__":
    main()
