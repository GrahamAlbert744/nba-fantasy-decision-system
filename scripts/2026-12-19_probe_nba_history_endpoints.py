"""Probe which NBA.com stats endpoints return full-league player seasons before 1996-97.

Purpose : Aim 2 (stars across eras) needs player seasons before 1996-97. Basketball-Reference's
          terms rule out bulk pulls (references/data_sources.yaml), so check NBA.com first:
          does `leagueleaders` (Totals, regular season) list every player for an old season,
          and does `teamyearbyyearstats` give team totals for pace? Read-only, a few calls,
          0.8 s apart. Date: 2026-12-19.
Inputs  : stats.nba.com via nba_api (home PC only)
Outputs : printed row counts and column names; nothing saved
Run     : .venv/Scripts/python scripts/2026-12-19_probe_nba_history_endpoints.py
"""
from __future__ import annotations

import argparse
import sys
import time

from nba_api.stats.endpoints import leagueleaders, teamyearbyyearstats


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seasons", nargs="+", default=["1960-61", "1985-86", "1995-96"])
    args = ap.parse_args()
    for s in args.seasons:
        d = leagueleaders.LeagueLeaders(season=s, per_mode48="Totals", scope="S",
                                        season_type_all_star="Regular Season",
                                        stat_category_abbreviation="PTS", timeout=60).get_data_frames()[0]
        print(s, len(d), "rows;", list(d.columns))
        print(d.head(3).to_string())
        time.sleep(0.8)
    t = teamyearbyyearstats.TeamYearByYearStats(team_id=1610612747, timeout=60).get_data_frames()[0]
    print("Lakers team seasons:", len(t), list(t.columns))
    print(t[t.YEAR.isin(["1985-86", "1960-61"])].to_string())


if __name__ == "__main__":
    main()
