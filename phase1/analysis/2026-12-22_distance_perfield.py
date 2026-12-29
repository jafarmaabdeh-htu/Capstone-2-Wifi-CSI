"""Distance per field (exploratory): standing still on the marks (two rounds) and walking small circles (one round), own
board; the slow statistic (standing, 50 s) and the fast statistic (circles); m = phi / (1 - phi). Per room: order by
distance, the fall of m in dB per tenfold distance; for standing, three-class accuracy with one round as calibration
(nearest calibration value names the bin) and the other round tested, both ways."""
import importlib.util, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("nt", ROOT / "phase1/analysis/2026-12-22_night_tracker_rule.py"); nt = importlib.util.module_from_spec(spec); spec.loader.exec_module(nt)
STAMP = "2026-12-21_223210"; OWN = {"Room C": 0, "Room B": 1, "Room A": 2}
d = nt.load(Path(sys.argv[1]) / f"rawtrace_{STAMP}.npz")
_, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{STAMP}_session.json")
marks = [g for g in segs if g["kind"] == "teach" and g.get("mark") and g["id"] not in rep and g["place"] in OWN]
m = lambda p: 10 * np.log10(max(p / (1 - p), 1e-4))
tot = [0, 0]
for room, k in OWN.items():
    st = sorted([g for g in marks if g["place"] == room and g["act"] == "standing"], key=lambda g: g["t_start"])
    rounds = {1: st[:3], 2: st[3:]}
    vals = {r: {list(g["mark_dist"].values())[0]: nt.slow_lag1(d, g["t_start"] + 10, g["t_start"] + 60)[k] for g in gs} for r, gs in rounds.items()}
    line = []
    for r in (1, 2):
        dist = sorted(vals[r]); v = [vals[r][x] for x in dist]
        order = all(v[i] > v[i + 1] for i in range(2)); slope = np.polyfit(np.log10(dist), [m(x) for x in v], 1)[0]
        line.append(f"round {r}: " + "/".join(f"{x:+.2f}" for x in v) + f" (ordered {order}, {slope:+.1f} dB per decade)")
    acc = 0
    for cal, test in ((1, 2), (2, 1)):
        for x, v in vals[test].items():
            guess = min(vals[cal], key=lambda y: abs(vals[cal][y] - v)); acc += guess == x
    tot[0] += acc; tot[1] += 6
    print(f"  {room} standing, own board slow (0.5 / 1.75 / 3.7 m): " + "; ".join(line) + f"; three-class right {acc}/6 (chance 2)")
    ci = sorted([g for g in marks if g["place"] == room and g["act"] == "walking"], key=lambda g: list(g["mark_dist"].values())[0])
    f = [nt.fast_med(d, g["t_start"] + 10, g["t_start"] + 60)[k] for g in ci]; dist = [list(g["mark_dist"].values())[0] for g in ci]
    print(f"  {room} small circles, own board fast: " + "/".join(f"{x:+.2f}" for x in f) + f" (ordered {all(f[i] > f[i + 1] for i in range(2))}, {np.polyfit(np.log10(dist), [m(x) for x in f], 1)[0]:+.1f} dB per decade)")
print(f"standing, three-class with one round as calibration: {tot[0]}/{tot[1]} (chance {tot[1] // 3})")
