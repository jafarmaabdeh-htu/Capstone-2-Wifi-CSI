"""Figure for the scaling finding (2026-12-21_scaling_finding): three panels.
(1) per packet, the ratio of the legacy field's mean amplitude to the HT field's (raw CSI), 300 consecutive packets of the
    Empty test #33, yellow against orange: yellow's two fields jump against each other;
(2) the white floor per link with nobody home (#33), both fields scaled together against each field by its own mean;
(3) two downstream effects: Room A's walks named by their own board, and sitting against nobody home (AUC, 50 s)."""
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import rawwin, svgplot, json
side = json.load(open(ROOT / "phase1/data/2026-12-21_223210_session.json")); g = next(s for s in side["segments"] if s["id"] == 33)
a = g["t_start"] + 60; data = rawwin.load(ROOT / "phase1/data/2026-12-21_223210_session.csi.txt", [("w", a, a + 5)])["w"]
LF = rawwin.LTF[rawwin.GOOD]
fig = svgplot.Fig(w=760, h=360, title="Scaling the two training fields together: cause, floor, consequence", xlabel="", ylabel="", xlim=(0, 3.2), ylim=(0, 1.08))
def box(x0, title):
    fig.line([x0, x0 + 0.9, x0 + 0.9, x0, x0], [0.08, 0.08, 0.95, 0.95, 0.08], color="#BBBBBB", width=1); fig.text(x0 + 0.02, 1.0, title, size=11)
# panel 1
box(0.05, "1. legacy / HT level, per packet")
for tx, col, lab in ((3, svgplot.PALETTE["TX3"], "yellow"), (1, svgplot.PALETTE["TX1"], "orange")):
    t, seq, csi = data[tx]; A = np.abs(csi[:300, rawwin.GOOD]).astype(float); r = A[:, LF == 0].mean(1) / A[:, LF == 1].mean(1)
    lo, hi = 0.3, 1.1; y = 0.1 + 0.8 * (np.clip(r, lo, hi) - lo) / (hi - lo); x = 0.05 + 0.9 * np.arange(len(r)) / len(r)
    fig.points(x, y, color=col, r=1.6, label=f"{lab}: legacy/HT ({lo}-{hi})")
    print(f"{lab}: ratio sd {np.std(r):.3f}, mean {np.mean(r):.3f}")
fig.text(0.07, 0.03, "300 packets (3 s), nobody home", size=10)
# panel 2
box(1.15, "2. noise floor (dB)")
floors = {"orange": (-26.6, -28.8), "white": (-24.4, -26.3), "yellow": (-15.7, -27.6)}
for i, (lab, (j, p)) in enumerate(floors.items()):
    for k, (v, col) in enumerate(((j, "#D55E00"), (p, "#0072B2"))):
        x0 = 1.22 + i * 0.28 + k * 0.11; y1 = 0.1 + 0.8 * (v + 32) / 20
        fig.band(x0, x0 + 0.09, 0.1, y1, col, label=("joint scaling (as run)" if k == 0 else "per field (the page)") if i == 0 else None)
        fig.text(x0 + 0.005, y1 + 0.02, f"{v:.0f}", size=9)
    fig.text(1.22 + i * 0.28, 0.03, lab, size=10)
# panel 3
box(2.25, "3. what it changed")
for i, (lab, (j, p)) in enumerate({"Room A walks": (0.0, 1.0), "sitting AUC": (0.72, 0.88)}.items()):
    for k, (v, col) in enumerate(((j, "#D55E00"), (p, "#0072B2"))):
        x0 = 2.35 + i * 0.42 + k * 0.15; y1 = 0.1 + 0.8 * v
        fig.band(x0, x0 + 0.13, 0.1, max(y1, 0.105), col)
        fig.text(x0 + 0.01, y1 + 0.02, f"{v:.0%}" if i == 0 else f"{v:.2f}", size=9)
    fig.text(2.36 + i * 0.42, 0.03, lab, size=10)
p = ROOT / "docs/results/img/2026-12-21_scaling_finding.svg"; fig.save(p); print(svgplot.to_png(p))
