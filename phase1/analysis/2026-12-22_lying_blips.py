"""Exploratory follow-up to K2: the lying blips one by one; orange's blip rate per room and activity; and whether blips
follow the Mac's Wi-Fi traffic (raised packet loss on any link within 10 s) where no body can cause them (nobody home,
Wi-Fi on). Tonight's session, per-packet cache. Blip: a 2 s window (every 1 s) above the link's nobody-home median + 5
robust spreads (z > 5); also z > 3 for more events."""
import importlib.util, sys
from datetime import datetime
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import ampcache
spec = importlib.util.spec_from_file_location("kk", ROOT / "phase1/analysis/2026-12-22_k2_k3.py"); kk = importlib.util.module_from_spec(spec); spec.loader.exec_module(kk)
nt = kk.nt; STAMP = "2026-12-21_223210"; WIFI_OFF = datetime(2026, 12, 22, 0, 28).timestamp()
d = nt.load(Path(sys.argv[1]) / f"rawtrace_{STAMP}.npz"); c = ampcache.load(Path(sys.argv[2]), STAMP)
_, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{STAMP}_session.json")
nob = [g for g in segs if g["kind"] in ("baseline", "test")]
ref = [np.concatenate([kk.lag2s(c, k + 1, g["t_start"], g["t_stop"]) for g in nob]) for k in range(3)]
med = [np.nanmedian(r[:, 0]) for r in ref]; spr = [1.4826 * np.nanmedian(np.abs(r[:, 0] - m)) for r, m in zip(ref, med)]
def zs(a, b):
    V = [kk.lag2s(c, k + 1, a, b) for k in range(3)]; st = np.arange(a, b - 2 + 1e-9, 1.0)
    return st, np.column_stack([(v[:, 0] - med[k]) / spr[k] for k, v in enumerate(V)]), np.column_stack([v[:, 2] for v in V])
def runs(idx):
    return [i for j, i in enumerate(idx) if j == 0 or i - idx[j - 1] > 3]
print("Q2. the lying blips (z > 5, windows under 5 % loss), one by one:")
for g in segs:
    if g["kind"] == "teach" and g["id"] not in rep and g["act"] == "lying":
        st, Z, L = zs(g["t_start"] + 10, g["t_stop"]); found = False
        for k in range(3):
            for i in runs(np.where((Z[:, k] > 5) & (L[:, k] < 0.05))[0]):
                found = True; around = (st >= st[i] - 10) & (st <= st[i] + 10)
                print(f"  #{g['id']:2d} {g['place']} {datetime.fromtimestamp(st[i]):%H:%M:%S} TX{k + 1}: z {Z[i, k]:5.1f}, loss in the window " + "/".join(f"{100 * x:.0f}%" for x in L[i])
                      + ", highest loss within 10 s " + "/".join(f"{100 * x:.0f}%" for x in np.nanmax(L[around], 0)))
        if not found:
            print(f"  #{g['id']:2d} {g['place']}: none")
print("\nQ2b. orange (TX1) blips per minute by room and activity (z > 5 and z > 3; windows under 5 % loss):")
for act in ("lying", "sitting", "standing"):
    for room in ("Room A", "Room B", "Room C"):
        gs = [g for g in segs if g["kind"] == "teach" and g["id"] not in rep and g["act"] == act and g["place"] == room]
        n5 = n3 = w = 0; per = np.zeros(3, int)
        for g in gs:
            st, Z, L = zs(g["t_start"] + 10, g["t_stop"]); ok = L[:, 0] < 0.05; w += ok.sum()
            n5 += len(runs(np.where((Z[:, 0] > 5) & ok)[0])); n3 += len(runs(np.where((Z[:, 0] > 3) & ok)[0]))
            for k in range(3):
                per[k] += len(runs(np.where((Z[:, k] > 5) & (L[:, k] < 0.05))[0]))
        if gs:
            print(f"  {act:8s} {room}: {len(gs)} steps, {w / 60:4.1f} min: orange z>5 {n5} ({n5 / (w / 60):.2f}/min), z>3 {n3} ({n3 / (w / 60):.2f}/min); z>5 per link TX1/TX2/TX3 {per[0]}/{per[1]}/{per[2]}")
print("\nQ3. nobody home: orange blips in minutes with the Mac's Wi-Fi traffic (any link losing 3 %+ within 10 s) vs quiet ones")
for label, gs in (("Wi-Fi on (#1, #2)", [g for g in nob if g["t_start"] < WIFI_OFF]), ("Wi-Fi off (#33)", [g for g in nob if g["t_start"] >= WIFI_OFF]),
                  ("lying #16 (Wi-Fi on)", [g for g in segs if g["id"] == 16]), ("other lying steps (Wi-Fi on)", [g for g in segs if g["kind"] == "teach" and g["act"] == "lying" and g["id"] not in (16,) and g["id"] not in rep])):
    tot = {"traffic": [0, 0, 0], "quiet": [0, 0, 0]}
    for g in gs:
        a = g["t_start"] + (10 if g["kind"] == "teach" else 0); st, Z, L = zs(a, g["t_stop"])
        busy = np.array([np.nanmax(L[(st >= s - 10) & (st <= s + 10)]) >= 0.03 for s in st])
        for key, m in (("traffic", busy), ("quiet", ~busy)):
            tot[key][0] += m.sum(); tot[key][1] += len(runs(np.where((Z[:, 0] > 5) & m)[0])); tot[key][2] += len(runs(np.where((Z[:, 0] > 3) & m)[0]))
    print(f"  {label:30s} " + "; ".join(f"{k}: {v[0] / 60:4.1f} min, orange z>5 {v[1]} ({v[1] / max(v[0] / 60, 1e-9):.2f}/min), z>3 {v[2]} ({v[2] / max(v[0] / 60, 1e-9):.2f}/min)" for k, v in tot.items()))
