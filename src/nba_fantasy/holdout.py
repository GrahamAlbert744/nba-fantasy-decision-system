"""Holdout protocol: which seasons a comparison may use, and a register of every comparison.

Why: each time a new variant is judged on the same test seasons, the best-looking one gains
from luck. So variants are compared on development seasons only, each question gets one
logged look at the locked seasons, and every comparison goes in a register that corrects
its p-value for how many were tried. Rules: references/holdout_protocol.md.
"""
from __future__ import annotations

from datetime import date
from math import comb
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
PROTOCOL = ROOT / "references" / "holdout_protocol.yml"
KEY = ["question", "scope", "variant", "compared_with"]
REGISTER_COLS = ["date", *KEY, "metric", "seasons", "better", "worse", "tied",
                 "p_two_sided", "p_holm"]
LOOK_COLS = ["date", "question", "variant", "reason"]


def load_protocol(path: Path = PROTOCOL) -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def split_of(season: int, cfg: dict) -> str:
    """'dev', 'locked' or 'prospective' for an outcome season."""
    if season < cfg["locked_first"]:
        return "dev"
    return "locked" if season <= cfg["locked_last"] else "prospective"


def seasons_in(seasons, split: str, cfg: dict) -> list[int]:
    return sorted({int(s) for s in seasons if split_of(int(s), cfg) == split})


def sign_test_p(better: int, worse: int) -> float:
    """Two-sided exact sign test (ties dropped): how likely a split this uneven is by chance."""
    n, k = better + worse, min(better, worse)
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def holm(p: pd.Series) -> pd.Series:
    """Holm-adjusted p-values: each p corrected for how many were tested together."""
    s = p.sort_values()
    still_in = pd.Series(range(len(s), 0, -1), index=s.index)
    adj = (s * still_in).clip(upper=1.0).cummax()
    return adj.reindex(p.index)


def compare(per_season: pd.DataFrame, pairs: list[tuple[str, str]], question: str, scope: str,
            metric: str, lower_is_better: bool = True, when: str | None = None) -> pd.DataFrame:
    """One register row per (variant, compared_with) pair. per_season: a row per season and
    a column per model."""
    rows = []
    for a, b in pairs:
        d = per_season[a] - per_season[b]
        d = -d if lower_is_better else d
        better, worse = int((d > 0).sum()), int((d < 0).sum())
        rows.append({"date": when or date.today().isoformat(), "question": question,
                     "scope": scope, "variant": a, "compared_with": b, "metric": metric,
                     "seasons": len(d), "better": better, "worse": worse,
                     "tied": len(d) - better - worse, "p_two_sided": sign_test_p(better, worse)})
    return pd.DataFrame(rows)


def register(rows: pd.DataFrame, path: Path) -> pd.DataFrame:
    """Add comparisons to the register and recompute Holm within each question and scope.

    A rerun of the same comparison replaces its result but keeps its first date, so reruns
    don't inflate the count and nothing tried ever disappears.
    """
    path = Path(path)
    new = rows.copy()
    if path.exists():
        old = pd.read_csv(path)
        first = old.set_index(KEY)["date"]
        new["date"] = [first.get(tuple(r[k] for k in KEY), r["date"]) for _, r in new.iterrows()]
        new = pd.concat([old, new], ignore_index=True)
    new = new.drop_duplicates(KEY, keep="last").reset_index(drop=True)
    new["p_holm"] = new.groupby(["question", "scope"])["p_two_sided"].transform(holm)
    new = new.sort_values(["question", "scope", "p_two_sided"], kind="stable")[REGISTER_COLS]
    new.round({"p_two_sided": 6, "p_holm": 6}).to_csv(path, index=False, lineterminator="\n")
    return new


def open_locked(question: str, variant: str, reason: str, path: Path) -> None:
    """Log the one look a question gets at the locked seasons. A second look is refused."""
    path = Path(path)
    looks = pd.read_csv(path) if path.exists() else pd.DataFrame(columns=LOOK_COLS)
    if not reason.strip():
        raise ValueError("a look at the locked seasons needs a reason")
    used = looks[looks["question"] == question]
    if len(used):
        u = used.iloc[0]
        raise RuntimeError(f"'{question}' already used its locked look on {u['date']} "
                           f"({u['variant']}: {u['reason']}). Use the next prospective season.")
    row = pd.DataFrame([[date.today().isoformat(), question, variant, reason]], columns=LOOK_COLS)
    pd.concat([looks, row], ignore_index=True).to_csv(path, index=False, lineterminator="\n")


def backtest(lab: pd.DataFrame, score, evaluate, question: str, out: Path,
             final_look: str | None = None, variant: str = "logit", test_seasons: int = 6,
             cfg: dict | None = None, root: Path = ROOT) -> tuple[pd.DataFrame, ...]:
    """Season-level award backtest under the protocol.

    score(train, test) returns test with one score column per model; evaluate(scored, split)
    returns (summary, winner ranks per season). Default: dev seasons only, a time-ordered
    split plus leave-one-season-out, written to <out>/dev. With final_look (the reason):
    train on dev, test once on the locked seasons, written to <out>/final.
    Returns (summary, per-season ranks to print, per-season ranks to compare, scope).
    """
    cfg = cfg or load_protocol()
    s = lab["SEASON_START"]
    dev = seasons_in(s, "dev", cfg)
    if final_look is not None:
        locked = seasons_in(s, "locked", cfg)
        open_locked(question, variant, final_look, root / cfg["looks"])
        summary, per = evaluate(score(lab[s.isin(dev)], lab[s.isin(locked)]), "locked")
        shown = compared = per
        scope, folder = "locked", out / "final"
    else:
        tr, te = dev[:-test_seasons], dev[-test_seasons:]
        s1, shown = evaluate(score(lab[s.isin(tr)], lab[s.isin(te)]), "time_80_20")
        loso = pd.concat([score(lab[s.isin(dev) & (s != t)], lab[s == t]) for t in dev])
        s2, compared = evaluate(loso, "loso")
        summary, per = pd.concat([s1, s2]), pd.concat([shown, compared])
        scope, folder = "dev", out / "dev"
    folder.mkdir(parents=True, exist_ok=True)
    summary.to_csv(folder / "summary.csv", index=False)
    per.to_csv(folder / "per_season.csv")
    return summary, shown, compared, scope


def report(compared: pd.DataFrame, pairs: list[tuple[str, str]], question: str, scope: str,
           cfg: dict | None = None, root: Path = ROOT) -> pd.DataFrame:
    """Register and print the winner-rank comparisons; returns ranks by season and model."""
    cfg = cfg or load_protocol()
    ranks = compared.reset_index().pivot_table(index="SEASON_START", columns="model",
                                               values="winner_rank")
    reg = register(compare(ranks, pairs, question, scope, "winner rank"), root / cfg["register"])
    show(reg, question, scope)
    return ranks


def show(reg: pd.DataFrame, question: str, scope: str) -> None:
    r = reg[(reg.question == question) & (reg.scope == scope)]
    print(f"\n== {question}, {scope} seasons: every comparison so far (two-sided sign test; "
          f"p_holm corrects for {len(r)} tried) ==")
    print(r[["variant", "compared_with", "better", "worse", "tied", "p_two_sided", "p_holm"]]
          .round(4).to_string(index=False))
