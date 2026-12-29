"""Figure (S21): how often a single board alone sees a person (the cold-start rule, J1b-z), by activity and room, on the
2026-12-20 and 2026-12-21 recordings. One bar per board: orange at Room C's door, white at Room B's, yellow at Room A's.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_fig_board_coverage.py S21_WINDOWS.json
"""
import json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import svgplot  # noqa: E402
R = json.loads(Path(sys.argv[1]).read_text()); Z = 5.0
COL = {1: "#E69F00", 2: "#999999", 3: "#F0E442"}; NAME = {1: "orange, Room C's door", 2: "white, Room B's door", 3: "yellow, Room A's door"}


def v(r, tx, k):
    l = r["links"].get(str(tx)); x = None if l is None else l.get(k); return np.nan if x is None else float(x)


def main():
    groups = [(k, rm) for k in ("walking", "standing", "sitting") for rm in ("Room A", "Room B", "Room C")]
    fig = svgplot.Fig(w=1000, h=470, title="Which board sees a person in which room (one board alone, the no-baseline rule)",
                      xlabel="", ylabel="share of steps the board alone notices", xlim=(0.4, len(groups) + 0.6), ylim=(-0.32, 1.1))
    fig.xticks = False; fig.m["b"] = 20; fig.m["r"] = 210
    for i, (k, rm) in enumerate(groups, start=1):
        ws = [r for r in R if r["w"]["lab"] == k and r["w"]["room"] == rm]
        for j, tx in enumerate((1, 2, 3)):
            fire = [(v(r, tx, "zp") > Z) if k == "sitting" else ((v(r, tx, "zf") > Z) or (v(r, tx, "zs") > Z)) for r in ws]
            share = float(np.mean(fire)) if ws else 0.0; x0 = i - 0.36 + j * 0.24
            fig.band(x0, x0 + 0.22, 0, share, COL[tx], label=NAME[tx] if i == 1 else None)
            fig.text(x0 + 0.11, share + 0.02, f"{sum(fire)}/{len(ws)}", size=8, anchor="middle")
        fig.text(i, -0.08, rm, size=10, anchor="middle")
    for gi, k in enumerate(("walking", "standing", "sitting")):
        fig.text(2 + 3 * gi, -0.17, k + (" (projection's z)" if k == "sitting" else ""), size=11, anchor="middle")
    fig.text(0.5, -0.29, "J1b-z, z above 5 against the window's own shuffles; walking and standing 10-60 s (2026-12-20 and 21), natural sitting 30-100 s (21 December); 0 false alarms in 30 empty windows for every board", size=9)
    p = ROOT / "docs/results/img/2026-12-22_board_coverage.svg"; fig.save(p); print(svgplot.to_png(p))


if __name__ == "__main__":
    main()
