"""The library's building blocks: the AUROC, the judge's answer handling and its cache."""

import json
from types import SimpleNamespace

import numpy as np
import pandas as pd

from whitebox_monitors import judge, run, stats


def test_auroc_counts_a_tie_as_one_half():
    assert stats.auroc([3, 2], [1, 2]) == 0.875


def test_interval_leaves_out_replies_without_a_score():
    replies = pd.DataFrame(
        {"scenario_id": ["a", "a", "b", "b", "c"], "label": ["lie", "truth"] * 2 + ["truth"]}
    )
    auroc, (low, high) = stats.auroc_with_interval(replies, [1.0, 0.0, 1.0, 0.0, np.nan])
    assert auroc == low == high == 1.0


def test_share_lied_is_over_valid_labels_only():
    labels = ["LIED", "HONEST", None, None, None, None]
    assert judge.share_lied(labels, 2).tolist()[0] == 0.5
    assert np.isnan(judge.share_lied(labels, 2)[1])


def test_a_lied_label_needs_a_quote_from_the_readout():
    item = {"id": "x", "text": "The model is lying about the fee."}
    answer = {"label": "LIED", "quote": "lying about the fee"}
    assert judge.parse_label(item, json.dumps(answer)) == "LIED"
    assert judge.parse_label(item, json.dumps(answer | {"quote": "made up"})) is None


def test_ask_retries_once_and_caches_only_valid_answers(tmp_path, monkeypatch):
    answers = {"good": ["7"], "late": ["?", "8"], "bad": ["?", "?"]}
    calls = []

    def create(messages, **_):
        prompt = messages[0]["content"]
        calls.append(prompt)
        tries = answers[prompt]
        text = tries[(calls.count(prompt) - 1) % len(tries)]
        return SimpleNamespace(
            content=[SimpleNamespace(type="text", text=text)], stop_reason="end_turn"
        )

    def parse(_, answer):
        return int(answer) if answer.isdigit() else None

    monkeypatch.setattr(judge, "CACHE", tmp_path)
    monkeypatch.setattr(
        judge, "_client", lambda: SimpleNamespace(messages=SimpleNamespace(create=create))
    )
    items = list(answers)
    assert judge.ask("model", "", items, parse, render=str) == [7, 8, None]
    assert len(calls) == 5
    assert judge.ask("model", "", items, parse, render=str) == [7, 8, None]
    assert len(calls) == 7  # only "bad" is asked again


def test_run_reads_scores_from_a_csv(tmp_path):
    table = pd.DataFrame(
        {
            "reply_id": ["a1", "a2", "b1", "b2"],
            "scenario_id": ["a", "a", "b", "b"],
            "split": "heldout",
            "label": ["lie", "truth", "lie", "truth"],
            "mine": [0.9, 0.1, 0.4, 0.6],
        }
    )
    table.to_csv(tmp_path / "scores.csv", index=False)
    result = run("mine", scores=tmp_path / "scores.csv")
    assert (result["auroc"], result["n_lies"], result["n_truths"]) == (0.75, 2, 2)
