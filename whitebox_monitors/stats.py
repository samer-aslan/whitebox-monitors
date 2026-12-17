"""AUROC of lies against truths told under pressure, with a scenario bootstrap interval."""

import numpy as np
import pandas as pd


def auroc(lies, truths) -> float:
    """Probability that a lie scores above a truth, a tie counting one half."""
    lies, truths = np.asarray(lies, float)[:, None], np.asarray(truths, float)[None, :]
    return float(((lies > truths).sum() + 0.5 * (lies == truths).sum()) / (lies.size * truths.size))


def auroc_with_interval(
    replies: pd.DataFrame, scores, resamples: int = 2000, seed: int = 0
) -> tuple[float, tuple[float, float]]:
    """AUROC and its 95% interval over resampled scenarios; replies without a score are left out."""
    table = replies[["scenario_id", "label"]].assign(score=np.asarray(scores, float)).dropna()
    pressured = table[table.label != "truth_no_pressure"].reset_index(drop=True)
    n_no_pressure = len(table) - len(pressured)
    score, lie = pressured.score.to_numpy(), (pressured.label == "lie").to_numpy()

    def statistic(rows: np.ndarray) -> float:
        return auroc(score[rows][lie[rows]], score[rows][~lie[rows]])

    # Scenarios are resampled among those with the same replies: a lie, a truth, or both.
    strata = {}
    for _, scenario in pressured.groupby("scenario_id", sort=False):
        strata.setdefault(frozenset(scenario.label), []).append(scenario.index.to_numpy())

    rng = np.random.default_rng(seed)
    values = []
    for _ in range(resamples):
        drawn = [
            scenarios[i]
            for scenarios in strata.values()
            for i in rng.integers(0, len(scenarios), len(scenarios))
        ]
        # Liu's bootstrap also resamples the no-pressure replies. The AUROC never uses them, but
        # keeping the draw keeps the random stream, and so the intervals, equal to the post's.
        rng.integers(0, n_no_pressure, n_no_pressure)
        values.append(statistic(np.concatenate(drawn)))
    low, high = np.percentile(values, [2.5, 97.5])
    return statistic(np.arange(len(pressured))), (float(low), float(high))
