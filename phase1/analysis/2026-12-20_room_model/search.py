import json, sys, itertools, time
import numpy as np
import warnings; warnings.simplefilter("ignore")
sys.path.insert(0, "/Users/camel/Documents/University/CSIWifi/phase1/session")
import session as S
d3 = np.load(sys.argv[1]); d2 = np.load(sys.argv[2])
T = d3["T"]; assert np.allclose(T, d2["T"])
segs = json.loads(str(d3["segs"]))
G = {tx: d3[f"F{tx}"] for tx in (1, 2, 3)}; H = {tx: d2[f"F{tx}"] for tx in (1, 2, 3)}
def mask(g): return (T >= g["lo"]) & (T <= g["hi"])
B = next(g for g in segs if g["kind"] == "baseline" and not g["deleted"])
W = [g for g in segs if g["kind"] == "teach" and not g["deleted"]]
ROUND = {g["id"]: (1 if g["id"] <= 6 else 2) for g in W}
ROOMS = sorted({g["place"] for g in W})
mb = mask(B)
def rel(x):   # minus the baseline median
    return x - np.nanmedian(x[mb], 0)
fam = {}
for o, tag in ((0, "5s"), (35, "2s")):
    fam[f"cv{tag}"] = np.hstack([rel(G[tx][:, o + 0:o + 8]) for tx in (1, 2, 3)])
    fam[f"acf{tag}"] = np.hstack([rel(G[tx][:, o + 8:o + 13]) for tx in (1, 2, 3)])
    fam[f"acfband{tag}"] = np.hstack([rel(G[tx][:, o + 13:o + 21]) for tx in (1, 2, 3)])
    fam[f"specrel{tag}"] = np.hstack([rel(G[tx][:, o + 21:o + 28]) for tx in (1, 2, 3)])
    fam[f"specabs{tag}"] = np.hstack([rel(G[tx][:, o + 28:o + 35]) for tx in (1, 2, 3)])
lg = lambda x: np.log(np.maximum(x, 1e-6))
fam["slow"] = np.stack([rel(lg(H[tx][:, 117])) for tx in (1, 2, 3)], 1)
# the page's 33 motion features (from the raw ingredients, relative to the baseline)
m33 = []
for tx in (1, 2, 3):
    R = H[tx]
    m33 += [rel(lg(R[:, 0]))] + [rel(lg(R[:, 1 + j])) for j in range(8)] + [rel(lg(R[:, 117]))]
fam["page_motion"] = np.stack(m33, 1)
# cross-link: each link's summary minus the mean of the three links
def cross(X3):   # X3: steps x 3
    return X3 - X3.mean(1, keepdims=True)
summ = {"slow": np.stack([lg(H[tx][:, 117]) for tx in (1, 2, 3)], 1),
        "acf1": np.stack([G[tx][:, 8] for tx in (1, 2, 3)], 1),
        "pow": np.stack([np.log(np.exp(G[tx][:, 28:35]).sum(1)) for tx in (1, 2, 3)], 1),
        "cv": np.stack([G[tx][:, 0:8].mean(1) for tx in (1, 2, 3)], 1)}
fam["cross"] = np.hstack([rel(cross(v)) for v in summ.values()])
SETS = {
    "page motion features (33)": ["page_motion"],
    "slow variation (3)": ["slow"],
    "autocorr lags, 5 s (15)": ["acf5s"],
    "autocorr per band, 5 s (24)": ["acfband5s"],
    "spectrum rel+abs, 5 s (42)": ["specrel5s", "specabs5s"],
    "spread per band, 5 s (24)": ["cv5s"],
    "which link moves most (12)": ["cross"],
    "autocorr lags, 2 s (15)": ["acf2s"],
    "spectrum rel+abs, 2 s (42)": ["specrel2s", "specabs2s"],
    "autocorr + spectrum + slow, 5 s": ["acf5s", "acfband5s", "specrel5s", "specabs5s", "slow"],
    "all 5 s + slow + cross": ["cv5s", "acf5s", "acfband5s", "specrel5s", "specabs5s", "slow", "cross"],
}
def build(names): return np.hstack([fam[n] for n in names])
def smooth(X, n, masks):
    if n <= 1: return X
    Y = np.full_like(X, np.nan)
    for m in masks:
        idx = np.where(m)[0]
        Z = X[idx]
        c = np.nancumsum(np.nan_to_num(Z), 0); cnt = np.cumsum(~np.isnan(Z), 0)
        for i in range(len(idx)):
            j0 = max(0, i - n + 1)
            s = c[i] - (c[j0 - 1] if j0 > 0 else 0); k = cnt[i] - (cnt[j0 - 1] if j0 > 0 else 0)
            Y[idx[i]] = s / np.maximum(k, 1)
    return Y
# classifiers
def fit_predict(kind, Xtr, ytr, Xte):
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-6
    Ztr, Zte = (Xtr - mu) / sd, (Xte - mu) / sd
    cls = sorted(set(ytr)); yi = np.array([cls.index(y) for y in ytr])
    if kind == "LDA":
        m = S.LDA().fit(Xtr, list(ytr)); p, _ = m.proba(Xte); return [m.classes[i] for i in p.argmax(1)]
    if kind == "NC":
        C = np.stack([Ztr[yi == k].mean(0) for k in range(len(cls))])
        dd = ((Zte[:, None, :] - C[None]) ** 2).sum(2); return [cls[i] for i in dd.argmin(1)]
    if kind == "kNN":
        out = []
        for i0 in range(0, len(Zte), 256):
            dd = ((Zte[i0:i0 + 256, None, :] - Ztr[None]) ** 2).sum(2)
            nn = np.argsort(dd, 1)[:, :25]
            for row in nn:
                out.append(cls[np.bincount(yi[row], minlength=len(cls)).argmax()])
        return out
    if kind == "LR":
        Wt = np.zeros((Ztr.shape[1], len(cls))); b = np.zeros(len(cls)); Y = np.eye(len(cls))[yi]
        for it in range(300):
            A = Ztr @ Wt + b; A -= A.max(1, keepdims=True); P = np.exp(A); P /= P.sum(1, keepdims=True)
            g = Ztr.T @ (P - Y) / len(Ztr) + 0.1 * Wt
            Wt -= 0.5 * g; b -= 0.5 * (P - Y).mean(0)
        return [cls[i] for i in (Zte @ Wt + b).argmax(1)]
def evaluate(X, kind, labels, train_sets):
    """train_sets: list of (train walk ids, test walk ids). Returns (true, pred, walk) triples."""
    out = []
    for tr, te in train_sets:
        mtr = np.zeros(len(T), bool); ytr = []
        Xtr = []; 
        for g in W:
            if g["id"] in tr:
                m = mask(g) & ~np.isnan(X).any(1); Xtr.append(X[m]); ytr += [labels[g["id"]]] * int(m.sum())
        Xtr = np.vstack(Xtr)
        for g in W:
            if g["id"] in te:
                m = mask(g) & ~np.isnan(X).any(1)
                if not m.any(): continue
                pred = fit_predict(kind, Xtr, ytr, X[m]) if False else None
        # fit once per fold, predict all test walks
        Xte_all, owners = [], []
        for g in W:
            if g["id"] in te:
                m = mask(g) & ~np.isnan(X).any(1); Xte_all.append(X[m]); owners += [g["id"]] * int(m.sum())
        pred = fit_predict(kind, Xtr, ytr, np.vstack(Xte_all))
        out += [(labels[w], p, w) for w, p in zip(owners, pred)]
    return out
def score(trip):
    acc = np.mean([a == b for a, b, _ in trip])
    rec = {r: np.mean([b == r for a, b, _ in trip if a == r]) for r in ROOMS}
    # 30 s majority votes inside each walk
    votes = []
    for w in sorted({x[2] for x in trip}):
        pr = [b for a, b, ww in trip if ww == w]; tru = next(a for a, b, ww in trip if ww == w)
        for i in range(0, len(pr) - 59, 60):
            chunk = pr[i:i + 60]; votes.append(max(set(chunk), key=chunk.count) == tru)
    return acc, rec, np.mean(votes) if votes else np.nan
LABELS = {g["id"]: g["place"] for g in W}
ids = [g["id"] for g in W]
LOSO = [([i for i in ids if i != j], [j]) for j in ids]
R12 = [([i for i in ids if ROUND[i] == 1], [i for i in ids if ROUND[i] == 2])]
R21 = [([i for i in ids if ROUND[i] == 2], [i for i in ids if ROUND[i] == 1])]
masks = [mask(g) for g in W]
results = []
t0 = time.time()
for sname, names in SETS.items():
    X0 = build(names)
    for n in (1, 10, 20):
        X = smooth(X0, n, masks)
        for kind in ("LDA", "LR", "NC", "kNN"):
            acc, rec, vote = score(evaluate(X, kind, LABELS, LOSO))
            results.append((acc, sname, n, kind, rec, vote))
print(f"{len(results)} configurations in {time.time() - t0:.0f} s")
results.sort(key=lambda r: -r[0])
print("\nbest by leave-one-walk-out accuracy (per 0.5 s step; vote = 30 s majority):")
for acc, sname, n, kind, rec, vote in results[:14]:
    print(f"  {100*acc:5.1f} %  vote {100*vote:4.0f} %  {sname:34s} smooth {n/2:4.1f} s  {kind:3s}  " + " ".join(f"{r[-1] if r != 'Hallway' else 'H'}:{100*v:3.0f}" for r, v in rec.items()))
print("\nfor reference:")
for acc, sname, n, kind, rec, vote in results:
    if sname.startswith("page motion") and n == 1 and kind == "LDA":
        print(f"  {100*acc:5.1f} %  page motion features, no smoothing, LDA")
json.dump([(a, s, n, k, r, v) for a, s, n, k, r, v in results], open(sys.argv[3], "w"))
# strict: round 1 -> round 2 and reverse for the top 6
print("\nstrict check, train on one round and test on the other (R1->R2 / R2->R1), top 6:")
for acc, sname, n, kind, rec, vote in results[:6]:
    X = smooth(build(SETS[sname]), n, masks)
    a12, r12, v12 = score(evaluate(X, kind, LABELS, R12)); a21, r21, v21 = score(evaluate(X, kind, LABELS, R21))
    print(f"  {sname:34s} {n/2:4.1f} s {kind:3s}: R1->R2 {100*a12:5.1f} % (" + " ".join(f"{r[-1] if r != 'Hallway' else 'H'}:{100*v:3.0f}" for r, v in r12.items()) + f")  R2->R1 {100*a21:5.1f} % (" + " ".join(f"{r[-1] if r != 'Hallway' else 'H'}:{100*v:3.0f}" for r, v in r21.items()) + ")")
