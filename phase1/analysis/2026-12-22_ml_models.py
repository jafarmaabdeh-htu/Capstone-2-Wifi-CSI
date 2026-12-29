"""ML stage 2 (exploratory): relations in the data and a comparison of model families, numpy only (nothing installed),
on the feature table of 2026-12-22_ml_features.py. Nothing is scored on data it was trained on: whole steps are held out
(grouped folds), or whole sessions.

Models: the physics rules (thresholds set on the training part only), logistic regression (multinomial, L2), shrunk LDA,
Gaussian naive Bayes, k nearest neighbours, a random forest (CART, Gini, bootstrap, random feature subsets) and a small
neural network (one hidden layer of 32, ReLU, softmax, Adam, L2). Features are standardised on the training part.
Tasks:
  T1 presence (person against nobody home), one session held out at a time (20 s windows);
  T2 activity in five classes (walking, standing, sitting, lying, nobody home), 2026-12-21, steps held out (20 s and 50 s);
  T3 room of a walker, one session held out at a time (20 s);
  T4 room of a still person (standing, sitting, lying), 2026-12-21, steps held out (20 s);
  T5 distance of the floor mark (0.5 / 1.75 / 3.7 m), standing and small circles, 2026-12-21, steps held out (20 s);
  T6 walking in the Hallway against walking in a room, one session held out (20 s).
Relations: per-feature AUCs for the key contrasts, the features' correlation clusters, per-link ablation (one board's
features only), permutation importance of the best model, and a learning curve for T2.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_ml_models.py FEATURES_NPZ
"""
import json, sys
from collections import Counter, defaultdict
import numpy as np
Z = np.load(sys.argv[1], allow_pickle=True); X_all = Z["X"]; NAMES = list(Z["names"]); META = json.loads(str(Z["meta"]))
RNG = np.random.default_rng(2026)
ROOMS = ("Room A", "Room B", "Room C")


# ---------------- models (numpy) ----------------
class Std:
    def fit(self, X):
        self.med = np.nanmedian(X, 0); Xf = np.where(np.isfinite(X), X, self.med); self.mu = Xf.mean(0); self.sd = Xf.std(0) + 1e-9; return self
    def __call__(self, X): Xf = np.where(np.isfinite(X), X, self.med); return (Xf - self.mu) / self.sd


def softmax(Z): Z = Z - Z.max(1, keepdims=True); E = np.exp(Z); return E / E.sum(1, keepdims=True)


class Logistic:
    def __init__(self, lam=1e-2, it=600): self.lam, self.it = lam, it
    def fit(self, X, y, k):
        n, p = X.shape; W = np.zeros((p, k)); b = np.zeros(k); Y = np.eye(k)[y]; m1 = np.zeros_like(W); v1 = np.zeros_like(W); mb = np.zeros(k); vb = np.zeros(k)
        cw = np.bincount(y, minlength=k).astype(float); sw = (n / (k * np.maximum(cw, 1)))[y]
        for t in range(1, self.it + 1):
            P = softmax(X @ W + b); G = (P - Y) * sw[:, None] / n; gW = X.T @ G + self.lam * W; gb = G.sum(0)
            m1 = 0.9 * m1 + 0.1 * gW; v1 = 0.999 * v1 + 0.001 * gW ** 2; mb = 0.9 * mb + 0.1 * gb; vb = 0.999 * vb + 0.001 * gb ** 2
            W -= 0.05 * (m1 / (1 - 0.9 ** t)) / (np.sqrt(v1 / (1 - 0.999 ** t)) + 1e-8); b -= 0.05 * (mb / (1 - 0.9 ** t)) / (np.sqrt(vb / (1 - 0.999 ** t)) + 1e-8)
        self.W, self.b = W, b; return self
    def predict(self, X): return np.argmax(X @ self.W + self.b, 1)


class LDA:
    def fit(self, X, y, k, shrink=0.3):
        self.k = k; self.mu = np.array([X[y == c].mean(0) if np.any(y == c) else np.zeros(X.shape[1]) for c in range(k)])
        R = X - self.mu[y]; S = R.T @ R / len(X); self.Si = np.linalg.inv((1 - shrink) * S + shrink * np.eye(X.shape[1])); self.lp = np.log(np.maximum(np.bincount(y, minlength=k), 1) / len(y)); return self
    def predict(self, X):
        D = np.array([np.einsum("ij,jk,ik->i", X - m, self.Si, X - m) for m in self.mu]).T; return np.argmin(D - 2 * self.lp, 1)


class GNB:
    def fit(self, X, y, k):
        self.mu = np.array([X[y == c].mean(0) if np.any(y == c) else np.zeros(X.shape[1]) for c in range(k)])
        self.v = np.array([X[y == c].var(0) + 1e-2 if np.sum(y == c) > 1 else np.ones(X.shape[1]) for c in range(k)]); self.lp = np.log(np.maximum(np.bincount(y, minlength=k), 1) / len(y)); return self
    def predict(self, X):
        L = np.array([-0.5 * (((X - m) ** 2) / v + np.log(v)).sum(1) for m, v in zip(self.mu, self.v)]).T; return np.argmax(L + self.lp, 1)


class KNN:
    def __init__(self, k=5): self.kk = k
    def fit(self, X, y, k): self.X, self.y, self.k = X, y, k; return self
    def predict(self, X):
        D = ((X[:, None, :] - self.X[None]) ** 2).sum(2); idx = np.argsort(D, 1)[:, :self.kk]
        return np.array([np.bincount(self.y[i], minlength=self.k).argmax() for i in idx])


class Forest:
    def __init__(self, n=60, depth=6, leaf=2): self.n, self.depth, self.leaf = n, depth, leaf
    def _grow(self, X, Y, idx, d, rng):
        cnt = Y[idx].sum(0)
        if d >= self.depth or len(idx) < 2 * self.leaf or (cnt > 0).sum() == 1: return ("leaf", cnt / cnt.sum())
        best = (None, None, np.inf); p = X.shape[1]
        for f in rng.choice(p, max(1, int(np.sqrt(p))), replace=False):
            x = X[idx, f]; o = np.argsort(x, kind="mergesort"); xs = x[o]; Ys = Y[idx][o]
            cl = np.cumsum(Ys, 0)[:-1]; nl = np.arange(1, len(idx)); cr = cnt - cl; nr = len(idx) - nl
            ok = (xs[1:] > xs[:-1]) & (nl >= self.leaf) & (nr >= self.leaf)
            if not ok.any(): continue
            gl = 1 - ((cl / nl[:, None]) ** 2).sum(1); gr = 1 - ((cr / nr[:, None]) ** 2).sum(1); imp = np.where(ok, nl * gl + nr * gr, np.inf); j = int(np.argmin(imp))
            if imp[j] < best[2]: best = (f, (xs[j] + xs[j + 1]) / 2, imp[j])
        if best[0] is None: return ("leaf", cnt / cnt.sum())
        f, th, _ = best; L = idx[X[idx, f] <= th]; R = idx[X[idx, f] > th]
        return ("node", f, th, self._grow(X, Y, L, d + 1, rng), self._grow(X, Y, R, d + 1, rng))
    def fit(self, X, y, k):
        self.k = k; Y = np.eye(k)[y]; rng = np.random.default_rng(7); self.trees = []
        for _ in range(self.n):
            # class-balanced bootstrap
            idx = np.concatenate([rng.choice(np.where(y == c)[0], max(1, int(np.ceil(len(y) / k))), replace=True) for c in range(k) if np.any(y == c)])
            self.trees.append(self._grow(X, Y, idx, 0, rng))
        return self
    def _p(self, node, x):
        while node[0] == "node": node = node[3] if x[node[1]] <= node[2] else node[4]
        return node[1]
    def predict(self, X): return np.argmax(np.array([[self._p(t, x) for t in self.trees] for x in X]).mean(1), 1)


class MLP:
    def __init__(self, h=32, it=500, lam=1e-3, seed=0): self.h, self.it, self.lam, self.seed = h, it, lam, seed
    def fit(self, X, y, k):
        rng = np.random.default_rng(self.seed); n, p = X.shape; Y = np.eye(k)[y]
        cw = np.bincount(y, minlength=k).astype(float); sw = (n / (k * np.maximum(cw, 1)))[y]
        P = [rng.normal(0, np.sqrt(2 / p), (p, self.h)), np.zeros(self.h), rng.normal(0, np.sqrt(1 / self.h), (self.h, k)), np.zeros(k)]
        M = [np.zeros_like(q) for q in P]; V = [np.zeros_like(q) for q in P]
        for t in range(1, self.it + 1):
            H = np.maximum(X @ P[0] + P[1], 0); Pr = softmax(H @ P[2] + P[3]); G = (Pr - Y) * sw[:, None] / n
            g2 = H.T @ G + self.lam * P[2]; g3 = G.sum(0); GH = (G @ P[2].T) * (H > 0); g0 = X.T @ GH + self.lam * P[0]; g1 = GH.sum(0)
            for q, g, m, v in zip(P, (g0, g1, g2, g3), M, V):
                m *= 0.9; m += 0.1 * g; v *= 0.999; v += 0.001 * g ** 2; q -= 0.01 * (m / (1 - 0.9 ** t)) / (np.sqrt(v / (1 - 0.999 ** t)) + 1e-8)
        self.P = P; return self
    def predict(self, X): H = np.maximum(X @ self.P[0] + self.P[1], 0); return np.argmax(H @ self.P[2] + self.P[3], 1)


MODELS = {"logistic": lambda: Logistic(), "LDA": lambda: LDA(), "naive Bayes": lambda: GNB(), "kNN (5)": lambda: KNN(5), "forest": lambda: Forest(), "neural net": lambda: MLP()}


def bal_acc(y, p, k):
    r = [np.mean(p[y == c] == c) for c in range(k) if np.any(y == c)]; return float(np.mean(r))


def run_task(name, rows, X, y, classes, folds, rule=None, models=MODELS, feat_idx=None, report=True):
    """folds: list of (train_idx, test_idx). Returns {model: (pred over all test rows)}."""
    k = len(classes); out = {}
    cols = feat_idx if feat_idx is not None else np.arange(X.shape[1])
    for mname, mk in list(models.items()) + ([("rule", None)] if rule else []):
        pred = np.full(len(y), -1)
        for tr, te in folds:
            if mname == "rule":
                pred[te] = rule(tr, te); continue
            s = Std().fit(X[tr][:, cols]); m = mk().fit(s(X[tr][:, cols]), y[tr], k); pred[te] = m.predict(s(X[te][:, cols]))
        out[mname] = pred
    if report:
        tested = np.unique(np.concatenate([te for _, te in folds]))
        print(f"\n{name}: {len(tested)} windows scored; classes " + ", ".join(f"{c} {np.sum(y[tested] == i)}" for i, c in enumerate(classes)))
        for mname, pred in out.items():
            ba = bal_acc(y[tested], pred[tested], k); acc = np.mean(y[tested] == pred[tested])
            per = ", ".join(f"{c} {np.mean(pred[tested][y[tested] == i] == i):.2f}" for i, c in enumerate(classes) if np.any(y[tested] == i))
            print(f"  {mname:12s}: balanced accuracy {ba:.2f} (accuracy {acc:.2f}); per class {per}")
    return out


def group_folds(groups, y, nf=8, seed=1):
    g_un = sorted(set(groups)); rng = np.random.default_rng(seed)
    # stratify groups by their label
    lab = {g: Counter(y[[i for i, gg in enumerate(groups) if gg == g]]).most_common(1)[0][0] for g in g_un}
    fold_of = {}
    for c in sorted(set(lab.values())):
        gs = [g for g in g_un if lab[g] == c]; rng.shuffle(gs)
        for i, g in enumerate(gs): fold_of[g] = i % nf
    idx = np.arange(len(groups)); fo = np.array([fold_of[g] for g in groups])
    return [(idx[fo != f], idx[fo == f]) for f in range(nf) if np.any(fo == f)]


def session_folds(meta_rows):
    st = np.array([m["st"] for m in meta_rows]); idx = np.arange(len(st))
    return [(idx[st != s], idx[st == s]) for s in sorted(set(st))]


def auc(p, q):
    p, q = np.asarray(p), np.asarray(q); p = p[np.isfinite(p)]; q = q[np.isfinite(q)]
    if not len(p) or not len(q): return np.nan
    r = np.argsort(np.argsort(np.concatenate([p, q]))) + 1; return float((r[:len(p)].sum() - len(p) * (len(p) + 1) / 2) / (len(p) * len(q)))


def sel(L, **kw):
    ii = [i for i, m in enumerate(META) if m["L"] == L and all((m.get(k) in v) if isinstance(v, (tuple, list, set)) else m.get(k) == v for k, v in kw.items())]
    return np.array(ii, int)


fi = {n: i for i, n in enumerate(NAMES)}
# ---------------- relations ----------------
print("RELATIONS")
I20 = sel(20); M20 = [META[i] for i in I20]; X20 = X_all[I20]; act = np.array([m["act"] for m in M20]); st = np.array([m["st"] for m in M20])
contr = [("person vs nobody home", act != "empty", act == "empty", None), ("sitting vs nobody home (21 Dec)", (act == "sitting"), (act == "empty") & (st == "2026-12-21_223210"), None),
         ("lying vs nobody home (21 Dec)", act == "lying", (act == "empty") & (st == "2026-12-21_223210"), None), ("standing vs sitting", act == "standing", act == "sitting", None),
         ("walking vs standing", act == "walking", act == "standing", None)]
print("  per-feature AUC (20 s windows; 0.5 = no information; the three most informative features per contrast, and the best of each family):")
for name, pa, pb, _ in contr:
    au = np.array([auc(X20[pa, j], X20[pb, j]) for j in range(len(NAMES))]); dev = np.abs(au - 0.5); top = np.argsort(-np.nan_to_num(dev))[:3]
    print(f"    {name:32s}: " + ", ".join(f"{NAMES[j]} {au[j]:.2f}" for j in top))
Xs = Std().fit(X20)(X20); C = np.corrcoef(Xs.T)
print("  strongly correlated feature pairs (|r| > 0.85): " + ", ".join(f"{NAMES[i]}~{NAMES[j]} {C[i, j]:+.2f}" for i in range(len(NAMES)) for j in range(i + 1, len(NAMES)) if abs(C[i, j]) > 0.85))
for a_, b_ in (("fast_o", "fast_w"), ("slow_o", "slow_y"), ("proj_w", "proj_y"), ("rssi_o", "rssi_w"), ("lwhite_y", "upper_y"), ("lvar_w", "rssi_w")):
    print(f"    r({a_}, {b_}) = {C[fi[a_], fi[b_]]:+.2f}", end=";")
print()

# ---------------- T1 presence, sessions held out ----------------
y1 = (act != "empty").astype(int)
def rule_presence(tr, te):
    e = tr[y1[tr] == 0]; tf = np.nanpercentile(X20[e, fi["max_fast"]], 99); ts = np.nanpercentile(X20[e, fi["max_slow"]], 99)
    return ((X20[te, fi["max_fast"]] > tf) | (X20[te, fi["max_slow"]] > ts)).astype(int)
out1 = run_task("T1 presence (person against nobody home), one session held out at a time, 20 s windows", M20, X20, y1, ("nobody home", "person"), session_folds(M20), rule=rule_presence)
print("  per activity, found (model trained without that session):")
for mname in ("rule", "logistic", "forest", "neural net"):
    p = out1[mname]; print(f"    {mname:12s}: " + ", ".join(f"{a} {np.mean(p[act == a] == (a != 'empty')):.2f}" for a in ("walking", "standing", "sitting", "lying", "empty")))

# ---------------- T2 activity, 21 Dec, steps held out ----------------
CL2 = ("walking", "standing", "sitting", "lying", "empty")
for L in (20, 50):
    I = sel(L, st="2026-12-21_223210"); M = [META[i] for i in I]; X = X_all[I]; y = np.array([CL2.index(m["act"]) for m in M]); groups = [f"{m['st']}#{m['sid']}" for m in M]
    folds = group_folds(groups, y, nf=8)
    def rule2(tr, te, X=X, y=y):
        e = tr[y[tr] == 4]; tf = np.nanpercentile(X[e, fi["max_fast"]], 99); ts = np.nanpercentile(X[e, fi["max_slow"]], 99); tp = np.nanpercentile(X[e, fi["max_proj"]], 99)
        stv = X[tr][y[tr] == 1, fi["max_slow"]]; siv = X[tr][y[tr] == 2, fi["max_slow"]]; cut = (np.median(stv) + np.median(siv)) / 2
        out = []
        for x in X[te]:
            if x[fi["max_fast"]] > 0.05: out.append(0)
            elif x[fi["max_slow"]] > cut: out.append(1)
            elif x[fi["max_slow"]] > ts or x[fi["max_proj"]] > tp: out.append(2)
            else: out.append(4)
        return np.array(out)
    o2 = run_task(f"T2 activity in five classes, 21 Dec, whole steps held out (8 folds), {L} s windows", M, X, y, CL2, folds, rule=rule2)
    if L == 20:
        best = max((m for m in o2 if m != "rule"), key=lambda m: bal_acc(y, o2[m], 5))
        print(f"  confusion of the best model ({best}), rows truth, columns walking / standing / sitting / lying / nobody home:")
        for i, c in enumerate(CL2): print(f"    {c:8s}: " + " / ".join(str(int(np.sum((y == i) & (o2[best] == j)))) for j in range(5)))
        X2, y2, f2, b2 = X, y, folds, best

# ---------------- T3 room of a walker, sessions held out ----------------
I = np.array([i for i in sel(20, act="walking") if META[i]["room"] in ROOMS]); M = [META[i] for i in I]; X = X_all[I]; y = np.array([ROOMS.index(m["room"]) for m in M])
def rule3(tr, te, X=X): return np.array([("Room C", "Room B", "Room A").index(None) if False else ROOMS.index(("Room C", "Room B", "Room A")[int(np.argmax([x[fi["fast_o"]], x[fi["fast_w"]], x[fi["fast_y"]]]))]) for x in X[te]])
run_task("T3 room of a walker, one session held out at a time, 20 s windows", M, X, y, ROOMS, session_folds(M), rule=rule3)

# ---------------- T4 room of a still person, 21 Dec ----------------
I = np.array([i for i in sel(20, st="2026-12-21_223210", act=("standing", "sitting", "lying")) if META[i]["room"] in ROOMS]); M = [META[i] for i in I]; X = X_all[I]; y = np.array([ROOMS.index(m["room"]) for m in M])
def rule4(tr, te, X=X): return np.array([ROOMS.index(("Room C", "Room B", "Room A")[int(np.argmax([x[fi["slow_o"]], x[fi["slow_w"]], x[fi["slow_y"]]]))]) for x in X[te]])
o4 = run_task("T4 room of a still person (standing, sitting, lying), 21 Dec, whole steps held out, 20 s windows", M, X, y, ROOMS, group_folds([f"{m['sid']}" for m in M], y, nf=8), rule=rule4)
acts4 = np.array([m["act"] for m in M])
for mname in ("rule", "logistic", "forest"):
    print(f"    {mname:12s} by activity: " + ", ".join(f"{a} {np.mean(o4[mname][acts4 == a] == y[acts4 == a]):.2f}" for a in ("standing", "sitting", "lying")))

# ---------------- T5 distance of the mark, 21 Dec ----------------
DIST = (0.5, 1.75, 3.7)
I = np.array([i for i in sel(20, st="2026-12-21_223210", act=("standing", "walking")) if META[i]["dist"] in DIST and META[i]["room"] in ROOMS]); M = [META[i] for i in I]; X = X_all[I]
y = np.array([DIST.index(m["dist"]) for m in M])
run_task("T5 distance of the floor mark (0.5 / 1.75 / 3.7 m), standing and circles, 21 Dec, whole steps held out, 20 s windows", M, X, y, ("0.5 m", "1.75 m", "3.7 m"), group_folds([str(m["sid"]) for m in M], y, nf=6))

# ---------------- T6 Hallway against room walks ----------------
I = np.array([i for i in sel(20, act="walking") if META[i]["room"] in ROOMS + ("Hallway",) and not META[i]["mark"]]); M = [META[i] for i in I]; X = X_all[I]; y = np.array([int(m["room"] == "Hallway") for m in M])
run_task("T6 walking in the Hallway against walking in a room, one session held out, 20 s windows", M, X, y, ("a room", "Hallway"), session_folds(M))

# ---------------- which board carries what (T2, 20 s, logistic and forest) ----------------
print("\nWHICH BOARD CARRIES WHAT: T2 (activity) and T1 (presence) with one board's features only (balanced accuracy)")
for lk, suf in (("orange", "_o"), ("white", "_w"), ("yellow", "_y")):
    cols = np.array([i for i, n in enumerate(NAMES) if n.endswith(suf)])
    r2 = run_task("", None, X2, y2, CL2, f2, models={"logistic": MODELS["logistic"], "forest": MODELS["forest"]}, feat_idx=cols, report=False)
    r1 = run_task("", None, X20, y1, ("n", "p"), session_folds(M20), models={"logistic": MODELS["logistic"], "forest": MODELS["forest"]}, feat_idx=cols, report=False)
    print(f"  {lk:6s} only: activity logistic {bal_acc(y2, r2['logistic'], 5):.2f}, forest {bal_acc(y2, r2['forest'], 5):.2f}; presence logistic {bal_acc(y1, r1['logistic'], 2):.2f}, forest {bal_acc(y1, r1['forest'], 2):.2f}")

# ---------------- permutation importance, T2 best family ----------------
print("\nPERMUTATION IMPORTANCE (T2, 20 s, logistic regression; drop in balanced accuracy when one feature is shuffled in the held-out fold)")
drops = np.zeros(len(NAMES))
for tr, te in f2:
    s = Std().fit(X2[tr]); m = Logistic().fit(s(X2[tr]), y2[tr], 5); base = bal_acc(y2[te], m.predict(s(X2[te])), 5)
    for j in range(len(NAMES)):
        Xp = X2[te].copy(); Xp[:, j] = RNG.permutation(Xp[:, j]); drops[j] += base - bal_acc(y2[te], m.predict(s(Xp)), 5)
drops /= len(f2); top = np.argsort(-drops)[:10]
print("  " + ", ".join(f"{NAMES[j]} {drops[j]:+.3f}" for j in top))

# ---------------- learning curve, T2 ----------------
print("\nLEARNING CURVE (T2, 20 s, logistic and forest): share of the training steps used -> balanced accuracy on the held-out folds")
for frac in (0.25, 0.5, 0.75, 1.0):
    res = {"logistic": [], "forest": []}
    for rep in range(3):
        pred = {k: np.full(len(y2), -1) for k in res}
        for tr, te in f2:
            g = np.array([META[sel(20, st='2026-12-21_223210')[i]]["sid"] for i in tr]); ug = np.unique(g); keep = RNG.choice(ug, max(2, int(round(frac * len(ug)))), replace=False)
            trs = tr[np.isin(g, keep)]
            if len(np.unique(y2[trs])) < 2: continue
            s = Std().fit(X2[trs])
            for k in res: pred[k][te] = MODELS[k]().fit(s(X2[trs]), y2[trs], 5).predict(s(X2[te]))
        for k in res: res[k].append(bal_acc(y2, pred[k], 5))
    print(f"  {int(frac * 100):3d} %: logistic {np.mean(res['logistic']):.2f}, forest {np.mean(res['forest']):.2f}")
