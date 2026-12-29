"""Distance classes from one unlabelled set-up walk (exploratory; plan docs/results/2026-12-24_s5d_setup_walk_distance_plan.md,
committed before this file as e59ead9). V1: quantile cuts of the walk's own fast levels at its path shares; V2: 6 and 14
dB below the walk's top level (two-leg law, the board's leg). CSI-Bench (R1's samples; half of each home x device group
as the set-up, both halves) and our 21 December circles with the room walks as the set-up.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-24_s5d_setup_walk_distance.py CSIB_ACTIVITY_JSON
"""
import importlib.util, json, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
SEED = 20261224
D4 = ["0.5", "1.5", "2.5", "3.5"]; C3 = {"0.5": "very close", "1.5": "close", "2.5": "close", "3.5": "far"}; CL = ["very close", "close", "far"]
Q_CSIB, Q_HOUSE = (0.75, 0.25), (0.75, 0.375); S1, S2 = 6.0, 14.0
R1_NONE, R1_KNOWN = 0.41, 0.57
OWN = {"Room A": 3, "Room B": 2, "Room C": 1}; MARKCL = {"1": "very close", "2": "close", "3": "far"}


def lo(r): r = min(max(float(r), 1e-4), 1 - 1e-4); return 10 * np.log10(r / (1 - r))
def v1(v, setup, q):
    hi, low = np.quantile(setup, q[0]), np.quantile(setup, q[1]); return "very close" if v >= hi else ("far" if v < low else "close")
def v2(v, setup):
    top = np.percentile(setup, 95); return "very close" if v >= top - S1 else ("far" if v < top - S2 else "close")
def bal(pred, truth):
    cs = sorted(set(truth)); return float(np.mean([np.mean([p == t for p, t in zip(pred, truth) if t == c]) for c in cs])) if truth else np.nan


def csibench(path):
    R = [r for r in json.load(open(path)) if r.get("task") == "Multitask" and r.get("label") == "walking" and r.get("fast") is not None and r.get("distance") in D4
         and np.isfinite(r["fast"])]
    groups = defaultdict(list)
    for r in R: groups[(r["building"].split()[-1], r["device"])].append(r)
    rng = np.random.default_rng(SEED); res = {"V1": [], "V2": []}; pooled = {"V1": ([], []), "V2": ([], [])}; used = 0
    for key in sorted(groups):
        g = groups[key]
        if len(g) < 8: continue
        used += 1; idx = rng.permutation(len(g)); half = [idx[:len(g) // 2], idx[len(g) // 2:]]
        for ver in ("V1", "V2"):
            accs = []
            for a, b in ((0, 1), (1, 0)):
                setup = [lo(g[i]["fast"]) for i in half[a]]; sc = [g[i] for i in half[b]]
                pred = [v1(lo(r["fast"]), setup, Q_CSIB) if ver == "V1" else v2(lo(r["fast"]), setup) for r in sc]; truth = [C3[r["distance"]] for r in sc]
                accs.append(bal(pred, truth)); pooled[ver][0].extend(pred); pooled[ver][1].extend(truth)
            res[ver].append(float(np.mean(accs)))
    print(f"CSI-BENCH (R1's {len(R)} walking samples; {used} home x device groups of 8 or more; set-up = an unlabelled half, both halves)")
    for ver in ("V1", "V2"):
        x = np.array(res[ver])
        print(f"  {ver}: three-class balanced accuracy, mean over groups {x.mean():.2f} (median {np.median(x):.2f}); groups above R1's {R1_NONE}: {np.mean(x > R1_NONE):.2f}; "
              f"pooled over all scored samples {bal(*pooled[ver]):.2f}")
    print(f"  beside it, R1: no set-up {R1_NONE}, one known 1.5 m walk {R1_KNOWN} (homes held out)")
    return {ver: float(np.mean(res[ver])) for ver in res}


def house():
    _t = importlib.util.spec_from_file_location("ts", HERE / "2026-12-23_t_tonight.py"); ts = importlib.util.module_from_spec(_t); sys.modules["ts"] = ts; _t.loader.exec_module(ts)
    sns = ts.sns; side_p = ts.OLD; side = json.loads(side_p.read_text())
    import corrections
    corr = corrections.load(side_p); rel = {r["segment"]: r for r in corr.get("relabel", [])}; rep = corrections.replaced(corr)
    walks, circles = defaultdict(list), []
    for g in side["segments"]:
        if g.get("deleted") or g["id"] in rep or g.get("t_start") is None: continue
        act = rel[g["id"]]["corrected"] if g["id"] in rel and rel[g["id"]]["field"] == "activity" else g.get("activity")
        mark = g.get("mark") or (rel[g["id"]].get("mark") if g["id"] in rel else "")
        if g["kind"] == "teach" and act == "walking" and g.get("place") in OWN:
            (circles.append((g["id"], g["place"], mark)) if mark else walks[g["place"]].append(g["id"]))
    ids = sorted({i for v in walks.values() for i in v} | {c[0] for c in circles})
    segs, data, raw = ts.load(side_p, ids)

    def windows(i, tx, a0=5.0, a1=5.0):
        g = segs[i]; d = data[i].get(tx); out = []
        if d is None: return out
        for a in np.arange(g["t_start"] + a0, g["t_stop"] - a1 - 2.0 + 1e-6, 2.0):
            t, seq, amp, _ = ts.sel(d, a, a + 2.0)
            if len(t) >= 150: out.append(lo(sns.fast_stat(amp, seq, L=len(t), step=len(t))))
        return [x for x in out if np.isfinite(x)]
    print("\nOUR HOUSE, 21 December: set-up = the room's ordinary walks (2 s windows, distances unknown); scored = the nine circles at the marks (own board)")
    allp = {"V1": ([], []), "V2": ([], [])}; winp = {"V1": ([], []), "V2": ([], [])}
    for room, tx in OWN.items():
        setup = [x for i in walks[room] for x in windows(i, tx)]
        if not setup: print(f"  {room}: no set-up windows"); continue
        line = []
        for cid, place, mark in sorted([c for c in circles if c[1] == room], key=lambda c: c[2]):
            w = windows(cid, tx); lvl = float(np.median(w)) if w else np.nan; truth = MARKCL[mark[-1]]
            p1, p2 = v1(lvl, setup, Q_HOUSE), v2(lvl, setup)
            allp["V1"][0].append(p1); allp["V1"][1].append(truth); allp["V2"][0].append(p2); allp["V2"][1].append(truth)
            for x in w:
                winp["V1"][0].append(v1(x, setup, Q_HOUSE)); winp["V1"][1].append(truth); winp["V2"][0].append(v2(x, setup)); winp["V2"][1].append(truth)
            line.append(f"{mark} ({truth}) level {lvl:+.1f} dB -> V1 {p1}, V2 {p2}")
        print(f"  {room} (set-up: {len(walks[room])} walks, {len(setup)} windows; top {np.percentile(setup, 95):+.1f} dB, quartiles {np.percentile(setup, 25):+.1f}/{np.percentile(setup, 75):+.1f}): " + "; ".join(line))
    for ver in ("V1", "V2"):
        print(f"  {ver}: the nine steps, balanced {bal(*allp[ver]):.2f} (right {sum(p == t for p, t in zip(*allp[ver]))} of {len(allp[ver][0])}); every 2 s window, balanced {bal(*winp[ver]):.2f} ({len(winp[ver][0])} windows)")


def main():
    print("DISTANCE CLASSES FROM ONE UNLABELLED SET-UP WALK (exploratory; plan e59ead9). Classes: very close < 1 m, close 1-2.5 m, far > 2.5 m; chance 0.33\n")
    r = csibench(sys.argv[1]); house()
    worth = r["V1"] >= R1_NONE + 0.08 or r["V2"] >= R1_NONE + 0.08
    print(f"\nWORTH PROPOSING (beats R1's no-set-up {R1_NONE} by 0.08 on CSI-Bench, and our house not below chance): see the lines above; CSI-Bench part {'met' if worth else 'not met'} "
          f"(V1 {r['V1']:.2f}, V2 {r['V2']:.2f})")


if __name__ == "__main__":
    main()
