"""One-off: put the tracked-breakout models on the dashboard and into the docs.

Date: 2026-12-24. Inputs / outputs: the export script, dashboard page, newsletter.yml and docs
listed in EDITS, edited in place (each text must match once, or nothing is written).
Run: .venv/Scripts/python scripts/2026-12-24_apply_tracked_breakout_edits.py   (already applied)
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def watch_card(label: str, title: str, note: str, unit: str) -> str:
    return f'''      <div class="lab-card" id="watch-{label.replace("_", "-")}" data-embeddable>
        <h2>{title}</h2>
        <p class="lab-muted">{note}</p>
        <div class="lab-scroll" data-label="{label}"><table data-source="tracked_watch" data-row-key="key" aria-label="{title}">
          <thead><tr><th class="num" data-field="rank">#</th><th data-field="player">Player</th><th data-field="team">Team</th><th class="num" data-field="age">Age</th><th class="num" data-field="chance">Chance</th><th class="num" data-field="now">{unit} now</th><th class="num" data-field="needs">Needs</th><th data-field="on_pace">On pace</th></tr></thead>
          <tbody data-draw="trackedwatch"></tbody>
        </table></div>
      </div>
'''


BREAKOUT_INTRO = '''    <p>Two kinds of breakout are tracked: a <b>new career high</b> (a big jump to a level never reached before) and <b>skill</b> (much better per minute without playing more). Each has its own model, tested on 2009-10 to 2019-20 using only earlier seasons.</p>
    <p class="lab-muted">New career highs are fairly predictable, but mostly from two numbers: age and how big a jump the player needs. The full model adds a little. Skill breakouts are rare (about 1 player in 45) and close to a lottery: of the ten most likely each season, about one happened. Draft position added nothing to either once stats and age were known.</p>
'''

MODEL_CARD = '''    <div class="lab-card" id="auc-chart" data-embeddable>
      <h2>How well can each breakout be predicted?</h2>
      <p class="lab-muted">AUC: how often a real breakout is ranked above a non-breakout (0.5 is a coin flip). Top picks: the share of the 20 likeliest (new career high) or 10 likeliest (skill) each season that happened. The two-number rule was added after the first results.</p>
      <div class="lab-scroll"><table data-source="tracked_models" data-row-key="key" aria-label="Tracked breakout models">
        <thead><tr><th data-field="breakout">Breakout</th><th data-field="method">Method</th><th class="num" data-field="auc">AUC</th><th class="num" data-field="precision">Top picks right</th><th data-field="seasons">Model vs this rule, seasons</th></tr></thead>
        <tbody data-draw="trackedmodels"></tbody>
      </table></div>
    </div>
    <div class="lab-grid">
''' + watch_card("new_high", "2026-27 watch list: new career high",
                 "Chance of beating their best season by 25 % and 5 fantasy points a game. Chances are corrected to match past results. Now = as of December 9, 2026.",
                 "Fantasy pts") + \
    watch_card("skill", "2026-27 watch list: skill",
               "Chance of gaining 20 % and 5 fantasy points per 36 minutes, with minutes per game within 4 of last season's. Now = as of December 9, 2026.",
               "Per 36 min") + "    </div>\n"

DRAWINGS = '''  dash.draw('trackedmodels', (tb) => {
    const d = dash.data('tracked_models');
    if (d.status !== 'ok') { tb.replaceChildren(); return; }
    tb.replaceChildren(...d.data.map((r) => {
      const tr = document.createElement('tr');
      tr.dataset.key = r.key;
      if (r.used) tr.className = 'lab-strong';
      tr.append(td(r.breakout), td(r.method), td(FMT.auc(r.auc), 'num'), td(FMT.pct(r.precision), 'num'), td(r.seasons || '—'));
      return tr;
    }));
  });

  dash.draw('trackedwatch', (tb) => {
    const d = dash.data('tracked_watch');
    if (d.status !== 'ok') { tb.replaceChildren(); return; }
    const box = tb.closest('[data-label]');
    const one = (v) => (v == null ? '—' : d3.format('.1f')(v));
    tb.replaceChildren(...d.data.filter((r) => r.label === (box ? box.dataset.label : null)).map((r) => {
      const tr = document.createElement('tr');
      tr.dataset.key = r.key;
      if (r.on_pace === 'yes') tr.className = 'lab-strong';
      tr.append(td(String(r.rank), 'num'), td(r.player), td(r.team), td(FMT.int(r.age), 'num'),
        td(FMT.pct(r.chance), 'num'), td(one(r.now), 'num'), td(one(r.needs), 'num'), td(r.on_pace));
      return tr;
    }));
  });

'''

EXPORT_FN = '''def tracked_tables() -> dict[str, pd.DataFrame]:
    """New career high and Skill models (scripts/2026-12-24_backtest_tracked_breakouts.py)."""
    t = OUTS / "tracked"
    names = {"new_high": "New career high", "skill": "Skill"}
    methods = {"age_only": "Age only", "bounce_back": "Biggest drop per minute last season",
               "two_numbers": "Two numbers (age + the key gap)", "stats": "Model: stats",
               "stats_draft": "Model: stats + draft position"}
    m = pd.read_csv(t / "metrics.csv")
    m = m[m.model.isin(methods)].copy()
    per = pd.read_csv(t / "per_season.csv")
    used = m[m.used].set_index("label").model
    seasons = []
    for r in m.itertuples():
        g = per[per.label == r.label]
        d = g[used[r.label]] - g[r.model]
        seasons.append("" if r.used else f"{(d > 0).sum()} better, {(d < 0).sum()} worse")
    m = m.assign(key=m.label + " " + m.model, breakout=m.label.map(names), seasons=seasons,
                 method=m.model.map(methods), precision=m.precision_at_k)
    watch = []
    for label, base, now, rel in (("new_high", "CAREER_BEST_FPG", "FPG_NOW", 1.25),
                                  ("skill", "FP36", "FP36_NOW", 1.20)):
        w = pd.read_csv(t / f"watchlist_{label}.csv").head(20)
        watch.append(pd.DataFrame({
            "key": label + " " + w.RANK.astype(str), "label": label, "rank": w.RANK,
            "player": w.PLAYER_NAME, "team": w.TEAM_ABBREVIATION, "age": w.AGE, "chance": w.CHANCE,
            "now": w[now], "needs": (w[base] * rel).clip(lower=w[base] + 5),
            "on_pace": w.ON_PACE.map({True: "yes", False: "no"})}))
    return {"tracked_models": m[["key", "breakout", "method", "auc", "precision", "seasons", "used"]],
            "tracked_watch": pd.concat(watch)}


ERA_VARIANTS = {'''

DOC_RESULT = """# Predicting the two tracked breakouts: New career high and Skill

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

"""

FACT = """| 27 | 2026-12-24 | Once a player has a season behind them, draft position no longer helps predict a breakout | Adding draft slot and arriving rookies' minutes to a model with stats and age changed AUC by −0.001 for new career highs (4 seasons better, 7 worse) and −0.010 for skill breakouts (5 and 6) | `2026-12-24_backtest_tracked_breakouts.py` | Same players, seasons and model, with and without draft; each season predicted from earlier ones only | 11 test seasons; players with 500+ minutes, so high picks who never played aren't covered; "no gain seen" isn't proof of no effect | tentative |
"""

W, NL = "h1/watchlist_2026-27.csv", "tracked/watchlist_new_high.csv"
# (old, new) literal pairs; a pair whose first item starts with "re:" is a pattern
EDITS = {
    "scripts/2026-12-14_export_lab_dashboard.py": [
        ("ERA_VARIANTS = {", EXPORT_FN),
        ("**breakout_tables(), **era_tables()", "**breakout_tables(), **tracked_tables(), **era_tables()")],
    "references/lab_dashboard_page.html": [
        (r"re:(?<=<h2>Breakouts</h2>\n)    <p>.*?</p>\n", BREAKOUT_INTRO),
        (r're:    <div class="lab-card" id="auc-chart".*?(?=  </section>)', MODEL_CARD),
        (r"re:  dash\.draw\('watchtable'.*?\n  \}\);\n\n", DRAWINGS),
        (r"re:  // Breakout model AUC by test season\.\n  dash\.draw\('aucchart'.*?\n  \}\);\n\n", ""),
        ("The breakout model beats an age-only guess in", "The first breakout model (production) beats an age-only guess in")],
    "references/newsletter.yml": [
        (f'  - {{list: {W}, top: 50, rank_by: p_blend, reason: "Breakout watch list #{{rank}}"}}\n',
         f'  # since 2026-12-24 the watch lists are the tracked labels, not the H1 production model\n'
         f'  - {{list: {NL}, top: 50, rank_by: CHANCE, reason: "Breakout watch list #{{rank}}"}}\n'),
        (f"list: {W}, filter", f"list: {NL}, filter"), (f"list: {W}, max_age", f"list: {NL}, max_age")],
    "references/tracked_breakout_models.md": [
        ("# Predicting the two tracked breakouts: New career high and Skill\n\n", DOC_RESULT)],
    "references/factoids.md": [("| 26 | 2026-12-24 |", FACT + "| 26 | 2026-12-24 |")],
    "references/holdout_protocol.md": [
        ("- **Awards:** the features", "- **Tracked breakouts:** `predictions/2026-27_tracked_breakouts.csv` (2026-12-24), New career "
         "high and\n  Skill. Score in April 2027: AUC and precision at 20 / 10 of `chance` against `p_age`.\n"
         "- **Awards:** the features")],
    "CLAUDE.md": [
        ("**Breakout definition workshop (2026-12-13):**",
         "**Tracked breakout models (2026-12-24), now the main breakout models:** `tracked_breakouts.py`, method and "
         "results in `references/tracked_breakout_models.md`, outputs in `data/outputs/tracked/`. New career high: AUC "
         "0.89 vs 0.83 for age alone, but **age + jump needed gets 0.88**, so always give that comparison. Skill: 0.79, "
         "top-10 precision 9 %, nothing survives Holm: call it a lottery. Draft position added nothing and is out of both. "
         "Quote `CHANCE` (recalibrated). The dashboard watch lists and the Rising players tab use these, not H1.\n\n"
         "**Breakout definition workshop (2026-12-13):**"),
        (".venv\\Scripts\\python scripts\\2026-12-13_pull_bbref_awards.py",
         ".venv\\Scripts\\python scripts\\2026-12-24_pull_draft_history.py              # cached; one request\n"
         ".venv\\Scripts\\python scripts\\2026-12-24_backtest_tracked_breakouts.py      # tracked breakouts: backtest + watch "
         "lists -> data/outputs/tracked/ (before the export)\n"
         ".venv\\Scripts\\python scripts\\2026-12-13_pull_bbref_awards.py")],
    "README.md": [
        ("  Award voting 1996-97 to 2025-26 is pulled;",
         "  Each now has its own model ([references/tracked_breakout_models.md](references/tracked_breakout_models.md)):\n"
         "  new career highs are fairly predictable, mostly from age and the jump needed; skill breakouts barely are.\n"
         "  Award voting 1996-97 to 2025-26 is pulled;")],
    "references/CONTEXT.md": [
        ("- `early_races.md`:", "- `tracked_breakout_models.md`: models for New career high and Skill: method, results, watch lists\n- `early_races.md`:")],
    "src/CONTEXT.md": [
        ("- `nba_fantasy/era_robust.py`:", "- `nba_fantasy/tracked_breakouts.py`: New career high and Skill models: samples, draft features, recalibration\n- `nba_fantasy/era_robust.py`:")],
    "scripts/CONTEXT.md": [
        ("- `2026-12-24_era_v3_robustness.py`:",
         "- `2026-12-24_pull_draft_history.py`: every NBA draft pick, one request → `data/processed/draft_history.parquet`\n"
         "- `2026-12-24_backtest_tracked_breakouts.py`: New career high and Skill models: backtest and watch lists → `data/outputs/tracked/`\n"
         "- `2026-12-24_apply_tracked_breakout_edits.py`: one-off edits (already applied)\n"
         "- `2026-12-24_era_v3_robustness.py`:")],
}


def main() -> None:
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args()
    done = {}
    for name, edits in EDITS.items():
        t = (ROOT / name).read_text(encoding="utf-8")
        for old, new in edits:
            pat = old[3:] if old.startswith("re:") else re.escape(old)
            t, n = re.subn(pat, lambda _, new=new: new, t, flags=re.S)
            if n != 1:
                raise SystemExit(f"{name}: {n} matches for {old[:70]!r}")
        done[name] = t
    for name, t in done.items():
        (ROOT / name).write_text(t, encoding="utf-8")
        print("edited", name)


if __name__ == "__main__":
    main()
