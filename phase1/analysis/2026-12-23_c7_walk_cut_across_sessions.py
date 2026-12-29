"""Part C7 (exploratory; dated addition to docs/results/2026-12-23_c_plan.md, committed before running): the walking cut
from a short walk (C2: empty median + 0.5 x (walk median - empty median), best-board fast statistic) set in one of our
sessions and applied to every other session, against 0.05.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-23_c7_walk_cut_across_sessions.py A1_JSON
"""
import json, sys
from datetime import datetime
import numpy as np
STAMPS = ["2026-12-20_013941", "2026-12-20_020702", "2026-12-20_222340", "2026-12-21_223210"]


def bal(y, p):
    y, p = np.asarray(y, bool), np.asarray(p, bool); return float((np.mean(p[y]) + np.mean(~p[~y])) / 2) if y.any() and (~y).any() else np.nan


def main():
    A = json.load(open(sys.argv[1])); W = [w for w in A["windows"] if not w["short_empty"] and all(w["links"].get(str(t)) for t in (1, 2, 3))]
    f = lambda w: max(w["links"][str(t)]["fast"] for t in (1, 2, 3)); when = {st: datetime.strptime(st, "%Y-%m-%d_%H%M%S") for st in STAMPS}
    cut = {}
    for st in STAMPS:
        e = np.median([f(w) for w in W if w["st"] == st and w["act"] == "empty"])
        wk = sorted([w for w in W if w["st"] == st and w["act"] == "walking"], key=lambda w: (w["seg"], w["off"])); wb = wk[:max(1, int(round(0.4 * len(wk))))]
        cut[st] = float(e + 0.5 * (np.median([f(w) for w in wb]) - e))
    print("C7: THE WALKING CUT FROM ONE SESSION'S SHORT WALK APPLIED TO EVERY OTHER SESSION (our house; walking against everything else)")
    for st in STAMPS: print(f"  {st}: cut {cut[st]:+.3f}")
    print("  cut from      applied to     hours apart  balanced with this cut  balanced with 0.05   (walking found / others called walking)")
    for i in STAMPS:
        for j in STAMPS:
            ws = [w for w in W if w["st"] == j]; y = np.array([w["act"] == "walking" for w in ws]); x = np.array([f(w) for w in ws])
            p, q = x > cut[i], x > 0.05; h = abs((when[j] - when[i]).total_seconds()) / 3600
            print(f"  {i[5:16]}  {j[5:16]}  {h:11.1f}  {bal(y, p):22.2f}  {bal(y, q):17.2f}   ({int(p[y].sum())}/{int(y.sum())}, {int(p[~y].sum())}/{int((~y).sum())} | {int(q[y].sum())}/{int(y.sum())}, {int(q[~y].sum())}/{int((~y).sum())})" + ("  (its own)" if i == j else ""))


if __name__ == "__main__":
    main()
