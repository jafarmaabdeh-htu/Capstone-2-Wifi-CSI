import json, sys
import numpy as np
import warnings; warnings.simplefilter("ignore")
sys.path.insert(0, "/Users/camel/Documents/University/CSIWifi/phase1/session")
import session as S
d = np.load(sys.argv[1]); T = d["T"]; F = {1: d["F1"], 2: d["F2"], 3: d["F3"]}; segs = json.loads(str(d["segs"]))
TXS = (1, 2, 3); Q = 99.7
def mask(g): return (T >= g["lo"]) & (T <= g["hi"])
B = {g["base_id"]: g for g in segs if g["kind"] == "baseline"}; WALK = [g for g in segs if g["kind"] == "teach"]
s7 = next(g for g in segs if g["id"] == 7)
AFTER = {"lo": s7["t1"] + 20, "hi": T[-1] - 5}
print(f"'after' period (user at the Mac, rooms empty): {(AFTER['hi'] - AFTER['lo']) / 60:.1f} min")
lg = lambda x: np.log(np.maximum(x, 1e-6))
def col(tx, c, log=True): x = F[tx][:, c].astype(float); return lg(x) if log else x
def rolling(x, n):
    if n <= 1: return x
    out = np.full(len(x), np.nan); start = 0
    for i in range(len(x)):
        if i > 0 and T[i] - T[i - 1] > 0.6: start = i
        w = x[max(start, i - n + 1):i + 1]; w = w[~np.isnan(w)]
        if len(w) >= n // 2: out[i] = np.median(w)
    return out
def events(fl):
    n, last = 0, -10
    for i in np.where(fl)[0]:
        if i - last > 2: n += 1
        last = i
    return n
rows = []
def report(name, flags_for):
    """flags_for(b) -> boolean flags over all steps, calibrated on baseline b."""
    det = {g["id"]: float(np.mean(flags_for(B[g["base_id"]])[mask(g)])) for g in WALK}
    fa = {}
    for cal, oth in ((1, 2), (2, 1)):
        fl = flags_for(B[cal])[mask(B[oth])]; fa[oth] = events(fl) / ((B[oth]["hi"] - B[oth]["lo"]) / 300)
    fl = flags_for(B[2])[mask(AFTER)]
    after = (events(fl) / ((AFTER["hi"] - AFTER["lo"]) / 300), float(np.mean(fl)))
    a = np.mean([det[g["id"]] for g in WALK if g["place"] == "Room A"])
    rows.append((name, det, a, fa, after))
    print(f"{name[:66]:66s}" + "".join(f"{100*det[g['id']]:5.0f}%" for g in WALK) + f" {100*a:5.0f}% | {fa[1]:4.1f} {fa[2]:4.1f} /5min | after: {after[0]:4.1f}/5min {100*after[1]:4.1f}%")
def thr_flags(score_fn):
    def f(b):
        sc = score_fn(b); thr = np.nanpercentile(sc[mask(b)], Q); return np.nan_to_num(sc, nan=-1e9) > thr
    return f
def norm(x, b): return x - np.nanmedian(x[mask(b)])
print(f"{'detector (threshold: 99.7th pct of the baseline in use)':66s}" + "".join(f" #{g['id']}{g['place'][-1]} " for g in WALK) + " meanA | FA B1  B4      | 24 min after #7")
# (a) deployed
def deployed(b):
    thr = {int(k): v["thresholds_by_window"]["0.75"] for k, v in b["baseline"].items()}
    zmax = np.nanmax(np.stack([F[tx][:, 119] / thr[tx] for tx in TXS], 1), 1)
    fl = np.zeros(len(T), bool)
    for i in range(len(T)):
        fl[i] = zmax[i] > 1 or (i > 0 and fl[i - 1] and T[i] - T[i - 1] < 0.6 and (zmax[i] >= 0.7 or zmax[i - 1] >= 0.7))
    return fl
report("(a) current rule (any link, 0.75 s, 2 x p95), as deployed", deployed)
for W, c in ((1, 120), (2, 121), (5, 123)):
    report(f"    CV median {W} s, max over links", thr_flags(lambda b, c=c: np.nanmax(np.stack([norm(col(tx, c), b) for tx in TXS], 1), 1)))
# (c) ACF
ACI = {1: 124, 2: 131, 5: 138}
for W in (1, 2, 5):
    for how in ("max", "mean"):
        for n in (1, 10):
            def fn(b, W=W, how=how, n=n):
                A = np.stack([norm(col(tx, ACI[W], False), b) for tx in TXS], 1)
                s = np.nanmax(A, 1) if how == "max" else np.nanmean(A, 1)
                return rolling(s, n)
            report(f"(c) ACF lag 1, {W} s window, {how} over links" + (", median of last 5 s" if n > 1 else ""), thr_flags(fn))
# slow / fast
report("    slow variation 5 s, mean over links, median of last 5 s", thr_flags(lambda b: rolling(np.nanmean(np.stack([norm(col(tx, 117), b) for tx in TXS], 1), 1), 10)))
report("    slow/fast ratio, mean over links, median of last 5 s", thr_flags(lambda b: rolling(np.nanmean(np.stack([norm(col(tx, 117) - col(tx, 120), b) for tx in TXS], 1), 1), 10)))
# (d) union of the fast rule and the best slow detector
def union(b):
    acf = thr_flags(lambda bb: rolling(np.nanmean(np.stack([norm(col(tx, 138, False), bb) for tx in TXS], 1), 1), 10))(b)
    return deployed(b) | acf
report("(d) current rule OR ACF 5 s mean over links (median 5 s)", union)
json.dump([(r[0], r[1], r[2], r[3], r[4]) for r in rows], open(sys.argv[2], "w"))
