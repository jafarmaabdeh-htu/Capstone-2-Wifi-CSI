"""F6 design check (exploratory; a check of the design, not a result): rule H with its ranks taken from a short stand-in
calibration walk only (about 30 s from the first walk of each room and of the Hallway), h = 0.35, scored on the session's
remaining walks; next to the transductive version (ranks among all of the session's walking windows, the H study).

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_f6_calibration_check.py FEATURES.npz
"""
import json, sys
from collections import Counter
import numpy as np
z = np.load(sys.argv[1], allow_pickle=True); P = z["P"]; T = z["t"]; meta = json.loads(str(z["meta"]))
sess = np.array([m["session"] for m in meta]); kind = np.array([m["kind"] for m in meta]); rep = np.array([m["replaced"] for m in meta])
place = np.array([m["place"] or "" for m in meta], dtype=object); act = np.array([m["activity"] or "" for m in meta], dtype=object)
truth = np.array([m["truth"] or "" for m in meta], dtype=object); mark = np.array([m["mark"] is not None for m in meta]); sid = np.array([f"{m['session']}#{m['id']}" for m in meta])
R4 = ("Room A", "Room B", "Room C", "Hallway"); OWN_ROOM = {0: "Room C", 1: "Room B", 2: "Room A"}; H = 0.35
walk = ~rep & (((kind == "teach") & (act == "walking") & np.isin(place, R4) & ~mark) | ((kind == "test") & np.isin(truth, R4)))
lab = np.where(kind == "test", truth, place)
def ranks(ref, m):
    F = np.full((m.sum(), 3), np.nan)
    for j in range(3): r = np.sort(P[ref, j]); F[:, j] = np.searchsorted(r, P[m, j]) / len(r)
    return F
def predict(F):
    room = np.array([OWN_ROOM[int(k)] for k in np.nanargmax(np.nan_to_num(F, nan=-1e9), 1)], dtype=object); room[np.nanmin(F, 1) > H] = "Hallway"; return room
tot = Counter()
for s in ("2026-12-20_020702", "2026-12-20_222340", "2026-12-21_223210"):
    ws = walk & (sess == s); steps = {}
    for x in sorted(set(sid[ws]), key=lambda x: T[sid == x].min()): steps.setdefault(lab[sid == x][0], []).append(x)
    cal_steps = [v[0] for k, v in steps.items() if k in R4]
    cal = np.zeros(len(P), bool)
    for x in cal_steps:
        m = sid == x; t0 = T[m].min(); cal |= m & (T <= t0 + 30)
    rest = [x for v in steps.values() for x in v if x not in cal_steps]
    m_all = sess == s
    Fc = ranks(cal & ws, m_all); Ft = ranks(ws, m_all); pc = predict(Fc); pt = predict(Ft)
    idx = np.where(m_all)[0]; pos = {i: k for k, i in enumerate(idx)}
    def score(pred, steps_):
        out = []
        for x in steps_:
            w = [pos[i] for i in np.where(sid == x)[0]]; out.append((lab[sid == x][0], Counter(pred[w]).most_common(1)[0][0]))
        return out
    rc = score(pc, rest); rt = score(pt, rest); rt_all = score(pt, [x for v in steps.values() for x in v])
    tot["cal"] += sum(a == b for a, b in rc); tot["trans_rest"] += sum(a == b for a, b in rt); tot["n_rest"] += len(rc); tot["trans_all"] += sum(a == b for a, b in rt_all); tot["n_all"] += len(rt_all)
    print(f"{s}: stand-in calibration from {', '.join(cal_steps)} ({int(cal.sum())} windows of 0.5 s); remaining walks {len(rc)}: calibration-only ranks {sum(a == b for a, b in rc)}/{len(rc)} "
          f"({', '.join(f'{a}->{b}' for a, b in rc if a != b) or 'all right'}); transductive ranks on the same walks {sum(a == b for a, b in rt)}/{len(rt)}; transductive, all walks {sum(a == b for a, b in rt_all)}/{len(rt_all)}")
print(f"\nin all: calibration-only {tot['cal']}/{tot['n_rest']}, transductive on the same walks {tot['trans_rest']}/{tot['n_rest']}, transductive on all walks {tot['trans_all']}/{tot['n_all']} (the H study: 25 of 28)")
