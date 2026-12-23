"""Holdout protocol: season splits, the comparison register and the one-look rule."""
import pandas as pd
import pytest

from nba_fantasy.holdout import (
    backtest, compare, holm, load_protocol, open_locked, register, seasons_in, split_of)

CFG = {"locked_first": 2020, "locked_last": 2025, "prospective_first": 2026,
       "register": "reg.csv", "looks": "looks.csv"}


def test_split_boundaries_and_real_protocol():
    assert [split_of(s, CFG) for s in (2019, 2020, 2025, 2026)] == [
        "dev", "locked", "locked", "prospective"]
    assert seasons_in([2026, 2019, 2018, 2019, 2021], "dev", CFG) == [2018, 2019]
    real = load_protocol()
    assert real["prospective_first"] == real["locked_last"] + 1


def test_holm_matches_hand_calculation():
    p = pd.Series([0.04, 0.01, 0.03], index=["a", "b", "c"])
    # sorted: .01*3=.03, .03*2=.06, .04*1=.04 -> raised to .06 (never below an earlier one)
    assert holm(p).round(6).to_dict() == {"a": 0.06, "b": 0.03, "c": 0.06}


def test_compare_direction():
    per = pd.DataFrame({"m": [1, 1, 5, 2], "base": [2, 3, 4, 2]})
    r = compare(per, [("m", "base")], "Q", "dev", "winner rank").iloc[0]
    assert (r.better, r.worse, r.tied) == (2, 1, 1)
    r = compare(per, [("m", "base")], "Q", "dev", "auc", lower_is_better=False).iloc[0]
    assert (r.better, r.worse) == (1, 2)


def test_register_keeps_history_and_corrects_for_everything_tried(tmp_path):
    path = tmp_path / "reg.csv"
    per = pd.DataFrame({"m": [1] * 6, "m2": [1] * 6, "base": [2] * 6})
    first = register(compare(per, [("m", "base")], "Q", "dev", "rank", when="2026-01-01"), path)
    assert first.p_holm.iloc[0] == pytest.approx(0.03125)
    both = register(compare(per, [("m", "base"), ("m2", "base")], "Q", "dev", "rank",
                            when="2026-02-01"), path)
    assert len(both) == 2                                        # rerun replaced, not repeated
    assert both.set_index("variant").loc["m", "date"] == "2026-01-01"
    assert both.p_holm.tolist() == pytest.approx([0.0625, 0.0625])  # second try costs both


def test_locked_seasons_open_once_per_question(tmp_path):
    path = tmp_path / "looks.csv"
    open_locked("Q", "m", "final check", path)
    with pytest.raises(RuntimeError, match="already used"):
        open_locked("Q", "m2", "another go", path)
    open_locked("Other", "m", "final check", path)
    with pytest.raises(ValueError):
        open_locked("Third", "m", " ", path)


def test_backtest_never_touches_locked_seasons_by_default(tmp_path):
    lab = pd.DataFrame({"SEASON_START": range(2008, 2027)})
    seen = []

    def score(train, test):
        seen.append((set(train.SEASON_START), set(test.SEASON_START)))
        return test

    def evaluate(scored, split):
        return pd.DataFrame({"split": [split]}), scored.assign(split=split)

    *_, scope = backtest(lab, score, evaluate, "Q", tmp_path, cfg=CFG, root=tmp_path)
    assert scope == "dev"
    assert max(max(tr | te) for tr, te in seen) == 2019
    assert all(not tr & te for tr, te in seen)

    seen.clear()
    *_, scope = backtest(lab, score, evaluate, "Q", tmp_path, final_look="done choosing",
                         cfg=CFG, root=tmp_path)
    assert scope == "locked"
    assert seen == [(set(range(2008, 2020)), set(range(2020, 2026)))]
    with pytest.raises(RuntimeError):
        backtest(lab, score, evaluate, "Q", tmp_path, final_look="again", cfg=CFG, root=tmp_path)
