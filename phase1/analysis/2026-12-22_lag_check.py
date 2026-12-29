"""Exploratory check: own-board autocorrelation at lags 1-10 packets for small circles
and nobody home, with the raw amplitude (as in the first distance table) and with the per-packet normalised
amplitude (as in the refinements), to see whether the lag-0 extrapolation is stable."""
import json, subprocess, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import rawwin, svgplot
sp = ROOT / "phase1/data/2026-12-21_223210_session.json"; side = json.loads(sp.read_text())
segs = {g["id"]: g for g in side["segments"] if g.get("duration")}
cases = [("C1 circle 0.5 m (TX1)", 49, 1), ("C3 circle 3.7 m (TX1)", 52, 1), ("A1 circle 0.5 m (TX3)", 47, 3), ("B1 circle 0.5 m (TX2)", 51, 2), ("nobody home #33 (TX1)", 33, 1)]
data = rawwin.load(sp.parent / side["raw_file"], [(i, segs[i]["t_start"] + 5, segs[i]["t_start"] + 55) for _, i, _ in cases])
def acf(t, seq, csi, norm):
    amp = np.abs(csi[:, rawwin.GOOD]).astype(np.float64)
    if norm: amp /= np.maximum(amp.mean(1, keepdims=True), 1e-9)
    out = []
    for s in np.arange(t[0], t[-1] - 10, 10.0):
        sel = (t >= s) & (t < s + 10); x = amp[sel]; q = seq[sel]
        x = x - x.mean(0); tt = (q - q.mean()).astype(float); x -= np.outer(tt, (tt @ x) / (tt @ tt)); var = (x ** 2).mean(0)
        row = []
        for k in range(1, 11):
            i = np.where(q[k:] - q[:-k] == k)[0]; row.append(float(np.mean((x[i] * x[i + k]).mean(0) / np.maximum(var, 1e-12))))
        out.append(row)
    return np.median(np.array(out), 0)
fig = svgplot.Fig(title="Autocorrelation against lag (own board), raw and per-packet normalised amplitude", xlabel="lag (packets, 10 ms each)", ylabel="autocorrelation", xlim=(0.5, 10.5))
cols = ["#D55E00", "#F4A582", "#E6B800", "#7F7F7F", "#56B4E9"]
for (name, i, tx), col in zip(cases, cols):
    for norm, dash in ((False, "5,4"), (True, None)):
        a = acf(*data[i][tx], norm)
        print(f"{name:24s} {'normalised' if norm else 'raw       '}: " + " ".join(f"{v:+.3f}" for v in a))
        fig.line(range(1, 11), a, color=col, width=2, dash=dash, label=f"{name}, {'normalised' if norm else 'raw'}")
p = ROOT / "docs/results/img/2026-12-21_lag_check.svg"; fig.save(p)
subprocess.run(["qlmanage", "-t", "-s", "1400", "-o", str(p.parent), str(p)], capture_output=True, timeout=60)
if (p.parent / (p.name + ".png")).exists(): (p.parent / (p.name + ".png")).rename(p.with_suffix(".png"))
