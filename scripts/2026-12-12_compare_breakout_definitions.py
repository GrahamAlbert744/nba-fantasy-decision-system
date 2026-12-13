"""Breakout definition workshop: compare four breakout definitions on one common sample.

Purpose : Aim 1 of references/research_plan.md. Decide what "breakout" should mean by
          comparing definitions side by side. Date: 2026-12-12.
Inputs  : data/processed/player_seasons.parquet; references/breakout_definitions.yml
Outputs : data/outputs/breakout_defs/ summary.csv, rate_by_age.csv, overlap.csv,
          rate_by_season.csv, examples.csv, workshop.json (for the comparison page);
          printed summary
Run     : .venv/Scripts/python scripts/2026-12-12_compare_breakout_definitions.py
Notes   : descriptive, not predictive: the sample conditions on 40+ games in t+1.
          Only seasons whose t+1 is complete are used.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from nba_fantasy.analytics import add_rates  # noqa: E402
from nba_fantasy.breakout_labels import jaccard, label_all, load_definitions  # noqa: E402

OUT = ROOT / "data" / "outputs" / "breakout_defs"
AGE_BINS = [18, 21, 23, 25, 27, 30, 40]
AGE_LABELS = ["≤21", "22–23", "24–25", "26–27", "28–30", "31+"]
pd.set_option("display.width", 170)


def summarize(lab: pd.DataFrame, names: list[str]) -> pd.DataFrame:
    rows = []
    for n in names:
        f = lab[lab[f"BO_{n}"]]
        st = f[f"STICKY_{n}"].dropna()
        rows.append({
            "definition": n, "flags": len(f), "rate": len(f) / len(lab),
            "median_age": f["AGE"].median(),
            "minutes_driven": ((f["MPG_N"] - f["MPG"]) >= 6).mean(),
            "bounce_back": (f["FPG_N"] <= f["PRIOR_BEST_FPG"]).mean(),
            "sticky": st.mean(), "sticky_n": len(st),
        })
    return pd.DataFrame(rows)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", type=Path, default=None,
                    help="definitions YAML (default: references/breakout_definitions.yml)")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    cfg = load_definitions(args.config) if args.config else load_definitions()
    names = list(cfg["definitions"])
    raw = pd.read_parquet(ROOT / "data" / "processed" / "player_seasons.parquet")
    cur = int(raw["SEASON_START"].max())
    lab = label_all(add_rates(raw), cfg)
    lab = lab[lab["SEASON_START"] <= cur - 2]  # t+1 must be a finished season
    print(f"Common sample: {len(lab)} player-seasons (t = {lab.SEASON.min()} … {lab.SEASON.max()}), "
          f"{lab.PLAYER_ID.nunique()} players\n")

    summ = summarize(lab, names)
    summ.to_csv(OUT / "summary.csv", index=False)
    print("== Summary ==  (minutes_driven: MPG +6 or more; bounce_back: t+1 no higher than an "
          "earlier peak; sticky: keeps half the gain in t+2)")
    print(summ.round(3).to_string(index=False), "\n")

    lab["AGE_BIN"] = pd.cut(lab["AGE"], AGE_BINS, labels=AGE_LABELS)
    by_age = lab.groupby("AGE_BIN", observed=True)[[f"BO_{n}" for n in names]].mean()
    by_age.columns = names
    by_age.to_csv(OUT / "rate_by_age.csv")
    print("== Rate by age ==")
    print((by_age * 100).round(1).to_string(), "\n")

    ov = pd.DataFrame({a: {b: jaccard(lab[f"BO_{a}"], lab[f"BO_{b}"]) for b in names} for a in names})
    ov.to_csv(OUT / "overlap.csv")
    print("== Overlap (Jaccard: shared flags / all flags of the pair) ==")
    print(ov.round(2).to_string(), "\n")
    k = lab[[f"BO_{n}" for n in names]].sum(axis=1)
    print("Flagged by how many definitions:", k.value_counts().sort_index().to_dict(), "\n")

    by_season = lab.groupby("SEASON_START")[[f"BO_{n}" for n in names]].mean()
    by_season.columns = names
    by_season.to_csv(OUT / "rate_by_season.csv")
    era_bins = pd.cut(lab["SEASON_START"], [1995, 2004, 2012, 2018, 2030],
                      labels=["1996–2004", "2005–12", "2013–18", "2019–24"])
    raw_era = lab.groupby(era_bins, observed=True)[[f"BO_{n}" for n in names]].mean()
    raw_era.columns = names
    # Direct age standardization: weight each era's age-bin rates by the whole sample's age mix,
    # so an era with more young players doesn't look "breakout-rich" just for that reason.
    w = lab["AGE_BIN"].value_counts(normalize=True)
    cell = lab.groupby([era_bins, "AGE_BIN"], observed=True)[[f"BO_{n}" for n in names]].mean()
    std_era = cell.mul(w, level="AGE_BIN", axis=0).groupby(level=0, observed=True).sum()
    std_era.columns = names
    young = lab.groupby(era_bins, observed=True)["AGE"].apply(lambda a: (a <= 23).mean())
    print("== Rate by era (%): raw ==")
    print((raw_era * 100).round(1).to_string())
    print("== Rate by era (%): age-standardized (same age mix in every era) ==")
    print((std_era * 100).round(1).to_string())
    print("share of sample aged 23 or under, by era:", (young * 100).round(0).to_dict(), "\n")
    era_tbl = pd.concat({"raw": raw_era, "age_standardized": std_era}, axis=1)
    era_tbl.to_csv(OUT / "rate_by_era.csv")

    lab["N_DEFS"] = k
    lab["FPG_GAIN"] = lab["FPG_N"] - lab["FPG"]
    ex_cols = ["SEASON", "PLAYER_NAME", "AGE", "MPG", "MPG_N", "FPG", "FPG_N", "FP36", "FP36_N",
               "PIE", "PIE_N", "N_DEFS"] + [f"BO_{n}" for n in names]
    recent = lab[(lab.SEASON_START == cur - 2) & (k > 0)].sort_values(["N_DEFS", "FPG_GAIN"],
                                                                      ascending=False)
    recent[ex_cols].to_csv(OUT / "examples.csv", index=False)
    print(f"== Into {cur - 1}-{str(cur)[-2:]}: flagged by at least one definition ({len(recent)}) ==")
    print(recent[ex_cols].head(25).round(3).to_string(index=False), "\n")
    only = {n: int((lab[f"BO_{n}"] & (k == 1)).sum()) for n in names}
    print("Flags unique to one definition:", only)

    payload = {
        "sample": {"n": len(lab), "players": int(lab.PLAYER_ID.nunique()),
                   "first": lab.SEASON.min(), "last": lab.SEASON.max()},
        "definitions": {n: cfg["definitions"][n] for n in names},
        "summary": summ.to_dict(orient="records"),
        "by_age": {"bins": AGE_LABELS, **{n: by_age[n].reindex(AGE_LABELS).tolist() for n in names}},
        "overlap": {a: {b: ov.loc[b, a] for b in names} for a in names},
        "n_defs": {int(i): int(v) for i, v in k.value_counts().sort_index().items()},
        "by_season": {"seasons": [int(s) for s in by_season.index],
                      **{n: by_season[n].round(4).tolist() for n in names}},
        "by_era": {"eras": [str(e) for e in raw_era.index],
                   "raw": {n: raw_era[n].round(4).tolist() for n in names},
                   "age_standardized": {n: std_era[n].round(4).tolist() for n in names},
                   "share_young": [round(float(v), 3) for v in young]},
        "examples": recent[ex_cols].head(30).round(3).to_dict(orient="records"),
        "unique": only,
    }
    (OUT / "workshop.json").write_text(json.dumps(payload, ensure_ascii=False, default=str),
                                       encoding="utf-8")


if __name__ == "__main__":
    main()
