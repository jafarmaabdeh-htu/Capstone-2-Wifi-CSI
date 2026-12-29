"""Per-field re-runs (exploratory): (a) noise floor against RSSI and the two-floor fit; (b) the two-leg sketch refitted
to the per-field walking profiles; (c) the own board's lag-1 against distance on the small circles (fast and slow)."""
import importlib.util, os, sys
from datetime import datetime
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import ampcache
spec = importlib.util.spec_from_file_location("nt", ROOT / "phase1/analysis/2026-12-22_night_tracker_rule.py"); nt = importlib.util.module_from_spec(spec); spec.loader.exec_module(nt)
spec2 = importlib.util.spec_from_file_location("L", ROOT / "phase1/analysis/2026-12-22_l_two_leg_model.py")
assert os.environ.get("CSI_PERFIELD") == "1"
STAMP = "2026-12-21_223210"; OWN = {"Room C": 0, "Room B": 1, "Room A": 2}
OFF = [(datetime(2026, 12, 22, 0, 28).timestamp(), datetime(2026, 12, 22, 0, 51).timestamp()), (datetime(2026, 12, 22, 0, 59).timestamp(), 2e9)]
T = Path(sys.argv[1]); d = nt.load(T / f"rawtrace_{STAMP}.npz"); c = ampcache.load(Path(sys.argv[2]), STAMP)
_, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{STAMP}_session.json")
print("(a) per-field white floor against RSSI (still 10 s windows) and relative floor^2 = e^2 + N / P")
pts = {k: [] for k in range(3)}
for a in np.arange(d["t"][0], d["t"][-1] - 10, 10.0):
    sel = (d["t"] >= a) & (d["t"] < a + 10)
    if not sel.any(): continue
    mov = (d["fast"][sel] > d["thr"]).any(0); off = any(x <= a < y for x, y in OFF)
    for k in range(3):
        if mov[k]: continue
        t, seq, r, amp = ampcache.window(c, k + 1, a, a + 10)
        if len(t) < 500: continue
        p = np.where(np.diff(seq) == 1)[0]; pts[k].append((np.median(r), ((amp[p + 1] - amp[p]) ** 2).mean() / 2, off))
allx, ally = [], []
for k, name in enumerate(("orange", "white", "yellow")):
    P = np.array(pts[k]); x = 10 ** (-P[:, 0] / 10); y = P[:, 1]; allx += list(x); ally += list(y)
    for lab, m in (("all", np.ones(len(P), bool)), ("Wi-Fi off", P[:, 2] == 1)):
        slope = np.polyfit(P[m, 0], 10 * np.log10(y[m]), 1)[0]
        (e2, N), *_ = np.linalg.lstsq(np.column_stack([np.ones(m.sum()), x[m]]), y[m], rcond=None)
        cross = f"crossover {10 * np.log10(N / e2):.1f} dBm" if N > 0 and e2 > 0 else "receiver-noise term not supported (N <= 0)"
        print(f"  {name:6s} {lab:9s} n={m.sum():4d}: RSSI {np.percentile(P[m, 0], 5):.0f} to {np.percentile(P[m, 0], 95):.0f} dBm, floor {np.percentile(10 * np.log10(y[m]), 5):.1f} to {np.percentile(10 * np.log10(y[m]), 95):.1f} dB, "
              f"slope {slope:+.2f} dB/dB; e = {10 * np.log10(max(e2, 1e-12)):.1f} dB, {cross}")
(e2, N), *_ = np.linalg.lstsq(np.column_stack([np.ones(len(allx)), allx]), np.array(ally), rcond=None)
print(f"  pooled: e = {10 * np.log10(max(e2, 1e-12)):.1f} dB, " + (f"crossover {10 * np.log10(N / e2):.1f} dBm" if N > 0 and e2 > 0 else "no receiver-noise term (N <= 0)"))
print("\n(b) walking profiles per field (median of the fast statistic over 10-60 s per link) and the two-leg sketch refitted")
meas = {}
for room in ("Room A", "Room B", "Room C"):
    gs = [g for g in segs if g["kind"] == "teach" and g["id"] not in rep and g["act"] == "walking" and g["place"] == room]
    v = np.median([nt.fast_med(d, g["t_start"] + 10, g["t_start"] + 60) for g in gs], 0); meas[room] = tuple(np.clip(v / (1 - v), 1e-3, None)); print(f"  {room}: fast " + "/".join(f"{x:+.3f}" for x in v))
L = importlib.util.module_from_spec(spec2)
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    spec2.loader.exec_module(L)
best = None
for xp in np.arange(-4.0, 3.6, 0.5):
    err = 0
    for room, person in L.PEOPLE.items():
        if room in meas:
            pr = L.profile(person, (xp, -1.0)); rel = pr - pr.max(); m = 10 * np.log10(np.array(meas[room])); m = m - m.max()
            err += np.sum((np.clip(rel, -20, 0) - np.clip(m, -20, 0)) ** 2)
    if best is None or err < best[0]: best = (err, xp)
    print(f"    pink at x = {xp:+.1f}: squared error {err:.0f}")
print(f"  closest pink position now: x = {best[1]:+.1f} m (error {best[0]:.0f} dB^2)")
print("\n(c) small circles, own board: fast (median 10-60 s) and slow (50 s) per distance, per field")
marks = [g for g in segs if g["kind"] == "teach" and g.get("mark") and g["id"] not in rep and g["act"] == "walking"]
for room in ("Room A", "Room B", "Room C"):
    gs = sorted([g for g in marks if g["place"] == room], key=lambda g: list(g["mark_dist"].values())[0]); k = OWN[room]
    f = [nt.fast_med(d, g["t_start"] + 10, g["t_start"] + 60)[k] for g in gs]; s = [nt.slow_lag1(d, g["t_start"] + 10, g["t_start"] + 60)[k] for g in gs]
    dist = [list(g["mark_dist"].values())[0] for g in gs]
    print(f"  {room}: " + "; ".join(f"{x} m fast {a:+.3f} slow {b:+.3f}" for x, a, b in zip(dist, f, s)) + f" -> fast ordered {all(f[i] > f[i + 1] for i in range(2))}, slow ordered {all(s[i] > s[i + 1] for i in range(2))}"
          + f"; slope of m in dB per decade {np.polyfit(np.log10(dist), 10 * np.log10(np.clip(np.array(f) / (1 - np.array(f)), 1e-4, None)), 1)[0]:+.1f}")
