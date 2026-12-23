"""Seed the variant register with everything already tried, and freeze 2026-27 predictions.

Purpose : the holdout protocol (references/holdout_protocol.md) needs the history in the
          register, so old comparisons count towards the correction, and needs predictions
          for the one season nobody has seen. Date: 2026-12-23. Run once.
Inputs  : data/outputs/{roy,mip,mvp,dpoy}/per_season.csv (published, leave-one-season-out),
          data/outputs/h1/{per_season_auc,watchlist_2026-27}.csv,
          data/outputs/eras_v2/heldout_votes.csv
Outputs : references/variant_register.csv (scope "published": all seasons, before the protocol);
          references/predictions/2026-27_breakouts.csv (rank, player, probabilities only)
Run     : .venv/Scripts/python scripts/2026-12-23_seed_register_and_freeze.py
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from nba_fantasy.holdout import KEY, compare, load_protocol, register, show, sign_test_p  # noqa: E402

OUTS = ROOT / "data" / "outputs"
SCOPE = "published"
AWARDS = {
    "ROY": ("2026-12-13", [("logit", "baseline"), ("ridge_share", "baseline"),
                           ("logit_no_winpct", "logit")]),
    "MIP": ("2026-12-13", [("logit", "baseline"), ("labels_plus_ppg_jump", "baseline"),
                           ("logit_no_labels", "logit")]),
    "MVP": ("2026-12-13", [("logit", "baseline_top3_pie"), ("logit", "baseline_pie"),
                           ("ridge_share", "baseline_pie"), ("logit_no_team", "logit"),
                           ("logit_no_prev", "logit")]),
    "DPOY": ("2026-12-14", [("logit", "baseline_stocks_top10"), ("logit", "baseline_stocks"),
                            ("logit_no_team", "logit"), ("logit_no_prev", "logit")]),
}


def published_rows() -> pd.DataFrame:
    rows = []
    for name, (when, pairs) in AWARDS.items():
        p = pd.read_csv(OUTS / name.lower() / "per_season.csv")
        p = p[p.split == "loso"].pivot_table(index="SEASON_START", columns="model",
                                             values="winner_rank")
        rows.append(compare(p, pairs, name, SCOPE, "winner rank", when=when))
    auc = pd.read_csv(OUTS / "h1" / "per_season_auc.csv", index_col=0)
    for when, tag in (("2026-12-09", "v1"), ("2026-12-12", "v2")):
        pairs = [(f"{m}_{tag}", "age_baseline") for m in ("logistic", "gbm")]
        if tag == "v2":
            pairs += [(f"{m}_v2", f"{m}_v1") for m in ("logistic", "gbm")]
        rows.append(compare(auc, pairs, "breakout", SCOPE, "AUC", False, when))
    e = pd.read_csv(OUTS / "eras_v2" / "heldout_votes.csv")
    rows.append(pd.DataFrame([{
        "date": "2026-12-20", "question": "era weights", "scope": SCOPE,
        "variant": f"{r.score}_V", "compared_with": f"{r.score}_CR", "metric": "winner rank",
        "seasons": r.seasons, "better": r.V_better, "worse": r.V_worse,
        "tied": r.seasons - r.V_better - r.V_worse,
        "p_two_sided": sign_test_p(r.V_better, r.V_worse)} for r in e.itertuples()]))
    return pd.concat(rows, ignore_index=True)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args()
    rows = published_rows()
    assert not rows.duplicated(KEY).any()
    reg = register(rows, ROOT / load_protocol()["register"])
    for q in reg[reg.scope == SCOPE].question.unique():
        show(reg, q, SCOPE)

    out = ROOT / "references" / "predictions" / "2026-27_breakouts.csv"
    if out.exists():
        print(f"\n{out.name} is already frozen; left alone")
        return
    w = pd.read_csv(OUTS / "h1" / "watchlist_2026-27.csv").sort_values("p_blend", ascending=False)
    w = w[["PLAYER_NAME", "TEAM_ABBREVIATION", "p_blend", "p_age_baseline"]].round(4)
    w.insert(0, "rank", range(1, len(w) + 1))
    out.parent.mkdir(exist_ok=True)
    w.to_csv(out, index=False, encoding="utf-8", lineterminator="\n")
    print(f"\nFroze {len(w)} breakout predictions -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
