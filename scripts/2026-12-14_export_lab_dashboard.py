"""Export the analytics results as small JSON files for the lab dashboard (a private Artifact).

Purpose : one page for all analytics results: breakout definitions and model, the ROY, MIP,
          MVP and DPOY award models, the 2026-27 races, the stars-across-eras results (v2,
          added 2026-12-20) and the factoids log. Date: 2026-12-14.
Design  : reads only derived outputs (never raw NBA.com or Basketball-Reference pages) and
          writes one {rows, meta} JSON per dataset; meta carries this script's own text so
          every number on the page can be traced to code. No NaN in the output.
Inputs  : data/outputs/{h1,roy,mip,mvp,dpoy,breakout_defs,eras_v2}/*.csv,
          data/processed/news_items.parquet (weekly ESPN newsletter, added 2026-12-20),
          data/processed/award_votes.parquet (winner names only), references/factoids.md
Outputs : data/outputs/dashboard/<dataset>.json (git-ignored)
Run     : .venv/Scripts/python scripts/2026-12-14_export_lab_dashboard.py
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from nba_fantasy.news import load_config as load_newsletter_config  # noqa: E402
from nba_fantasy.news import rising_players, rising_stories  # noqa: E402

OUTS = ROOT / "data" / "outputs"
DEST = OUTS / "dashboard"
AWARDS = {"ROY": "roy", "MIP": "mip", "MVP": "mvp", "DPOY": "dpoy"}
AWARD_NAMES = {"ROY": "Rookie of the Year", "MIP": "Most Improved", "MVP": "MVP",
               "DPOY": "Defensive Player of the Year"}
# The baseline each award's model is compared with (the toughest simple rule tried).
BASELINE = {"ROY": "baseline", "MIP": "baseline", "MVP": "baseline_pie", "DPOY": "baseline_stocks"}
MODEL_LABELS = {
    "baseline": "Simple rule", "baseline_pie": "Simple rule: best PIE",
    "baseline_top3_pie": "Best PIE on a top-3 team", "logit": "Logistic model",
    "logit_no_winpct": "Logistic, no team win %", "logit_no_labels": "Logistic, no breakout labels",
    "labels_plus_ppg_jump": "Breakout labels + points jump only",
    "logit_no_team": "Logistic, no team success", "logit_no_prev": "Logistic, no prior votes",
    "ridge_share": "Ridge on vote share",
    "baseline_stocks_top10": "Blocks + steals on a top-10 defence",
}
RULES = {"ROY": "Top-scoring rookie with 50+ games", "MIP": "Biggest jump in points per game",
         "MVP": "Best PIE", "DPOY": "Most blocks + steals"}
FEATURES = {
    "PPG": "Points per game", "RPG": "Rebounds per game", "APG": "Assists per game",
    "STOCKS_PG": "Steals + blocks", "MPG": "Minutes per game", "GP_SHARE": "Share of games played",
    "PIE": "PIE (share of game events)", "TS_PCT": "True shooting %", "USG_PCT": "Usage %",
    "W_PCT": "Team win %", "TEAM_WPCT": "Team win %", "AGE": "Age", "AGE_N": "Age",
    "NET_RATING": "On-court net rating", "PM_PG": "Plus-minus per game",
    "TEAM_TOP3": "Top-3 team", "PREV_MVP_SHARE": "Last season's MVP vote share",
    "PREV_MVP_WON": "Won MVP last season", "D_PPG": "Change in points per game",
    "D_MPG": "Change in minutes", "D_FPG": "Change in fantasy points", "D_FP36": "Change per 36 min",
    "D_PIE": "Change in PIE", "D_USG": "Change in usage", "D_TS": "Change in true shooting",
    "D_WPCT": "Change in team win %", "PPG_N": "Points per game (award season)",
    "GP_SHARE_N": "Share of games played", "YEARS": "Seasons in the league",
    "GAIN_OVER_BEST": "Gain over career best", "BO_new_high": "Breakout: new career high",
    "BO_skill": "Breakout: skill (per minute)", "BLK_PG": "Blocks per game",
    "STL_PG": "Steals per game", "DREB_PG": "Defensive rebounds", "DREB_PCT": "Defensive rebound %",
    "DEF_RATING": "On-court defensive rating", "TEAM_DEF_RATING": "Team defensive rating",
    "PF_PG": "Fouls per game", "TEAM_DEF_TOP5": "Top-5 defence",
    "PREV_DPOY_SHARE": "Last season's DPOY vote share", "PREV_DPOY_WON": "Won DPOY last season",
}
DEFS = {"production": "Production", "new_high": "New career high", "skill": "Skill",
        "impact": "Impact"}


def season_label(start: int) -> str:
    return f"{start}-{str(start + 1)[-2:]}"


def clean(v):
    """JSON-safe scalar: NaN becomes None, numpy types become Python ones."""
    if v is None:
        return None
    if hasattr(v, "item"):
        v = v.item()
    if isinstance(v, float) and math.isnan(v):
        return None
    return v


def records(df: pd.DataFrame) -> list[dict]:
    return [{k: clean(v) for k, v in r.items()} for r in df.to_dict("records")]


def winners_by_season() -> pd.DataFrame:
    v = pd.read_parquet(ROOT / "data" / "processed" / "award_votes.parquet")
    w = v[v.won & v.award.isin(list(AWARDS))].copy()
    w["season_start"] = w.season_end - 1
    return w.groupby(["award", "season_start"])["player"].agg(" / ".join).rename("winner").reset_index()


def award_tables() -> dict[str, pd.DataFrame]:
    summ, seasons, coefs, races = [], [], [], []
    winners = winners_by_season()
    for code, folder in AWARDS.items():
        d = OUTS / folder
        s = pd.read_csv(d / "summary.csv")
        s = s[s.split == "loso"].copy()
        s["award"], s["model_key"] = code, s.model
        s["model"] = s.model_key.map(MODEL_LABELS).fillna(s.model_key)
        s.loc[s.model_key == BASELINE[code], "model"] = "Simple rule: " + RULES[code]
        summ.append(s[["award", "model_key", "model", "seasons", "top1", "top3", "mean_rank",
                       "worst_rank"]])

        p = pd.read_csv(d / "per_season.csv")
        p = p[p.split == "loso"]
        m = p[p.model == "logit"].set_index("SEASON_START")
        b = p[p.model == BASELINE[code]].set_index("SEASON_START")
        t = pd.DataFrame({"model_rank": m.winner_rank, "rule_rank": b.winner_rank,
                          "model_pick": m.predicted}).reset_index(names="season_start")
        t["award"] = code
        t["season"] = t.season_start.map(season_label)
        t = t.merge(winners, on=["award", "season_start"], how="left")
        t["key"] = t.award + " " + t.season
        seasons.append(t[["key", "award", "season", "season_start", "winner", "model_rank",
                          "rule_rank", "model_pick"]])

        c = pd.read_csv(d / "coefficients.csv", index_col=0).reset_index(names="code")
        c["feature"] = c.code.str.removeprefix("Z_").map(FEATURES).fillna(c.code)
        c["award"] = code
        c = c.reindex(c.coef.abs().sort_values(ascending=False).index).head(8)
        c["key"] = c.award + " " + c.feature
        coefs.append(c[["key", "award", "feature", "coef"]])

        # Tested odds (references/early_races.md), not the race file's overconfident win_chance
        odds = pd.read_csv(OUTS / "early" / "race_odds_2026.csv")
        odds = odds[odds.award == code].drop_duplicates("PLAYER_NAME")
        r = pd.read_csv(d / "race_2026.csv").drop(columns="win_chance").merge(
            odds[["PLAYER_NAME", "tested_odds"]], on="PLAYER_NAME", how="left")
        r["win_chance"] = r.tested_odds
        r = r.sort_values("win_chance", ascending=False).head(8).copy()
        r["award"], r["rank"] = code, range(1, len(r) + 1)
        r["player"] = r.PLAYER_NAME
        if code == "MIP":
            r["line"] = r.apply(lambda x: f"{x.PPG:.1f} → {x.PPG_N:.1f} pts, "
                                          f"{x.MPG:.0f} → {x.MPG_N:.0f} min", axis=1)
        elif code == "DPOY":
            r["line"] = r.apply(lambda x: f"{x.BLK_PG:.1f} blk, {x.STL_PG:.1f} stl, "
                                          f"def rating {x.DEF_RATING:.1f}", axis=1)
        else:
            r["line"] = r.apply(lambda x: f"{x.PPG:.1f} pts, {x.RPG:.1f} reb, {x.APG:.1f} ast, "
                                          f"{int(x.GP)} games", axis=1)
        r["key"] = r.award + " " + r["rank"].astype(str)
        races.append(r[["key", "award", "rank", "player", "line", "win_chance"]])
    return {"award_summary": pd.concat(summ).assign(key=lambda x: x.award + " " + x.model_key),
            "award_seasons": pd.concat(seasons), "award_coefs": pd.concat(coefs),
            "races": pd.concat(races), "early_races": early_table()}


def early_table() -> pd.DataFrame:
    """How often the leader at the 25- and 41-game marks went on to win, one row per award."""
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


def breakout_tables() -> dict[str, pd.DataFrame]:
    m = pd.read_csv(OUTS / "h1" / "metrics.csv")
    keep = {"age_baseline": "Age only (baseline)", "logistic_v1": "Logistic, stats",
            "gbm_v1": "Gradient boosting, stats", "logistic_v2": "Logistic, stats + team minutes",
            "gbm_v2": "Gradient boosting, stats + team minutes"}
    m = m[m.model.isin(keep)].assign(label=lambda x: x.model.map(keep))
    m = m[["model", "label", "auc_pooled", "precision_at_20", "seasons_beating_baseline_auc"]]
    a = pd.read_csv(OUTS / "h1" / "per_season_auc.csv")
    a = a.assign(season=a.SEASON_START.map(season_label))[
        ["season", "SEASON_START", "age_baseline", "logistic_v2"]]
    w = pd.read_csv(OUTS / "h1" / "watchlist_2026-27.csv").head(20).copy()
    w.insert(0, "rank", range(1, len(w) + 1))
    w = w[["rank", "PLAYER_NAME", "TEAM_ABBREVIATION", "AGE", "p_blend", "MPG_NOW", "FPG_NOW",
           "ON_PACE"]].rename(columns=str.lower)
    w["on_pace"] = w.on_pace.map({True: "yes", False: "no"})
    s = pd.read_csv(OUTS / "breakout_defs" / "summary.csv")
    s["label"] = s.definition.map(DEFS)
    s = s[["definition", "label", "rate", "minutes_driven", "sticky"]]
    g = pd.read_csv(OUTS / "breakout_defs" / "rate_by_age.csv").melt(
        id_vars="AGE_BIN", var_name="definition", value_name="rate")
    g["label"] = g.definition.map(DEFS)
    g = g.rename(columns={"AGE_BIN": "age"})
    g["key"] = g.age + " " + g.definition
    return {"h1_metrics": m, "h1_seasons": a, "watchlist": w, "breakout_defs": s,
            "breakout_age": g[["key", "age", "definition", "label", "rate"]]}


def tracked_tables() -> dict[str, pd.DataFrame]:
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


ERA_VARIANTS = {
    "CORE_V1": "Core, original (v1)", "CORE_C": "Core, capped", "CORE_CR": "Core, capped + re-standardised (headline)",
    "CORE_V": "Core, vote-weighted", "FULL_V1": "Wider, original (v1)", "FULL_C": "Wider, capped",
    "FULL_CR": "Wider, capped + re-standardised", "FULL_V": "Wider, vote-weighted",
}
ERA_STATS = {"PTS36": "Points", "AST36": "Assists", "REB36": "Rebounds", "BLK36": "Blocks",
             "TOV36": "Avoiding turnovers", "STL36": "Steals", "TSADD36": "Shooting efficiency"}


def era_tables() -> dict[str, pd.DataFrame]:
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


def news_tables() -> dict[str, pd.DataFrame]:
    """Last 7 days of the ESPN news archive (scripts/2026-12-20_pull_espn_news.py)."""
    path = ROOT / "data" / "processed" / "news_items.parquet"
    if not path.exists():
        return {}
    d = pd.read_parquet(path)
    ts = pd.to_datetime(d.published, utc=True)
    d = d[ts > ts.max() - pd.Timedelta(days=7)].copy()
    d["writers"] = d.writers.map(lambda w: ", ".join(w) or "ESPN (no byline)")
    d["players"] = d.players.map(lambda p: ", ".join(p[:4]))
    d["date"] = pd.to_datetime(d.published, utc=True).dt.strftime("%b %d")
    d["tracked"] = d.tracked.map({True: "yes", False: "no"})
    items = d[["url", "published", "date", "headline", "blurb", "writers", "kind", "players",
               "tracked"]].sort_values("published", ascending=False)
    w = pd.read_parquet(path).writers.explode().dropna()
    w = w[w.index.isin(d.index)].value_counts().rename_axis("writer").reset_index(name="stories")
    span = pd.DataFrame([{"key": "window", "first": d.published.min(), "last": d.published.max(),
                          "stories": len(d), "tracked": int((d.tracked == "yes").sum())}])
    return {"news_items": items, "news_writers": w, "news_span": span,
            "rising_news": rising_table(pd.read_parquet(path))}


def rising_table(archive: pd.DataFrame) -> pd.DataFrame:
    """Archived stories that mention a player on the lab's rising lists (newsletter.yml)."""
    rules = load_newsletter_config()["rising"]
    tables = {r["list"]: pd.read_csv(OUTS / r["list"]) for r in rules}
    rising = rising_players(rules, tables)
    s = rising_stories(archive, rising)
    s["writers"] = s.writers.map(lambda w: ", ".join(w) or "ESPN (no byline)")
    s["date"] = pd.to_datetime(s.published, utc=True).dt.strftime("%b %d")
    s["key"] = s.url + " " + s.player
    return s[["key", "url", "published", "date", "player", "reason", "headline", "blurb",
              "writers", "kind"]]


def factoids() -> pd.DataFrame:
    rows = []
    for line in (ROOT / "references" / "factoids.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 8 and re.fullmatch(r"\d+", cells[0]):
            num, date, claim, number, _method, _controls, caveat, status = cells
            rows.append({"num": int(num), "date": date, "claim": claim.replace("*", ""),
                         "number": number.replace("*", ""), "caveat": caveat, "status": status})
    return pd.DataFrame(rows)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dest", type=Path, default=DEST)
    args = ap.parse_args()
    args.dest.mkdir(parents=True, exist_ok=True)
    code = Path(__file__).read_text(encoding="utf-8")
    tables = {**award_tables(), **breakout_tables(), **tracked_tables(), **era_tables(), **news_tables(),
              "factoids": factoids()}
    now = datetime.now(UTC).isoformat(timespec="seconds")
    for name, df in tables.items():
        meta = [{"label": Path(__file__).name, "value": code, "type": "code", "lang": "python"},
                {"label": "Exported", "value": now}]
        path = args.dest / f"{name}.json"
        path.write_text(json.dumps({"rows": records(df), "meta": meta}, ensure_ascii=False),
                        encoding="utf-8")
        print(f"{name:15s} {len(df):4d} rows  {path.stat().st_size / 1024:6.1f} KB")


if __name__ == "__main__":
    main()
