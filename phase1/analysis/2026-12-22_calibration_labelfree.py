"""Exploratory robustness check of the per-session calibration (exploration E): normalise each session's room
features with statistics of ALL its windows (every step, whatever happened: fully label-free), or of the windows from
steps where the motion detector fired for at least half the step (no labels), instead of its walking windows."""
import json, sys
from collections import Counter
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "phase1/session"))
import session as S
z = np.load(sys.argv[1]); P = z["P"]; meta = json.loads(str(z["meta"]))
sess = np.array([m["session"] for m in meta]); kind = np.array([m["kind"] for m in meta]); rep = np.array([m["replaced"] for m in meta])
place = np.array([m["place"] or "" for m in meta], dtype=object); act = np.array([m["activity"] or "" for m in meta], dtype=object)
truth = np.array([m["truth"] or "" for m in meta], dtype=object); moving = np.array([m["moving"] if m["moving"] is not None else -1 for m in meta], float)
mark = np.array([m["mark"] is not None for m in meta]); sid = np.array([f"{m['session']}#{m['id']}" for m in meta])
R4 = ("Room A", "Room B", "Room C", "Hallway")
walk = ~rep & (((kind == "teach") & (act == "walking") & np.isin(place, R4) & ~mark) | ((kind == "test") & np.isin(truth, R4)))
lab = np.where(kind == "test", truth, place)
sessions = ["2026-12-20_020702", "2026-12-20_222340", "2026-12-21_223210"]
def run(name, ref_of):
    F = P.copy()
    for s in sessions:
        m = sess == s; ref = m & ref_of(s)
        for j in range(3):
            r = np.sort(F[ref, j]); F[m, j] = np.searchsorted(r, F[m, j]) / max(len(r), 1)
    out = []
    for held in sessions:
        tr = walk & (sess != held); te = walk & (sess == held)
        mdl = S.LDA().fit(F[tr], list(lab[tr])); pred = np.array(mdl.classes)[mdl.proba(F[te])[0].argmax(1)]
        steps = sorted(set(sid[te])); right = sum(Counter(pred[sid[te] == x]).most_common(1)[0][0] == lab[te][sid[te] == x][0] for x in steps)
        out.append(f"{held[:13]} {right}/{len(steps)}")
    print(f"  ranks per session from {name}: " + "; ".join(out))
print("room for a walker, one session left out (rank normalisation per session):")
run("walking windows (exploration E)", lambda s: walk)
run("ALL windows of the session (label-free)", lambda s: np.ones(len(P), bool))
run("windows of steps where the motion detector fired >= half the step (no labels)", lambda s: moving >= 0.5)
