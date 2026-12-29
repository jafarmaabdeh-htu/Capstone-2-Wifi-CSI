"""Plain-text data for the report's charts, per field (2026-12-22): the legacy-to-HT level ratio of 300 consecutive packets
(Empty test #33, yellow and orange); the small-circle lag-1 per room (own board, 10 s chunks); the 75 activity windows of
2026-12-21 (fast, slow, best link) with the old 99 % thresholds and the confusion table. Paths are the night's scratch files."""
import importlib.util, json, os, sys
from datetime import datetime
from pathlib import Path
import numpy as np
ROOT = Path("/Users/camel/Documents/University/CSIWifi"); sys.path.insert(0, str(ROOT / "phase1/analysis"))
import rawwin, ampcache
spec = importlib.util.spec_from_file_location("nt", ROOT / "phase1/analysis/2026-12-22_night_tracker_rule.py"); nt = importlib.util.module_from_spec(spec); spec.loader.exec_module(nt)
T = Path("/private/tmp/claude-501/s/441199467075/scratchpad"); STAMP = "2026-12-21_223210"
side = json.load(open(ROOT / f"phase1/data/{STAMP}_session.json")); g33 = next(s for s in side["segments"] if s["id"] == 33)
a = g33["t_start"] + 60; data = rawwin.load(ROOT / f"phase1/data/{STAMP}_session.csi.txt", [("w", a, a + 5)])["w"]; LF = rawwin.LTF[rawwin.GOOD]
print(f"1. ratio values: Empty test #33, starting {datetime.fromtimestamp(a):%H:%M:%S} (60 s after its start), first 300 packets of each link")
for tx, lab in ((3, "yellow"), (1, "orange")):
    t, seq, csi = data[tx]; A = np.abs(csi[:300, rawwin.GOOD]).astype(float); r = A[:, LF == 0].mean(1) / A[:, LF == 1].mean(1)
    print(f"{lab} (first packet {datetime.fromtimestamp(t[0]):%H:%M:%S.%f}"[:-3] + f", last {datetime.fromtimestamp(t[299]):%H:%M:%S}): " + ",".join(f"{x:.2f}" for x in r))
os.environ["CSI_PERFIELD"] = "1"; c = ampcache.load(T / "ampcache", STAMP)
d = nt.load(T / f"pf/rawtrace_{STAMP}.npz"); _, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{STAMP}_session.json")
OWN = {"Room C": 1, "Room B": 2, "Room A": 3}
def lag1(t, seq, amp, a, b):
    vals = []
    for s0 in np.arange(a, b - 10 + 1e-9, 10.0):
        sel = (t >= s0) & (t < s0 + 10); x = amp[sel]; q = seq[sel]
        if len(q) < 300: continue
        x = x - x.mean(0); tt = (q - q.mean()).astype(float); x = x - np.outer(tt, (tt @ x) / (tt @ tt)); var = (x ** 2).mean(0); p = np.where(np.diff(q) == 1)[0]
        vals.append(np.mean((x[p] * x[p + 1]).mean(0) / np.maximum(var, 1e-12)))
    return float(np.median(vals))
print("\n6. distance chart, per field: lag-1 per 10 s chunk from 5 s after the start, median over the step's chunks, own board")
for room in ("Room A", "Room B", "Room C"):
    gs = sorted([g for g in segs if g["kind"] == "teach" and g.get("mark") and g["place"] == room and g["act"] == "walking"], key=lambda g: list(g["mark_dist"].values())[0])
    v = [lag1(*ampcache.window(c, OWN[room], g["t_start"], g["t_stop"])[:2], ampcache.window(c, OWN[room], g["t_start"], g["t_stop"])[3], g["t_start"] + 5, g["t_stop"]) for g in gs]
    print(f"  {room} ({OWN[room]}): " + " / ".join(f"{x:.2f}" for x in v) + " at 0.5 / 1.75 / 3.7 m")
nob = [g for g in segs if g["kind"] in ("baseline", "test")]
E = [lag1(*ampcache.window(c, k, g["t_start"], g["t_stop"])[:2], ampcache.window(c, k, g["t_start"], g["t_stop"])[3], g["t_start"] + 5, g["t_stop"]) for g in nob for k in (1, 2, 3)]
print(f"  empty house (3 nobody-home recordings x 3 links): median {np.median(E):.2f} (range {min(E):.2f} to {max(E):.2f})")
print("\n7. activity chart, per field (75 windows of 50 s; fast = median 2 s lag-1, slow = 4 Hz slow lag-1; best of 3 links)")
nw = [(x, x + 50) for g in nob for x in np.arange(g["t_start"], g["t_stop"] - 50 + 1e-9, 5.0)]
tf = np.nanpercentile([np.nanmax(nt.fast_med(d, x, y)) for x, y in nw], 99); ts = np.nanpercentile([np.nanmax(nt.slow_lag1(d, x, y)) for x, y in nw], 99)
rows = []
for g in segs:
    if g["kind"] == "teach" and g["id"] in rep: continue
    parts = [(g["t_start"] + 50 * i, g["t_start"] + 50 * (i + 1)) for i in range(6)] if g["kind"] in ("baseline", "test") else [(g["t_start"] + 10, g["t_start"] + 60)]
    lab = "empty" if g["kind"] in ("baseline", "test") else g["act"]; room = "" if lab == "empty" else g["place"]
    for x, y in parts:
        f, s = np.nanmax(nt.fast_med(d, x, y)), np.nanmax(nt.slow_lag1(d, x, y)); rows.append((lab, room, f, s))
for r in rows: print(f"{r[0]},{r[1]},{r[2]:.3f},{r[3]:.3f}")
print(f"thresholds (99 % of the {len(nw)} nobody-home 50 s windows, every 5 s): fast {tf:.3f}, slow {ts:.3f}")
from collections import Counter
cnt = Counter((r[0], "walking" if r[2] > tf else ("standing" if r[3] > ts else "resting or empty")) for r in rows)
print("truth \\ called: walking / standing / resting or empty")
for lab in ("walking", "standing", "sitting", "lying", "empty"):
    print(f"  {lab} ({sum(v for (l, _), v in cnt.items() if l == lab)}): " + " / ".join(str(cnt.get((lab, p), 0)) for p in ("walking", "standing", "resting or empty")))
