import json, sys
import numpy as np
import warnings; warnings.simplefilter("ignore")
TXS = (1, 2, 3); ACI = {1: 124, 2: 131, 5: 138}
class Sess:
    def __init__(self, path):
        d = np.load(path); self.T = d["T"]; self.F = {1: d["F1"], 2: d["F2"], 3: d["F3"]}; self.segs = json.loads(str(d["segs"]))
    def mask(self, g): return (self.T >= g["lo"]) & (self.T <= g["hi"])
    def acf(self, tx, W): return self.F[tx][:, ACI[W]].astype(float)
    def rolling(self, x, n):
        if n <= 1: return x
        T = self.T; out = np.full(len(x), np.nan); start = 0
        for i in range(len(x)):
            if i > 0 and T[i] - T[i - 1] > 0.6: start = i
            w = x[max(start, i - n + 1):i + 1]; w = w[~np.isnan(w)]
            if len(w) >= max(1, n // 2): out[i] = np.median(w)
        return out
    def deployed(self, b):
        thr = {int(k): v["thresholds_by_window"]["0.75"] for k, v in b["baseline"].items()}
        z = np.nanmax(np.stack([self.F[tx][:, 119] / thr[tx] for tx in TXS], 1), 1); T = self.T
        fl = np.zeros(len(T), bool)
        for i in range(len(T)):
            fl[i] = z[i] > 1 or (i > 0 and fl[i - 1] and T[i] - T[i - 1] < 0.6 and (z[i] >= 0.7 or z[i - 1] >= 0.7))
        return fl
A = Sess(sys.argv[1]); Bn = Sess(sys.argv[2])
def events(fl):
    n, last = 0, -10
    for i in np.where(fl)[0]:
        if i - last > 2: n += 1
        last = i
    return n
def threshold(sc, m, how):
    v = sc[m]; v = v[~np.isnan(v)]
    med = np.median(v); mad = 1.4826 * np.median(np.abs(v - med))
    if how == "q":
        return np.percentile(v, 99.7)
    return max(np.percentile(v, 99.7), med + 4 * mad, med + 0.03)
def score(S, b, W, how, n):
    M = np.stack([S.acf(tx, W) - np.nanmedian(S.acf(tx, W)[S.mask(b)]) for tx in TXS], 1)
    s = np.nanmean(M, 1) if how == "mean" else np.nanmax(M, 1)
    return S.rolling(s, n)
def flags(S, b, cal, W, how, n, th, union):
    sc = score(S, cal, W, how, n); t = threshold(sc, S.mask(cal), th)
    fl = np.nan_to_num(sc, nan=-1e9) > t
    return (fl | S.deployed(b)) if union else fl
Ab = {g["base_id"]: g for g in A.segs if g["kind"] == "baseline"}; Aw = [g for g in A.segs if g["kind"] == "teach"]
Bb = next(g for g in Bn.segs if g["kind"] == "baseline"); Bw = [g for g in Bn.segs if g["kind"] == "teach"]
mid = (Bb["lo"] + Bb["hi"]) / 2; H = [dict(Bb, lo=Bb["lo"], hi=mid), dict(Bb, lo=mid, hi=Bb["hi"])]
print(f"{'detector':44s} | 00:35 session: #2A #3A #5A #6A #7B | 01:50 #2A | FA/5min: 00:35 B1 B4 | 01:41 halves")
def row(name, W, how, n, th, union):
    det = [np.mean(flags(A, Ab[g['base_id']], Ab[g['base_id']], W, how, n, th, union)[A.mask(g)]) for g in Aw]
    detB = [np.mean(flags(Bn, Bb, Bb, W, how, n, th, union)[Bn.mask(g)]) for g in Bw]
    fa = [events(flags(A, Ab[c], Ab[c], W, how, n, th, union)[A.mask(Ab[o])]) / ((Ab[o]["hi"] - Ab[o]["lo"]) / 300) for c, o in ((2, 1), (1, 2))]
    fb = [events(flags(Bn, Bb, H[c], W, how, n, th, union)[Bn.mask(H[o])]) / ((H[o]["hi"] - H[o]["lo"]) / 300) for c, o in ((0, 1), (1, 0))]
    print(f"{name:44s} |  " + " ".join(f"{100*x:3.0f}" for x in det) + f"   | {100*detB[0]:4.0f}    |  {fa[0]:4.1f} {fa[1]:4.1f}       | {fb[0]:4.1f} {fb[1]:4.1f}")
dep = [np.mean(A.deployed(Ab[g['base_id']])[A.mask(g)]) for g in Aw]; depB = np.mean(Bn.deployed(Bb)[Bn.mask(Bw[0])])
print(f"{'current rule (deployed)':44s} |  " + " ".join(f"{100*x:3.0f}" for x in dep) + f"   | {100*depB:4.0f}    |")
for W in (1, 2, 5):
    for how in ("mean", "max"):
        for n in (1, 4, 10):
            for th in ("q", "robust"):
                row(f"ACF {W} s, {how}, median {n/2:g} s, thr {th}", W, how, n, th, False)
print("with the current rule OR-ed in (fast reaction to strong motion):")
for W, how, n in ((1, "mean", 4), (2, "mean", 4), (2, "mean", 10), (5, "mean", 10)):
    row(f"rule OR ACF {W} s, {how}, median {n/2:g} s, robust", W, how, n, "robust", True)
