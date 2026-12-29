"""Part C9 (exploratory; dated addition to docs/results/2026-12-23_c_plan.md, committed before running): the room from a
short walk in each room at set-up, by the nearest centre on the links' relative levels (log of each link's fast statistic,
clipped at 0.001, over their sum); centres from the first k one-person walking windows or samples per room; k as a curve.

    .venv-ml/bin/python -I phase1/analysis/2026-12-23_c9_room_from_walk.py A2_KOFN_WINDOWS_JSON CSIB_ROOMS_JSON
"""
import json, sys
from collections import defaultdict
import numpy as np
KS = [1, 2, 5, 10, 20]; ROOM = {"1": 0, "10": 1, "100": 2}


def rel(f):
    f = np.clip(np.asarray(f, float), 1e-3, None); return np.log(f / f.sum())


def nearest(C, x): return min(C, key=lambda r: float(np.sum((C[r] - x) ** 2)))


def main():
    print("=" * 110); print("C9: THE ROOM FROM A SHORT WALK IN EACH ROOM AT SET-UP (nearest centre on the links' relative levels)"); print("=" * 110)
    # ---------------- CSI-Bench homes (one person walking in room 1, 2 or 3; three links per sample)
    S = defaultdict(dict)
    for r in json.load(open(sys.argv[2])):
        if r.get("task") == "Localization" and r.get("fast") is not None: S[(r["building"], r["rec"])][int(r["link"]) - 1] = r
    H = defaultdict(list)
    for (b, rec), L in S.items():
        if len(L) == 3 and L[0]["room"] in ROOM: H[b].append(dict(sess=rec.split("|")[0], room=ROOM[L[0]["room"]], x=rel([L[k]["fast"] for k in range(3)])))
    for b in sorted(H):
        X = sorted(H[b], key=lambda s: s["sess"])
        if len({s["room"] for s in X}) < 3: continue
        line = []
        for k in KS:
            C, used = {}, set()
            for room in range(3):
                first = [i for i, s in enumerate(X) if s["room"] == room][:k]; used |= set(first); C[room] = np.mean([X[i]["x"] for i in first], axis=0)
            rest = [s for i, s in enumerate(X) if i not in used]
            line.append(f"k {k} ({5 * k} s per room): {np.mean([nearest(C, s['x']) == s['room'] for s in rest]):.2f}")
        print(f"  {b:28s} " + "; ".join(line))
    # ---------------- our house, across sessions only (A2's 10 s windows; rooms A, B, C, and the Hallway apart)
    K = [w for w in json.load(open(sys.argv[1]))["10.0"] if w["act"] == "walking" and all(w["links"].get(str(t)) for t in (1, 2, 3))]
    for w in K: w["x"] = rel([w["links"][str(t)]["fast"] for t in (1, 2, 3)]); w["fbest"] = ["Room C", "Room B", "Room A"][int(np.argmax([w["links"][str(t)]["fast"] for t in (1, 2, 3)]))]
    rooms3 = ["Room A", "Room B", "Room C"]; sessions = sorted(set(w["st"] for w in K))
    setups = [st for st in sessions if all(any(w["st"] == st and w["truth"] == r for w in K) for r in rooms3)]
    print("\n  OUR HOUSE, across sessions (centres from one session's first k walking windows per room; scored on the other sessions)")
    for k in KS:
        acc3, acc4, hall, reg = [], [], [], []
        for i in setups:
            byroom = {r: sorted([w for w in K if w["st"] == i and w["truth"] == r], key=lambda w: (w["seg"], w["off"])) for r in rooms3 + ["Hallway"]}
            if any(len(byroom[r]) < k for r in rooms3): continue
            C3 = {r: np.mean([w["x"] for w in byroom[r][:k]], axis=0) for r in rooms3}
            C4 = dict(C3, **({"Hallway": np.mean([w["x"] for w in byroom["Hallway"][:k]], axis=0)} if len(byroom["Hallway"]) >= k else {}))
            for j in sessions:
                if j == i: continue
                T = [w for w in K if w["st"] == j]
                for w in T:
                    if w["truth"] in rooms3:
                        acc3.append(nearest(C3, w["x"]) == w["truth"]); reg.append(w["fbest"] == w["truth"])
                        if "Hallway" in C4: acc4.append(nearest(C4, w["x"]) == w["truth"])
                    elif w["truth"] == "Hallway" and "Hallway" in C4: hall.append(nearest(C4, w["x"]) == "Hallway")
        if acc3: print(f"    k {k:2d} ({10 * k:3d} s per room): rooms A-C {np.mean(acc3):.2f} (registered strongest-board rule on the same windows {np.mean(reg):.2f}; n {len(acc3)}) | with a Hallway centre: rooms A-C {np.mean(acc4) if acc4 else float('nan'):.2f}, Hallway named {np.mean(hall) if hall else float('nan'):.2f} ({len(hall)})")
        else: print(f"    k {k:2d}: not enough walking windows per room in a set-up session")


if __name__ == "__main__":
    main()
