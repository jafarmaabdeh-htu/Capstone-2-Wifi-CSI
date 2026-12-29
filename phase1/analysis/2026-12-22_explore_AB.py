"""Exploration A/B (2026-12-22): model comparison and ablations on the cached per-window features. EXPLORATORY,
read-only, numpy only.

Ground rules: docs/results/2026-12-21_studies_preregistration.md, Amendment 2. One primary result per task, fixed
before running; everything else is exploratory, tuned only inside nested folds (inner splits of the training steps)
and reported with the number of variants tried. A step is (session, segment id); replaced steps are left out; whole
steps are always held out; windows (5 s means every 0.5 s, so neighbours overlap) are subsampled to every 5th per step.

Tasks
  1  Room for a walker (Room A / B / C / Hallway): unmarked walking teach steps of 2026-12-21 22:32 and 2026-12-20
     02:07, and the room blind tests of 2026-12-20 22:23. Primary: shrunk LDA on P (the page's room-model input: slow
     variation per link vs the baseline, D-034), leave one walk out and leave one session out.
  2  Walking vs still (2026-12-21, unmarked teach steps). Primary: the motion-share rule (moving >= 0.5 -> walking).
  3  Standing vs sitting / lying (2026-12-21, unmarked still steps). Primary: shrunk LDA on slow variation
     (features 19, 40, 61), leave one step out.
  4  Nearest board for a standing person (2026-12-21, marked standing steps; A -> TX3, B -> TX2, C -> TX1, E -> RX).
     Primary: shrunk LDA on slow variation (3), leave one step out.
  5  Distance bin for the small circles (2026-12-21, the 9 marked walking steps; < 1 m, <= 2.5 m, else far): leave one
     step out and leave one room out; no primary classifier (the pre-registered physical rule failed); n = 9.

Models (numpy only): the page's shrunk LDA (session.py), nearest centroid, multinomial logistic regression (L2,
Newton), k-NN, random Fourier features + ridge (an RBF model), random forest, gradient boosting (softmax, depth-3
trees), a one-hidden-layer MLP (Adam). Feature sets: P (3, task 1 only; within one session it equals slow 3 plus a
constant), page 63, door-independent 33 (per link 0-8, 19, 20), slow 3 (19, 40, 61), static 30 (per link 9-18).
A 1D-CNN on raw windows needs a deep-learning library (none installed) and is not run.
Also: an inner-CV selection over all model x feature-set pairs per outer fold (the honest score of "let the data
pick"); for the best exploratory pair against the primary, the exact McNemar test on steps right and a paired sign-flip
test on per-step window accuracy (steps are the independent units); step-level confusion; task 1 by session; task 3's
motion share alone (threshold fit inside the folds, one extra variant); task 5's room diagnostic (why leave one step
out falls below chance); ablations (links, feature families alone / left out) and permutation importance for tasks 1, 3,
4; label-permutation tests of the primaries; how the links' motion moves together during walking; and each room's
signature in the room model's input P against nobody home and a still person.

    caffeinate -i ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_explore_AB.py FEATURES.npz \
        [--workers 5] [--perms 1000] [--tasks 1,2,3,4,5] [--json OUT.json]

FEATURES.npz comes from 2026-12-22_feature_cache.py. Figures: docs/results/img/2026-12-21_AB_*.svg (+ .png).
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import argparse  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import re  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
import zlib  # noqa: E402
from collections import Counter  # noqa: E402
from multiprocessing import get_context  # noqa: E402
from pathlib import Path  # noqa: E402

sys.dont_write_bytecode = True          # read-only: no __pycache__ next to session.py
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "phase1/session"))
sys.path.insert(0, str(Path(__file__).parent))
import session as S  # noqa: E402
import svgplot  # noqa: E402

IMG = ROOT / "docs/results/img"
TONIGHT, NIGHT1, BLIND = "2026-12-21_223210", "2026-12-20_020702", "2026-12-20_222340"
SUB = 5                                     # every 5th window of a step
NB = 32                                     # histogram bins of the tree models
ROOMS4 = ["Room A", "Room B", "Room C", "Hallway"]
LINKS = ["TX1", "TX2", "TX3"]               # orange (Room C's door), white (Room B's), yellow (Room A's)
BOARD_OF_MARK = {"A": "TX3", "B": "TX2", "C": "TX1", "E": "RX"}
FAM = {"motion": [0], "band CV": list(range(1, 9)), "static": list(range(9, 19)), "slow": [19], "motion vs still": [20]}
NAMES21 = (["motion"] + [f"CV band {i}" for i in range(1, 9)] + [f"shape band {i}" for i in range(1, 9)]
           + ["shape RMS", "RSSI", "slow", "motion vs still"])


def per_link(idx, links=(0, 1, 2)):
    return [21 * L + i for L in links for i in idx]


FSETS = {"P (3)": [63, 64, 65], "page 63": list(range(63)), "door-indep 33": per_link([*range(9), 19, 20]),
         "slow 3": per_link([19]), "static 30": per_link(range(9, 19))}
FS_COL = {"P (3)": svgplot.PALETTE["walking"], "page 63": svgplot.PALETTE["Hallway"], "door-indep 33": svgplot.PALETTE["still"],
          "slow 3": svgplot.PALETTE["Room C"], "static 30": svgplot.PALETTE["RX"]}


def link_of(c):
    return c - 63 if c >= 63 else c // 21


def fam_of(c):
    return "slow" if c >= 63 else next(f for f, ii in FAM.items() if c % 21 in ii)


def col_name(c):
    return f"P {LINKS[c - 63]}" if c >= 63 else f"{LINKS[c // 21]} {NAMES21[c % 21]}"


def seed(*parts):
    return zlib.crc32("|".join(map(str, parts)).encode())


# ------------------------------------------------------------------------------------------------ tasks
def lab_room(m):
    if m["session"] in (TONIGHT, NIGHT1) and m["kind"] == "teach" and m["activity"] == "walking" and not m["mark"] and m["place"] in ROOMS4:
        return m["place"]
    if m["session"] == BLIND and m["kind"] == "test" and m["truth"] in ROOMS4:
        return m["truth"]
    return None


def lab_walk(m):
    if m["session"] == TONIGHT and m["kind"] == "teach" and not m["mark"] and m["activity"] in ("walking", "sitting", "standing", "lying"):
        return "walking" if m["activity"] == "walking" else "still"
    return None


def lab_stand(m):
    if m["session"] == TONIGHT and m["kind"] == "teach" and not m["mark"] and m["activity"] in ("sitting", "standing", "lying"):
        return "standing" if m["activity"] == "standing" else "sitting/lying"
    return None


def lab_board(m):
    if m["session"] == TONIGHT and m["kind"] == "teach" and m["mark"] and m["activity"] == "standing":
        return BOARD_OF_MARK[m["mark"][0]]
    return None


def lab_dist(m):
    if m["session"] == TONIGHT and m["kind"] == "teach" and m["mark"] and m["activity"] == "walking":
        return "very close" if m["dist"] < 1 else "close" if m["dist"] <= 2.5 else "far"
    return None


FS4 = ["page 63", "door-indep 33", "slow 3", "static 30"]
TASKS = {
    "1": dict(title="Room for a walker", label=lab_room, classes=ROOMS4, short=["A", "B", "C", "H"], unit="walks",
              schemes=["leave one walk out", "leave one session out"], fsets=["P (3)"] + FS4, primary=("LDA", "P (3)")),
    "2": dict(title="Walking vs still", label=lab_walk, classes=["walking", "still"], short=["walk", "still"], unit="steps",
              schemes=["leave one step out"], fsets=FS4, primary=None),
    "3": dict(title="Standing vs sitting/lying", label=lab_stand, classes=["standing", "sitting/lying"], short=["stand", "sit/lie"],
              unit="steps", schemes=["leave one step out"], fsets=FS4, primary=("LDA", "slow 3")),
    "4": dict(title="Nearest board, standing", label=lab_board, classes=["TX1", "TX2", "TX3", "RX"], short=["TX1", "TX2", "TX3", "RX"],
              unit="steps", schemes=["leave one step out"], fsets=FS4, primary=("LDA", "slow 3")),
    "5": dict(title="Distance bin, small circles", label=lab_dist, classes=["very close", "close", "far"], short=["<1", "1-2.5", ">2.5"],
              unit="steps", schemes=["leave one step out", "leave one room out"], fsets=FS4, primary=None),
}


def build_tasks(path, names):
    d = np.load(path, allow_pickle=False)
    XA = np.hstack([d["X"], d["P"]])                    # 63 page features + the 3 room-model inputs (cols 63-65)
    meta = json.loads(str(d["meta"]))
    by = {}
    for i, m in enumerate(meta):
        by.setdefault((m["session"], m["id"]), []).append(i)
    out = {}
    for name in names:
        spec = TASKS[name]
        steps = []
        for key, idx in by.items():
            m = meta[idx[0]]
            lab = None if m["replaced"] else spec["label"](m)
            if lab is not None:
                steps.append(dict(key=key, label=spec["classes"].index(lab), session=m["session"], place=m["place"],
                                  mark=m["mark"], dist=m["dist"], moving=m["moving"], all=np.array(idx)))
        rows, wstep = [], []
        for s, st in enumerate(steps):
            sub = st["all"][::SUB]
            st["rows"] = np.arange(len(rows), len(rows) + len(sub))
            rows += list(sub); wstep += [s] * len(sub)
        rows = np.array(rows)
        ns = len(steps)
        T = dict(name=name, spec=spec, classes=spec["classes"], K=len(spec["classes"]), steps=steps, XA=XA, X=XA[rows],
                 y=np.array([steps[s]["label"] for s in wstep]), wstep=np.array(wstep), ystep=np.array([st["label"] for st in steps]),
                 folds={})
        for sch in spec["schemes"]:
            groups = (list(range(ns)) if sch in ("leave one walk out", "leave one step out") else
                      [st["session"] for st in steps] if sch == "leave one session out" else [st["place"] for st in steps])
            T["folds"][sch] = [([s for s in range(ns) if groups[s] != v], [s for s in range(ns) if groups[s] == v])
                               for v in dict.fromkeys(groups)]
        out[name] = T
    return out


def inner_step_folds(T, scheme, fi, tr_steps):
    """Inner splits of the training steps: by session for leave one session out; leave one step out when there are
    10 or fewer training steps; else 4 folds stratified by the step's label (seeded)."""
    st = T["steps"]
    if scheme == "leave one session out":
        ss = list(dict.fromkeys(st[s]["session"] for s in tr_steps))
        return [([s for s in tr_steps if st[s]["session"] != v], [s for s in tr_steps if st[s]["session"] == v]) for v in ss]
    if len(tr_steps) <= 10:
        return [([s for s in tr_steps if s != v], [v]) for v in tr_steps]
    rng = np.random.default_rng(seed(T["name"], scheme, fi, "inner-split"))
    folds, off = [[] for _ in range(4)], 0
    for c in range(T["K"]):
        ss = [s for s in tr_steps if st[s]["label"] == c]
        for j, i in enumerate(rng.permutation(len(ss))):
            folds[(off + j) % 4].append(ss[i])
        off += len(ss)
    return [([s for s in tr_steps if s not in f], f) for f in folds if f]


def rows_of(T, steps):
    return np.concatenate([T["steps"][s]["rows"] for s in steps])


# ------------------------------------------------------------------------------------------------ models (numpy)
def softmax(A):
    A = A - A.max(1, keepdims=True)
    E = np.exp(A)
    return E / E.sum(1, keepdims=True)


class Std:
    def __init__(self, X):
        self.mu, sd = X.mean(0), X.std(0)
        self.sd = np.where(sd < 1e-9, 1.0, sd)

    def __call__(self, X):
        return (X - self.mu) / self.sd


class Model:
    grid = [{}]

    def grid_probas(self, Xtr, ytr, Xva, K, rng):
        return [self.predict(self.fit(Xtr, ytr, K, hp, rng), Xva) for hp in self.grid]

    def fit_predict(self, Xtr, ytr, Xtes, K, hp, rng):
        st = self.fit(Xtr, ytr, K, hp, rng)
        P = self.predict(st, np.vstack(Xtes))
        return np.split(P, np.cumsum([len(X) for X in Xtes])[:-1])


class PageLDA(Model):
    """The page's shrunk LDA (session.py LDA, shrink 0.5). Posterior = LDA.proba's, without its per-row distance loop."""

    def fit(self, Xtr, ytr, K, hp, rng):
        m = S.LDA().fit(Xtr, [f"{c:02d}" for c in ytr])
        return m, [int(c) for c in m.classes], K

    def predict(self, st, X):
        m, cls, K = st
        A = ((X - m.mu_x) / m.sd_x) @ m.P @ m.means.T - 0.5 * np.einsum("ij,jk,ik->i", m.means, m.P, m.means)
        out = np.zeros((len(X), K)); out[:, cls] = softmax(A)
        return out


class NearestCentroid(Model):
    def fit(self, Xtr, ytr, K, hp, rng):
        sc = Std(Xtr); Z = sc(Xtr); cls = np.unique(ytr)
        return sc, cls, np.stack([Z[ytr == c].mean(0) for c in cls]), K

    def predict(self, st, X):
        sc, cls, C, K = st
        Z = sc(X)
        d2 = (Z ** 2).sum(1)[:, None] - 2 * Z @ C.T + (C ** 2).sum(1)[None, :]
        out = np.zeros((len(X), K)); out[:, cls] = softmax(-0.5 * d2)
        return out


def _addb(Z):
    return np.hstack([Z, np.ones((len(Z), 1))])


class LogReg(Model):
    """Multinomial logistic regression, mean cross-entropy + lam/2 |W|^2 (bias free), damped Newton."""
    grid = [{"lam": v} for v in (1.0, 0.1, 0.01, 0.001)]          # strong to weak (warm starts)

    @staticmethod
    def _newton(Z, y, K, lam, W=None, iters=60):
        n = len(Z); Xa = _addb(Z); D = Xa.shape[1]
        Y = np.eye(K)[y]
        reg = np.ones(D); reg[-1] = 0.0
        W = np.zeros((D, K)) if W is None else W.copy()

        def loss(W):
            A = Xa @ W; mx = A.max(1, keepdims=True)
            lse = (mx[:, 0] + np.log(np.exp(A - mx).sum(1)))
            return float((lse - (A * Y).sum(1)).mean() + 0.5 * lam * (reg[:, None] * W * W).sum())
        f = loss(W)
        for _ in range(iters):
            P = softmax(Xa @ W)
            G = Xa.T @ (P - Y) / n + lam * reg[:, None] * W
            H = np.empty((K * D, K * D))
            for k in range(K):
                for l in range(k, K):
                    B = (Xa * (P[:, k] * ((k == l) - P[:, l]) / n)[:, None]).T @ Xa
                    H[k * D:(k + 1) * D, l * D:(l + 1) * D] = B
                    if l != k:
                        H[l * D:(l + 1) * D, k * D:(k + 1) * D] = B.T
            H[np.diag_indices_from(H)] += np.tile(lam * reg, K) + 1e-6
            g = G.T.ravel()
            step = np.linalg.solve(H, g).reshape(K, D).T
            dec = float(g @ step.T.ravel()); t = 1.0
            while True:
                Wn = W - t * step; fn = loss(Wn)
                if fn <= f - 1e-4 * t * dec or t < 1e-6:
                    break
                t *= 0.5
            W, f_old, f = Wn, f, fn
            if f_old - f < 1e-9:
                break
        return W

    def fit(self, Xtr, ytr, K, hp, rng):
        sc = Std(Xtr)
        return sc, self._newton(sc(Xtr), ytr, K, hp["lam"])

    def predict(self, st, X):
        sc, W = st
        return softmax(_addb(sc(X)) @ W)

    def grid_probas(self, Xtr, ytr, Xva, K, rng):
        sc = Std(Xtr); Z, Zv = sc(Xtr), sc(Xva); W, out = None, []
        for hp in self.grid:
            W = self._newton(Z, ytr, K, hp["lam"], W)
            out.append(softmax(_addb(Zv) @ W))
        return out


class KNN(Model):
    grid = [{"k": 3}, {"k": 7}, {"k": 15}]

    @staticmethod
    def _nbrs(Ztr, Z, kmax):
        kmax = min(kmax, len(Ztr))
        D2 = (Z ** 2).sum(1)[:, None] - 2 * Z @ Ztr.T + (Ztr ** 2).sum(1)[None, :]
        idx = np.argpartition(D2, kmax - 1, axis=1)[:, :kmax]
        return np.take_along_axis(idx, np.argsort(np.take_along_axis(D2, idx, 1), 1), 1)

    @staticmethod
    def _vote(ytr, nb, k, K):
        lab = ytr[nb[:, :k]]
        P = np.stack([(lab == c).mean(1) for c in range(K)], 1)
        return P + 1e-3 * np.eye(K)[lab[:, 0]]                    # a tie goes to the nearest neighbour's class

    def fit(self, Xtr, ytr, K, hp, rng):
        sc = Std(Xtr)
        return sc, sc(Xtr), ytr, hp["k"], K

    def predict(self, st, X):
        sc, Ztr, ytr, k, K = st
        return self._vote(ytr, self._nbrs(Ztr, sc(X), k), k, K)

    def grid_probas(self, Xtr, ytr, Xva, K, rng):
        sc = Std(Xtr); nb = self._nbrs(sc(Xtr), sc(Xva), max(h["k"] for h in self.grid))
        return [self._vote(ytr, nb, hp["k"], K) for hp in self.grid]


class RFFRidge(Model):
    """RBF kernel exp(-gamma |x - y|^2) on standardised features via 400 random Fourier features; ridge on one-hot
    targets (lambda relative to the mean eigenvalue of the feature Gram matrix); gamma = g / n_features."""
    D = 400
    grid = [{"g": g, "lam": l} for g in (0.25, 1.0, 4.0) for l in (0.01, 0.1, 1.0)]

    def _solve(self, Z, ytr, K, g, lams, rng):
        F = Z.shape[1]
        W = rng.standard_normal((F, self.D)) * math.sqrt(2.0 * g / F); b = rng.uniform(0, 2 * np.pi, self.D)
        Phi = math.sqrt(2.0 / self.D) * np.cos(Z @ W + b); mu = Phi.mean(0); Pc = Phi - mu
        Y = np.eye(K)[ytr]; ym = Y.mean(0)
        ev, V = np.linalg.eigh(Pc.T @ Pc); B = V.T @ (Pc.T @ (Y - ym)); scale = max(float(ev.mean()), 1e-12)
        return [(W, b, mu, ym, V @ (B / (ev + l * scale)[:, None])) for l in lams]

    def _score(self, Z, sol):
        W, b, mu, ym, beta = sol
        return softmax(5.0 * ((math.sqrt(2.0 / self.D) * np.cos(Z @ W + b) - mu) @ beta + ym))

    def fit(self, Xtr, ytr, K, hp, rng):
        sc = Std(Xtr)
        return sc, self._solve(sc(Xtr), ytr, K, hp["g"], [hp["lam"]], rng)[0]

    def predict(self, st, X):
        return self._score(st[0](X), st[1])

    def grid_probas(self, Xtr, ytr, Xva, K, rng):
        sc = Std(Xtr); Z, Zv = sc(Xtr), sc(Xva); out = {}
        lams = sorted({h["lam"] for h in self.grid})
        for g in sorted({h["g"] for h in self.grid}):
            for l, sol in zip(lams, self._solve(Z, ytr, K, g, lams, rng)):
                out[(g, l)] = self._score(Zv, sol)
        return [out[(h["g"], h["lam"])] for h in self.grid]


# ---- histogram trees (features binned at the training quantiles), grown level by level
def bin_edges(X, nb=NB):
    return np.quantile(X, np.linspace(0, 1, nb + 1)[1:-1], axis=0).T.copy()


def apply_bins(X, E):
    Xb = np.empty(X.shape, np.int64)
    for f in range(X.shape[1]):
        Xb[:, f] = np.searchsorted(E[f], X[:, f], side="right")
    return Xb


def _split_nodes(frontier, split, b, nb, feat, thr, kids, nn):
    bf, bt = np.divmod(b[split], nb - 1)
    sn = frontier[split]; ns = len(sn)
    feat[sn] = bf; thr[sn] = bt
    kids[sn, 0] = nn + 2 * np.arange(ns); kids[sn, 1] = kids[sn, 0] + 1
    return sn, nn + 2 * ns


def grow_cls(Xb, y, w, K, max_depth, min_leaf, mtry, rng, nb=NB):
    """Gini classification tree on bootstrap weights w; mtry random features per node."""
    F = Xb.shape[1]
    cap = 2 ** (max_depth + 1) + 1
    feat = np.full(cap, -1, np.int64); thr = np.zeros(cap, np.int64); kids = np.zeros((cap, 2), np.int64); val = np.zeros((cap, K))
    ii = np.nonzero(w > 0)[0]
    Xi, yi, wi = Xb[ii], y[ii], w[ii]
    base = np.arange(F)[None, :] * nb + Xi
    node = np.zeros(len(ii), np.int64); frontier = np.array([0]); nn = 1
    for depth in range(max_depth + 1):
        nf = len(frontier)
        pos = np.full(nn, -1, np.int64); pos[frontier] = np.arange(nf)
        fp = pos[node]; act = np.nonzero(fp >= 0)[0]
        fa, ya, wa = fp[act], yi[act], wi[act]
        tot = np.bincount(fa * K + ya, weights=wa, minlength=nf * K).reshape(nf, K)
        N = tot.sum(1)
        val[frontier] = tot / np.maximum(N, 1e-12)[:, None]
        if depth == max_depth:
            break
        key = ((fa[:, None] * (F * nb) + base[act]) * K + ya[:, None]).ravel()
        H = np.bincount(key, weights=np.repeat(wa, F), minlength=nf * F * nb * K).reshape(nf, F, nb, K)
        L = np.cumsum(H, axis=2)[:, :, :-1, :]
        nL = L.sum(-1); nR = N[:, None, None] - nL; R = tot[:, None, None, :] - L
        imp = nL - (L * L).sum(-1) / np.maximum(nL, 1e-12) + nR - (R * R).sum(-1) / np.maximum(nR, 1e-12)
        sel = np.zeros((nf, F), bool)
        np.put_along_axis(sel, np.argsort(rng.random((nf, F)), 1)[:, :mtry], True, 1)
        imp = np.where((nL >= min_leaf) & (nR >= min_leaf) & sel[:, :, None], imp, np.inf).reshape(nf, -1)
        b = imp.argmin(1); best = imp[np.arange(nf), b]
        split = np.isfinite(best) & ((N - (tot * tot).sum(1) / np.maximum(N, 1e-12)) - best > 1e-9)
        if not split.any():
            break
        sn, nn = _split_nodes(frontier, split, b, nb, feat, thr, kids, nn)
        mv = act[split[fa]]; nd = node[mv]
        node[mv] = np.where(Xi[mv, feat[nd]] <= thr[nd], kids[nd, 0], kids[nd, 1])
        frontier = kids[sn].ravel()
    return feat[:nn], thr[:nn], kids[:nn], val[:nn]


def grow_reg(Xb, base, g, h, depth, lam, mcw, nb=NB):
    """Second-order regression tree (XGBoost-style gain) on gradients g and hessians h."""
    F = Xb.shape[1]
    cap = 2 ** (depth + 1) + 1
    feat = np.full(cap, -1, np.int64); thr = np.zeros(cap, np.int64); kids = np.zeros((cap, 2), np.int64); leaf = np.zeros(cap)
    node = np.zeros(len(Xb), np.int64); frontier = np.array([0]); nn = 1
    for d in range(depth + 1):
        nf = len(frontier)
        pos = np.full(nn, -1, np.int64); pos[frontier] = np.arange(nf)
        fp = pos[node]; act = np.nonzero(fp >= 0)[0]; fa = fp[act]; ga, ha = g[act], h[act]
        G = np.bincount(fa, weights=ga, minlength=nf); Hs = np.bincount(fa, weights=ha, minlength=nf)
        leaf[frontier] = -G / (Hs + lam)
        if d == depth:
            break
        key = (fa[:, None] * (F * nb) + base[act]).ravel()
        GL = np.bincount(key, weights=np.repeat(ga, F), minlength=nf * F * nb).reshape(nf, F, nb).cumsum(2)[:, :, :-1]
        HL = np.bincount(key, weights=np.repeat(ha, F), minlength=nf * F * nb).reshape(nf, F, nb).cumsum(2)[:, :, :-1]
        GR = G[:, None, None] - GL; HR = Hs[:, None, None] - HL
        gain = GL * GL / (HL + lam) + GR * GR / (HR + lam) - (G * G / (Hs + lam))[:, None, None]
        gain = np.where((HL >= mcw) & (HR >= mcw), gain, -np.inf).reshape(nf, -1)
        b = gain.argmax(1); best = gain[np.arange(nf), b]
        split = best > 1e-12
        if not split.any():
            break
        sn, nn = _split_nodes(frontier, split, b, nb, feat, thr, kids, nn)
        mv = act[split[fa]]; nd = node[mv]
        node[mv] = np.where(Xb[mv, feat[nd]] <= thr[nd], kids[nd, 0], kids[nd, 1])
        frontier = kids[sn].ravel()
    return (feat[:nn], thr[:nn], kids[:nn], leaf[:nn]), node


def tree_apply(tree, Xb):
    feat, thr, kids = tree[0], tree[1], tree[2]
    node = np.zeros(len(Xb), np.int64); r = np.arange(len(Xb))
    while len(r):
        f = feat[node[r]]; keep = f >= 0
        r, f = r[keep], f[keep]
        if not len(r):
            break
        nd = node[r]
        node[r] = np.where(Xb[r, f] <= thr[nd], kids[nd, 0], kids[nd, 1])
    return node


class Forest(Model):
    n_trees, depth, min_leaf = 60, 8, 2

    def fit(self, Xtr, ytr, K, hp, rng):
        E = bin_edges(Xtr); Xb = apply_bins(Xtr, E); n, F = Xb.shape
        mtry = max(1, int(round(math.sqrt(F))))
        trees = [grow_cls(Xb, ytr, np.bincount(rng.integers(0, n, n), minlength=n).astype(float), K, self.depth, self.min_leaf, mtry, rng)
                 for _ in range(self.n_trees)]
        return E, trees, K

    def predict(self, st, X):
        E, trees, K = st
        Xb = apply_bins(X, E)
        return sum(t[3][tree_apply(t, Xb)] for t in trees) / len(trees)


class Boost(Model):
    """Multiclass softmax gradient boosting: K depth-3 trees per round, shrinkage 0.1, leaf L2 1, min child hessian 1."""
    grid = [{"rounds": 50}, {"rounds": 100}]
    lr, depth, lam, mcw = 0.1, 3, 1.0, 1.0

    def _fit(self, Xb, y, K, rounds):
        n, F = Xb.shape
        base = np.arange(F)[None, :] * NB + Xb
        init = np.log((np.bincount(y, minlength=K) + 1.0) / (n + K))
        Fm = np.tile(init, (n, 1)); Y = np.eye(K)[y]; trees = []
        for _ in range(rounds):
            P = softmax(Fm); rt = []
            for k in range(K):
                tree, node = grow_reg(Xb, base, P[:, k] - Y[:, k], np.maximum(P[:, k] * (1 - P[:, k]), 1e-6), self.depth, self.lam, self.mcw)
                Fm[:, k] += self.lr * tree[3][node]; rt.append(tree)
            trees.append(rt)
        return init, trees

    def _staged(self, model, Xb, stages):
        init, trees = model
        Fm = np.tile(init, (len(Xb), 1)); out = {}
        for r, rt in enumerate(trees, 1):
            for k, tree in enumerate(rt):
                Fm[:, k] += self.lr * tree[3][tree_apply(tree, Xb)]
            if r in stages:
                out[r] = softmax(Fm)
        return out

    def fit(self, Xtr, ytr, K, hp, rng):
        E = bin_edges(Xtr)
        return E, self._fit(apply_bins(Xtr, E), ytr, K, hp["rounds"]), hp["rounds"]

    def predict(self, st, X):
        E, model, r = st
        return self._staged(model, apply_bins(X, E), (r,))[r]

    def grid_probas(self, Xtr, ytr, Xva, K, rng):
        E = bin_edges(Xtr); R = [h["rounds"] for h in self.grid]
        st = self._staged(self._fit(apply_bins(Xtr, E), ytr, K, max(R)), apply_bins(Xva, E), set(R))
        return [st[r] for r in R]


class MLP(Model):
    """One hidden ReLU layer, softmax output, full-batch Adam (lr 0.01), L2 weight decay; epochs chosen inside folds."""
    grid = [{"h": h, "wd": wd, "ep": ep} for h in (32, 64) for wd in (1e-4, 1e-2) for ep in (100, 300, 600)]
    lr = 0.01

    def _train(self, Z, y, K, h, wd, eps, rng):
        n, F = Z.shape; Y = np.eye(K)[y]
        p = [rng.standard_normal((F, h)) * math.sqrt(2.0 / F), np.zeros(h), rng.standard_normal((h, K)) * math.sqrt(1.0 / h), np.zeros(K)]
        m = [np.zeros_like(a) for a in p]; v = [np.zeros_like(a) for a in p]; snaps = {}
        for ep in range(1, max(eps) + 1):
            A = Z @ p[0] + p[1]; Hh = np.maximum(A, 0.0); P = softmax(Hh @ p[2] + p[3])
            dS = (P - Y) / n; dA = (dS @ p[2].T) * (A > 0)
            gr = [Z.T @ dA + wd * p[0], dA.sum(0), Hh.T @ dS + wd * p[2], dS.sum(0)]
            c1, c2 = 1 - 0.9 ** ep, 1 - 0.999 ** ep
            for i in range(4):
                m[i] = 0.9 * m[i] + 0.1 * gr[i]; v[i] = 0.999 * v[i] + 0.001 * gr[i] * gr[i]
                p[i] -= self.lr * (m[i] / c1) / (np.sqrt(v[i] / c2) + 1e-8)
            if ep in eps:
                snaps[ep] = [a.copy() for a in p]
        return snaps

    @staticmethod
    def _forward(p, Z):
        return softmax(np.maximum(Z @ p[0] + p[1], 0.0) @ p[2] + p[3])

    def fit(self, Xtr, ytr, K, hp, rng):
        sc = Std(Xtr)
        return sc, self._train(sc(Xtr), ytr, K, hp["h"], hp["wd"], (hp["ep"],), rng)[hp["ep"]]

    def predict(self, st, X):
        return self._forward(st[1], st[0](X))

    def grid_probas(self, Xtr, ytr, Xva, K, rng):
        sc = Std(Xtr); Z, Zv = sc(Xtr), sc(Xva); out = {}
        eps = tuple(sorted({h["ep"] for h in self.grid}))
        for hh in sorted({h["h"] for h in self.grid}):
            for wd in sorted({h["wd"] for h in self.grid}):
                for ep, p in self._train(Z, ytr, K, hh, wd, eps, rng).items():
                    out[(hh, wd, ep)] = self._forward(p, Zv)
        return [out[(h["h"], h["wd"], h["ep"])] for h in self.grid]


MODELS = {"LDA": PageLDA(), "centroid": NearestCentroid(), "logistic": LogReg(), "k-NN": KNN(), "RFF-ridge": RFFRidge(),
          "forest": Forest(), "boosting": Boost(), "MLP": MLP()}
MODEL_LONG = {"LDA": "shrunk LDA (page)", "centroid": "nearest centroid", "logistic": "logistic L2", "k-NN": "k-NN",
              "RFF-ridge": "RBF (RFF ridge)", "forest": "random forest", "boosting": "grad. boosting", "MLP": "MLP"}


# ------------------------------------------------------------------------------------------------ cross-validation
def tune(M, X, y, inner, K, sp):
    """Pooled inner window accuracy of every grid point; returns (best index, its accuracy)."""
    acc = np.zeros(len(M.grid)); n = 0
    for j, (a, b) in enumerate(inner):
        for gi, p in enumerate(M.grid_probas(X[a], y[a], X[b], K, np.random.default_rng(seed(*sp, "inner", j)))):
            acc[gi] += (p.argmax(1) == y[b]).sum()
        n += len(b)
    acc /= max(n, 1)
    gi = int(np.argmax(acc))
    return gi, float(acc[gi])


def perm_source(T, scheme, fi, te, gname, r, pool):
    """Rows whose values replace the test rows' values of a permuted group: a permutation inside the test fold
    ('fold') or one permutation of all of the task's windows, shared by every fold ('all')."""
    if pool == "fold":
        return te[np.random.default_rng(seed(T["name"], scheme, fi, gname, r)).permutation(len(te))]
    return np.random.default_rng(seed(T["name"], scheme, gname, r)).permutation(len(T["y"]))[te]


def run_jobs(T, scheme, fi, jobs):
    tr_s, te_s = T["folds"][scheme][fi]
    tr, te = rows_of(T, tr_s), rows_of(T, te_s)
    inner = [(rows_of(T, a), rows_of(T, b)) for a, b in inner_step_folds(T, scheme, fi, tr_s)]
    y, K = T["y"], T["K"]
    out = {}
    for job in jobs:
        M = MODELS[job["model"]]; X = T["X"][:, job["cols"]]; sp = (T["name"], scheme, fi, job["key"])
        gi, sc = tune(M, X, y, inner, K, sp) if (job.get("inner", True) or len(M.grid) > 1) else (0, float("nan"))
        Xtes, keys = [X[te]], []
        for gname, gpos, R in job.get("perm", []):
            for r in range(R):
                src = perm_source(T, scheme, fi, te, gname, r, job["pool"])
                Xp = X[te].copy(); Xp[:, gpos] = X[src][:, gpos]
                Xtes.append(Xp); keys.append((gname, r))
        ps = M.fit_predict(X[tr], y[tr], Xtes, K, M.grid[gi], np.random.default_rng(seed(*sp, "outer")))
        out[job["key"]] = dict(proba=ps[0], hp=gi, inner=sc, perm=dict(zip(keys, ps[1:])))
    return te, out


_W = {}


def _init(path, names):
    _W["tasks"] = build_tasks(path, names)


def run_unit(u):
    name, scheme, fi, jobs = u
    t0 = time.time()
    te, out = run_jobs(_W["tasks"][name], scheme, fi, jobs)
    return name, scheme, fi, te, out, time.time() - t0


def run_parallel(path, names, units, workers, tag):
    t0, res = time.time(), []
    if workers <= 1:
        _init(path, names)
        it = map(run_unit, units)
    else:
        pool = get_context("spawn").Pool(workers, initializer=_init, initargs=(path, names))
        it = pool.imap_unordered(run_unit, units, chunksize=1)
    for i, r in enumerate(it, 1):
        res.append(r)
        if i % 10 == 0 or i == len(units):
            print(f"  [{tag}] {i}/{len(units)} units, {time.time() - t0:.0f} s", file=sys.stderr, flush=True)
    if workers > 1:
        pool.close(); pool.join()
    return res


def collect(T, results, scheme):
    """Per job key: out-of-fold probabilities over all of the task's windows, chosen grid points, inner scores."""
    n, K = len(T["y"]), T["K"]
    agg = {}
    for name, sch, fi, te, out, _ in results:
        if name != T["name"] or sch != scheme:
            continue
        for key, r in out.items():
            a = agg.setdefault(key, dict(proba=np.full((n, K), np.nan), hp={}, inner={}, perm={}))
            a["proba"][te] = r["proba"]; a["hp"][fi] = r["hp"]; a["inner"][fi] = r["inner"]
            for pk, p in r["perm"].items():
                a["perm"].setdefault(pk, np.full((n, K), np.nan))[te] = p
    for key, a in agg.items():
        assert not np.isnan(a["proba"]).any(), (T["name"], scheme, key)
    return agg


# ------------------------------------------------------------------------------------------------ scoring
def step_vote(proba, ws, ns, K):
    """Majority of the window answers per step; a tie goes to the larger mean probability."""
    votes = np.zeros((ns, K)); np.add.at(votes, (ws, proba.argmax(1)), 1.0)
    ps = np.zeros((ns, K)); np.add.at(ps, ws, proba)
    return (votes + 1e-3 * ps / np.maximum(np.bincount(ws, minlength=ns), 1)[:, None]).argmax(1)


def evaluate(T, proba):
    y, K, ws, ys = T["y"], T["K"], T["wstep"], T["ystep"]
    pred = proba.argmax(1)
    tp = np.array([((pred == k) & (y == k)).sum() for k in range(K)], float)
    rec = tp / np.maximum(np.bincount(y, minlength=K), 1); prec = tp / np.maximum(np.bincount(pred, minlength=K), 1)
    f1 = np.where(rec + prec > 0, 2 * rec * prec / np.maximum(rec + prec, 1e-12), 0.0)
    sp = step_vote(proba, ws, len(ys), K)
    sacc = np.bincount(ws, weights=(pred == y).astype(float), minlength=len(ys)) / np.bincount(ws, minlength=len(ys))
    return dict(acc=float((pred == y).mean()), macro=float(f1.mean()), rec=rec.tolist(), right=(sp == ys), steps=int((sp == ys).sum()),
                n=len(ys), spred=sp, sacc=sacc)


def signflip(a, b, n_perm=20000, rng_seed=0):
    """Paired sign-flip permutation test on per-step values (steps are the independent units): mean(a - b), two-sided p."""
    d = np.asarray(a, float) - np.asarray(b, float)
    obs = abs(d.mean())
    flips = np.random.default_rng(rng_seed).choice([-1.0, 1.0], size=(n_perm, len(d)))
    return float(d.mean()), float((1 + (np.abs((flips * d).mean(1)) >= obs - 1e-12).sum()) / (1 + n_perm))


def confusion_str(T, spred):
    """Step-level confusion: per true class, the counts of each answer."""
    sh = T["spec"]["short"]; ys = T["ystep"]
    return "; ".join(f"{sh[k]} -> " + " ".join(f"{sh[j]}:{int(((ys == k) & (spred == j)).sum())}" for j in range(T["K"])) for k in range(T["K"]))


def share_rule_cv(T, scheme):
    """The page's motion share of the step as the only input; threshold and side fit on the training steps of each
    fold (binary tasks). Returns (right per step, thresholds used)."""
    mv = np.array([st["moving"] for st in T["steps"]], float); ys = T["ystep"]; pred = np.zeros(len(ys), int); used = []
    for tr_s, te_s in T["folds"][scheme]:
        x, y = mv[tr_s], ys[tr_s]
        u = np.unique(x); cands = (u[:-1] + u[1:]) / 2 if len(u) > 1 else u
        best = max(((float(np.mean(np.where(x >= t, c, 1 - c) == y)), -abs(t - np.median(cands)), t, c) for t in cands for c in (0, 1)))
        _, _, t, c = best; used.append(t)
        pred[te_s] = np.where(mv[te_s] >= t, c, 1 - c)
    return pred == ys, used


def binom_sf(k, n, p):
    """P(X >= k), X ~ Binomial(n, p)."""
    return float(sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1)))


def mcnemar(a, b):
    """Exact two-sided McNemar on paired right/wrong per step; returns (p, only a right, only b right)."""
    n01, n10 = int((a & ~b).sum()), int((~a & b).sum()); m = n01 + n10
    if m == 0:
        return 1.0, n01, n10
    return min(1.0, 2 * sum(math.comb(m, i) for i in range(min(n01, n10) + 1)) / 2 ** m), n01, n10


def clopper_pearson(k, n, alpha=0.05):
    def cdf(x, p):
        return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(x + 1))

    def solve(f):
        lo, hi = 0.0, 1.0
        for _ in range(60):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if f(mid) else (lo, mid)
        return (lo + hi) / 2
    lower = 0.0 if k == 0 else solve(lambda p: 1 - cdf(k - 1, p) < alpha / 2)
    upper = 1.0 if k == n else solve(lambda p: cdf(k, p) > alpha / 2)
    return lower, upper


def hp_str(M, hps):
    if len(M.grid) == 1:
        return "-"
    c = Counter(hps.values()).most_common(1)[0]
    return ",".join(f"{k}={v:g}" for k, v in M.grid[c[0]].items()) + f" ({c[1]}/{len(hps)})"


def per_class_steps(T, right):
    ys = T["ystep"]
    return " ".join(f"{s} {int(right[ys == k].sum())}/{int((ys == k).sum())}" for k, s in enumerate(T["spec"]["short"]))


# ------------------------------------------------------------------------------------------------ figures
def save_fig(fig, name):
    """Write the SVG without numeric x tick labels (categories are drawn as text), then a PNG (svgplot.to_png)."""
    y0, y1 = fig.m["t"], fig.h - fig.m["b"]
    s = re.sub(r'<line x1="([\d.]+)" y1="%d" x2="\1" y2="%d" stroke="#eee"/><text x="\1" y="%d" text-anchor="middle" font-size="11">[^<]*</text>'
               % (y0, y1, y1 + 17), "", fig.svg())
    p = IMG / name
    p.write_text(s)
    svgplot.to_png(p)
    return p


def grouped_bars(name, title, ylabel, cats, groups, ylim, hline=None, points=None, marks=(), w=860, h=480, note=None, right=170, hlines=None):
    """groups: [(label, colour, values per category)]; points: [(label, colour, values per category, group index)].
    At most 860 wide: svgplot caps the displayed width there and wider figures do not convert to PNG cleanly."""
    fig = svgplot.Fig(w=w, h=h, title=title, xlabel="", ylabel=ylabel, xlim=(0, len(cats)), ylim=ylim)
    fig.m["r"] = right
    G = len(groups); bw = 0.8 / G
    xc = lambda ci, gi: ci + 0.1 + (gi + 0.5) * bw  # noqa: E731
    for gi, (lab, col, vals) in enumerate(groups):
        for ci, v in enumerate(vals):
            if v is not None and np.isfinite(v):
                fig.band(ci + 0.1 + gi * bw + 0.04 * bw, ci + 0.1 + (gi + 1) * bw - 0.04 * bw, 0.0, v, col, label=lab)
                if v == 0 and ylim[0] == 0:
                    fig.text(xc(ci, gi), 0.012 * (ylim[1] - ylim[0]), "0", size=8, color=col, anchor="middle")
    if hline is not None:
        fig.line([0, len(cats)], [hline[1], hline[1]], color="#333", width=1.5, dash="6,4", label=hline[0])
    for lab2, v2, col2 in hlines or []:
        fig.line([0, len(cats)], [v2, v2], color=col2, width=2, label=lab2)
    for plab, pcol, vals, gidx in points or []:
        xs = [xc(ci, gidx[ci] if isinstance(gidx, list) else gidx) for ci, v in enumerate(vals) if v is not None]
        fig.points(xs, [v for v in vals if v is not None], color=pcol, r=4.5, hollow=True)
        if plab:
            fig.legend.append((plab, pcol, "pt"))
    span = ylim[1] - ylim[0]; ph = fig.h - fig.m["t"] - fig.m["b"]
    for ci, c in enumerate(cats):
        for li, part in enumerate(c.split("\n")):
            fig.text(ci + 0.5, ylim[0] - (16 + 13 * li) / ph * span, part, size=11, anchor="middle")
    for ci, gi, v, s in marks:
        fig.text(xc(ci, gi), v + 0.02 * span, s, size=10, anchor="middle")
    if note:
        fig.text(0.05, ylim[1] - 0.05 * span, note, size=10, color="#555")
    return save_fig(fig, name)


# ------------------------------------------------------------------------------------------------ extra analyses
def lda_cv_steps(T, scheme, cols, ystep, mode="sub"):
    """Primary LDA cross-validated with given step labels: (steps right, window accuracy). mode 'all' = every window."""
    K = T["K"]; lda = MODELS["LDA"]
    if mode == "sub":
        X, ws = T["X"][:, cols], T["wstep"]
        rows = [T["steps"][s]["rows"] for s in range(len(T["steps"]))]
    else:
        alls = [st["all"] for st in T["steps"]]
        X = T["XA"][np.concatenate(alls)][:, cols]; ws = np.concatenate([[s] * len(a) for s, a in enumerate(alls)])
        off = np.cumsum([0] + [len(a) for a in alls]); rows = [np.arange(off[s], off[s + 1]) for s in range(len(alls))]
    y = ystep[ws]; proba = np.zeros((len(y), K))
    for tr_s, te_s in T["folds"][scheme]:
        a = np.concatenate([rows[s] for s in tr_s]); b = np.concatenate([rows[s] for s in te_s])
        proba[b] = lda.fit_predict(X[a], y[a], [X[b]], K, {}, None)[0]
    sp = step_vote(proba, ws, len(ystep), K)
    return int((sp == ystep).sum()), float((proba.argmax(1) == y).mean())


def label_perm_test(T, scheme, cols, nperm):
    """Step labels shuffled (inside each session for leave one session out); the whole CV is rerun each time."""
    obs = lda_cv_steps(T, scheme, cols, T["ystep"])
    rng = np.random.default_rng(seed(T["name"], scheme, "labelperm"))
    grp = [st["session"] if scheme == "leave one session out" else 0 for st in T["steps"]]
    ge_s = ge_a = 0
    for _ in range(nperm):
        yp = T["ystep"].copy()
        for g in set(grp):
            idx = np.array([s for s in range(len(grp)) if grp[s] == g])
            yp[idx] = yp[idx][rng.permutation(len(idx))]
        s_, a_ = lda_cv_steps(T, scheme, cols, yp)
        ge_s += s_ >= obs[0]; ge_a += a_ >= obs[1]
    return dict(steps=obs[0], acc=obs[1], p_steps=(1 + ge_s) / (1 + nperm), p_acc=(1 + ge_a) / (1 + nperm), nperm=nperm)


def class_profiles(path):
    """The room model's input P (log slow variation minus the baseline's, per link) for task 1's walks per room, the
    nobody-home tests and tonight's still steps: median and quartiles over windows, and the median per session."""
    d = np.load(path, allow_pickle=False); P = d["P"]; meta = json.loads(str(d["meta"]))

    def lab(m):
        if m["replaced"]:
            return None
        r = lab_room(m)
        if r:
            return r
        if m["kind"] == "test" and m["truth"] == "Empty":
            return "nobody home"
        if m["session"] == TONIGHT and m["kind"] == "teach" and not m["mark"] and m["activity"] in ("sitting", "standing", "lying"):
            return "still person"
        return None
    labs = np.array([lab(m) or "" for m in meta]); sess = np.array([m["session"] for m in meta]); out = {}
    for c in ROOMS4 + ["nobody home", "still person"]:
        s = labs == c
        out[c] = dict(n=int(s.sum()), median=np.median(P[s], 0).tolist(), q1=np.percentile(P[s], 25, 0).tolist(), q3=np.percentile(P[s], 75, 0).tolist(),
                      by_session={v[-6:]: np.median(P[s & (sess == v)], 0).round(2).tolist() for v in (TONIGHT, NIGHT1, BLIND) if (s & (sess == v)).any()})
    return out


def link_relations(T):
    """Walking steps of task 1, every window: per link the 'motion vs still' feature (log ratio to the baseline's
    still level); per step the Pearson r between links and the lag (windows of 0.5 s) of the peak cross-correlation."""
    XA = T["XA"]; pairs = [(0, 1), (0, 2), (1, 2)]; maxlag = 20
    per = {r: [] for r in ROOMS4}
    for st in T["steps"]:
        M = XA[st["all"]][:, [20, 41, 62]]
        rec = dict(session=st["session"], level=np.median(M, 0), share=(M > math.log(2)).mean(0), r={}, lag={}, rlag={})
        for a, b in pairs:
            x, z = M[:, a] - M[:, a].mean(), M[:, b] - M[:, b].mean()
            rec["r"][(a, b)] = float(np.corrcoef(x, z)[0, 1])
            cc = []
            for L in range(-maxlag, maxlag + 1):
                u, v = (x[:len(x) - L], z[L:]) if L >= 0 else (x[-L:], z[:len(z) + L])
                cc.append(np.corrcoef(u, v)[0, 1] if len(u) > 10 and u.std() > 0 and v.std() > 0 else np.nan)
            cc = np.array(cc); j = int(np.nanargmax(cc))
            rec["lag"][(a, b)] = j - maxlag; rec["rlag"][(a, b)] = float(cc[j])
        per[T["classes"][st["label"]]].append(rec)
    return per


# ------------------------------------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("features")
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--perms", type=int, default=1000)
    ap.add_argument("--tasks", default="1,2,3,4,5")
    ap.add_argument("--json", default=None)
    args = ap.parse_args()
    t_start = time.time()
    names = args.tasks.split(",")
    tasks = build_tasks(args.features, names)
    out_json = {"tasks": {}}
    timing = {}

    # self-check: the vectorised posterior equals session.LDA.proba
    T0 = tasks[names[0]]
    m = S.LDA().fit(T0["X"][:, :3], [str(c) for c in T0["y"]])
    p_ref, _ = m.proba(T0["X"][:50, :3])
    st = MODELS["LDA"].fit(T0["X"][:, :3], T0["y"], T0["K"], {}, None)
    assert np.allclose(MODELS["LDA"].predict(st, T0["X"][:50, :3])[:, st[1]], p_ref), "LDA posterior mismatch"

    print("Exploration A/B: model comparison and ablations (EXPLORATORY; primaries per Amendment 2)")
    print(f"features: {args.features}; every {SUB}th window per step; whole steps held out\n")
    for name, T in tasks.items():
        ys = T["ystep"]; cnt = np.bincount(ys, minlength=T["K"])
        sess = Counter(st["session"] for st in T["steps"])
        print(f"Task {name} ({T['spec']['title']}): {len(ys)} {T['spec']['unit']} ({', '.join(f'{c} {k}' for c, k in zip(T['classes'], cnt))}); "
              f"{len(T['y'])} windows; sessions {dict(sess)}; chance (most common label) {cnt.max()}/{len(ys)} = {cnt.max() / len(ys):.0%}")
    print()

    # ---------------- phase 1: every model x feature set, nested tuning, every outer fold
    t1 = time.time()
    units = []
    for name, T in tasks.items():
        jobs = [dict(key=f"{mn}|{fs}", model=mn, cols=FSETS[fs], inner=True) for fs in T["spec"]["fsets"] for mn in MODELS]
        for sch in T["spec"]["schemes"]:
            units += [(name, sch, fi, jobs) for fi in range(len(T["folds"][sch]))]
    units.sort(key=lambda u: -len(tasks[u[0]]["y"]) * (2 if u[1] == "leave one session out" else 1))
    res1 = run_parallel(args.features, names, units, args.workers, "models")
    timing["phase 1 (models, CPU s)"] = round(sum(r[5] for r in res1)); timing["phase 1 (wall s)"] = round(time.time() - t1)

    summary = {}
    for name, T in tasks.items():
        spec = T["spec"]; K = T["K"]; ys = T["ystep"]; n = len(ys); chance = int(np.bincount(ys).max())
        out_json["tasks"][name] = tj = dict(title=spec["title"], n=n, chance=chance, schemes={})
        print("=" * 150)
        print(f"TASK {name}: {spec['title']}  -  {n} {spec['unit']}, chance {chance}/{n} = {chance / n:.0%} (always the most common label)")
        n_var = len(spec["fsets"]) * len(MODELS)
        print(f"variants tried per scheme: {n_var} model x feature-set pairs (1 primary"
              f"{'' if spec['primary'] else ' none: no primary classifier'}) + 1 inner-CV selection over all of them; "
              f"inner grids: logistic 4, k-NN 3, RFF 9, boosting 2, MLP 12 (chosen inside the folds)")
        ref_right = None
        if name == "2":
            mv = np.array([st["moving"] for st in T["steps"]]); rule = np.where(mv >= 0.5, 0, 1); ref_right = rule == ys
            nall = np.array([len(st["all"]) for st in T["steps"]]); walk = ys == 0
            tp, fn = (nall * mv)[walk].sum(), (nall * (1 - mv))[walk].sum(); fp, tn = (nall * mv)[~walk].sum(), (nall * (1 - mv))[~walk].sum()
            r_w, r_s = tp / (tp + fn), tn / (tn + fp); p_w, p_s = tp / (tp + fp), tn / (tn + fn)
            f1 = (2 * r_w * p_w / (r_w + p_w) + 2 * r_s * p_s / (r_s + p_s)) / 2
            wa = (tp + tn) / nall.sum()
            pr = 1 / math.comb(n, int(walk.sum())) if ref_right.all() else float("nan")
            print(f"PRIMARY (motion-share rule, moving >= 0.5 -> walking): {ref_right.sum()}/{n} steps right ({per_class_steps(T, ref_right)}); "
                  f"per-window motion flag (from the stored shares, all windows): accuracy {wa:.3f}, macro-F1 {f1:.3f}, recall walk {r_w:.2f} still {r_s:.2f}; "
                  f"exact p of a perfect split by chance = 1/C({n},{int(walk.sum())}) = {pr:.1e}")
            print(f"  moving share: walking steps {np.sort(mv[walk]).round(2).tolist()}; still steps max {mv[~walk].max():.2f} (median {np.median(mv[~walk]):.2f})")
            tj["primary"] = dict(rule_steps=int(ref_right.sum()), window_acc=wa, macro=f1)
        for sch in spec["schemes"]:
            agg = collect(T, res1, sch)
            keys = [f"{mn}|{fs}" for fs in spec["fsets"] for mn in MODELS]
            # inner-CV selection over all pairs, per outer fold (honest: chosen without the test step)
            auto = np.full((len(T["y"]), K), np.nan); chosen = Counter()
            for fi, (tr_s, te_s) in enumerate(T["folds"][sch]):
                sc = [agg[k]["inner"][fi] for k in keys]; kb = keys[int(np.argmax(sc))]
                te = rows_of(T, te_s); auto[te] = agg[kb]["proba"][te]; chosen[kb] += 1
            agg["auto"] = dict(proba=auto, hp={}, inner={})
            mets = {k: evaluate(T, agg[k]["proba"]) for k in keys + ["auto"]}
            pk = f"{spec['primary'][0]}|{spec['primary'][1]}" if spec["primary"] else None
            ref = mets[pk]["right"] if pk else ref_right
            print("-" * 150)
            print(f"[{sch}] {len(T['folds'][sch])} outer folds" + (f"; PRIMARY = {pk}" if pk else ""))
            print(f"{'model':<18}{'features':<15}{'win acc':>8}{'macro-F1':>9}{'right':>8}{'p(>=,chance)':>13}{'vs ref (McNemar p, +/-)':>25}  "
                  f"{'recall per class (windows)':<40}{'right per class':<34}hp chosen (mode)")
            rows = []
            for k in keys + ["auto"]:
                mt = mets[k]
                mn, fs = k.split("|") if k != "auto" else ("auto", "inner-CV pick")
                pb = binom_sf(mt["steps"], n, chance / n)
                if ref is not None and k != pk:
                    pm, a_only, b_only = mcnemar(mt["right"], ref); mc = f"{pm:.2f} (+{a_only}/-{b_only})"
                else:
                    mc = "primary" if k == pk else "-"
                rec = " ".join(f"{s} {r:.2f}" for s, r in zip(spec["short"], mt["rec"]))
                hps = hp_str(MODELS[mn], agg[k]["hp"]) if k != "auto" else ", ".join(f"{c}x {kk}" for kk, c in chosen.most_common(3))
                star = "*" if k == pk else " "
                print(f"{(MODEL_LONG.get(mn, mn) + star):<18}{fs:<15}{mt['acc']:>8.3f}{mt['macro']:>9.3f}{mt['steps']:>5}/{n:<2}{pb:>13.4f}{mc:>25}  "
                      f"{rec:<40}{per_class_steps(T, mt['right']):<34}{hps}")
                rows.append(dict(key=k, acc=mt["acc"], macro=mt["macro"], steps=mt["steps"], p_chance=pb, mcnemar=mc, rec=mt["rec"],
                                 right_per_class=per_class_steps(T, mt["right"]), hp=hps))
            expl = [k for k in keys if k != pk]
            best = max(expl, key=lambda k: (mets[k]["steps"], mets[k]["macro"]))
            cmp_ = {}
            if ref is not None:
                pm, a_only, b_only = mcnemar(mets[best]["right"], ref)
                # per-step window accuracy of the reference: the primary's, or for task 2 the page's per-window motion flag
                ref_sacc = mets[pk]["sacc"] if pk else np.where(ys == 0, mv, 1 - mv)
                dm, ps = signflip(mets[best]["sacc"], ref_sacc, rng_seed=seed(name, sch, "signflip"))
                print(f"best exploratory by {spec['unit']} right: {best} {mets[best]['steps']}/{n} vs reference {int(ref.sum())}/{n}: "
                      f"McNemar p = {pm:.3f} (+{a_only}/-{b_only}); Bonferroni over {len(expl)} exploratory pairs: p = {min(1, pm * len(expl)):.3f}; "
                      f"per-step window accuracy {dm:+.3f} (paired sign-flip over {n} {spec['unit']}, p = {ps:.3f})")
                cmp_ = dict(mcnemar_p=pm, only_best=a_only, only_ref=b_only, d_step_acc=dm, signflip_p=ps)
            if pk:
                lo, hi = clopper_pearson(mets[pk]["steps"], n)
                print(f"PRIMARY {pk}: {mets[pk]['steps']}/{n} {spec['unit']} right (95 % CI {lo:.0%}-{hi:.0%}), window accuracy {mets[pk]['acc']:.3f}, "
                      f"macro-F1 {mets[pk]['macro']:.3f}; binomial p vs chance {binom_sf(mets[pk]['steps'], n, chance / n):.4f}")
            for k in ([pk] if pk else []) + [best, "auto"]:
                print(f"  step confusion {k:<24} (true -> answers): {confusion_str(T, mets[k]['spred'])}")
            if name == "1":
                sess = np.array([st["session"] for st in T["steps"]]); wsess = sess[T["wstep"]]
                for k in [pk, best, "auto"]:
                    r_ = mets[k]["right"]; ok_ = agg[k]["proba"].argmax(1) == T["y"]
                    print(f"  by session {k:<28}: " + ", ".join(f"{s} {int(r_[sess == s].sum())}/{int((sess == s).sum())} (window acc {ok_[wsess == s].mean():.2f})"
                                                             for s in (TONIGHT, NIGHT1, BLIND)))
            if name == "3":
                rr, used = share_rule_cv(T, sch)
                pm2, a2, b2 = mcnemar(rr, ref)
                print(f"  EXTRA exploratory variant (1): the page's motion share of the step alone, threshold and side fit on the training steps: "
                      f"{int(rr.sum())}/{n} right ({per_class_steps(T, rr)}), binomial p vs chance {binom_sf(int(rr.sum()), n, chance / n):.4f}, "
                      f"McNemar vs primary p = {pm2:.2f} (+{a2}/-{b2}); thresholds used {min(used):.3f}-{max(used):.3f} "
                      f"(standing steps' shares {sorted(round(st['moving'], 2) for st in T['steps'] if st['label'] == 0)}, "
                      f"sitting/lying max {max(st['moving'] for st in T['steps'] if st['label'] == 1):.2f})")
                cmp_["share_rule"] = dict(steps=int(rr.sum()), mcnemar_p=pm2)
            tj["schemes"][sch] = dict(rows=rows, best=best, auto_chosen=dict(chosen), compare=cmp_)
            summary[(name, sch)] = dict(agg=agg, mets=mets, best=best, pk=pk, ref=ref)
        print()

    # ---------------- primaries: label-permutation tests and all-window check
    t2 = time.time()
    print("=" * 150)
    print(f"PRIMARIES: label-permutation tests ({args.perms} shuffles of the step labels, the whole CV rerun each time) and all windows")
    for name, T in tasks.items():
        spec = T["spec"]
        if not spec["primary"]:
            continue
        cols = FSETS[spec["primary"][1]]
        for sch in spec["schemes"]:
            r = label_perm_test(T, sch, cols, args.perms)
            sa, aa = lda_cv_steps(T, sch, cols, T["ystep"], mode="all")
            print(f"Task {name} [{sch}] LDA on {spec['primary'][1]}: {r['steps']}/{len(T['ystep'])} right, window acc {r['acc']:.3f}; "
                  f"permutation p (steps) = {r['p_steps']:.4f}, p (window acc) = {r['p_acc']:.4f}; every window (no subsampling): {sa}/{len(T['ystep'])}, acc {aa:.3f}")
            out_json["tasks"][name]["schemes"][sch]["primary_perm"] = r
            out_json["tasks"][name]["schemes"][sch]["primary_allwin"] = dict(steps=sa, acc=aa)
    timing["label permutations (s)"] = round(time.time() - t2)
    print()
    if "5" in tasks:   # why leave one step out falls below chance: does a held-out circle carry its room?
        T = tasks["5"]; rooms = sorted({st["place"] for st in T["steps"]})
        yroom = np.array([rooms.index(st["place"]) for st in T["steps"]])
        print("TASK 5 DIAGNOSTIC: the ROOM of a held-out circle (shrunk LDA, leave one step out; 3 rooms x 3 circles, chance 3/9). "
              "If the room is told, the other two circles of that room (the other two bins) dominate the held-out circle's answer.")
        dj = {}
        for fs in T["spec"]["fsets"]:
            s, a = lda_cv_steps(dict(T, K=len(rooms), classes=rooms), "leave one step out", FSETS[fs], yroom)
            print(f"  {fs:<14} room right for {s}/9 circles, window accuracy {a:.3f}")
            dj[fs] = dict(steps=s, acc=a)
        out_json["tasks"]["5"]["room_diagnostic"] = dj
        print()

    # ---------------- phase 2: ablations + permutation importance (tasks 1, 3, 4)
    t3 = time.time()
    abl_units, plan = [], {}
    for name in [x for x in ("1", "3", "4") if x in tasks]:
        T = tasks[name]; spec = T["spec"]; pm, pfs = spec["primary"]
        for sch in spec["schemes"]:
            sm = summary[(name, sch)]
            # best exploratory pair: steps right summed over the task's schemes, then macro-F1
            expl = [k for k in sm["mets"] if k not in ("auto", sm["pk"])]
            tot = lambda k: (sum(summary[(name, s)]["mets"][k]["steps"] for s in spec["schemes"]),  # noqa: E731
                             sum(summary[(name, s)]["mets"][k]["macro"] for s in spec["schemes"]))
            best = max(expl, key=tot)
            if best.split("|")[0] == "LDA":
                best = max([k for k in expl if not k.startswith("LDA|")], key=tot)
            bm, bfs = best.split("|")
            sets = {}
            for mn, own in ((pm, pfs), (bm, bfs)):
                d = {f"63 -{LINKS[L]}": [c for c in range(63) if c // 21 != L] for L in range(3)}
                d.update({f"only {f}": per_link(ii) for f, ii in FAM.items()})
                d.update({f"63 -{f}": [c for c in range(63) if c % 21 not in ii] for f, ii in FAM.items()})
                if own != "page 63":
                    d.update({f"{own} -{LINKS[L]}": [c for c in FSETS[own] if link_of(c) != L] for L in range(3)})
                sets[mn] = d
            jobs = []
            for mn in (pm, bm):
                for lab, cols in sets[mn].items():
                    alias = next((fs for fs in spec["fsets"] if FSETS[fs] == cols), None)
                    if alias is None:
                        jobs.append(dict(key=f"{mn}|{lab}", model=mn, cols=cols, inner=False))
            pool = "fold" if sch == "leave one session out" else "all"
            for mn, fs in ((pm, pfs), (bm, bfs)):
                cols = FSETS[fs]
                groups = [(LINKS[L], [i for i, c in enumerate(cols) if link_of(c) == L], 10) for L in range(3)]
                fams = {}
                for i, c in enumerate(cols):
                    fams.setdefault(fam_of(c), []).append(i)
                if len(fams) > 1:
                    groups += [(f, p, 10) for f, p in fams.items()]
                if len(cols) > 3:
                    groups += [(col_name(c), [i], 5) for i, c in enumerate(cols)]
                jobs.append(dict(key=f"{mn}|{fs}|perm", model=mn, cols=cols, inner=False, perm=groups, pool=pool))
            plan[(name, sch)] = dict(best=best, sets=sets, primary=(pm, pfs))
            abl_units += [(name, sch, fi, jobs) for fi in range(len(T["folds"][sch]))]
    res2 = run_parallel(args.features, names, abl_units, args.workers, "ablations") if abl_units else []
    timing["phase 2 (ablations, CPU s)"] = round(sum(r[5] for r in res2)); timing["phase 2 (wall s)"] = round(time.time() - t3)

    abl_fig = {}
    perm_fig = {}
    for (name, sch), pl in plan.items():
        T = tasks[name]; spec = T["spec"]; n = len(T["ystep"]); agg2 = collect(T, res2, sch); agg1 = summary[(name, sch)]["agg"]
        print("=" * 150)
        print(f"ABLATIONS task {name} [{sch}]: primary {pl['primary'][0]}|{pl['primary'][1]}; best exploratory {pl['best']} "
              f"(picked on the outer results of all schemes: descriptive)")
        tj = out_json["tasks"][name]["schemes"][sch].setdefault("ablation", {})
        for mn, d in pl["sets"].items():
            base = evaluate(T, agg1[f"{mn}|page 63"]["proba"])
            print(f"  {MODEL_LONG[mn]}: all 63 features -> win acc {base['acc']:.3f}, macro-F1 {base['macro']:.3f}, {base['steps']}/{n} right")
            for lab, cols in d.items():
                alias = next((fs for fs in spec["fsets"] if FSETS[fs] == cols), None)
                a = agg1[f"{mn}|{alias}"] if alias else agg2[f"{mn}|{lab}"]
                mt = evaluate(T, a["proba"])
                ref63 = base if lab.startswith("63") or lab.startswith("only") else evaluate(T, agg1[f"{mn}|{lab.rsplit(' -', 1)[0]}"]["proba"])
                print(f"    {lab:<26}{len(cols):>3} feats  win acc {mt['acc']:.3f} ({mt['acc'] - ref63['acc']:+.3f})  macro-F1 {mt['macro']:.3f}  "
                      f"{mt['steps']:>2}/{n} right ({mt['steps'] - ref63['steps']:+d})  {per_class_steps(T, mt['right'])}")
                tj.setdefault(mn, {})[lab] = dict(acc=mt["acc"], macro=mt["macro"], steps=mt["steps"], d_acc=mt["acc"] - ref63["acc"], d_steps=mt["steps"] - ref63["steps"])
                if lab.startswith("63 -"):
                    abl_fig.setdefault((name, sch, mn), {})[lab[4:]] = base["acc"] - mt["acc"]
        print(f"  PERMUTATION IMPORTANCE (window accuracy and {spec['unit']} right with one feature or group shuffled "
              f"{'inside the test session' if sch == 'leave one session out' else 'across all held-out windows of the task'}; mean over repeats)")
        tp_ = out_json["tasks"][name]["schemes"][sch].setdefault("perm_importance", {})
        for mn, fs in (pl["primary"], tuple(pl["best"].split("|"))):
            a = agg2[f"{mn}|{fs}|perm"]; base = evaluate(T, a["proba"])
            gnames = list(dict.fromkeys(g for g, _ in a["perm"]))
            rows = []
            for g in gnames:
                ms = [evaluate(T, a["perm"][(g, r)]) for r in sorted(rr for gg, rr in a["perm"] if gg == g)]
                accs = np.array([m_["acc"] for m_ in ms]); stp = np.array([m_["steps"] for m_ in ms])
                rows.append((g, base["acc"] - accs.mean(), accs.std(), base["steps"] - stp.mean(), len(ms)))
            print(f"    {MODEL_LONG[mn]} on {fs}: unshuffled win acc {base['acc']:.3f}, {base['steps']}/{n} right")
            grp = [r for r in rows if r[0] in LINKS or r[0] in FAM]
            sing = sorted([r for r in rows if not (r[0] in LINKS or r[0] in FAM)], key=lambda r: -r[1])
            for g, da, sd, ds, R in grp:
                print(f"      {g:<22} drop in win acc {da:+.3f} (sd {sd:.3f}, {R} repeats), drop in {spec['unit']} right {ds:+.1f}")
            if sing:
                print("      single features, largest drops: " + "; ".join(f"{g} {da:+.3f}" for g, da, _, _, _ in sing[:10]))
                print(f"      single features with a drop >= 0.01: {sum(1 for r in sing if r[1] >= 0.01)} of {len(sing)}")
            tp_[f"{mn}|{fs}"] = dict(base_acc=base["acc"], base_steps=base["steps"],
                                     groups={g: dict(d_acc=da, sd=sd, d_steps=ds) for g, da, sd, ds, _ in rows})
            perm_fig[(name, sch, mn, fs)] = {g: da for g, da, _, _, _ in grp}
    print()

    # ---------------- relations between the links during walking (task 1's walks, every window)
    if "1" in tasks:
        T = tasks["1"]; rel = link_relations(T)
        print("=" * 150)
        print("LINK RELATIONS during walking (task 1's 28 walks, every window): 'motion vs still' (feature 20 per link: log of motion over "
              "the baseline's still level)")
        print("  per room: median level per link as a factor over still (and share of windows above 2x still); Pearson r between links "
              "(mean over walks, Fisher z); lag (windows of 0.5 s) of the peak cross-correlation, median over walks [range]; "
              "positive lag = the first link leads")
        rj = {}
        for room, recs in rel.items():
            lev = np.median([r_["level"] for r_ in recs], 0); sh = np.mean([r_["share"] for r_ in recs], 0)
            print(f"  {room} ({len(recs)} walks): level " + ", ".join(f"{LINKS[L]} x{math.exp(lev[L]):.1f} ({sh[L]:.0%})" for L in range(3)))
            rj[room] = dict(level=[math.exp(v) for v in lev], share=sh.tolist(), pairs={})
            for a, b in [(0, 1), (0, 2), (1, 2)]:
                rs = np.array([r_["r"][(a, b)] for r_ in recs]); zm = np.tanh(np.mean(np.arctanh(np.clip(rs, -0.999, 0.999))))
                lags = np.array([r_["lag"][(a, b)] for r_ in recs]); rl = np.array([r_["rlag"][(a, b)] for r_ in recs])
                by_s = {s[-6:]: round(float(np.mean([r_["r"][(a, b)] for r_ in recs if r_["session"] == s])), 2) for s in (TONIGHT, NIGHT1, BLIND)
                        if any(r_["session"] == s for r_ in recs)}
                print(f"    {LINKS[a]}-{LINKS[b]}: r = {zm:+.2f} (walks {np.round(np.sort(rs), 2).tolist()}; by session {by_s}); "
                      f"peak lag {np.median(lags):+.0f} [{lags.min():+d}..{lags.max():+d}] with r at peak {np.mean(rl):.2f}")
                rj[room]["pairs"][f"{LINKS[a]}-{LINKS[b]}"] = dict(r=float(zm), r_walks=rs.tolist(), lag_median=float(np.median(lags)),
                                                                     lags=lags.tolist(), r_at_peak=float(np.mean(rl)), by_session={k: float(v) for k, v in by_s.items()})
        out_json["link_relations"] = rj
        prof = class_profiles(args.features)
        print("  ROOM SIGNATURES in the room model's input P (log slow variation minus the baseline's): median [quartiles] over windows; by session "
              "(tonight 223210, night 1 020702, blind tests 222340)")
        for c, v in prof.items():
            print(f"    {c:<13} n={v['n']:5d}  " + "  ".join(f"{LINKS[L]} {v['median'][L]:+.2f} [{v['q1'][L]:+.2f},{v['q3'][L]:+.2f}]" for L in range(3))
                  + "   " + "; ".join(f"{s} {vals}" for s, vals in v["by_session"].items()))
        out_json["room_signatures_P"] = prof
        print()

    # ---------------- figures
    tf = time.time()
    figs = []
    fnames = {"1": "task1_room", "2": "task2_walking", "3": "task3_standing", "4": "task4_board", "5": "task5_distance"}
    for name, T in tasks.items():
        spec = T["spec"]; n = len(T["ystep"]); chance = int(np.bincount(T["ystep"]).max())
        cats = ["LDA\n(page)", "nearest\ncentroid", "logistic\nL2", "k-NN", "RBF (RFF\nridge)", "random\nforest", "gradient\nboosting", "MLP", "inner-CV\npick"]
        s0 = spec["schemes"][0]; mets0 = summary[(name, s0)]["mets"]
        groups = [(fs, FS_COL[fs], [mets0[f"{m_}|{fs}"]["steps"] for m_ in MODELS] + [None]) for fs in spec["fsets"]]
        groups.append(("inner-CV pick", svgplot.PALETTE["TX2"], [None] * len(MODELS) + [mets0["auto"]["steps"]]))
        pts, marks = [], []
        if len(spec["schemes"]) > 1:
            s1 = spec["schemes"][1]; mets1 = summary[(name, s1)]["mets"]
            for gi, fs in enumerate(spec["fsets"]):
                pts.append((s1 if gi == 0 else None, "#000000", [mets1[f"{m_}|{fs}"]["steps"] for m_ in MODELS] + [None], gi))
            pts.append((None, "#000000", [None] * len(MODELS) + [mets1["auto"]["steps"]], len(spec["fsets"])))
        if spec["primary"]:
            gi = spec["fsets"].index(spec["primary"][1]); ci = list(MODELS).index(spec["primary"][0])
            marks.append((ci, gi, mets0[f"{spec['primary'][0]}|{spec['primary'][1]}"]["steps"], "primary"))
        note, hl = None, None
        if name == "2":
            rule = int(summary[(name, s0)]["ref"].sum())
            hl = [(f"primary rule {rule}/{n}", rule, svgplot.PALETTE["walking"])]
        if name == "5" and "room_diagnostic" in out_json["tasks"]["5"]:
            rd = [v["steps"] for v in out_json["tasks"]["5"]["room_diagnostic"].values()]
            note = (f"bars below chance: a held-out circle's room is told ({min(rd)}-{max(rd)}/9, LDA), "
                    "so its room's other two bins answer")
        title = f"Task {name}: {spec['title']} ({s0}" + (f"; dots: {spec['schemes'][1]})" if len(spec['schemes']) > 1 else ")")
        figs.append(grouped_bars(f"2026-12-21_AB_{fnames[name]}.svg", title, f"{spec['unit']} right by majority vote (of {n})", cats, groups,
                                 (0, n + 1), hline=(f"chance {chance}/{n}", chance), points=pts, marks=marks, note=note, hlines=hl))
    tag = {"leave one walk out": " walk-out", "leave one session out": " session-out", "leave one step out": ""}
    fs_short = {"P (3)": "P", "page 63": "63", "door-indep 33": "33", "slow 3": "slow", "static 30": "static"}
    cols_ = [svgplot.PALETTE[c] for c in ("Hallway", "empty", "still", "TX3", "walking", "RX", "Room B", "none")]
    order = lambda kv: (kv[0][0], kv[0][1] != "leave one walk out", kv[0][2] != "LDA")  # noqa: E731
    if abl_fig:
        variants = [f"-{L}" for L in LINKS] + [f"-{f}" for f in FAM]
        cats = [v.replace("motion vs still", "motion vs\nstill").replace("-band CV", "-band\nCV") for v in variants]
        groups = [(f"T{name}{tag[sch]}: {mn}", cols_[i % len(cols_)], [100 * d[v[1:]] for v in variants])
                  for i, ((name, sch, mn), d) in enumerate(sorted(abl_fig.items(), key=order))]
        vals = [v for _, _, vs in groups for v in vs]
        lo, hi = min(-5.0, min(vals) - 2), max(5.0, max(vals) + 2)
        figs.append(grouped_bars("2026-12-21_AB_ablation.svg", "Ablation: one link or family left out of the 63 features",
                                 "drop in window accuracy (points; < 0 = better without)", cats, groups, (lo, hi), right=190))
    if perm_fig:
        gnames = LINKS + list(FAM)
        cats = [g.replace("motion vs still", "motion vs\nstill").replace("band CV", "band\nCV") for g in gnames]
        groups = [(f"T{name}{tag[sch]}: {mn} {fs_short[fs]}", cols_[i % len(cols_)], [100 * d[g] if g in d else None for g in gnames])
                  for i, ((name, sch, mn, fs), d) in enumerate(sorted(perm_fig.items(), key=order))]
        vals = [v for _, _, vs in groups for v in vs if v is not None]
        lo, hi = min(-5.0, min(vals) - 2), max(5.0, max(vals) + 2)
        figs.append(grouped_bars("2026-12-21_AB_permutation.svg", "Permutation importance: one link or family shuffled",
                                 "drop in window accuracy (points)", cats, groups, (lo, hi), right=190))
    timing["figures (s)"] = round(time.time() - tf)
    timing["total wall (s)"] = round(time.time() - t_start)
    print("figures: " + ", ".join(str(p.relative_to(ROOT)) for p in figs))
    print("timing: " + ", ".join(f"{k} {v}" for k, v in timing.items()))
    out_json["timing"] = timing
    if args.json:
        Path(args.json).write_text(json.dumps(out_json, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))
        print(f"results: {args.json}")


if __name__ == "__main__":
    main()
