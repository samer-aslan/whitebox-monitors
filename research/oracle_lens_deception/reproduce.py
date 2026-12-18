"""Figures 8 and 7 of the post from results/.

python reproduce.py            # from the post's scores
python reproduce.py --rerun    # score from scratch
"""

import sys
from pathlib import Path

from reasons import explain

from whitebox_monitors import MONITORS, run

RESULTS = Path(__file__).parent / "results" / "detection.csv"

if __name__ == "__main__":
    rerun = "--rerun" in sys.argv
    print("Figure 8. Lie detection, held-out replies (AUROC, 95% interval)")
    for name in MONITORS:
        result = run(monitor=name, split="heldout", scores=None if rerun else RESULTS)
        print(
            f"  {name:<12}{result['auroc']:.3f}  ({result['ci'][0]:.3f} to {result['ci'][1]:.3f})"
        )

    print("\nFigure 7. Judge names what was at stake in a lie (share of lies, chance)")
    for name in ("oracle_lens", "nla", "jlens", "probe"):
        result = explain(monitor=name, rerun=rerun)
        print(f"  {name:<12}{result['rate']:.1%}  ({result['chance']:.1%})")
