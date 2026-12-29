"""Part D (exploratory; plan docs/results/2026-12-23_d_plan.md, committed before any outcome): placing the presence line
from the place's own unlabelled stream. Per place: the set-up empty recording (first 40 % of its empty windows) gives the
robust z scale and V1's five-spread line; the rest is split by recording into a fit half (drawn into unlabelled streams of
occupied share p, walking removed by the walking rule) and a score half. Two variants: G (two-part Gaussian mixture, BIC
gain per window as the two-groups test, the equal-posterior point as the line) and O (Otsu's between-group share and
threshold). The test's cut is chosen leaving one data set out. The line is used only if "two groups" and above z = 1.

    .venv-ml/bin/python -I phase1/analysis/2026-12-23_d_unlabelled_line.py A1_JSON FEATURE_JSON...
"""
import importlib.util, json, sys, warnings
from collections import defaultdict
from pathlib import Path
import numpy as np
from sklearn.mixture import GaussianMixture
warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("bsc", HERE / "2026-12-23_b_score.py"); bsc = importlib.util.module_from_spec(_s); _s.loader.exec_module(bsc)
PS = [0.0, 0.1, 0.25, 0.5, 0.75, 1.0]; DRAWS = 20; CG = [0.02, 0.05, 0.1, 0.2, 0.3, 0.5]; CO = [0.5, 0.6, 0.7, 0.8, 0.9]
REST = {"sitting", "lying", "standing", "still", "asleep"}; Z5, Z1 = np.arcsinh(5.0), np.arcsinh(1.0)


def at_rest(w):
    if w["label"] in REST: return True
    return w["set"].startswith("Brescia") and w["count"] is not None and w["count"] >= 2          # people at desks


def order(w): return (w["rec"], w["A"], w["links"][0].get("img") or 0)


def build_places(W):
    by = defaultdict(list)
    for w in W: by[w["building"]].append(w)
    P = {}
    for b, ws in by.items():
        if b.startswith("TU Wien") or b == "WiCount" or (b.startswith("WiMANS") and "5 GHz" not in b): continue
        stat = "fast" if b.startswith("WiMANS") else "slow"
        ws = [w for w in ws if w[stat] is not None and (w["count"] == 0 or at_rest(w) or w["label"] == "walking")]
        if b.startswith("WiMANS"): ws = [w for w in ws if w["count"] in (0, 1)]
        emp = sorted([w for w in ws if w["count"] == 0], key=order)
        if len(emp) < 5 or not any(at_rest(w) for w in ws): continue
        base = emp[:max(1, int(round(0.4 * len(emp))))]; ids = {id(w) for w in base}
        v = np.array([w[stat] for w in base]); m = np.median(v); s = max(1.4826 * np.median(np.abs(v - m)), 1e-12)
        for w in ws: w["_u"] = float(np.arcsinh((w[stat] - m) / s))
        rest = [w for w in ws if id(w) not in ids]; fit, score = [], []
        for kind in ("empty", "rest", "walking"):
            sel = [w for w in rest if (w["count"] == 0 if kind == "empty" else at_rest(w) if kind == "rest" else w["label"] == "walking")]
            recs = sorted(set(w["rec"] for w in sel))
            if len(recs) >= 2:
                half = {r: i % 2 for i, r in enumerate(recs)}; fit += [w for w in sel if half[w["rec"]] == 0]; score += [w for w in sel if half[w["rec"]] == 1]
            else:
                sel = sorted(sel, key=order); fit += sel[0::2]; score += sel[1::2]
        if not any(w["count"] == 0 for w in score) or not any(at_rest(w) for w in score): continue
        P[b] = dict(set=ws[0]["set"], stat=stat, fit=fit, score=score, has_fast=any(w["fast"] is not None for w in ws))
    return P


def streams(Pl, p, rng, walk=False):
    E = [w for w in Pl["fit"] if w["count"] == 0]; R = [w for w in Pl["fit"] if at_rest(w)]; Wk = [w for w in Pl["fit"] if w["label"] == "walking"]
    if p == 0: s = list(E)
    elif p == 1: s = list(R)
    else:
        n = int(min(len(E) / (1 - p), len(R) / p)); nr = int(round(p * n)); ne = n - nr
        if nr < 1 or ne < 1: return None
        s = [E[i] for i in rng.choice(len(E), ne, replace=False)] + [R[i] for i in rng.choice(len(R), nr, replace=False)]
    if walk and Wk:
        nw = int(round(0.25 * len(s))); s += [Wk[i] for i in rng.choice(len(Wk), min(nw, len(Wk)), replace=False)]
    if Pl["has_fast"]: s = [w for w in s if not (w["fast"] is not None and w["fast"] > 0.05)]          # the walking rule removes walking first
    return np.array([w["_u"] for w in s]) if len(s) >= 10 else None


def gmm_test(u):
    x = u.reshape(-1, 1); g1 = GaussianMixture(1, random_state=0).fit(x); g2 = GaussianMixture(2, random_state=0, n_init=3).fit(x)
    gain = (g1.bic(x) - g2.bic(x)) / len(u); mu = g2.means_.ravel(); lo, hi = np.sort(mu)
    grid = np.linspace(lo, hi, 400); post = g2.predict_proba(grid.reshape(-1, 1))[:, int(np.argmax(mu))]
    k = np.flatnonzero(post >= 0.5); line = float(grid[k[0]]) if len(k) else float(hi)
    return gain, line


def otsu_test(u):
    v = np.sort(u); n = len(v); i = np.arange(1, n); cs = np.cumsum(v)[:-1]
    ma = cs / i; mb = (v.sum() - cs) / (n - i); sb = i * (n - i) / n ** 2 * (ma - mb) ** 2; k = int(np.argmax(sb))
    return float(sb[k] / max(v.var(), 1e-12)), float((v[k] + v[k + 1]) / 2)


def decide_from(test, c):
    stat, line = test
    return line if (stat > c and line > Z1) else Z5


def score(Pl, line):
    S = Pl["score"]; u = np.array([w["_u"] for w in S]); y = np.array([at_rest(w) for w in S]); e = np.array([w["count"] == 0 for w in S]); p = u > line
    found, fa = float(np.mean(p[y])), float(np.mean(p[e])); return dict(found=found, fa=fa, bal=(found + 1 - fa) / 2)


def t0(Pl):
    S = Pl["score"]; y = np.array([at_rest(w) for w in S]); e = np.array([w["count"] == 0 for w in S])
    p = np.array([bsc.present_T0(w) for w in S]); found, fa = float(np.mean(p[y])), float(np.mean(p[e])); return dict(found=found, fa=fa, bal=(found + 1 - fa) / 2)


def main():
    rows = bsc.house(json.load(open(sys.argv[1])))
    for f in sys.argv[2:]: rows += json.load(open(f))
    W = bsc.windows_of(rows); P = build_places(W); sets = sorted(set(Pl["set"] for Pl in P.values()))
    print("=" * 120); print("PART D: THE LINE FROM THE PLACE'S OWN UNLABELLED STREAM"); print("=" * 120)
    for b, Pl in P.items(): print(f"  {b:44s} ({Pl['stat']}): fit {len(Pl['fit'])} windows, score {len(Pl['score'])} (empty {sum(w['count'] == 0 for w in Pl['score'])}, at rest {sum(at_rest(w) for w in Pl['score'])})")
    tests = {}; cache = {}
    def tests_of(b, variant, p, walk=False, n=None):
        key = (b, variant, p, walk, n)
        if key not in tests:
            T = []
            for d in range(DRAWS):
                u = streams(P[b], p, np.random.default_rng(1000 * d + 7), walk)
                if u is None: continue
                if n is not None:
                    if len(u) < n: continue
                    u = u[np.random.default_rng(d).choice(len(u), n, replace=False)]
                T.append(gmm_test(u) if variant == "G" else otsu_test(u))
            tests[key] = T
        return tests[key]
    def run(b, variant, c, p, walk=False, n=None):
        key = (b, variant, c, p, walk, n)
        if key not in cache:
            R = [score(P[b], decide_from(t, c)) for t in tests_of(b, variant, p, walk, n)]
            cache[key] = dict(found=np.mean([r["found"] for r in R]), fa=np.mean([r["fa"] for r in R]), bal=np.mean([r["bal"] for r in R])) if R else None
        return cache[key]
    chosen = {}
    for variant, grid in (("G", CG), ("O", CO)):
        for s in sets:
            def obj(c):
                v = [run(b, variant, c, p)["bal"] for b in P if P[b]["set"] != s for p in PS if run(b, variant, c, p)]
                return np.mean(v) if v else -1
            chosen[(variant, s)] = max(grid, key=obj)
    print("\n  cut chosen leaving each data set out: " + "; ".join(f"{s}: G {chosen[('G', s)]}, O {chosen[('O', s)]}" for s in sets))
    print("\n  per place: found / false alarms / balanced, on the score half")
    print(f"  {'place':44s} {'no-setup':>17s} {'V1 (5 spreads)':>17s} | unlabelled G at p = 0, 0.25, 0.5, 1 | O at p = 0, 0.25, 0.5, 1 | G, 0.5 with walking")
    safe = defaultdict(list); gain = defaultdict(list); worse = defaultdict(list)
    for b, Pl in P.items():
        a, v1 = t0(Pl), score(Pl, Z5); line = f"  {b:44s} {a['found']:.2f}/{a['fa']:.2f}/{a['bal']:.2f}  {v1['found']:.2f}/{v1['fa']:.2f}/{v1['bal']:.2f} |"
        for variant in ("G", "O"):
            c = chosen[(variant, Pl["set"])]
            for p in (0.0, 0.25, 0.5, 1.0):
                r = run(b, variant, c, p); line += f" {r['found']:.2f}/{r['fa']:.2f}/{r['bal']:.2f}" if r else "  -  "
            line += " |"
            r0 = run(b, variant, c, 0.0)
            if r0: safe[variant].append(r0["fa"] <= v1["fa"] + 1e-9)
            for p in (0.25, 0.5, 0.75):
                r = run(b, variant, c, p)
                if r:
                    if v1["bal"] < 0.90: gain[variant].append(r["bal"] - v1["bal"])
                    if r["fa"] > v1["fa"] + 0.05: worse[variant].append(f"{b} p {p}")
        rw = run(b, "G", chosen[("G", Pl["set"])], 0.5, walk=True); line += f" {rw['found']:.2f}/{rw['fa']:.2f}/{rw['bal']:.2f}" if rw else "  -"
        print(line)
        if b == "Our house":
            for lab in ("standing", "sitting", "lying"):
                S = [w for w in Pl["score"] if w["label"] == lab]
                for variant in ("G", "O"):
                    c = chosen[(variant, Pl["set"])]; F = [np.mean([w["_u"] > decide_from(t, c) for w in S]) for t in tests_of(b, variant, 0.5)]
                    print(f"      our house, {lab:8s} found with {variant} at p 0.5: {np.mean(F):.2f} (V1: {np.mean([w['_u'] > Z5 for w in S]):.2f}; {len(S)} windows)")
    print("\n  PASS CHECKS")
    for variant in ("G", "O"):
        print(f"  {variant}: safety (all-empty streams keep a line no lower than V1's): {sum(safe[variant])} of {len(safe[variant])} places; "
              f"gain where V1 < 0.90 (mixed streams): mean {np.mean(gain[variant]) if gain[variant] else float('nan'):+.3f} over {len(gain[variant])} cases; "
              f"false alarms up by more than 0.05: {', '.join(worse[variant]) or 'none'}")
    print("\n  D4: share of places where the unlabelled line is at least as good as V1 (balanced within 0.01), by stream size n and occupied share p")
    for variant in ("G", "O"):
        for p in (0.1, 0.25, 0.5):
            cells = []
            for n in (10, 20, 50, 100):
                ok = [run(b, variant, chosen[(variant, P[b]['set'])], p, n=n)["bal"] >= score(P[b], Z5)["bal"] - 0.01 for b in P if run(b, variant, chosen[(variant, P[b]['set'])], p, n=n)]
                cells.append(f"n {n}: {np.mean(ok):.2f} ({len(ok)})" if ok else f"n {n}: -")
            print(f"    {variant}, p {p}: " + "; ".join(cells))


if __name__ == "__main__":
    main()
