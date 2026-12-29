"""Part C6 (exploratory; dated addition to docs/results/2026-12-23_c_plan.md, committed before running): each of our
sessions' registered V1 line applied to every other session's A1 windows, against the time between them.

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-23_c6_v1_across_sessions.py AMPCACHE A1_JSON
"""
import importlib.util, json, sys
from datetime import datetime
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
argv = sys.argv; sys.argv = [argv[0], argv[1], ""]
_a = importlib.util.spec_from_file_location("a1", HERE / "2026-12-22_a1_before_table.py"); a1 = importlib.util.module_from_spec(_a); sys.modules["a1"] = a1; _a.loader.exec_module(a1); sys.argv = argv


def main():
    A = json.load(open(sys.argv[2])); W = [w for w in A["windows"] if not w["short_empty"] and all(w["links"].get(str(t)) for t in (1, 2, 3))]
    best = lambda w, k: max(w["links"][str(t)][k] for t in (1, 2, 3))
    thr = {st: a1.v1_thr(st) for st in a1.STAMPS}; when = {st: datetime.strptime(st, "%Y-%m-%d_%H%M%S") for st in a1.STAMPS}
    print("C6: EACH SESSION'S V1 LINE APPLIED TO EVERY OTHER SESSION (our house; A1's windows)")
    for st in a1.STAMPS: print(f"  {st}: V1 line fast > {thr[st]['fast']:+.4f}, slow > {thr[st]['slow']:.5f}")
    print("  line from      applied to      hours apart  false alarms (empty)  walking found  standing found  sitting found  lying found")
    for i in a1.STAMPS:
        for j in a1.STAMPS:
            t = thr[i]; ws = [w for w in W if w["st"] == j]; fire = lambda w: best(w, "fast") > t["fast"] or best(w, "slow") > t["slow"]
            cnt = lambda act: f"{sum(fire(w) for w in ws if w['act'] == act)}/{sum(w['act'] == act for w in ws)}" if any(w["act"] == act for w in ws) else "-"
            h = abs((when[j] - when[i]).total_seconds()) / 3600
            print(f"  {i[5:16]}  {j[5:16]}  {h:11.1f}  {cnt('empty'):>20s}  {cnt('walking'):>13s}  {cnt('standing'):>14s}  {cnt('sitting'):>13s}  {cnt('lying'):>11s}" + ("   (its own)" if i == j else ""))


if __name__ == "__main__":
    main()
