"""One-off: label every reported sign test two-sided and add the Holm-corrected value.

Purpose : the review found H1's p = 0.025 was one-sided and unlabelled. Date: 2026-12-23.
Inputs  : references/{h1_breakout_backtest,mip_model,mvp_model,dpoy_model,roy_model,factoids,
          research_plan}.md, references/lab_dashboard_page.html, the four award scripts' headers
Outputs : the same files, edited in place; each replacement must match exactly once,
          otherwise nothing is written. Numbers come from references/variant_register.csv.
Run     : .venv/Scripts/python scripts/2026-12-23_label_sign_tests.py
"""
from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
R, S = ROOT / "references", ROOT / "scripts"
NOTE = ("\n\n> **Testing note (2026-12-23):** sign tests here are two-sided, on all voted seasons, before\n"
        "> the holdout protocol. {}\n> New variants are compared on seasons to 2019-20 only: `holdout_protocol.md`.\n")

EDITS = {
    R / "h1_breakout_backtest.md": [
        ("**Verdict: yes, modestly. Team opportunity adds a small but consistent gain.**",
         "**Verdict: yes, modestly. Team opportunity probably adds a little more (suggestive, not settled).**"),
        ("SE 0.0024, sign-test p = 0.025).",
         "SE 0.0024). The two-sided sign test gives p = 0.049, or 0.098 after correcting for the six\n"
         "  comparisons tried. *(Corrected 2026-12-23: this said \"p = 0.025\", a one-sided value that\n"
         "  wasn't labelled. See `holdout_protocol.md`.)*"),
        ("**13 / 17** (p = 0.025)", "**13 / 17** (two-sided p = 0.049; corrected 0.098)"),
        ("12 / 17 (p = 0.072)", "12 / 17 (two-sided p = 0.14; corrected 0.14)"),
    ],
    R / "factoids.md": [
        ("the model gain is tested by season (13/17, p = 0.025)",
         "the model gain is tested by season (13/17, two-sided p = 0.049, 0.098 corrected for six comparisons; "
         "first reported as a one-sided 0.025)"),
        ("Descriptive rate; teams with high picks look more open (rookies not counted) | solid |",
         "The rate gap is descriptive; whether it improves prediction is only suggestive. Teams with high picks "
         "look more open (rookies not counted) | tentative |"),
        ("leave-one-season-out, sign test p = 0.004",
         "leave-one-season-out, two-sided sign test p = 0.004 (0.013 corrected for three comparisons)"),
        ("leave-one-season-out, sign test p = 0.001",
         "leave-one-season-out, two-sided sign test p < 0.001 (0.003 corrected for four comparisons)"),
        ("in 16 seasons and lower in 1 (p < 0.001)", "in 16 seasons and lower in 1 (two-sided p < 0.001)"),
    ],
    R / "lab_dashboard_page.html": [
        ("The breakout model is trained only on seasons before each test season (a rolling backtest).",
         "The breakout model is trained only on seasons before each test season (a rolling backtest). "
         "All sign tests are two-sided. These results use every past season and were seen while the models were "
         "being built, so they are not a clean test: from 2026-12-23 new versions are compared on seasons to "
         "2019-20 only, 2020-21 to 2025-26 are locked for one final look, and 2026-27 predictions are frozen as "
         "the real test (references/holdout_protocol.md)."),
    ],
}
NOTES = {
    "mip_model.md": "Corrected for the three comparisons tried, the model's\n> edge over the simple rule is p = 0.013.",
    "mvp_model.md": "Corrected for the five comparisons tried, the model's\n> edge over best PIE is p = 0.46, so no edge is shown.",
    "dpoy_model.md": "Corrected for the four comparisons tried, the model's\n> edge is p = 0.003 over blocks + steals and p = 0.036 over the top-10-defence rule.",
    "roy_model.md": "No comparison is significant.",
}


def main() -> None:
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args()
    done = {}
    for path, edits in EDITS.items():
        t = path.read_text(encoding="utf-8")
        for old, new in edits:
            if t.count(old) != 1:
                raise SystemExit(f"{path.name}: {t.count(old)} matches for {old[:60]!r}")
            t = t.replace(old, new)
        done[path] = t
    for name, text in NOTES.items():
        t = (R / name).read_text(encoding="utf-8")
        title, rest = t.split("\n", 1)
        done[R / name] = title + NOTE.format(text) + rest
    for path in [*S.glob("2026-12-13_backtest_*_model.py"), S / "2026-12-14_backtest_dpoy_model.py"]:
        t = path.read_text(encoding="utf-8")
        old = "{dev,final}/ summary.csv, per_season.csv, coefficients.csv"
        if t.count(old) != 1:
            raise SystemExit(f"{path.name}: outputs line not found")
        done[path] = t.replace(old, "{dev,final}/{summary,per_season}.csv; one level up: coefficients.csv")
    for path, t in done.items():
        path.write_text(t, encoding="utf-8")
        print("edited", path.name)


if __name__ == "__main__":
    main()
