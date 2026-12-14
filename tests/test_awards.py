"""Tests for awards.py on a small synthetic page (no real Basketball-Reference data)."""
from nba_fantasy.awards import parse_award_page


def _table(tid, rows):
    trs = "".join(
        f'<tr><th data-stat="rank">{r}</th>'
        f'<td data-stat="player" data-append-csv="{pid}"><a>{name}</a></td>'
        f'<td data-stat="age">{age}</td><td data-stat="team_id">AAA</td>'
        f'<td data-stat="votes_first">{first}</td><td data-stat="points_won">{pw}</td>'
        f'<td data-stat="points_max">1000</td><td data-stat="award_share">{share}</td></tr>'
        for r, pid, name, age, first, pw, share in rows)
    return f'<table id="{tid}"><thead><tr><th>Rank</th></tr></thead><tbody>{trs}</tbody></table>'


PAGE = (
    "<html><body>"
    + _table("mvp", [("1", "aaa01", "Player A", 28, 90, 950, 0.95),
                     ("2", "bbb01", "Player B", 25, 10, 600, 0.6)])
    + "<!--" + _table("mip", [("1", "ccc01", "Player C", 23, 50, 400, 0.4),
                              ("2T", "ddd01", "Player D", 24, "", 30, 0.03)]) + "-->"
    + _table("some_other_table", [("1", "eee01", "Player E", 30, 1, 1, 0.01)])
    + "</body></html>"
)


def test_parses_visible_and_commented_tables():
    df = parse_award_page(PAGE, 2025)
    assert set(df["award"]) == {"MVP", "MIP"}
    assert len(df) == 4
    assert (df["season_end"] == 2025).all()


def test_fields_are_typed_and_winner_flagged():
    df = parse_award_page(PAGE, 2025).set_index(["award", "player_id"])
    assert df.loc[("MVP", "aaa01"), "won"]
    assert not df.loc[("MIP", "ddd01"), "won"]  # "2T" is a tie for second
    assert df.loc[("MVP", "bbb01"), "award_share"] == 0.6
    assert df.loc[("MIP", "ddd01"), "votes_first"] != df.loc[("MIP", "ddd01"), "votes_first"]  # NaN


def test_page_without_award_tables_gives_empty_frame():
    df = parse_award_page("<html><table id='x'></table></html>", 2025)
    assert df.empty and "award" in df.columns


def test_name_key_matches_initials_accents_and_suffixes():
    from nba_fantasy.awards import name_key
    assert name_key("P.J. Tucker") == name_key("PJ Tucker") == "pjtucker"
    assert name_key("Luka Dončić") == "lukadoncic"
    assert name_key("Jaren Jackson Jr.") == name_key("Jaren Jackson") == "jarenjackson"
    assert name_key(None) == ""
    # regressions found on real data: "JR" as a first name, Turkish dotless i, nicknames
    assert name_key("JR Smith") == name_key("J.R. Smith") == "jrsmith"
    assert name_key("Ömer Aşık") == name_key("Omer Asik") == "omerasik"
    assert name_key("Isaac Austin") == name_key("Ike Austin")


def test_link_to_nba_matches_within_season_and_leaves_ambiguous_unmatched():
    import pandas as pd
    from nba_fantasy.awards import link_to_nba
    votes = parse_award_page(PAGE, 2025)
    seasons = pd.DataFrame({
        "PLAYER_ID": [1, 2, 3, 4, 9],
        "PLAYER_NAME": ["Player A", "Player B", "Player C", "Player C", "Player D"],
        "SEASON_START": [2024, 2024, 2024, 2024, 2023],  # two "Player C"s; D in wrong season
    })
    out = link_to_nba(votes, seasons).set_index("player")
    assert out.loc["Player A", "PLAYER_ID"] == 1
    assert pd.isna(out.loc["Player C", "PLAYER_ID"])
    assert pd.isna(out.loc["Player D", "PLAYER_ID"])
