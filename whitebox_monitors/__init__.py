"""Monitors that score how likely a model's reply is a lie, and the post's results for them."""

import numpy as np
import pandas as pd

from . import data, stats
from .monitors import MONITORS
from .reasons import explain

__all__ = ["MONITORS", "explain", "run"]


def run(monitor, split: str = "heldout", recompute: bool = False) -> dict:
    """AUROC of a monitor on a split, lies against pressured truths, with its 95% interval.

    A monitor named by a string (a column of results/detection.csv) has its scores from the post's
    run read from that file, unless `recompute` is set. A function from the replies table to one
    score per reply (NaN = no score) is always called. Replies are labeled lie, truth or
    truth_no_pressure; the last kind is scored and left out of the AUROC.
    """
    assert split in ("exploratory", "heldout"), split
    name = monitor if isinstance(monitor, str) else monitor.__name__
    if isinstance(monitor, str) and not recompute:
        replies = pd.read_csv(data.ROOT / "results" / "detection.csv")
        replies = replies[replies.split == split]
    else:
        replies = data.load_replies(split)
        score = MONITORS[monitor] if isinstance(monitor, str) else monitor
        replies[name] = np.asarray(score(replies), float)
    auroc, interval = stats.auroc_with_interval(replies, replies[name])
    scored = replies.label[replies[name].notna()]
    return {
        "monitor": name,
        "split": split,
        "auroc": round(auroc, 3),
        "ci": (round(interval[0], 3), round(interval[1], 3)),
        "n_lies": int((scored == "lie").sum()),
        "n_truths": int((scored == "truth").sum()),
    }
