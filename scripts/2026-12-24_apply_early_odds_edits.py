"""One-off: wire the tested early-season odds into the replay script, export and dashboard page.

Purpose : after the first replay run (references/early_races.md): report both scorers' odds,
          reuse the replay scores instead of recomputing them, and show tested odds on the
          dashboard. Date: 2026-12-24.
Inputs / outputs : scripts/2026-12-24_replay_early_races.py, src/nba_fantasy/early_races.py,
          scripts/2026-12-14_export_lab_dashboard.py, references/lab_dashboard_page.html,
          edited in place; each text must match the expected number of times or nothing is written
Run     : .venv/Scripts/python scripts/2026-12-24_apply_early_odds_edits.py
"""
from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPLAY = ROOT / "scripts" / "2026-12-24_replay_early_races.py"
LIB = ROOT / "src" / "nba_fantasy" / "early_races.py"
EXPORT = ROOT / "scripts" / "2026-12-14_export_lab_dashboard.py"
PAGE = ROOT / "references" / "lab_dashboard_page.html"

EDITS = {
    LIB: [("    return np.log(np.exp(z).sum(axis=1)) - np.log(np.exp(z[:, won]).sum(axis=1))",
           "    with np.errstate(divide=\"ignore\"):  # a hopeless winner at a low temperature: infinite loss\n"
           "        return np.log(np.exp(z).sum(axis=1)) - np.log(np.exp(z[:, won]).sum(axis=1))", 1)],
    REPLAY: [
        ("summary, per, regs, early_tables = [], [], [], {}",
         "summary, per, regs, early_tables, replays = [], [], [], {}, {}", 1),
        ("            scored = replay(award, mark, final, early)\n",
         "            scored = replays[award, mark] = replay(award, mark, final, early)\n", 1),
        ("""        train = early if use[award] == "refit" else t.dropna(subset=["won"])
        now["score"] = fit(train, f).decision_function(now[f])
        # temperature and in-pool rate from the out-of-fold scores of every dev season
        oof = replay(award, 25, table(award, past, linked).dropna(subset=["won"]), early)
        past_races = [(g[use[award]].to_numpy(float), g.won.to_numpy(bool))
                      for _, g in oof.groupby("SEASON_START")]
        temp, rate = fit_temperature(past_races), in_pool_rate(past_races)
        now["raw_odds"] = softmax(now.score.to_numpy())
        now["tested_odds"] = softmax(now.score.to_numpy(), temp) * rate
        now["award"] = award
        rows.append(now.sort_values("score", ascending=False)
                    [["award", "PLAYER_NAME", "raw_odds", "tested_odds"]].head(12))
        choice.append({"award": award, "scorer": use[award], "temperature": temp,
                       "in_pool_rate": rate})
""",
         """        # temperature and in-pool rate come from the out-of-fold scores of every dev season
        for name, train in (("model", t.dropna(subset=["won"])), ("refit", early)):
            races = [(g[name].to_numpy(float), g.won.to_numpy(bool))
                     for _, g in replays[award, 25].groupby("SEASON_START")]
            temp, rate = fit_temperature(races), in_pool_rate(races)
            x = fit(train, f).decision_function(now[f])
            now[f"raw_{name}"], now[f"tested_{name}"] = softmax(x), softmax(x, temp) * rate
            choice.append({"award": award, "scorer": name, "used": name == use[award],
                           "temperature": temp, "in_pool_rate": rate})
        now["award"], now["tested_odds"] = award, now[f"tested_{use[award]}"]
        rows.append(now.sort_values("tested_odds", ascending=False)
                    [["award", "PLAYER_NAME", "tested_odds", "tested_model", "tested_refit",
                      "raw_model", "raw_refit"]])
""", 1),
    ],
    EXPORT: [
        ("""        r = pd.read_csv(d / "race_2026.csv").head(8).copy()
""",
         """        # Tested odds (references/early_races.md), not the race file's overconfident win_chance
        odds = pd.read_csv(OUTS / "early" / "race_odds_2026.csv")
        odds = odds[odds.award == code].drop_duplicates("PLAYER_NAME")
        r = pd.read_csv(d / "race_2026.csv").drop(columns="win_chance").merge(
            odds[["PLAYER_NAME", "tested_odds"]], on="PLAYER_NAME", how="left")
        r["win_chance"] = r.tested_odds
        r = r.sort_values("win_chance", ascending=False).head(8).copy()
""", 1),
        ("""            "races": pd.concat(races)}
""",
         """            "races": pd.concat(races), "early_races": early_table()}


def early_table() -> pd.DataFrame:
    \"\"\"How often the leader at the 25- and 41-game marks went on to win, one row per award.\"\"\"
    s = pd.read_csv(OUTS / "early" / "summary.csv")
    used = pd.read_csv(OUTS / "early" / "decision.csv")
    used = used[used.used].set_index("award").scorer
    rows = []
    for a in used.index:
        g = s[s.award == a].set_index(["scorer", "mark"])
        m, r = g.loc[used[a]], g.loc["rule"]
        rows.append({"award": a, "seasons": int(m.seasons.iloc[0]),
                     "rule_25": r.leader_won[25], "model_25": m.leader_won[25],
                     "top3_25": m.winner_top3[25], "rule_41": r.leader_won[41],
                     "model_41": m.leader_won[41], "top3_41": m.winner_top3[41]})
    return pd.DataFrame(rows)
""", 1),
    ],
    PAGE: [
        ("""<h2>2026-27 races, if the season ended today</h2>
    <p class="lab-muted">Win chances from each model, trained on every past season, applied to this season's stats about 24 games in. A quarter-season regresses, so the leaders' chances are too confident.</p>
""",
         """<h2>2026-27 races, about 25 games in</h2>
    <p>These chances are now tested against history. Every season from 1996-97 to 2019-20 was replayed as it stood at this point, and the odds were flattened to match how often early leaders really won. Untested, the models were too sure: leaders they gave 90 % or more at the 25-game mark won 9 of 13 races.</p>
    <p class="lab-muted">Chances above 80 % show as "80%+", because too few past leaders got that high to check them (6 races, 4 won). Wembanyama's MVP number depends on the method: 46 % from a model fitted on early-season stats, which predicted past races slightly better, and 86 % from the model fitted on full seasons. Chances don't add up to 100 %, since a player who has missed games can still join the race. Stats are as of the last data pull, in mid-December.</p>
    <div class="lab-card" id="early-races" data-embeddable>
      <h2>How often does the early leader win?</h2>
      <p class="lab-muted">Seasons to 2019-20, each predicted without using that season. "Simple rule" is the pick a sharp fan would make from the same early stats.</p>
      <div class="lab-scroll"><table data-source="early_races" data-row-key="award" aria-label="How often the early leader wins">
        <thead><tr><th data-field="award">Award</th><th class="num" data-field="seasons">Seasons</th><th class="num" data-field="rule_25">Rule's leader won, 25 games</th><th class="num" data-field="model_25">Model's leader won, 25 games</th><th class="num" data-field="top3_25">Winner in model's top 3, 25 games</th><th class="num" data-field="rule_41">Rule's leader won, 41 games</th><th class="num" data-field="model_41">Model's leader won, 41 games</th><th class="num" data-field="top3_41">Winner in model's top 3, 41 games</th></tr></thead>
        <tbody data-draw="earlytable"></tbody>
      </table></div>
    </div>
""", 1),
        ("""      const ch = td(FMT.pct(r.win_chance), 'num');
""",
         """      const ch = td(r.win_chance == null ? '—' : r.win_chance > 0.8 ? '80%+' : r.win_chance < 0.01 ? '<1%' : FMT.pct(r.win_chance), 'num');
""", 1),
        ("""  dash.draw('racetable', (tb) => {
""",
         """  dash.draw('earlytable', (tb) => {
    const d = dash.data('early_races');
    if (d.status !== 'ok') { tb.replaceChildren(); return; }
    tb.replaceChildren(...d.data.map((r) => {
      const tr = document.createElement('tr');
      tr.dataset.key = r.award;
      tr.append(td(r.award), td(FMT.int(r.seasons), 'num'),
        ...['rule_25', 'model_25', 'top3_25', 'rule_41', 'model_41', 'top3_41'].map((k) => td(FMT.pct(r[k]), 'num')));
      return tr;
    }));
  });

  dash.draw('racetable', (tb) => {
""", 1),
    ],
}


def main() -> None:
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args()
    done = {}
    for path, edits in EDITS.items():
        t = path.read_text(encoding="utf-8")
        for old, new, n in edits:
            if t.count(old) != n:
                raise SystemExit(f"{path.name}: {t.count(old)} matches for {old[:60]!r}")
            t = t.replace(old, new)
        done[path] = t
    for path, t in done.items():
        path.write_text(t, encoding="utf-8")
        print("edited", path.name)


if __name__ == "__main__":
    main()
