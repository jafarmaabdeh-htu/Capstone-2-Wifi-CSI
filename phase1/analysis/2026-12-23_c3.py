"""Part C3 (exploratory; plan docs/results/2026-12-23_c_plan.md, committed before any outcome): one person against
several, against the place's own one-person level from a set-up minute. "Several" if (x - e0) / (L1 - e0) > f, with x the
place's main movement statistic (the fast one where it exists, else the slow one; best of links), e0 its median over the
empty recording, L1 its median over the one-person set-up windows. f chosen on the WiMANS classroom at 5 GHz.

    .venv-ml/bin/python -I phase1/analysis/2026-12-23_c3.py HOUSE_SCENES_JSON FEATURE_JSON...
"""
import importlib.util, json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("bsc", HERE / "2026-12-23_b_score.py"); bsc = importlib.util.module_from_spec(_s); _s.loader.exec_module(bsc)
FS = [1.0, 1.1, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0, 4.0]


def bal(y, p):
    y, p = np.asarray(y, bool), np.asarray(p, bool)
    return float((np.mean(p[y]) + np.mean(~p[~y])) / 2) if y.any() and (~y).any() else np.nan


def order(w): return (w["rec"], w["A"], w["links"][0].get("img") or 0)


def place(ws, one_kinds):
    stat = "fast" if any(w["fast"] is not None for w in ws) else "slow"
    emp = sorted([w for w in ws if w["count"] == 0 and w[stat] is not None], key=order)
    one = sorted([w for w in ws if w["count"] == 1 and w[stat] is not None and (one_kinds is None or w["label"] in one_kinds)], key=order)
    if len(emp) < 2 or len(one) < 3: return None
    eb = emp[:max(1, int(round(0.4 * len(emp))))]; ob = one[:max(1, int(round(0.4 * len(one))))]; ids = {id(w) for w in eb + ob}
    e0 = float(np.median([w[stat] for w in eb])); L1 = float(np.median([w[stat] for w in ob]))
    rest = [w for w in ws if id(w) not in ids and w["count"] is not None and w["count"] >= 1 and w[stat] is not None]
    return dict(stat=stat, e0=e0, L1=L1, rest=rest)


def score(P, f, sel=lambda w: True):
    R = [w for w in P["rest"] if sel(w)]
    if not R: return None
    y = np.array([w["count"] >= 2 for w in R]); r = np.array([(w[P["stat"]] - P["e0"]) / max(P["L1"] - P["e0"], 1e-12) for w in R]); p = r > f
    return dict(bal=bal(y, p), rec=float(np.mean(p[y])) if y.any() else np.nan, fs=float(np.mean(p[~y])) if (~y).any() else np.nan, n1=int((~y).sum()), n2=int(y.sum()))


def main():
    scenes = json.load(open(sys.argv[1])); rows = []
    for p in sys.argv[2:]: rows += json.load(open(p))
    W = bsc.windows_of(rows); by = {}
    for w in W: by.setdefault(w["building"], []).append(w)
    matched = lambda w: w["count"] == 1 and w["label"] in ("walking", "still") or "all still" in w["label"] or "all walking" in w["label"]
    print("=" * 120); print("C3: ONE PERSON AGAINST SEVERAL, against a one-person set-up level; 'several' if (x - empty) / (one-person level - empty) > f"); print("=" * 120)
    ref = place(by["WiMANS classroom 5 GHz"], ("walking", "still"))
    f = max(FS, key=lambda f: score(ref, f, matched)["bal"])
    print(f"  f chosen on the WiMANS classroom at 5 GHz (one-person walking and still set-up; scored on one person walking or still against 2-5 all still or all walking): f = {f}")
    def show(name, P, sel=lambda w: True, note=""):
        s = score(P, f, sel)
        if s: print(f"  {name:44s} ({P['stat']}): 'several' recall {s['rec']:.2f} ({s['n2']}), one person called 'several' {s['fs']:.2f} ({s['n1']}), balanced {s['bal']:.2f} {note}")
    show("WiMANS classroom 5 GHz, matched actions", ref, matched, "(where f was chosen)")
    show("WiMANS classroom 5 GHz, any actions", ref)
    for b in sorted(by):
        if b.startswith("WiMANS") and b != "WiMANS classroom 5 GHz":
            P = place(by[b], ("walking", "still"))
            if P: show(f"{b}, matched actions", P, matched); show(f"{b}, any actions", P)
    for b, kinds in (("WiCount", None), ("Intel", None), ("Brescia 20 MHz", None), ("Brescia 40 MHz", None), ("Brescia 80 MHz", None)):
        if b in by:
            P = place(by[b], kinds)
            if P: show(b, P)
    # our house's built scenes: set-up from one half's one-walker scenes and empty scenes, scored on the other half; both directions pooled
    ys, ps = [], []
    for tr, te in (("H1", "H2"), ("H2", "H1")):
        for st in sorted(set(s["st"] for s in scenes)):
            e0 = np.median([s["TP"] for s in scenes if s["st"] == st and s["half"] == tr and s["n"] == 0] or [0.0])
            L1 = np.median([s["TP"] for s in scenes if s["st"] == st and s["half"] == tr and s["n"] == 1] or [np.nan])
            for s in scenes:
                if s["st"] == st and s["half"] == te and s["n"] >= 1 and np.isfinite(L1):
                    ys.append(s["n"] >= 2); ps.append((s["TP"] - e0) / max(L1 - e0, 1e-12) > f)
    ys, ps = np.array(ys), np.array(ps)
    print(f"  {'our house, built scenes (total motion power)':44s} (power): 'several' recall {np.mean(ps[ys]):.2f} ({int(ys.sum())}), one walker called 'several' {np.mean(ps[~ys]):.2f} ({int((~ys).sum())}), balanced {bal(ys, ps):.2f}")


if __name__ == "__main__":
    main()
