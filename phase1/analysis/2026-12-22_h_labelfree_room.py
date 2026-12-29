"""H (exploratory): a room rule with no teaching at all. Per link, the room model's slow-variation feature (the 3 features
of the pooled room model, 5 s means per 0.5 s window) turned into its rank among the session's own walking windows (no
room labels); the room is that of the link with the highest rank, and "Hallway" when all three ranks are above h. h is
fixed on one session (2026-12-20 02:07) and applied to the other two. Scored per walk (majority over its windows) on the
28 walks of the three sessions, next to the leave-one-session-out LDA rows. Variant 2: z-scores instead of ranks.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_h_labelfree_room.py FEATURES.npz
"""
import json, sys
from collections import Counter
import numpy as np
z = np.load(sys.argv[1]); P = z["P"]; meta = json.loads(str(z["meta"]))
sess = np.array([m["session"] for m in meta]); kind = np.array([m["kind"] for m in meta]); rep = np.array([m["replaced"] for m in meta])
place = np.array([m["place"] or "" for m in meta], dtype=object); act = np.array([m["activity"] or "" for m in meta], dtype=object)
truth = np.array([m["truth"] or "" for m in meta], dtype=object); mark = np.array([m["mark"] is not None for m in meta]); sid = np.array([f"{m['session']}#{m['id']}" for m in meta])
R4 = ("Room A", "Room B", "Room C", "Hallway"); OWN_ROOM = {0: "Room C", 1: "Room B", 2: "Room A"}
walk = ~rep & (((kind == "teach") & (act == "walking") & np.isin(place, R4) & ~mark) | ((kind == "test") & np.isin(truth, R4)))
lab = np.where(kind == "test", truth, place)
sessions = ["2026-12-20_020702", "2026-12-20_222340", "2026-12-21_223210"]
def scaled(mode):
    F = np.full_like(P, np.nan, dtype=float)
    for s in sessions:
        m = sess == s; ref = m & walk
        for j in range(3):
            if mode == "rank":
                r = np.sort(P[ref, j]); F[m, j] = np.searchsorted(r, P[m, j]) / len(r)
            else:
                mu, sd = np.median(P[ref, j]), 1.4826 * np.median(np.abs(P[ref, j] - np.median(P[ref, j]))); F[m, j] = (P[m, j] - mu) / sd
    return F
def predict(F, h):
    room = np.array([OWN_ROOM[int(k)] for k in np.nanargmax(np.nan_to_num(F, nan=-1e9), 1)], dtype=object)
    room[np.nanmin(F, 1) > h] = "Hallway"
    return room
def score(F, h, s):
    te = walk & (sess == s); steps = sorted(set(sid[te])); res = []
    pr = predict(F[te], h)
    for x in steps:
        w = sid[te] == x; res.append((lab[te][w][0], Counter(pr[w]).most_common(1)[0][0]))
    return res
for mode, grid in (("rank", np.round(np.arange(0.20, 0.96, 0.05), 2)), ("z-score", np.round(np.arange(-1.0, 2.01, 0.25), 2))):
    F = scaled(mode)
    fit = [(sum(t == p for t, p in score(F, h, sessions[0])), h) for h in grid]
    best = max(fit)[0]; h = min(hh for k, hh in fit if k == best)          # the lowest h among the best on 02:07
    print(f"\nH, {mode}: Hallway threshold h = {h} (fixed on 2026-12-20 02:07: {best} of {len(score(F, h, sessions[0]))} walks right there)")
    tot = Counter(); allres = []
    for s in sessions:
        r = score(F, h, s); allres += [(s, t, p) for t, p in r]
        print(f"  {s}{' (h fitted here)' if s == sessions[0] else ''}: {sum(t == p for t, p in r)}/{len(r)}  " + ", ".join(f"{t}->{p}" for t, p in r if t != p))
    for room in R4:
        rr = [(t, p) for s, t, p in allres if t == room]
        print(f"    {room}: {sum(t == p for t, p in rr)}/{len(rr)}", end="")
    oth = [(t, p) for s, t, p in allres if s != sessions[0]]
    print(f"\n  all three sessions {sum(t == p for _, t, p in allres)}/{len(allres)}; the two sessions h never saw {sum(t == p for t, p in oth)}/{len(oth)}")
    rooms_only = [(t, p) for s, t, p in allres if t != "Hallway"]
    print(f"  rooms only (no threshold involved if Hallway is never called): {sum(t == p for t, p in rooms_only)}/{len(rooms_only)}")
print("\nfor comparison, leave-one-session-out LDA (exploration E): page features 5/8, 12/12, 7/8; per-session z-scores 7/8, 12/12, 8/8; per-session ranks 8/8, 12/12, 8/8")
