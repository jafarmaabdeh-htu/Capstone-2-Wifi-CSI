"""Exploratory: what limits a resting person's visibility, the receiver's own noise or something proportional to the
direct path? Over the whole night, per link and 10 s window: the median RSSI and the white-noise floor of the
per-packet normalised amplitude, from consecutive packets only: sigma^2 = mean((a[i+1] - a[i])^2) / 2 per subcarrier,
expressed (a) relative to the packet's mean amplitude (as the statistics use it): mean over subcarriers, in dB, and
(b) relative to each subcarrier's own mean: median over subcarriers of sigma^2 / mean^2, in dB. Windows with motion
(any tick of the window above the link's nobody-home 99th percentile) are left out. Slope of the floor against RSSI:
-1 dB per dB = receiver-noise limited; 0 = limited by something proportional to the signal (scaling, quantisation).
Then the levels of walking, standing, sitting and lying against that floor."""
import importlib.util, sys
from datetime import datetime
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import ampcache
spec = importlib.util.spec_from_file_location("nt", ROOT / "phase1/analysis/2026-12-22_night_tracker_rule.py"); nt = importlib.util.module_from_spec(spec); spec.loader.exec_module(nt)
STAMP = "2026-12-21_223210"; OFF = [(datetime(2026, 12, 22, 0, 28).timestamp(), datetime(2026, 12, 22, 0, 51).timestamp()), (datetime(2026, 12, 22, 0, 59).timestamp(), 2e9)]
d = nt.load(Path(sys.argv[1]) / f"rawtrace_{STAMP}.npz"); c = ampcache.load(Path(sys.argv[2]), STAMP)
def floor_of(t, seq, amp):
    p = np.where(np.diff(seq) == 1)[0]
    if len(p) < 200: return np.nan, np.nan
    s2 = ((amp[p + 1] - amp[p]) ** 2).mean(0) / 2; mu = amp.mean(0)
    return 10 * np.log10(s2.mean()), 10 * np.log10(np.median(s2 / np.maximum(mu, 1e-6) ** 2))
rows = {k: [] for k in range(3)}
t0, t1 = d["t"][0], d["t"][-1]
for a in np.arange(t0, t1 - 10, 10.0):
    sel = (d["t"] >= a) & (d["t"] < a + 10)
    if not sel.any(): continue
    moving = (d["fast"][sel] > d["thr"]).any(0)
    wifi_off = any(x <= a < y for x, y in OFF)
    for k in range(3):
        if moving[k]: continue
        t, seq, r, amp = ampcache.window(c, k + 1, a, a + 10)
        if len(t) < 500: continue
        fa, fb = floor_of(t, seq, amp); rows[k].append((a, np.median(r), fa, fb, wifi_off))
print("noise floor of the normalised amplitude against RSSI, still 10 s windows of the whole night")
for k, name in enumerate(("TX1 orange", "TX2 white", "TX3 yellow")):
    R = np.array(rows[k], dtype=float)
    for lab, m in (("all", np.ones(len(R), bool)), ("Wi-Fi off", R[:, 4] == 1), ("Wi-Fi on", R[:, 4] == 0)):
        x, ya, yb = R[m, 1], R[m, 2], R[m, 3]
        if len(x) < 20 or np.ptp(x) < 2: 
            print(f"  {name} {lab:9s}: n={len(x)}, RSSI range {np.ptp(x) if len(x) else 0:.0f} dB (too narrow for a slope)"); continue
        sa = np.polyfit(x, ya, 1)[0]; sb = np.polyfit(x, yb, 1)[0]
        q = lambda v: f"{np.percentile(v, 5):.1f} to {np.percentile(v, 95):.1f}"
        print(f"  {name} {lab:9s}: n={len(x):4d}, RSSI {q(x)} dBm; floor (a) {q(ya)} dB, slope {sa:+.2f} dB per dB; floor (b) {q(yb)} dB, slope {sb:+.2f} dB per dB")
    # binned view for white
    if k == 1:
        R2 = R[R[:, 4] == 1]
        for lo in range(int(np.floor(R2[:, 1].min())), int(np.ceil(R2[:, 1].max()))):
            m = (R2[:, 1] >= lo) & (R2[:, 1] < lo + 1)
            if m.sum() >= 5: print(f"      white, Wi-Fi off, RSSI {lo} dBm: n={m.sum():3d}, floor (a) {np.median(R2[m, 2]):.1f} dB, (b) {np.median(R2[m, 3]):.1f} dB")
# levels of each activity against the floor, own board, 110 s chunks: band power 0.08-10 Hz of the fluctuation vs the
# white floor scaled to the same band
_, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{STAMP}_session.json")
OWN = {"Room C": 0, "Room B": 1, "Room A": 2}
print("\nlevels against the floor (own board; 110 s from 10 s after the start; dB of the 0.08-10 Hz motion power above the noise in that band)")
def level(k, a, b):
    t, seq, _, amp = ampcache.window(c, k + 1, a, b)
    g = np.arange(a, b, 0.01); X = np.column_stack([np.interp(g, t, amp[:, j]) for j in range(amp.shape[1])]); X -= X.mean(0)
    F = np.fft.rfft(X, axis=0); f = np.fft.rfftfreq(len(g), 0.01)
    band = (np.abs(F[(f >= 0.08) & (f <= 10)]) ** 2).sum(0).mean(); fl = (np.abs(F[(f >= 20) & (f <= 40)]) ** 2).sum(0).mean()
    return band, fl * ((10 - 0.08) / 20.0)
nob = [g for g in segs if g["kind"] in ("baseline", "test")]
ratio = np.median([[level(k, g["t_start"] + o, g["t_start"] + o + 110)[0] / level(k, g["t_start"] + o, g["t_start"] + o + 110)[1] for k in range(3)] for g in nob for o in (10, 120)], 0)
print("  empty house: band power / (floor scaled to the band) per link " + "/".join(f"{v:.2f}" for v in ratio) + " (the empty house's own colour, removed below)")
for act in ("walking", "standing", "sitting", "lying"):
    vals = []
    for g in segs:
        if g["kind"] == "teach" and g["id"] not in rep and g["act"] == act and g["place"] in OWN and g["t_stop"] - g["t_start"] >= 119:
            k = OWN[g["place"]]; bp, fl = level(k, g["t_start"] + 10, g["t_stop"]); vals.append(10 * np.log10(max(bp / (ratio[k] * fl) - 1, 1e-3)))
    print(f"  {act:8s}: n={len(vals):2d}, person's motion power over the noise in 0.08-10 Hz: median {np.median(vals):+.1f} dB (range {min(vals):+.1f} to {max(vals):+.1f}; -30 means none measurable)")
