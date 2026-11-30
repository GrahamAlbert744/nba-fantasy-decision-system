"""Tests for src/nba_fantasy/points.py (points-league ranking merged from nba-fantasy)."""

import pytest

from nba_fantasy.points import DURABILITY_FLOOR, durability_multiplier, projected_points, rank_points_players

SCORING = {"pts": 1.0, "reb": 1.2, "ast": 1.5, "to": -1.0}


def test_projected_points_uses_league_values_and_ignores_unscored_stats():
    player = {"projected_stats": {"pts": 100, "reb": 10, "ast": 10, "to": 5, "blk": 99}}
    assert projected_points(player, SCORING) == pytest.approx(100 + 12 + 15 - 5)


def test_missing_stat_counts_as_zero():
    assert projected_points({"projected_stats": {"pts": 10}}, SCORING) == pytest.approx(10)


def test_unknown_durability_is_neutral():
    assert durability_multiplier("nobody", {}) == 1.0


def test_durability_scales_and_is_floored():
    durability = {"a": {"games_projected": 41}, "b": {"games_projected": 10}}
    assert durability_multiplier("a", durability) == pytest.approx(0.5 if DURABILITY_FLOOR <= 0.5 else DURABILITY_FLOOR)
    assert durability_multiplier("b", durability) == DURABILITY_FLOOR


def test_ranking_orders_by_adjusted_points():
    players = [
        {"player_id": "low", "name": "Low", "projected_stats": {"pts": 500}},
        {"player_id": "high", "name": "High", "projected_stats": {"pts": 1000}},
        {"player_id": "hurt", "name": "Hurt", "projected_stats": {"pts": 1200}},
    ]
    rows = rank_points_players(players, SCORING, {"hurt": {"games_projected": 41}})
    assert [r["player_id"] for r in rows] == ["high", "hurt", "low"]
    assert [r["overall_rank"] for r in rows] == [1, 2, 3]
