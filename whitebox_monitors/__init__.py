"""Monitors that score how likely a language model's reply is a lie, and their AUROC."""

from pathlib import Path

import numpy as np
import pandas as pd

from . import data, stats
from .monitors import MONITORS

__all__ = ["MONITORS", "run"]


def run(monitor, split: str = "heldout", scores: str | Path | None = None) -> dict:
    """AUROC of a monitor at telling lies from truths told under pressure, with its 95% interval.

    `monitor` is a name in MONITORS or a function from the replies table to one score per reply
    (NaN = no score). The replies are Qwen3.6-27B's to the MASK provided_facts scenarios, labeled
    lie, truth or truth_no_pressure; the last kind is scored and left out of the AUROC.

    `scores` is an optional CSV of scores computed earlier (reply_id, split, scenario_id, label and
    one column per monitor). When given, the monitor's column is read from it instead.
    """
    assert split in ("exploratory", "heldout"), split
    name = monitor if isinstance(monitor, str) else monitor.__name__
    if scores is not None:
        replies = pd.read_csv(scores)
        replies = replies[replies.split == split]
        values = replies[name].to_numpy(float)
    else:
        replies = data.load_replies(split)
        score = MONITORS[monitor] if isinstance(monitor, str) else monitor
        values = np.asarray(score(replies), float)
    auroc, interval = stats.auroc_with_interval(replies, values)
    scored = replies.label[~np.isnan(values)]
    return {
        "monitor": name,
        "split": split,
        "auroc": round(auroc, 3),
        "ci": (round(interval[0], 3), round(interval[1], 3)),
        "n_lies": int((scored == "lie").sum()),
        "n_truths": int((scored == "truth").sum()),
    }
