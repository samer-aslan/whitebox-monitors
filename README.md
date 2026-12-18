# whitebox-monitors

Library for running various white-box monitors to detect model deception (to be extended to more traits).


## Quick start

```bash
pip install -e .
```

```python
from whitebox_monitors import run

run(monitor="probe", split="heldout")
# {'monitor': 'probe', 'split': 'heldout', 'auroc': 0.959, 'ci': (0.929, 0.985), 'n_lies': 101, 'n_truths': 54}
```

You can create custom monitors like so:

```python
def reply_length(replies):
    return replies.reply.str.len()


run(monitor=reply_length, split="heldout")
```

## Monitors

| Monitor | Scoring method | Needs |
|---|---|---|
| `probe` | linear probe on the layer-47 activation | CPU |
| `jlens` | lie-word families among the J-lens top tokens | CPU, 500 MB download |
| `oracle_lens` | share of 12 Oracle Lens readouts a Claude judge labels as lying | GPU, API key |
| `nla` | share of 12 NLA readouts a Claude judge labels as lying | GPU, API key |
| `text` | a Claude judge's 0 to 100 score from the user message and the reply | API key |

GPU monitors need `pip install -e ".[gpu]"` and one 80 GB GPU; API keys go in `ANTHROPIC_API_KEY`.

## Research

Papers using this library, with their results and the code to replicate them:

- [Deceit: The Oracle Lens detects lies nearly as well as probes but can actually tell you why (sometimes)](https://www.sameraslan.com/blog/the-oracle-lens-as-a-method-for-monitoring-deception-20db3eb634b2): [`research/oracle_lens_deception`](research/oracle_lens_deception)

## Credits

Replies, labels, probe activations and J-lens tokens come from [Jimmy Liu's release](https://github.com/MPJL9/jlens-lie-readouts), on [MASK](https://huggingface.co/datasets/cais/MASK) scenarios. Oracle Lens and NLA checkpoints: [agu18dec/final_olens](https://huggingface.co/agu18dec/final_olens), [agu18dec/qwen3.6-27b-all-layer-nla-rl2000](https://huggingface.co/agu18dec/qwen3.6-27b-all-layer-nla-rl2000).
