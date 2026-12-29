"""CSI-Bench room localisation, presence and the walking-cut fair test (exploratory; fixed in 4161167 and aba3339 before
any of these homes was seen): for each place with empty samples, walking (one or two people) against the empty home, with
0.05, f 0.5 and f 0.25 (e and w from the first 40 % of the place's empty and one-person samples, in recording order), and
presence by the no-setup rule and V1 (five spreads from the same empty part), on the rest.

    .venv-ml/bin/python -I phase1/analysis/2026-12-23_csibench_rooms_presence_walk.py CSIB_ROOMS_JSON
"""
import importlib.util, json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("bsc", HERE / "2026-12-23_b_score.py"); bsc = importlib.util.module_from_spec(_s); _s.loader.exec_module(bsc)


def main():
    W = bsc.windows_of([r for r in json.load(open(sys.argv[1])) if r.get("task") == "Localization"])
    order = lambda w: (w["rec"], w["A"])
    for b in sorted(set(w["building"] for w in W)):
        ws = [w for w in W if w["building"] == b and (w["fast"] is not None or w["slow"] is not None)]          # 30 a second (E07, E08): slow only (addendum 2)
        emp = sorted([w for w in ws if w["count"] == 0], key=order); one = sorted([w for w in ws if w["count"] == 1], key=order)
        if len(emp) < 5 or len(one) < 5: continue
        eb = emp[:max(1, int(round(0.4 * len(emp))))]; wb = one[:max(1, int(round(0.4 * len(one))))]; ids = {id(w) for w in eb + wb}
        e = float(np.median([w["fast"] for w in eb])) if all(w["fast"] is not None for w in eb) else np.nan; wl = float(np.median([w["fast"] for w in wb])) if all(w["fast"] is not None for w in wb) else np.nan
        rest = [w for w in ws if id(w) not in ids]; y = np.array([w["count"] >= 1 for w in rest]); has_fast = all(w["fast"] is not None for w in ws)
        print(f"{b}: scored {int(y.sum())} with people walking, {int((~y).sum())} empty" + (f"; empty level {e:+.3f}, walk level {wl:+.3f}" if has_fast else "; no fast statistic at 30 a second: the walking cut is not scored"))
        x = np.array([w["fast"] if has_fast else np.nan for w in rest])
        for name, cut in ((("0.05", 0.05), ("f 0.5", e + 0.5 * (wl - e)), ("f 0.25", e + 0.25 * (wl - e))) if has_fast else ()):
            p = x > cut; print(f"   walking cut {name:7s} ({cut:+.3f}): walking found {int(p[y].sum())}/{int(y.sum())}, empty called walking {int(p[~y].sum())}/{int((~y).sum())}, balanced {(np.mean(p[y]) + np.mean(~p[~y])) / 2:.2f}")
        st = {}
        for k in ("fast", "slow"):
            v = np.array([w[k] for w in eb if w[k] is not None])
            if len(v): m = np.median(v); st[k] = (m, 1.4826 * np.median(np.abs(v - m)))
        t0 = np.array([bsc.present_T0(w) for w in rest]); v1 = np.array([any(w[k] is not None and w[k] > st[k][0] + 5 * st[k][1] for k in st) for w in rest])
        for name, p in (("no-setup rule", t0), ("V1 (five spreads)", v1)):
            print(f"   presence, {name}: people found {int(p[y].sum())}/{int(y.sum())}, false alarms {int(p[~y].sum())}/{int((~y).sum())}, balanced {(np.mean(p[y]) + np.mean(~p[~y])) / 2:.2f}")


if __name__ == "__main__":
    main()
