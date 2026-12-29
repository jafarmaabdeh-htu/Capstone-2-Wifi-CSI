"""Part C1 and C2 (exploratory; plan docs/results/2026-12-23_c_plan.md, committed before any outcome): the check of the
empty recording, a better line from it, and the walking cut from the place's own empty recording or a short walk.
Free numbers chosen leaving one building (data set) out.

    .venv-ml/bin/python -I phase1/analysis/2026-12-23_c1_c2.py A1_JSON HOUSE_NOISE_JSON FEATURE_JSON...
"""
import importlib.util, json, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("bsc", HERE / "2026-12-23_b_score.py"); bsc = importlib.util.module_from_spec(_s); _s.loader.exec_module(bsc)
KS = [1, 1.5, 2, 3, 4, 5, 6, 8, 10]; QS = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7]


def rob(v):
    v = np.asarray([x for x in v if x is not None and np.isfinite(x)], float)
    if not len(v): return np.nan, np.nan
    m = np.median(v); return float(m), float(1.4826 * np.median(np.abs(v - m)))


def bal(y, p):
    y, p = np.asarray(y, bool), np.asarray(p, bool)
    return float((np.mean(p[y]) + np.mean(~p[~y])) / 2) if y.any() and (~y).any() else np.nan


def load():
    rows = bsc.house(json.load(open(sys.argv[1])))
    noise = {(r["st"], r["seg"], r["off"]): np.median(list(r["links"].values())) for r in json.load(open(sys.argv[2])) if r["links"]}
    for r in rows: r["pnoise"] = noise.get((r["st"], int(r["rec"].split("#")[1]), r["A"]))
    for p in sys.argv[3:]: rows += json.load(open(p))
    W = bsc.windows_of(rows)
    for w in W:
        v = [r.get("pnoise") for r in w["links"] if r.get("pnoise") is not None]; w["pnoise"] = float(np.median(v)) if v else None
        w["setname"] = w["set"]
    return W


def order(w): return (w["rec"], w["A"], w["links"][0].get("img") or 0)


def main():
    W = load(); by = defaultdict(list)
    for w in W: by[w["building"]].append(w)
    # ------------------------------------------------------------------ C1: places with empty and occupied windows (TU Wien DA and WiCount out, as in Part B)
    places = {}
    for b, ws in by.items():
        if b.startswith("TU Wien DA") or b == "WiCount": continue
        ws = [w for w in ws if w["count"] is not None]; emp = sorted([w for w in ws if w["count"] == 0], key=order)
        if len(emp) < 3 or not any(w["count"] > 0 for w in ws): continue
        nb = max(1, int(round(0.4 * len(emp)))); base = emp[:nb]; ids = {id(w) for w in base}
        rest = [w for w in ws if id(w) not in ids]
        keys = [k for k in ("fast", "slow") if any(w[k] is not None for w in base)]
        places[b] = dict(set=ws[0]["setname"], base=base, rest=rest, keys=keys, y=np.array([w["count"] > 0 for w in rest]))
    def fire(P, w, line): return any(w[k] is not None and line.get(k) is not None and w[k] > line[k] for k in P["keys"])
    def lineof(P, k, half=False):
        out = {}
        for key in P["keys"]:
            v = np.array([w[key] for w in P["base"] if w[key] is not None], float)
            if half and len(v) >= 4: v = v[v <= np.median(v)]
            m, s = rob(v); out[key] = m + k * s if np.isfinite(m) else None
        return out
    def score(P, line):
        p = np.array([fire(P, w, line) for w in P["rest"]]); y = P["y"]
        return dict(bal=bal(y, p), fa=float(np.mean(p[~y])) if (~y).any() else np.nan, rec=float(np.mean(p[y])) if y.any() else np.nan, nfa=int(p[~y].sum()), ne=int((~y).sum()))
    V1 = {b: score(P, lineof(P, 5)) for b, P in places.items()}
    fails = {b: V1[b]["bal"] < 0.90 for b in places}
    sets = sorted(set(P["set"] for P in places.values()))
    print("=" * 120); print("C1 (a): THE CHECK OF THE EMPTY RECORDING: flag if packet noise > a or busy share > b; truth: V1 (five spreads) below 0.90 balanced accuracy on the scored windows"); print("=" * 120)
    feat = {}
    for b, P in places.items():
        pn = [w["pnoise"] for w in P["base"] if w.get("pnoise") is not None]
        busy = np.mean([bsc.present_T0(w) for w in P["base"]])
        feat[b] = (float(np.median(pn)) if pn else np.nan, float(busy))
    cand_a = sorted(set([np.inf] + [v[0] for v in feat.values() if np.isfinite(v[0])])); cand_b = sorted(set([np.inf] + [v[1] for v in feat.values()]))
    right = 0
    for s in sets:
        train = [b for b in places if places[b]["set"] != s]
        best = max(((sum((feat[b][0] > a or feat[b][1] > c) == fails[b] for b in train), -sum((feat[b][0] > a or feat[b][1] > c) for b in train), a, c) for a in cand_a for c in cand_b))
        a, c = best[2], best[3]
        for b in [b for b in places if places[b]["set"] == s]:
            flag = feat[b][0] > a or feat[b][1] > c; right += flag == fails[b]
            print(f"  {b:34s} packet noise {feat[b][0]:.3f}  busy {feat[b][1]:.2f} | cut (from the other sets) noise > {a:.3f} or busy > {c:.2f} -> {'FLAGGED' if flag else 'passed '} | V1 balanced {V1[b]['bal']:.2f}: {'fails' if fails[b] else 'works'}  {'(right)' if flag == fails[b] else '(WRONG)'}")
    print(f"  right in {right} of {len(places)} places")
    print("\n" + "=" * 120); print("C1 (b): A BETTER LINE? per place: balanced accuracy / false-alarm share / recall on the scored windows"); print("=" * 120)
    def choose(fn, grid, exclude):
        return max(grid, key=lambda k: np.nanmean([fn(places[b], k)["bal"] for b in places if places[b]["set"] != exclude]))
    res = {"V1 (5 spreads)": {}, "(i) k spreads": {}, "(ii) quietest half, 5 spreads": {}, "(iii) quietest half, k spreads": {}}; kk = {}
    for s in sets:
        k1 = choose(lambda P, k: score(P, lineof(P, k)), KS, s); k3 = choose(lambda P, k: score(P, lineof(P, k, True)), KS, s); kk[s] = (k1, k3)
        for b in [b for b in places if places[b]["set"] == s]:
            P = places[b]
            res["V1 (5 spreads)"][b] = V1[b]; res["(i) k spreads"][b] = score(P, lineof(P, k1)); res["(ii) quietest half, 5 spreads"][b] = score(P, lineof(P, 5, True)); res["(iii) quietest half, k spreads"][b] = score(P, lineof(P, k3, True))
    print("  k chosen leaving each set out: " + "; ".join(f"{s}: (i) {kk[s][0]}, (iii) {kk[s][1]}" for s in sets))
    for b in places:
        print(f"  {b:34s} " + " | ".join(f"{n.split(' (')[0] if n.startswith('V1') else n.split(')')[0] + ')'} {r[b]['bal']:.2f} / {r[b]['fa']:.2f} / {r[b]['rec']:.2f}" for n, r in res.items()))
    for n, r in res.items():
        worse = [b for b in places if r[b]["fa"] > V1[b]["fa"] + 0.05]; fixed = [b for b in places if fails[b] and r[b]["bal"] >= 0.90]
        print(f"  {n:32s}: mean balanced {np.nanmean([r[b]['bal'] for b in places]):.3f}; failing places repaired {len(fixed)} of {sum(fails.values())} ({', '.join(fixed) or 'none'}); places with false alarms up by more than 0.05: {', '.join(worse) or 'none'}")
    # ------------------------------------------------------------------ C2: the walking cut
    print("\n" + "=" * 120); print("C2: THE WALKING CUT from the place's empty recording (median + k spreads of the fast statistic) or a short unlabelled walk (empty median + q x (walk median - empty median)); balanced accuracy on the scored windows (one person or nobody)"); print("=" * 120)
    is_walk = lambda w: w["label"] in ("walking", "walking + waving")
    wp = {}
    for b, ws in by.items():
        if b.startswith("WiMANS") and "5 GHz" not in b: continue
        ws = [w for w in ws if (w["count"] is None or w["count"] <= 1) and w["fast"] is not None]
        if not any(is_walk(w) for w in ws) or not any(w["count"] == 0 for w in ws): continue
        emp = sorted([w for w in ws if w["count"] == 0], key=order); wk = sorted([w for w in ws if is_walk(w)], key=order)
        eb = emp[:max(1, int(round(0.4 * len(emp))))]; wb = wk[:max(1, int(round(0.4 * len(wk))))]; ids = {id(w) for w in eb + wb}
        rest = [w for w in ws if id(w) not in ids]
        if not any(is_walk(w) for w in rest) or all(is_walk(w) for w in rest): continue
        wp[b] = dict(set=ws[0]["setname"], e=rob([w["fast"] for w in eb]), wmed=float(np.median([w["fast"] for w in wb])), rest=rest, y=np.array([is_walk(w) for w in rest]), f=np.array([w["fast"] for w in rest]))
    def sc(P, cut): return bal(P["y"], P["f"] > cut)
    cutE = lambda P, k: P["e"][0] + k * P["e"][1]; cutW = lambda P, q: P["e"][0] + q * (P["wmed"] - P["e"][0])
    wsets = sorted(set(P["set"] for P in wp.values())); out = defaultdict(dict)
    for s in wsets:
        tr = [b for b in wp if wp[b]["set"] != s]
        k = max(KS, key=lambda k: np.mean([sc(wp[b], cutE(wp[b], k)) for b in tr])); q = max(QS, key=lambda q: np.mean([sc(wp[b], cutW(wp[b], q)) for b in tr]))
        for b in [b for b in wp if wp[b]["set"] == s]:
            P = wp[b]; own = max(sc(P, c) for c in np.unique(P["f"]))
            out[b] = dict(ours=sc(P, 0.05), E=sc(P, cutE(P, k)), W=sc(P, cutW(P, q)), own=own, k=k, q=q, cE=cutE(P, k), cW=cutW(P, q))
            print(f"  {b:28s} ours 0.05: {out[b]['ours']:.2f} | (i) empty + {k} spreads (cut {out[b]['cE']:+.3f}): {out[b]['E']:.2f} | (ii) walk, q {q} (cut {out[b]['cW']:+.3f}): {out[b]['W']:.2f} | own best (hindsight) {own:.2f}")
    for n in ("ours", "E", "W", "own"):
        per_set = [np.mean([out[b][n] for b in out if wp[b]["set"] == s]) for s in wsets]
        print(f"  mean over buildings, {dict(ours='ours 0.05', E='(i) from the empty recording', W='(ii) from a short walk', own='own best (hindsight)')[n]:30s}: {np.mean(per_set):.3f}")


if __name__ == "__main__":
    main()
