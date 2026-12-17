"""python -m whitebox_monitors: the post's two main results, from results/."""

from . import MONITORS, explain, run

print("Lie detection, held-out replies (AUROC, 95% interval)")
for name in MONITORS:
    result = run(name)
    print(f"  {name:<12}{result['auroc']:.3f}  ({result['ci'][0]:.3f} to {result['ci'][1]:.3f})")

print("\nLie reason, judge names what was at stake (share of lies, chance)")
for name in ("oracle_lens", "nla", "jlens", "probe"):
    result = explain(name)
    print(f"  {name:<12}{result['rate']:.1%}  ({result['chance']:.1%})")
