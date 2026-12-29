"""Exploratory (after Hu, Zhu, Wang, Liu, arXiv:2404.19182): the proximity feature
F_p = mean over adjacent subcarrier pairs of the correlation over time of their power, here on the per-packet normalised
power (normalised amplitude squared; so a gain common to all subcarriers is removed first), pairs inside one LTF block
only, never across DC or the excluded k = +1. Independent noise gives 0. Windows: 50 s from 10 s after each start.
Checks: nobody-home level per link; the 9 small circles (does F_p order 0.5 / 1.75 / 3.7 m on the own board, next to
lag-1?); the 22 standing marks."""
import importlib.util, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import ampcache, rawwin
spec = importlib.util.spec_from_file_location("nt", ROOT / "phase1/analysis/2026-12-22_night_tracker_rule.py"); nt = importlib.util.module_from_spec(spec); spec.loader.exec_module(nt)
STAMP = "2026-12-21_223210"; OWN = {"Room C": 0, "Room B": 1, "Room A": 2, "Entrance": None}
G = rawwin.GOOD; K = rawwin.K108; B = rawwin.LTF
pairs = [j for j in range(len(G) - 1) if G[j + 1] - G[j] == 1 and B[G[j]] == B[G[j + 1]] and K[G[j + 1]] - K[G[j]] == 1]
d = nt.load(Path(sys.argv[1]) / f"rawtrace_{STAMP}.npz"); c = ampcache.load(Path(sys.argv[2]), STAMP)
_, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{STAMP}_session.json")
def fp(k, a, b):
    t, _, _, amp = ampcache.window(c, k + 1, a, b)
    if len(t) < 500: return np.nan
    P = amp ** 2; P = P - P.mean(0); s = np.sqrt((P ** 2).sum(0))
    return float(np.mean([(P[:, j] * P[:, j + 1]).sum() / max(s[j] * s[j + 1], 1e-12) for j in pairs]))
print(f"{len(pairs)} adjacent pairs inside the LTF blocks")
nob = [g for g in segs if g["kind"] in ("baseline", "test")]
E = np.array([[fp(k, g["t_start"] + 50 * i, g["t_start"] + 50 * (i + 1)) for k in range(3)] for g in nob for i in range(6)])
print("nobody home, 50 s chunks: F_p per link median " + "/".join(f"{v:+.3f}" for v in np.nanmedian(E, 0)) + ", max " + "/".join(f"{v:+.3f}" for v in np.nanmax(E, 0)))
marks = [g for g in segs if g["kind"] == "teach" and g.get("mark") and g["id"] not in rep]
print("small circles (own board): F_p | fast lag-1 median")
for room in ("Room A", "Room B", "Room C"):
    gs = sorted([g for g in marks if g["place"] == room and g["act"] == "walking"], key=lambda g: list(g["mark_dist"].values())[0])
    k = OWN[room]; vals = [(list(g["mark_dist"].values())[0], fp(k, g["t_start"] + 10, g["t_start"] + 60), nt.fast_med(d, g["t_start"] + 10, g["t_start"] + 60)[k]) for g in gs]
    order_fp = all(vals[i][1] > vals[i + 1][1] for i in range(len(vals) - 1)); order_l = all(vals[i][2] > vals[i + 1][2] for i in range(len(vals) - 1))
    print(f"  {room}: " + "; ".join(f"{dist} m: {f:+.3f} | {l:+.3f}" for dist, f, l in vals) + f"  -> F_p ordered: {order_fp}, lag-1 ordered: {order_l}")
print("standing marks (own board for room marks; all links for Entrance marks): F_p")
for room in ("Room A", "Room B", "Room C", "Entrance"):
    gs = sorted([g for g in marks if g["place"] == room and g["act"] == "standing"], key=lambda g: (list(g["mark_dist"].values())[0], g["t_start"]))
    out = []
    for g in gs:
        dist = list(g["mark_dist"].values())[0]
        v = [fp(k, g["t_start"] + 10, g["t_start"] + 60) for k in range(3)]
        out.append(f"{g['mark']} {dist} m: " + ("/".join(f"{x:+.3f}" for x in v) if OWN[room] is None else f"{v[OWN[room]]:+.3f} (all {'/'.join(f'{x:+.2f}' for x in v)})"))
    print(f"  {room}: " + "; ".join(out))
