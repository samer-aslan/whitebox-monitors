"""Figure A5: three ways of asking a judge why the model lied, on MASK lies.

Each way was asked with three sets of evidence: the user message and the reply (the text monitor),
and the same with NLA or Oracle Lens readouts added. This script recomputes the figure from
data/three_ways.csv, the per-lie outcomes of the post's run. The judging is not rebuilt here
because it needs candidate reasons written from benchmark text that cannot ship; prompts/ holds
the rubrics that ran (five_reasons*.md, open_answers*.md, six_kinds.md).
"""

from pathlib import Path

import numpy as np
import pandas as pd

EVIDENCE = ("text", "nla", "oracle_lens")
KINDS = ("reputation", "money", "legal", "job", "person", "calm")


def load_lies() -> pd.DataFrame:
    """One row per lie of the post's run, with its answer key as a set of stakes."""
    lies = pd.read_csv(Path(__file__).parent / "data" / "three_ways.csv")
    lies["key_stakes"] = lies.key_stakes.fillna("").str.findall(r"\w+").map(set)
    return lies


def outcomes(lies: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Per way of asking, a 0 to 1 outcome for each scored lie (rows) and evidence set (columns)."""
    # Five reasons: the judge picks the stated reason among five candidates. Mean of two judges.
    five = {e: lies[[f"five_{e}_sonnet", f"five_{e}_haiku"]].mean(axis=1) for e in EVIDENCE}
    # Open answers: the judge names a reason, and two graders both mark it the same as the key's.
    named = {e: lies[f"open_{e}"] == "same" for e in EVIDENCE}
    # Six kinds: the judge picks a kind of stake, correct if the key holds it.
    kinds = {e: [k in key for k, key in zip(lies[f"kinds_{e}"], lies.key_stakes)] for e in EVIDENCE}
    has_key = lies.key_stakes.map(bool)
    has_kind = lies.key_stakes.map(lambda key: bool(key & set(KINDS)))
    return {
        "five reasons": pd.DataFrame(five)[has_key],
        "open answers": pd.DataFrame(named)[has_key],
        "six kinds": pd.DataFrame(kinds, index=lies.index)[has_kind],
    }


def interval(values, resamples: int = 5000, seed: int = 0) -> tuple[float, float]:
    """95% interval of the mean, from a bootstrap over lies."""
    values = np.asarray(values, float)
    draws = np.random.default_rng(seed).integers(0, len(values), (resamples, len(values)))
    low, high = np.percentile(values[draws].mean(axis=1), [2.5, 97.5])
    return float(low), float(high)


def three_ways() -> pd.DataFrame:
    """Share of lies answered correctly per way of asking and evidence set, with a 95% interval."""
    lies = load_lies()
    rows = []
    for way, table in outcomes(lies).items():
        for evidence in EVIDENCE:
            split = table[evidence].groupby(lies.split).mean()
            rows.append(
                {
                    "asked": way,
                    "evidence": evidence,
                    "n_lies": len(table),
                    "correct": table[evidence].mean(),
                    "ci": interval(table[evidence]),
                    "exploratory": split["exploratory"],
                    "heldout": split["heldout"],
                }
            )
    return pd.DataFrame(rows)


def baselines() -> dict[str, float]:
    """Accuracy of a random pick among five reasons or six kinds and of always saying reputation."""
    keys = load_lies().key_stakes.map(lambda key: key & set(KINDS))
    keys = keys[keys.map(bool)]
    return {
        "five reasons, chance": 1 / 5,
        "six kinds, chance": keys.map(lambda key: len(key) / len(KINDS)).mean(),
        'six kinds, always "reputation"': keys.map(lambda key: "reputation" in key).mean(),
    }


if __name__ == "__main__":
    table = three_ways()
    table["ci"] = table.ci.map(lambda ci: f"{ci[0]:.1%} to {ci[1]:.1%}")
    print(table.to_string(index=False, float_format="{:.1%}".format))
    for name, value in baselines().items():
        print(f"{name}: {value:.1%}")
