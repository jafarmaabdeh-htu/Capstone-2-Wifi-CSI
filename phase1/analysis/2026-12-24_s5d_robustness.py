"""Study 5 robustness (exploratory; plan docs/results/2026-12-24_s5d_robustness_plan.md, committed before this file as
a57e11f): V1 with set-up pools of UNEVEN distance shares on CSI-Bench (random shares; the farthest or the nearest
distance missing); the cuts stay at the 75th and 25th percentiles.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-24_s5d_robustness.py CSIB_ACTIVITY_JSON
"""
import importlib.util, json, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("s5d", HERE / "2026-12-24_s5d_setup_walk_distance.py"); S = importlib.util.module_from_spec(_s); _s.loader.exec_module(S)
DRAWS = 20


def main():
    R = [r for r in json.load(open(sys.argv[1])) if r.get("task") == "Multitask" and r.get("label") == "walking" and r.get("fast") is not None and r.get("distance") in S.D4
         and np.isfinite(r["fast"])]
    groups = defaultdict(list)
    for r in R: groups[(r["building"].split()[-1], r["device"])].append(r)
    rng = np.random.default_rng(S.SEED)
    cases = {"equal shares (study 5)": None, "(a) random shares": "random", "(b) farthest missing": [1 / 3, 1 / 3, 1 / 3, 0.0], "(c) nearest missing": [0.0, 1 / 3, 1 / 3, 1 / 3]}
    res = {k: [] for k in cases}
    for key in sorted(groups):
        g = groups[key]
        if len(g) < 8: continue
        idx = rng.permutation(len(g)); half = [idx[:len(g) // 2], idx[len(g) // 2:]]
        for name, sh in cases.items():
            accs = []
            for a, b in ((0, 1), (1, 0)):
                pool = [g[i] for i in half[a]]; sc = [g[i] for i in half[b]]; truth = [S.C3[r["distance"]] for r in sc]
                byd = {d: [S.lo(r["fast"]) for r in pool if r["distance"] == d] for d in S.D4}
                for _ in range(DRAWS if sh == "random" else 1):
                    if sh is None: setup = [x for d in S.D4 for x in byd[d]]
                    else:
                        w = rng.dirichlet(np.ones(4)) if sh == "random" else np.array(sh)
                        n = len(pool); setup = []
                        for d, wd in zip(S.D4, w):
                            k = int(round(wd * n))
                            if k and byd[d]: setup += list(rng.choice(byd[d], size=k, replace=True))
                    if len(setup) < 4: continue
                    pred = [S.v1(S.lo(r["fast"]), setup, S.Q_CSIB) for r in sc]; accs.append(S.bal(pred, truth))
            if accs: res[name].append(float(np.mean(accs)))
    print("STUDY 5 ROBUSTNESS (exploratory; plan a57e11f): V1 with uneven set-up shares on CSI-Bench; cuts at the 75th and 25th percentiles; three-class balanced, mean over groups")
    for name, x in res.items():
        x = np.array(x); print(f"  {name:26s}: {x.mean():.2f} (median {np.median(x):.2f}; {len(x)} groups; above R1's 0.41 in {np.mean(x > 0.41):.2f})")
    a, b, c = (np.mean(res[k]) for k in ("(a) random shares", "(b) farthest missing", "(c) nearest missing"))
    print(f"\nREADING (fixed in the plan): {'V1 tolerates an uneven walk' if a >= 0.50 and b >= 0.45 and c >= 0.45 else 'V1 needs the walk done as assumed: from the board to the far wall and back, once, at a steady pace'}")


if __name__ == "__main__":
    main()
