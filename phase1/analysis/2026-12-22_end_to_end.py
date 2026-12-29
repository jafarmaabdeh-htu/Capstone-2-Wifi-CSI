"""End-to-end table of the cold-start flow as registered (per field; exploratory on old data): for every 50 s window of
J1 (four sessions; 10-60 s after each start; nobody-home chunks), present = any link's fast or slow statistic above 5
robust spreads of the window's own shuffles (J1b-z); walking if the best link's fast statistic is above 0.05, else still;
room = the strongest board (fast statistic for walking, slow statistic for still). Truth: the step's activity and room
(Hallway walks: room out of scope)."""
import json, sys
from collections import Counter
import numpy as np
J = json.load(open(sys.argv[1])); OWN_ROOM = {0: "Room C", 1: "Room B", 2: "Room A"}
tab = Counter(); detail = Counter()
for w in J["windows"]:
    if w.get("kind") == "replaced": continue
    L = w["links"]; zf = [(x["f"] - x["fm"]) / max(x["fs"], 1e-9) for x in L]; zs = [(x["s"] - x["sm"]) / max(x["ss"], 1e-9) for x in L]
    present = max(zf) > 5 or max(zs) > 5
    fast = max(x["f"] for x in L); act = "walking" if fast > 0.05 else "still"
    room = OWN_ROOM[int(np.argmax([x["f"] for x in L]))] if act == "walking" else OWN_ROOM[int(np.argmax([x["s"] for x in L]))]
    truth = w["label"]; tact = "walking" if truth == "walking" else ("still" if truth in ("standing", "sitting", "lying") else None)
    cls = truth if w["stamp"] == "2026-12-21_223210" or truth != "walking" else "walking (20 Dec)"
    if tact is None:
        out = "false alarm" if present else "right (nobody)"
    elif not present:
        out = "missed"
    elif act != tact:
        out = "present, activity wrong"
    elif w["room"] in ("Room A", "Room B", "Room C") and room != w["room"]:
        out = "room wrong"
    else:
        out = "all right" + (" (room out of scope)" if w["room"] not in ("Room A", "Room B", "Room C") else "")
    tab[(cls, out)] += 1
classes = ["walking", "walking (20 Dec)", "standing", "sitting", "lying", "empty"]
outs = ["all right", "all right (room out of scope)", "present, activity wrong", "room wrong", "missed", "false alarm", "right (nobody)"]
print("class               n  | " + " | ".join(outs))
for c in classes:
    n = sum(v for (k, _), v in tab.items() if k == c)
    print(f"{c:18s} {n:3d} | " + " | ".join(f"{tab.get((c, o), 0):3d}" for o in outs))
