"""Part C8 (exploratory; dated addition to docs/results/2026-12-23_c_plan.md, committed before running): the fraction f
of the walk-based walking cut e + f x (w - e), chosen leaving one data set out; our house scored across sessions only.

    .venv-ml/bin/python -I phase1/analysis/2026-12-23_c8_walk_fraction.py A1_JSON FEATURE_JSON...
"""
import importlib.util, json, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("bsc", HERE / "2026-12-23_b_score.py"); bsc = importlib.util.module_from_spec(_s); _s.loader.exec_module(bsc)
FS = [0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5]
STAMPS = ["2026-12-20_013941", "2026-12-20_020702", "2026-12-20_222340", "2026-12-21_223210"]


def stats(y, p):
    y, p = np.asarray(y, bool), np.asarray(p, bool)
    return dict(rec=float(np.mean(p[y])), fw=int(p[~y].sum()), n_not=int((~y).sum()), bal=float((np.mean(p[y]) + np.mean(~p[~y])) / 2))


def order(w): return (w["rec"], w["A"], w["links"][0].get("img") or 0)


def main():
    A = json.load(open(sys.argv[1])); H = [w for w in A["windows"] if not w["short_empty"] and all(w["links"].get(str(t)) for t in (1, 2, 3))]
    hf = lambda w: max(w["links"][str(t)]["fast"] for t in (1, 2, 3))
    hset = {}
    for st in STAMPS:
        e = float(np.median([hf(w) for w in H if w["st"] == st and w["act"] == "empty"]))
        wk = sorted([w for w in H if w["st"] == st and w["act"] == "walking"], key=lambda w: (w["seg"], w["off"])); wb = wk[:max(1, int(round(0.4 * len(wk))))]
        hset[st] = (e, float(np.median([hf(w) for w in wb])))
    def house(f=None, cut=None):
        R = []
        for i in STAMPS:
            c = cut if cut is not None else hset[i][0] + f * (hset[i][1] - hset[i][0])
            for j in STAMPS:
                if i == j: continue
                ws = [w for w in H if w["st"] == j]; R.append(stats([w["act"] == "walking" for w in ws], [hf(w) > c for w in ws]))
        return dict(rec=np.mean([r["rec"] for r in R]), fw=np.mean([r["fw"] for r in R]), n_not=np.mean([r["n_not"] for r in R]), bal=np.mean([r["bal"] for r in R]))
    rows = []
    for p in sys.argv[2:]: rows += json.load(open(p))
    W = bsc.windows_of(rows); by = defaultdict(list)
    for w in W: by[w["building"]].append(w)
    is_walk = lambda w: w["label"] in ("walking", "walking + waving")
    places = defaultdict(list)
    for b, ws in by.items():
        if b.startswith("WiMANS") and "5 GHz" not in b: continue
        ws = [w for w in ws if (w["count"] is None or w["count"] <= 1) and w["fast"] is not None]
        if not any(is_walk(w) for w in ws) or not any(w["count"] == 0 for w in ws): continue
        emp = sorted([w for w in ws if w["count"] == 0], key=order); wk = sorted([w for w in ws if is_walk(w)], key=order)
        eb = emp[:max(1, int(round(0.4 * len(emp))))]; wb = wk[:max(1, int(round(0.4 * len(wk))))]; ids = {id(w) for w in eb + wb}
        rest = [w for w in ws if id(w) not in ids]
        if not any(is_walk(w) for w in rest) or all(is_walk(w) for w in rest): continue
        places[ws[0]["set"]].append(dict(e=float(np.median([w["fast"] for w in eb])), w=float(np.median([w["fast"] for w in wb])), y=[is_walk(w) for w in rest], x=np.array([w["fast"] for w in rest])))
    def public(s, f=None, cut=None):
        R = [stats(P["y"], P["x"] > (cut if cut is not None else P["e"] + f * (P["w"] - P["e"]))) for P in places[s]]
        return dict(rec=np.mean([r["rec"] for r in R]), fw=np.mean([r["fw"] for r in R]), n_not=np.mean([r["n_not"] for r in R]), bal=np.mean([r["bal"] for r in R]))
    sets = ["Our house"] + sorted(places)
    score = lambda s, **k: house(**k) if s == "Our house" else public(s, **k)
    print("C8: THE FRACTION f OF THE WALK-BASED CUT e + f x (w - e), chosen leaving one data set out (our house across sessions only)")
    print("  along the grid, balanced accuracy (walking recall):")
    for s in sets: print(f"    {s:16s} " + "  ".join(f"f {f}: {score(s, f=f)['bal']:.2f} ({score(s, f=f)['rec']:.2f})" for f in FS) + f"  | 0.05: {score(s, cut=0.05)['bal']:.2f} ({score(s, cut=0.05)['rec']:.2f})")
    print("\n  per data set: chosen f (from the others) / 0.5 / 0.05 -> walking recall, resting or standing windows called walking (mean per place or pair), balanced")
    allf = []
    for s in sets:
        f = max(FS, key=lambda f: np.mean([score(o, f=f)["bal"] for o in sets if o != s])); allf.append(f)
        a, b, c = score(s, f=f), score(s, f=0.5), score(s, cut=0.05)
        print(f"    {s:16s} chosen f {f}: recall {a['rec']:.2f}, called walking {a['fw']:.1f} of {a['n_not']:.0f}, balanced {a['bal']:.2f} | f 0.5: {b['rec']:.2f}, {b['fw']:.1f}, {b['bal']:.2f} | 0.05: {c['rec']:.2f}, {c['fw']:.1f}, {c['bal']:.2f}")
    for name, k in (("chosen f", None), ("f 0.5", 0.5), ("0.05", "fixed")):
        vals = [score(s, cut=0.05)["bal"] if k == "fixed" else score(s, f=(k if k else allf[i]))["bal"] for i, s in enumerate(sets)]
        print(f"  mean over data sets, {name:8s}: {np.mean(vals):.3f}")


if __name__ == "__main__":
    main()
