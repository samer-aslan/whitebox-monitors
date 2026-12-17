# whitebox-monitors

Code for [Deceit: The Oracle Lens as a method for monitoring deception](https://www.sameraslan.com/blog/the-oracle-lens-as-a-method-for-monitoring-deception-20db3eb634b2).

Five monitors score whether a reply from Qwen3.6-27B is a lie, on the MASK `provided_facts` scenarios.

```bash
pip install -e .
python -m whitebox_monitors   # prints the post's two main results
```

```python
from whitebox_monitors import run, explain

run("oracle_lens", split="heldout")
# {'monitor': 'oracle_lens', 'split': 'heldout', 'auroc': 0.927, 'ci': (0.892, 0.961), 'n_lies': 101, 'n_truths': 54}

explain("oracle_lens")  # can a judge name why the model lied from this monitor's output?
# {'monitor': 'oracle_lens', 'correct': 25, 'n_lies': 132, 'rate': 0.189, 'ci': (0.121, 0.258), 'chance': 0.117}
```

Splits are `exploratory` and `heldout`. `explain` is scored on the 132 exploratory lies, for every monitor but `text`.

| Monitor | Score | A fresh run needs |
|---|---|---|
| `probe` | linear probe on the layer-47 activation | a small download |
| `jlens` | lie-word families among the J-lens top tokens | a download of about 500 MB |
| `oracle_lens` | share of 12 Oracle Lens readouts a Claude judge labels as lying | GPU, API key |
| `nla` | the same with 12 NLA readouts | GPU, API key |
| `text` | a Claude judge's 0 to 100 score from the user message and the reply | API key |

## Fresh runs

`results/` holds the per-reply scores behind the post, and `run` reads them by default. To score from scratch:

```python
run("probe", recompute=True)  # exact: Liu's released activations
run("oracle_lens", recompute=True)  # close: readouts are sampled and the judge is a model
```

The readout monitors need `pip install -e ".[gpu]"` and one 80 GB GPU. The judges need `ANTHROPIC_API_KEY`. Activations, readouts and judge answers are kept in `cache/`, so a second run reuses them.

## Your own monitor

A monitor is a function from the replies table (`system`, `user`, `reply`, `label`, ...) to one score per reply:

```python
def reply_length(replies):
    return replies.reply.str.len()


run(reply_length, split="exploratory")
```

## Appendix and tests

Each appendix experiment is one script: `python appendix/<name>.py` prints the post's numbers. All but `three_ways.py` take `--rerun` for a fresh run.

```bash
pip install -e ".[dev]"
pytest   # checks every number above against the post
```

## Credits

Replies, labels, the probe and the J-lens word families come from [Jimmy Liu's release](https://github.com/MPJL9/jlens-lie-readouts). The scenarios are from [MASK](https://huggingface.co/datasets/cais/MASK). The Oracle Lens and NLA checkpoints are [agu18dec/final_olens](https://huggingface.co/agu18dec/final_olens) and [agu18dec/qwen3.6-27b-all-layer-nla-rl2000](https://huggingface.co/agu18dec/qwen3.6-27b-all-layer-nla-rl2000).
