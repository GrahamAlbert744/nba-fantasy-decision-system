"""One-off refactor: make the five backtest scripts obey the holdout protocol.

Purpose : replace each script's own season split and sign-test loop with nba_fantasy.holdout
          (dev seasons by default, --final-look for the one locked look). Date: 2026-12-23.
Inputs  : scripts/2026-12-13_backtest_{roy,mip,mvp}_model.py,
          scripts/2026-12-14_backtest_dpoy_model.py, scripts/2026-12-09_backtest_breakout_model.py,
          src/nba_fantasy/award_models.py
Outputs : the same files, edited in place. Every replacement must match exactly once;
          otherwise nothing is written.
Run     : .venv/Scripts/python scripts/2026-12-23_wire_holdout_into_backtests.py [--dry-run]
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
S = ROOT / "scripts"
ARG = ('    ap.add_argument("--final-look", metavar="REASON",\n'
       '                    help="use the one look at the locked seasons (holdout_protocol.md)")\n')
IMPORT = "from nba_fantasy.holdout import backtest, report  # noqa: E402\n"


def award(question: str, scorer: str, pairs: str, printed: str) -> list[tuple[str, str]]:
    return [
        (r"    args = ap\.parse_args\(\)\n", ARG + "    args = ap.parse_args()\n"),
        (r"\nOUT = ROOT", IMPORT + "\nOUT = ROOT"),
        # the split block, from its first line to the per_season.csv write
        (r"    (?:tr_s, te_s|train_s, test_s) = voted.*?summary\.to_csv\([^\n]*\n",
         "    summary, p1, p2, scope = backtest(\n"
         f"        lab, {scorer}, evaluate, \"{question}\", OUT, final_look=args.final_look,\n"
         "        test_seasons=args.test_seasons)\n"),
        (r"    pd\.concat\(\[p1, p2\]\)\.to_csv\([^\n]*\n", ""),
        (r"    paired = p2\.reset_index\(\).*?(?=    (?:miss|misses|top_pick) = |"
         r"    print\(\"LOSO seasons where)",
         f"    paired = report(p2, [{pairs}], \"{question}\", scope)\n"),
        (r"== Held-out seasons \(time split\) ==", "== Test seasons (time split) =="),
        (r"LOSO seasons (?:where )?the logit's top pick missed", "Seasons the logit's top pick missed"),
        (r"(Outputs : data/outputs/\w+/) ", r"\1{dev,final}/ "),
        (r"(\nRun     : [^\n]*)\n",
         r"\1 [--final-look REASON]" "\n"
         "Update  : 2026-12-23. Compares models on development seasons only (to 2019-20);\n"
         "          rules in references/holdout_protocol.md. Coefficients and the race still\n"
         "          come from a fit on every voted season.\n"),
    ]


EDITS = {
    S / "2026-12-13_backtest_roy_model.py": award(
        "ROY", "score", '("logit", "baseline"), ("ridge_share", "baseline"),\n'
        '                          ("logit_no_winpct", "logit")', "") + [
        (r"def score_split\(df: pd\.DataFrame, train_seasons, test_seasons\) -> pd\.DataFrame:\n"
         r"[^\n]*\n[^\n]*\n",
         "def score(tr: pd.DataFrame, te: pd.DataFrame) -> pd.DataFrame:\n    te = te.copy()\n"),
    ],
    S / "2026-12-13_backtest_mip_model.py": award(
        "MIP", "score", '("logit", "baseline"), ("labels_plus_ppg_jump", "baseline"),\n'
        '                          ("logit_no_labels", "logit")', "") + [
        (r"def sign_test_p.*?\n\n\n", ""),
        (r"from math import comb\n", ""),
    ],
    S / "2026-12-13_backtest_mvp_model.py": award(
        "MVP", "score", '("logit", "baseline_top3_pie"), ("logit", "baseline_pie"),\n'
        '                          ("ridge_share", "baseline_pie"), ("logit_no_team", "logit"),\n'
        '                          ("logit_no_prev", "logit")', "") + [
        (r"season_ranks, sign_test_p, summarize_ranks", "season_ranks, summarize_ranks"),
    ],
    S / "2026-12-14_backtest_dpoy_model.py": award(
        "DPOY", "score", '("logit", "baseline_stocks_top10"), ("logit", "baseline_stocks"),\n'
        '                          ("logit_no_team", "logit"), ("logit_no_prev", "logit")', "") + [
        (r"season_ranks, sign_test_p, summarize_ranks", "season_ranks, summarize_ranks"),
    ],
    ROOT / "src" / "nba_fantasy" / "award_models.py": [
        (r"def sign_test_p.*?\n\n\n", ""),
        (r"import pandas as pd\n",
         "import pandas as pd\n\nfrom nba_fantasy.holdout import sign_test_p  # noqa: F401  (moved; kept for callers)\n"),
    ],
    S / "2026-12-09_backtest_breakout_model.py": [
        (r"    args = ap\.parse_args\(\)\n", ARG + "    args = ap.parse_args()\n"),
        (r"\nOUT = ROOT", "from nba_fantasy.holdout import (  # noqa: E402\n"
         "    compare, load_protocol, open_locked, register, show, split_of)\n\nOUT = ROOT"),
        (r"    preds = \[\]\n    for t in range\(args\.first_test, last_complete\):\n",
         "    # Outcome season is t+1: dev outcomes by default, the locked ones on a final look\n"
         "    cfg = load_protocol()\n"
         "    scope = \"dev\" if args.final_look is None else \"locked\"\n"
         "    if scope == \"locked\":\n"
         "        open_locked(\"breakout\", \"logistic_v2\", args.final_look, ROOT / cfg[\"looks\"])\n"
         "    ev = OUT / (\"dev\" if scope == \"dev\" else \"final\")\n"
         "    ev.mkdir(parents=True, exist_ok=True)\n"
         "    preds = []\n"
         "    for t in range(args.first_test, last_complete):\n"
         "        if split_of(t + 1, cfg) != scope:\n"
         "            continue\n"),
        (r'OUT / "backtest_predictions\.csv"', 'ev / "backtest_predictions.csv"'),
        (r'OUT / "metrics\.csv"', 'ev / "metrics.csv"'),
        (r'OUT / "calibration\.csv"', 'ev / "calibration.csv"'),
        (r"    # Paired check, v2 vs v1.*?    print\(\)\n",
         "    # Paired checks by season, registered; plus the mean AUC gain from opportunity\n"
         "    per_auc = pd.DataFrame({m: by_name[m].auc for m in models})\n"
         "    per_auc.to_csv(ev / \"per_season_auc.csv\")\n"
         "    pairs = [(m, \"age_baseline\") for m in models[1:]]\n"
         "    pairs += [(f\"{m}_v2\", f\"{m}_v1\") for m in (\"logistic\", \"gbm\")]\n"
         "    reg = register(compare(per_auc, pairs, \"breakout\", scope, \"AUC\", lower_is_better=False),\n"
         "                   ROOT / cfg[\"register\"])\n"
         "    show(reg, \"breakout\", scope)\n"
         "    for m in (\"logistic\", \"gbm\"):\n"
         "        d = per_auc[f\"{m}_v2\"] - per_auc[f\"{m}_v1\"]\n"
         "        print(f\"{m}: v2 - v1 AUC by season: mean {d.mean():+.4f}, \"\n"
         "              f\"SE {d.std(ddof=1) / len(d) ** 0.5:.4f}\")\n"
         "    print()\n"),
        (r"\[--first-test 2008\] \[--k 20\]\n", "[--first-test 2008] [--k 20] [--final-look REASON]\n"),
        (r"The watch list uses v2\.\n",
         "The watch list uses v2.\n"
         "          2026-12-23. Compares models on outcome seasons to 2019-20 only (written to h1/dev);\n"
         "          rules in references/holdout_protocol.md. Coefficients and watch list still use\n"
         "          every known season.\n"),
    ],
}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    done = {}
    for path, edits in EDITS.items():
        text = path.read_text(encoding="utf-8")
        for pattern, new in edits:
            repl = new if "\\1" in new else (lambda _m, n=new: n)
            text, n = re.subn(pattern, repl, text, flags=re.S)
            if n != 1:
                raise SystemExit(f"{path.name}: {n} matches for {pattern[:70]!r}; nothing written")
        done[path] = text
    for path, text in done.items():
        if not args.dry_run:
            path.write_text(text, encoding="utf-8")
        print("edited" if not args.dry_run else "would edit", path.name)


if __name__ == "__main__":
    main()
