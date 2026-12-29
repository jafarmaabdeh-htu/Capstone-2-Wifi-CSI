import json, sys, itertools
import numpy as np
import warnings; warnings.simplefilter("ignore")
sys.path.insert(0, "/Users/camel/Documents/University/CSIWifi/phase1/session")
import session as S
d2 = np.load(sys.argv[1]); T = d2["T"]; segs = json.loads(str(np.load(sys.argv[2])["segs"]))
H = {tx: d2[f"F{tx}"] for tx in (1, 2, 3)}
def mask(g): return (T >= g["lo"]) & (T <= g["hi"])
B = next(g for g in segs if g["kind"] == "baseline" and not g["deleted"]); mb = mask(B)
W = [g for g in segs if g["kind"] == "teach" and not g["deleted"]]
lg = lambda x: np.log(np.maximum(x, 1e-6))
X0 = np.stack([lg(H[tx][:, 117]) for tx in (1, 2, 3)], 1); X0 = X0 - np.nanmedian(X0[mb], 0)
def smooth(X, n):
    Y = np.full_like(X, np.nan)
    for g in W:
        idx = np.where(mask(g))[0]
        for k, i in enumerate(idx):
            w = X[idx[max(0, k - n + 1):k + 1]]; w = w[~np.isnan(w).any(1)]
            if len(w): Y[i] = w.mean(0)
    return Y
X = smooth(X0, 10)
data = {g["id"]: X[mask(g)][~np.isnan(X[mask(g)]).any(1)] for g in W}
ids = [g["id"] for g in W]
def loso(labels):
    right = tot = 0
    for j in ids:
        Xtr = np.vstack([data[i] for i in ids if i != j]); ytr = sum([[labels[i]] * len(data[i]) for i in ids if i != j], [])
        m = S.LDA().fit(Xtr, ytr); p, _ = m.proba(data[j])
        pred = [m.classes[k] for k in p.argmax(1)]
        right += sum(p_ == labels[j] for p_ in pred); tot += len(pred)
    return right / tot
true = {g["id"]: g["place"] for g in W}
acc_true = loso(true)
# all 105 ways to split the 8 walks into 4 pairs
def pairings(items):
    if not items: yield []; return
    a = items[0]
    for i in range(1, len(items)):
        rest = items[1:i] + items[i + 1:]
        for p in pairings(rest): yield [(a, items[i])] + p
accs = []
for P in pairings(ids):
    lab = {}
    for k, (a, b) in enumerate(P): lab[a] = lab[b] = f"G{k}"
    accs.append(loso(lab))
accs = np.array(accs)
print(f"true rooms: {100*acc_true:.1f} %; all 105 pairings: median {100*np.median(accs):.1f} %, 90th pct {100*np.percentile(accs, 90):.1f} %, max {100*accs.max():.1f} %; pairings scoring at least as high as the true one: {(accs >= acc_true - 1e-9).sum()} of 105")
print("top 5 pairings by score:", sorted(accs)[-5:])
