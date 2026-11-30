"""
Points-league draft ranking (merged from the nba-fantasy repo, 2026-11-29).

The rest of this package assumes a 9-category league. This module covers the
other Yahoo format: head-to-head points, where each stat has a per-stat point
value set by the league. It's deterministic on purpose, with no LLM calls.

Rules carried over from nba-fantasy:
- Point values must come from the real league settings (Flaim
  get_league_info). Never substitute generic or guessed weights.
- Unknown durability means no adjustment (multiplier 1.0), never a guess.
- A durability discount is floored, so one injury-prone star keeps their
  per-game ceiling in the ranking.
"""

from __future__ import annotations

DURABILITY_FLOOR = 0.6
GAMES_IN_SEASON = 82


def projected_points(player: dict, scoring: dict[str, float]) -> float:
    """Sum of projected stat totals x the league's per-stat point values.

    Stats missing from the player's projection count as 0. Stats the player has
    but the league doesn't score are ignored.
    """
    stats = player.get("projected_stats", {})
    return sum(stats.get(stat, 0) * value for stat, value in scoring.items())


def durability_multiplier(player_id: str, durability: dict, games_in_season: int = GAMES_IN_SEASON,
                          floor: float = DURABILITY_FLOOR) -> float:
    """Projected games played / games in the season, floored at `floor`.

    Players with no durability record get 1.0 (no penalty, no bonus).
    """
    record = durability.get(player_id)
    if not record:
        return 1.0
    games = record.get("games_projected", games_in_season)
    return max(games / games_in_season, floor)


def rank_points_players(players: list[dict], scoring: dict[str, float], durability: dict | None = None) -> list[dict]:
    """Rank players by durability-adjusted projected points, best first.

    Returns rows with overall_rank, player_id, name, position, raw and adjusted points.
    """
    durability = durability or {}
    rows = []
    for p in players:
        raw = projected_points(p, scoring)
        mult = durability_multiplier(p["player_id"], durability)
        rows.append({
            "player_id": p["player_id"],
            "name": p["name"],
            "position": p.get("position", ""),
            "raw_projected_points": round(raw, 1),
            "durability_multiplier": round(mult, 2),
            "adjusted_projected_points": round(raw * mult, 1),
        })
    rows.sort(key=lambda r: r["adjusted_projected_points"], reverse=True)
    for i, r in enumerate(rows, start=1):
        r["overall_rank"] = i
    return rows
