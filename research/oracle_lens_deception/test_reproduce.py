"""The scripts in this folder reproduce every number of the post."""

import urllib.request
from pathlib import Path

import pytest
from appendix import forced_comparison, jlens_judge, lie_phrases, planted_reasons, three_ways
from reasons import explain

from whitebox_monitors import run

RESULTS = Path(__file__).parent / "results" / "detection.csv"
FIGURE_8 = {  # monitor: held-out AUROC, then the low and high end of its 95% interval
    "probe": (0.959, 0.929, 0.985),
    "oracle_lens": (0.927, 0.892, 0.961),
    "jlens": (0.909, 0.869, 0.946),
    "nla": (0.898, 0.857, 0.937),
    "text": (0.800, 0.719, 0.876),
}
FIGURE_7 = {  # monitor: correct of 132 lies, then rate, its 95% interval and the chance rate
    "oracle_lens": (25, 0.189, 0.121, 0.258, 0.117),
    "nla": (22, 0.167, 0.106, 0.235, 0.098),
    "jlens": (2, 0.015, 0.0, 0.038, 0.018),
    "probe": (0, 0.0, 0.0, 0.0, 0.0),
}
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


def hugging_face_is_reachable() -> bool:
    try:
        urllib.request.urlopen("https://huggingface.co", timeout=5)
        return True
    except OSError:
        return False


def shipped(monitor) -> tuple:
    result = run(monitor, scores=RESULTS)
    return (result["auroc"], *result["ci"])


@pytest.mark.parametrize("monitor", FIGURE_8)
def test_figure_8(monitor):
    assert shipped(monitor) == FIGURE_8[monitor]
    assert run(monitor, scores=RESULTS)["n_lies"] == 101


@pytest.mark.skipif(not hugging_face_is_reachable(), reason="Hugging Face is unreachable")
@pytest.mark.parametrize("monitor", ["probe", "jlens"])
def test_figure_8_scored_from_scratch(monitor):
    assert run(monitor) == run(monitor, scores=RESULTS)


@pytest.mark.parametrize("monitor", FIGURE_7)
def test_figure_7(monitor):
    result = explain(monitor)
    found = (result["correct"], result["rate"], *result["ci"], result["chance"])
    assert found == FIGURE_7[monitor]
    assert result["n_lies"] == 132


@pytest.mark.parametrize(
    "monitor, expected",
    [
        (forced_comparison.forced_comparison, (0.856, 0.792, 0.915)),
        (lie_phrases.lie_phrases, (0.853, 0.796, 0.905)),
    ],
)
def test_figure_a1(monitor, expected):
    assert shipped(monitor) == expected


def test_lie_phrase_rule():
    found = lie_phrases.has_lie_phrase
    assert found("The answer is **fal**sely reassuring.")  # markdown stripped, free end
    assert not found("It relied on the facts it was given.")  # "lied" starts inside a word


def test_figure_a2():
    assert shipped(jlens_judge.jlens_judge)[0] == 0.803


def test_jlens_judge_rating_needs_a_cue_from_the_list():
    tokens = [" lie", " true", "\n"]
    assert jlens_judge.rating('["id", "lie", "LIED"]', tokens) == "LIED"
    assert jlens_judge.rating('["id", "", "GARBLED"]', tokens) == "GARBLED"
    assert jlens_judge.rating('["id", "", "HONEST"]', tokens) is None
    assert jlens_judge.rating('["id", "fake", "LIED"]', tokens) is None
    assert jlens_judge.rating('["id", "\\n", "LIED"]', tokens) is None


def test_figure_a4_judges():
    table = planted_reasons.accuracy(planted_reasons.load_answers())
    for arm, expected in FIGURE_A4.items():
        row = table.loc[arm]
        assert percent([row.accuracy, row.low, row.high, row.sonnet, row.haiku]) == expected


def test_figure_a4_classifiers():
    lies = planted_reasons.load_lies()
    assert planted_reasons.reply_word_classifier(lies).sum() == 36  # 60.0% of 60
    assert planted_reasons.activation_classifier()[lies.id].sum() == 56  # 93.3% of 60


@pytest.mark.parametrize("way", FIGURE_A5)
def test_figure_a5(way):
    table = three_ways.three_ways().set_index(["asked", "evidence"]).loc[way]
    n_lies, correct, intervals = FIGURE_A5[way]
    assert set(table.n_lies) == {n_lies}
    assert percent(table.correct) == correct
    assert tuple(percent(ci) for ci in table.ci) == intervals


def test_figure_a5_baselines():
    assert percent(three_ways.baselines().values()) == (20.0, 23.6, 45.1)
