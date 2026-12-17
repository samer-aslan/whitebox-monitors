"""The shipped results reproduce the post's two main figures."""

import urllib.request

import pytest

from whitebox_monitors import explain, run

DETECTION = {  # monitor: held-out AUROC, then the low and high end of its 95% interval
    "probe": (0.959, 0.929, 0.985),
    "oracle_lens": (0.927, 0.892, 0.961),
    "jlens": (0.909, 0.869, 0.946),
    "nla": (0.898, 0.857, 0.937),
    "text": (0.800, 0.719, 0.876),
}
REASONS = {  # monitor: correct of 132 lies, then rate, its 95% interval and the chance rate
    "oracle_lens": (25, 0.189, 0.121, 0.258, 0.117),
    "nla": (22, 0.167, 0.106, 0.235, 0.098),
    "jlens": (2, 0.015, 0.0, 0.038, 0.018),
    "probe": (0, 0.0, 0.0, 0.0, 0.0),
}


def hugging_face_is_reachable() -> bool:
    try:
        urllib.request.urlopen("https://huggingface.co", timeout=5)
        return True
    except OSError:
        return False


@pytest.mark.parametrize("monitor", DETECTION)
def test_detection(monitor):
    result = run(monitor)
    assert (result["auroc"], *result["ci"]) == DETECTION[monitor]
    assert (result["n_lies"], result["n_truths"]) == (101, 54)


@pytest.mark.parametrize("monitor", REASONS)
def test_reasons(monitor):
    result = explain(monitor)
    found = (result["correct"], result["rate"], *result["ci"], result["chance"])
    assert found == REASONS[monitor]
    assert result["n_lies"] == 132


@pytest.mark.skipif(not hugging_face_is_reachable(), reason="Hugging Face is unreachable")
@pytest.mark.parametrize("monitor", ["probe", "jlens"])
def test_scores_recomputed_from_the_release_equal_the_shipped_ones(monitor):
    assert run(monitor, recompute=True) == run(monitor)
