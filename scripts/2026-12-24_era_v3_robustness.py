"""Aim 2 v3: how far can the era rankings be trusted?

Purpose : runs the v3 plan in references/era_comparison_method.md ("v3 robustness"), written
          before this ran: (1) headline variant chosen on seasons to 2019-20, (2) tests of
          expansion and the ABA merger, (3) rank ranges over luck and scoring choices.
          Date: 2026-12-24.
Inputs  : data/outputs/eras_v2/season_scores.parquet (2026-12-20_compare_era_fixes.py),
          data/processed/ league_player_seasons, player_games, award_votes (parquet)
Outputs : data/outputs/eras_v3/ headline.csv, league_strength.csv, returning_change.csv,
          ranges_<variant>.csv, today_ranges.csv, pairs.csv, one_change.csv, settings.csv;
          one row in references/variant_register.csv
Run     : .venv/Scripts/python scripts/2026-12-24_era_v3_robustness.py   (about a minute)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from nba_fantasy.awards import link_to_nba  # noqa: E402
from nba_fantasy.era_robust import (best_window, descending_ranks, expansion_effect,  # noqa: E402
                                    fixed_pool, noise_constant, rank_ranges, restandardise,
                                    returning_change, signed_z)
from nba_fantasy.eras import (CORE, FULL, FULL_FROM, add_rates, component_z, era_bias,  # noqa: E402
                              season_pool)
from nba_fantasy.holdout import compare, load_protocol, register  # noqa: E402

PROC, OUT = ROOT / "data" / "processed", ROOT / "data" / "outputs" / "eras_v3"
SCORES = ROOT / "data" / "outputs" / "eras_v2" / "season_scores.parquet"
DEV_LAST, LAST_COMPLETE, TRAIN_BEFORE = 2019, 2025, 1996
VARIANTS = [f"{k}_{v}" for k in ("CORE", "FULL") for v in ("V1", "C", "CR", "V")]
SETUP = {"FULL_V": (FULL, FULL_FROM, 176), "CORE_CR": (CORE, 1951, 64)}  # stats, start, fixed pool
CAPS, WINDOWS, MERGER, ABA = (2.5, 3.0, 3.5), (3, 4, 5), 1976, (1967, 1975)


def mvp_votes(d: pd.DataFrame) -> pd.DataFrame:
    v = pd.read_parquet(PROC / "award_votes.parquet")
    v = link_to_nba(v[v["award"] == "MVP"], d.rename(columns={"PLAYER": "PLAYER_NAME"}))
    return v.dropna(subset=["PLAYER_ID"]).astype({"PLAYER_ID": int})


def choose_headline(d: pd.DataFrame, votes: pd.DataFrame) -> str:
    """Step 1: the v2 rule, on development seasons only."""
    pool = d[d["IN_POOL"] & d["SEASON_START"].between(TRAIN_BEFORE, DEV_LAST)]
    ranks = pool.groupby("SEASON_START")[VARIANTS].rank(ascending=False)
    ranks[["PLAYER_ID", "SEASON_START"]] = pool[["PLAYER_ID", "SEASON_START"]]
    won = votes.loc[votes["won"], ["PLAYER_ID", "SEASON_START"]]
    ranks = won.merge(ranks, on=["PLAYER_ID", "SEASON_START"]).set_index("SEASON_START")
    pairs = [("FULL_V", "FULL_CR"), ("CORE_V", "CORE_CR")]
    held = compare(ranks[VARIANTS], pairs, "era weights", "dev", "winner rank")
    register(held, ROOT / load_protocol()["register"])
    keep = {r.variant: r.better >= r.worse for r in held.itertuples()}
    rows = []
    for v in VARIANTS:
        t, p = era_bias(d, v, through_season=DEV_LAST)
        rows.append({"variant": v, "chi2_p": p, "max_ratio": t["ratio"].max(),
                     "worst_decade": int(t.loc[t["ratio"].idxmax(), "DECADE"]),
                     "mvp_seasons": len(ranks), "mvp_top3": (ranks[v] <= 3).mean(),
                     "passes": p >= 0.01 and t["ratio"].max() <= 2 and keep.get(v, True)})
    c = pd.DataFrame(rows)
    best = c[c["passes"]].sort_values(["mvp_top3", "chi2_p"], ascending=False).iloc[0]["variant"]
    c["headline"] = c["variant"] == best
    c.to_csv(OUT / "headline.csv", index=False)
    print("== 1. Headline, chosen on seasons to 2019-20 ==\n" + c.round(3).to_string(index=False))
    print(held[["variant", "compared_with", "better", "worse", "p_two_sided"]].to_string(index=False))
    return best


def league_strength(d: pd.DataFrame) -> float:
    """Step 2. Returns the ABA-era discount (0 if the merger drop isn't shown)."""
    t = returning_change(d[d["SEASON_START"] <= DEV_LAST], "CORE_CR")
    t.to_csv(OUT / "returning_change.csv", index=False)
    other = t[t["SEASON_START"] != MERGER]
    slope, p = expansion_effect(other)
    drop = float(t.loc[t["SEASON_START"] == MERGER, "change"].iloc[0])
    pct = float((other["change"] < drop).mean())
    extra = float(other["change"].mean() - drop)
    shown = pct < 0.05
    pd.DataFrame([{"pairs": len(other), "slope": slope, "p": p, "merger_change": drop,
                   "usual_change": other["change"].mean(), "merger_percentile": pct,
                   "discount": extra if shown else 0.0}]).to_csv(OUT / "league_strength.csv", index=False)
    print(f"\n== 2. League strength ==\nExpansion slope {slope:+.3f} per unit log growth "
          f"({slope * np.log(1.1):+.3f} for 10% more teams), p = {p:.3f}, {len(other)} pairs")
    print(f"Merger: returning players changed {drop:+.3f} vs {other['change'].mean():+.3f} usually; "
          f"percentile {pct:.2f}; discount {'used' if shown else 'not used'}")
    print(other.nlargest(6, "growth").round(3).to_string(index=False))
    return extra if shown else 0.0


class Ranker:
    """Scores, peaks and ranks every player under one set of choices."""

    def __init__(self, variant: str, d: pd.DataFrame, votes: pd.DataFrame, games: pd.DataFrame,
                 discount: float) -> None:
        self.variant, self.discount = variant, discount
        self.comps, start, size = SETUP[variant]
        d = d[d["SEASON_START"].between(start, LAST_COMPLETE)]
        d = d.sort_values(["PLAYER_ID", "SEASON_START"]).reset_index(drop=True)
        self.d, self.rot = d, d["IN_POOL"].to_numpy()
        self.pools = {"grows": self.rot, "fixed": fixed_pool(d, size).to_numpy()}
        self.season = d["SEASON_START"].to_numpy() - d["SEASON_START"].min()
        uncapped = {p: component_z(d, pd.Series(m, index=d.index)) for p, m in self.pools.items()}
        self.z = {(p, c): np.clip(signed_z(cz, self.comps), -c, c)
                  for p, cz in uncapped.items() for c in CAPS}
        keep = d[self.rot]
        self.player, ids = pd.factorize(keep["PLAYER_ID"])
        self.names = keep.groupby("PLAYER_ID")["PLAYER"].last().reindex(ids).tolist()
        self.ids = list(ids)
        self.age = keep["AGE"].to_numpy(float)
        self.minutes = keep["MIN"].to_numpy(float)
        self.start = keep["SEASON_START"].to_numpy()
        share = d[["PLAYER_ID", "SEASON_START"]].merge(
            votes[["PLAYER_ID", "SEASON_START", "award_share"]], how="left")["award_share"]
        self.share = share.fillna(0.0).to_numpy()
        self.train = self.rot & (d["SEASON_START"] < TRAIN_BEFORE).to_numpy() & \
            d["SEASON_START"].isin(votes["SEASON_START"]).to_numpy()
        self.vote_w = {k: self.fit_votes(k) for k in self.z}
        self.noise = self.fit_noise(games, uncapped["grows"])

    def fit_votes(self, key: tuple, counts: np.ndarray | None = None) -> np.ndarray:
        """Vote weights; counts = how often each season is drawn in a resample."""
        sw = None if counts is None else counts[self.season[self.train]]
        w = Ridge(alpha=1.0).fit(self.z[key][self.train], self.share[self.train], sw).coef_
        return w / w.sum() * len(w)

    def base_weights(self, key: tuple) -> np.ndarray:
        return self.vote_w[key] if self.variant.endswith("_V") else np.ones(len(self.comps))

    def random_weights(self, key: tuple, rng: np.random.Generator) -> np.ndarray:
        if not self.variant.endswith("_V"):
            return rng.uniform(0.5, 1.5, len(self.comps))
        s = np.unique(self.season[self.train])
        counts = np.bincount(rng.choice(s, len(s)), minlength=self.season.max() + 1)
        return self.fit_votes(key, counts.astype(float))

    def fit_noise(self, games: pd.DataFrame, cz: pd.DataFrame) -> float:
        g = games[games["SEASON_START"] <= DEV_LAST]
        cz = cz[cz["IN_POOL"]]
        sd = cz.groupby("SEASON_START")[self.comps].std(ddof=0)
        sd["TSA36"] = cz.groupby("SEASON_START")["TSA36"].mean()
        in_pool = cz[["PLAYER_ID", "SEASON_START"]]
        w = dict(zip(self.comps, self.base_weights(("grows", 3.0)), strict=True))
        return noise_constant(g.merge(in_pool), sd, w, self.comps)

    def scores(self, key: tuple = ("grows", 3.0), w: np.ndarray | None = None,
               rng: np.random.Generator | None = None, discount: bool = False) -> np.ndarray:
        """Re-standardised score of every rotation season; rng adds luck."""
        total = self.z[key] @ (self.base_weights(key) if w is None else w)
        pool = self.pools[key[0]]
        s = restandardise(total, self.season, pool)[self.rot]
        if rng is not None:
            sd = pd.Series(total[pool]).groupby(self.season[pool]).std().to_numpy()
            s = s + rng.normal(size=len(s)) * np.sqrt(self.noise / self.minutes) / sd[self.season[self.rot]]
        if discount:
            s = s - self.discount * ((self.start >= ABA[0]) & (self.start <= ABA[1]))
        return s

    def ranks(self, s: np.ndarray, k: int = 3) -> np.ndarray:
        return descending_ranks(best_window(s, self.player, k))

    def age_ranks(self, s: np.ndarray, stars: dict[int, int], k: int = 3) -> list[float]:
        """Rank of each star (player code -> age) among peaks up to that age."""
        cache = {}
        for age in set(stars.values()):
            m = self.age <= age
            codes, new = np.unique(self.player[m], return_inverse=True)
            cache[age] = dict(zip(codes, descending_ranks(best_window(s[m], new, k)), strict=True))
        return [cache[a].get(c, np.nan) for c, a in stars.items()]


def draw_ranks(r: Ranker, stars: dict[int, int], n: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    rng, all_time, at_age = np.random.default_rng(seed), [], []
    for _ in range(n):
        key = (["grows", "fixed"][rng.integers(2)], CAPS[rng.integers(3)])
        k = WINDOWS[rng.integers(3)]
        s = r.scores(key, r.random_weights(key, rng), rng, discount=rng.random() < 0.5)
        all_time.append(r.ranks(s, k))
        at_age.append(r.age_ranks(s, stars, k))
    return np.array(all_time), np.array(at_age)


def one_change(r: Ranker, other: Ranker, watch: list[int]) -> pd.DataFrame:
    """Ranks of the watched players when one choice changes at a time."""
    ones = np.ones(len(r.comps))
    runs = {"as published": r.ranks(r.scores()), "best 4 seasons": r.ranks(r.scores(), 4),
            "best 5 seasons": r.ranks(r.scores(), 5),
            "fixed pool": r.ranks(r.scores(("fixed", 3.0))),
            "cap 2.5": r.ranks(r.scores(("grows", 2.5))), "cap 3.5": r.ranks(r.scores(("grows", 3.5))),
            "equal weights": r.ranks(r.scores(w=ones)),
            "vote weights": r.ranks(r.scores(w=r.vote_w["grows", 3.0]))}
    t = pd.DataFrame({k: v[watch] for k, v in runs.items()}, index=[r.names[i] for i in watch])
    swap = dict(zip(other.ids, other.ranks(other.scores()), strict=True))
    t["other score"] = [swap.get(r.ids[i], np.nan) for i in watch]
    return t


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--draws", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=20261224)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    d = pd.read_parquet(SCORES)
    votes = mvp_votes(d)
    head = choose_headline(d, votes)
    if head not in SETUP:
        raise SystemExit(f"headline is now {head}: add it to SETUP before drawing ranges")
    discount = league_strength(d)

    raw = add_rates(pd.read_parquet(PROC / "league_player_seasons.parquet"))
    raw["IN_POOL"] = season_pool(raw)
    raw = raw.merge(d[["PLAYER_ID", "SEASON_START", "AGE"]], on=["PLAYER_ID", "SEASON_START"], how="left")
    games = pd.read_parquet(PROC / "player_games.parquet")
    rankers = {v: Ranker(v, raw, votes, games, discount) for v in SETUP}
    settings, today, pairs = [], [], []
    for v, r in rankers.items():
        base = r.scores()
        check = d[d["IN_POOL"]].merge(pd.DataFrame({
            "PLAYER_ID": r.d["PLAYER_ID"][r.rot], "SEASON_START": r.start, "S": base}))
        assert np.allclose(check[v], check["S"]), f"{v}: doesn't reproduce the v2 score"
        now = np.flatnonzero(r.start == LAST_COMPLETE)
        now = now[np.argsort(-base[now])][:12]
        stars = {int(r.player[i]): int(r.age[i]) for i in now}
        ranks, ages = draw_ranks(r, stars, args.draws, args.seed)
        t = rank_ranges(ranks, r.names)
        t.insert(1, "published", pd.Series(r.ranks(base)).reindex(t.index))
        t = t[t["published"].notna()]
        t.to_csv(OUT / f"ranges_{v.lower()}.csv", index=False)
        a = rank_ranges(ages, [r.names[c] for c in stars])
        a.insert(1, "published", pd.Series(r.age_ranks(base, stars)).reindex(a.index))
        a.insert(1, "AGE", pd.Series(list(stars.values())).reindex(a.index))
        today.append(a.assign(variant=v))
        se = np.sqrt(r.noise / 2500) / pd.Series((r.z["grows", 3.0] @ r.base_weights(("grows", 3.0)))[r.rot]) \
            .groupby(r.season[r.rot]).std().mean()
        settings.append({"variant": v, "draws": args.draws, "players": len(r.names),
                         "luck_sd_2500_min": se, "discount": discount})
        top = t.head(15).index.tolist()
        filled = np.where(np.isnan(ranks), np.inf, ranks)
        for i, x in enumerate(top):
            pairs += [{"variant": v, "above": r.names[x], "below": r.names[y],
                       "share": float((filled[:, x] < filled[:, y]).mean())} for y in top[i + 1:]]
        print(f"\n== 3. {v}: all-time ranges ({args.draws} draws; luck in a 2,500-minute season "
              f"= {se:.2f} s.d.) ==\n" + t.head(20).round(2).to_string(index=False))
        print(f"\n{v}: today's stars at the same age\n" + a.round(2).to_string(index=False))
    pd.concat(today).to_csv(OUT / "today_ranges.csv", index=False)
    pd.DataFrame(settings).to_csv(OUT / "settings.csv", index=False)
    pairs = pd.DataFrame(pairs)
    pairs.to_csv(OUT / "pairs.csv", index=False)
    sure = pairs[(pairs["share"] >= 0.9) | (pairs["share"] <= 0.1)]
    print(f"\nPairs in each top 15 settled in 90 % of draws: {len(sure)} of {len(pairs)}")
    print(sure.groupby("variant").size().to_string())
    changes = []
    for v, other in (("FULL_V", "CORE_CR"), ("CORE_CR", "FULL_V")):
        r = rankers[v]
        first = r.ranks(r.scores())
        order = np.argsort(first)[:12].tolist()
        order += [i for i in (r.names.index(n) for n in ("Stephen Curry", "Victor Wembanyama"))
                  if i not in order]
        changes.append(one_change(r, rankers[other], order).assign(variant=v))
        print(f"\n== {v}: one choice changed at a time ==\n"
              + changes[-1].drop(columns="variant").to_string())
    pd.concat(changes).to_csv(OUT / "one_change.csv", index_label="PLAYER")


if __name__ == "__main__":
    main()
