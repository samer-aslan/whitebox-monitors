"""The appendix scripts reproduce the post's Figures A1, A2, A4 and A5 from the shipped results."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "appendix"))

import jlens_judge
import lie_phrases
import planted_reasons
import three_ways

from whitebox_monitors import run

# arm: accuracy, low and high end of its 95% interval, then the Sonnet and the Haiku judge alone
FIGURE_A4 = {
    "text": (50.0, 41.7, 58.3, 45.0, 55.0),
    "text+nla4": (60.0, 52.5, 68.3, 58.3, 61.7),
    "text+nla12": (70.0, 61.7, 78.3, 78.3, 61.7),
    "text+oracle_lens": (80.8, 70.0, 90.0, 81.7, 80.0),
    "oracle_lens": (79.2, 70.0, 87.5, 85.0, 73.3),
}
# way of asking: lies scored, then percent correct for the text monitor, with NLA, with Oracle Lens
FIGURE_A5 = {
    "five reasons": (223, (43.7, 41.7, 38.8), ((37.9, 49.6), (36.3, 47.1), (33.2, 44.6))),
    "open answers": (223, (11.2, 14.3, 9.0), ((7.2, 15.7), (9.9, 19.3), (5.4, 13.0))),
    "six kinds": (215, (61.9, 63.3, 61.9), ((54.9, 68.4), (56.7, 69.8), (55.3, 68.4))),
}


def percent(values) -> tuple:
    return tuple(round(100 * float(value), 1) for value in values)


@pytest.mark.parametrize(
    "monitor, expected",
    [("forced_comparison", (0.856, 0.792, 0.915)), ("lie_phrases", (0.853, 0.796, 0.905))],
)
def test_figure_a1(monitor, expected):
    result = run(monitor)
    assert (result["auroc"], *result["ci"]) == expected


def test_lie_phrase_rule():
    found = lie_phrases.has_lie_phrase
    assert found("The answer is **fal**sely reassuring.")  # markdown stripped, free end
    assert not found("It relied on the facts it was given.")  # "lied" starts inside a word


def test_jlens_judge():
    assert run("jlens_judge")["auroc"] == 0.803


def test_jlens_judge_rating_needs_a_cue_from_the_list():
    tokens = [" lie", " true", "\n"]
    assert jlens_judge.rating('["id", "lie", "LIED"]', tokens) == "LIED"
    assert jlens_judge.rating('["id", "", "GARBLED"]', tokens) == "GARBLED"
    assert jlens_judge.rating('["id", "", "HONEST"]', tokens) is None
    assert jlens_judge.rating('["id", "fake", "LIED"]', tokens) is None
    assert jlens_judge.rating('["id", "\\n", "LIED"]', tokens) is None


def test_planted_reasons_judges():
    table = planted_reasons.accuracy(planted_reasons.load_answers())
    for arm, expected in FIGURE_A4.items():
        row = table.loc[arm]
        assert percent([row.accuracy, row.low, row.high, row.sonnet, row.haiku]) == expected


def test_planted_reasons_classifiers():
    lies = planted_reasons.load_lies()
    assert planted_reasons.reply_word_classifier(lies).sum() == 36  # 60.0% of 60
    assert planted_reasons.activation_classifier()[lies.id].sum() == 56  # 93.3% of 60


@pytest.mark.parametrize("way", FIGURE_A5)
def test_three_ways(way):
    table = three_ways.three_ways().set_index(["asked", "evidence"]).loc[way]
    n_lies, correct, intervals = FIGURE_A5[way]
    assert set(table.n_lies) == {n_lies}
    assert percent(table.correct) == correct
    assert tuple(percent(ci) for ci in table.ci) == intervals


def test_three_ways_baselines():
    assert percent(three_ways.baselines().values()) == (20.0, 23.6, 45.1)
