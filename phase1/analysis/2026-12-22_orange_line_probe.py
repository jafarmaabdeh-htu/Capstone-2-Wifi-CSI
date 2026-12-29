"""Exploratory checks of "orange's line to pink crosses the east side of Room B" (positions not yet known):
1. The floor marks as probes: per mark and round, per link, the slow statistic (standing steps, 50 s), the fast
   statistic (small circles), and the resting level against the other rooms' steps of Part 2 (RSSI in dB and the
   profile-shape change: RMS over subcarriers of the dB difference of the median normalised amplitude).
2. Orange's spectrum 0.1-0.6 Hz in the Room B lying and sitting steps against the empty chunks and the Room A and C
   lying steps (Welch, 50 s segments, median over subcarriers): the highest peak over the band's median, and where."""
import importlib.util, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import ampcache
spec = importlib.util.spec_from_file_location("nt", ROOT / "phase1/analysis/2026-12-22_night_tracker_rule.py"); nt = importlib.util.module_from_spec(spec); spec.loader.exec_module(nt)
spec2 = importlib.util.spec_from_file_location("g2", ROOT / "phase1/analysis/2026-12-22_g2_spectra.py"); g2 = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(g2)
STAMP = "2026-12-21_223210"
d = nt.load(Path(sys.argv[1]) / f"rawtrace_{STAMP}.npz"); c = ampcache.load(Path(sys.argv[2]), STAMP)
_, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{STAMP}_session.json")
marks = [g for g in segs if g["kind"] == "teach" and g.get("mark") and g["id"] not in rep]
def rest(g):
    out = []
    for tx in (1, 2, 3):
        t, _, r, amp = ampcache.window(c, tx, g["t_start"] + 10, g["t_start"] + 60)
        out.append((np.median(r), 20 * np.log10(np.maximum(np.median(amp, 0), 1e-6))))
    return out
R = {g["id"]: rest(g) for g in marks}
print("1. floor marks (rows: mark, round; per link TX1 orange / TX2 white / TX3 yellow)")
print("   standing: slow 50 s per link | RSSI change vs Part 2 steps in other rooms (dB) | profile-shape change (dB RMS)")
for room in ("Room B", "Room A", "Room C"):
    for m in sorted({g["mark"] for g in marks if g["place"] == room}):
        for g in [g for g in marks if g["mark"] == m and g["act"] == "standing"]:
            others = [x for x in marks if x["place"] != room and x["place"] in ("Room A", "Room B", "Room C")]
            s = nt.slow_lag1(d, g["t_start"] + 10, g["t_start"] + 60)
            dr = [R[g["id"]][k][0] - np.median([R[x["id"]][k][0] for x in others]) for k in range(3)]
            ds = [np.sqrt(np.mean((R[g["id"]][k][1] - np.median([R[x["id"]][k][1] for x in others], 0)) ** 2)) for k in range(3)]
            print(f"   {m} ({g['mark_dist']}) #{g['id']}: slow " + "/".join(f"{v:+.2f}" for v in s) + " | RSSI " + "/".join(f"{v:+.1f}" for v in dr) + " | shape " + "/".join(f"{v:.2f}" for v in ds))
        for g in [g for g in marks if g["mark"] == m and g["act"] == "walking"]:
            f = nt.fast_med(d, g["t_start"] + 10, g["t_start"] + 60)
            print(f"   {m} small circle #{g['id']}: fast " + "/".join(f"{v:+.3f}" for v in f))
print("\n2. orange (TX1) spectrum 0.1-0.6 Hz: highest peak over the band's median (dB) and its frequency")
def peak(a, b):
    P = g2.psd(c, 1, a, b); f = np.fft.rfftfreq(g2.SEG, 0.01); band = (f >= 0.1) & (f <= 0.6)
    pb = P[band]; i = int(np.argmax(pb)); return 10 * np.log10(pb[i] / np.median(pb)), f[band][i], 10 * np.log10(np.mean(pb))
rows = []
for g in segs:
    if g["kind"] == "teach" and g["id"] not in rep and g["act"] in ("lying", "sitting") and not g.get("mark"):
        rows.append((f"{g['place']} {g['act']} #{g['id']}", *peak(g["t_start"] + 10, g["t_stop"])))
emp = [peak(g["t_start"] + o, g["t_start"] + o + 110) for g in segs if g["kind"] in ("baseline", "test") for o in (10, 120)]
for name, h, fr, lvl in sorted(rows):
    print(f"   {name:24s} peak +{h:.1f} dB at {fr:.2f} Hz ({60 * fr:.0f}/min); band level {lvl:.1f} dB")
print("   empty chunks: " + "; ".join(f"+{h:.1f} dB at {fr:.2f} Hz, band {lvl:.1f}" for h, fr, lvl in emp))
print(f"   empty chunks: highest peak over the band median: median +{np.median([e[0] for e in emp]):.1f} dB, max +{max(e[0] for e in emp):.1f} dB")
