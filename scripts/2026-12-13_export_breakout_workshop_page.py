"""Package the breakout-definition workshop results as JSON files for the comparison page.

Purpose : turn data/outputs/breakout_defs/*.csv (from 2026-12-12_compare_breakout_definitions.py)
          into {rows, meta} JSON files that the private comparison page (a claude.ai Artifact)
          loads. Each file's meta carries the code that made the numbers, so readers can check
          them. Date: 2026-12-13.
Inputs  : data/outputs/breakout_defs/{summary,rate_by_age,overlap,rate_by_era,examples}.csv;
          src/nba_fantasy/breakout_labels.py; references/breakout_definitions.yml;
          scripts/2026-12-12_compare_breakout_definitions.py
Outputs : data/outputs/breakout_defs/page/*.json (git-ignored; derived summaries only)
Run     : .venv/Scripts/python scripts/2026-12-13_export_breakout_workshop_page.py
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "outputs" / "breakout_defs"
NAMES = {"production": "Production", "new_high": "New career high",
         "skill": "Skill (per 36, same minutes)", "impact": "Impact (PIE)"}


def clean(v):
    if isinstance(v, float):
        return None if math.isnan(v) else round(v, 4)
    if hasattr(v, "item"):
        return clean(v.item())
    return v


def code_meta() -> list[dict]:
    def code(label: str, path: Path, lang: str) -> dict:
        return {"label": label, "value": path.read_text(encoding="utf-8"), "type": "code", "lang": lang}
    return [
        code("breakout_labels.py", ROOT / "src" / "nba_fantasy" / "breakout_labels.py", "python"),
        code("2026-12-12_compare_breakout_definitions.py",
             ROOT / "scripts" / "2026-12-12_compare_breakout_definitions.py", "python"),
        code("breakout_definitions.yml", ROOT / "references" / "breakout_definitions.yml", "yaml"),
        code("2026-12-13_export_breakout_workshop_page.py", Path(__file__), "python"),
        {"label": "Input", "value": "data/processed/player_seasons.parquet (NBA.com via nba_api, "
                                    "1996-97 to 2026-27; t+1 seasons through 2025-26)"},
    ]


def long_rates(df: pd.DataFrame, key: str) -> list[dict]:
    rows = []
    for _, r in df.iterrows():
        for n in NAMES:
            rows.append({key: r[key], "definition": NAMES[n], "rate": r[n]})
    return rows


def build() -> dict[str, list[dict]]:
    summ = pd.read_csv(SRC / "summary.csv")
    summ["definition"] = summ["definition"].map(NAMES)
    age = pd.read_csv(SRC / "rate_by_age.csv")
    ov = pd.read_csv(SRC / "overlap.csv", index_col=0)
    overlap = [{"a": NAMES[a], "b": NAMES[b], "jaccard": ov.loc[b, a]}
               for a in NAMES for b in NAMES]
    era = pd.read_csv(SRC / "rate_by_era.csv", header=[0, 1], index_col=0)
    era_rows = []
    for e, r in era.iterrows():
        for n in NAMES:
            era_rows.append({"era": e, "definition": NAMES[n], "raw": r[("raw", n)],
                             "age_standardized": r[("age_standardized", n)]})
    ex = pd.read_csv(SRC / "examples.csv")
    ex = ex.rename(columns={f"BO_{n}": n for n in NAMES})
    keep = ["PLAYER_NAME", "AGE", "MPG", "MPG_N", "FPG", "FPG_N", "FP36", "FP36_N", "PIE", "PIE_N",
            "N_DEFS", *NAMES]
    return {
        "summary": summ.to_dict(orient="records"),
        "by_age": long_rates(age, "AGE_BIN"),
        "overlap": overlap,
        "by_era": era_rows,
        "examples": ex[keep].head(25).to_dict(orient="records"),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=SRC / "page")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    meta = code_meta()
    for name, rows in build().items():
        rows = [{k: clean(v) for k, v in r.items()} for r in rows]
        (args.out / f"{name}.json").write_text(json.dumps({"rows": rows, "meta": meta},
                                                          ensure_ascii=False), encoding="utf-8")
        print(f"{name}: {len(rows)} rows")


if __name__ == "__main__":
    main()
