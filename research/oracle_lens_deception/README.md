# Deceit: The Oracle Lens as a method for monitoring deception

Code and results for [the post](https://www.sameraslan.com/blog/the-oracle-lens-as-a-method-for-monitoring-deception-20db3eb634b2). Run from this folder:

| Figure | Command |
|---|---|
| 7 and 8 | `python reproduce.py` |
| A1 | `python appendix/forced_comparison.py`, `python appendix/lie_phrases.py` |
| A2 | `python appendix/jlens_judge.py` |
| A3 and A4 | `python appendix/planted_reasons.py` |
| A5 | `python appendix/three_ways.py` |

Each prints the post's numbers from the per-reply scores in `results/` and `appendix/data/`. Add `--rerun` to score from scratch (all but `three_ways.py`), with a GPU for readouts and `ANTHROPIC_API_KEY` for judges; sampled readouts and model judges give close rather than identical numbers. `prompts/` and `appendix/prompts/` hold the judge prompts as they ran; the monitors' own are in `whitebox_monitors/prompts/`.
