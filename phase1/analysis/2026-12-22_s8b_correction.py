"""S8b (exploratory): take the per-packet smooth jitter out, inside each window, without erasing a slow person.

Predictors per packet: the receiver's gain step (each field's raw level before the per-field scaling on a 0.5 dB grid
around the window's median; the joint label of both fields; steps with at least 30 packets) and, in the "+curv"
variants, the packet's legacy phase curvature across k (white's best predictor).
Two ways to fit the relation between the per-field normalised shape and the predictors, inside each window:
  plain: on the series itself (per-step means; least squares for the curvature);
  diff : on packet-to-packet differences only (consecutive packets), where the slow person contributes almost nothing
         and the white jitter everything; the fitted part is then subtracted from the undifferenced series.
Reported for 2026-12-21: smooth-subspace noise (cosine orders 1-3, per packet) in the nobody-home windows, after against
before in dB, per link; the plain slow statistic and the projection (4 Hz) for sitting, lying, standing and nobody home
(30-100 s) and walking (10-60 s), with AUCs against nobody home; the packet-rate plane share (S5c (a)) margin between
the highest nobody-home and the lowest walking window; and the same on time-shuffled copies (must stay at the null).

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_s8b_correction.py PF_TRACE_DIR S5_DIR
"""
import importlib.util, itertools, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import rawwin
spec = importlib.util.spec_from_file_location("mm", ROOT / "phase1/analysis/2026-12-22_m_noise_anatomy.py"); mm = importlib.util.module_from_spec(spec); spec.loader.exec_module(mm)
nt = mm.nt; B3 = mm.cosine_basis(3); GOOD = rawwin.GOOD; LF = rawwin.LTF[GOOD]; KC = rawwin.K108[GOOD]
STAMP = "2026-12-21_223210"; OWN = {"Room C": 0, "Room B": 1, "Room A": 2}; NAME = {1: "orange", 2: "white", 3: "yellow"}
S5 = Path(sys.argv[2]); TAUS = np.arange(-30e-9, 100.5e-9, 1e-9)
d = nt.load(Path(sys.argv[1]) / f"rawtrace_{STAMP}.npz"); _, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{STAMP}_session.json")
W = []
for g in segs:
    if g["kind"] in ("baseline", "test"):
        W += [("empty", f"{g['id']}{c}", g["t_start"] + x, g["t_start"] + y) for c, (x, y) in zip("ab", ((30, 100), (140, 210)))]
    elif g["kind"] == "teach" and g["id"] not in rep:
        if g["act"] in ("sitting", "lying", "standing") and g["place"] in OWN and g["t_stop"] - g["t_start"] >= 119:
            W.append((g["act"], str(g["id"]), g["t_start"] + 30, g["t_start"] + 100))
        elif g["act"] == "walking":
            W.append(("walking", str(g["id"]), g["t_start"] + 10, g["t_start"] + 60))
data = rawwin.load(ROOT / f"phase1/data/{STAMP}_session.csi.txt", [(str(i), a, b) for i, (_, _, a, b) in enumerate(W)])
rng = np.random.default_rng(5)

# ---- hardware response for the plane share (as in S5c): static states from S5, leaving the link out
FCOL = {f: np.where(LF == f)[0][np.argsort(KC[LF == f])] for f in (0, 1)}
def wline(kk, ph, w):
    sw = w.sum(-1, keepdims=True); kx = (w * kk).sum(-1, keepdims=True) / sw; px = (w * ph).sum(-1, keepdims=True) / sw
    sl = (w * (kk - kx) * (ph - px)).sum(-1, keepdims=True) / np.maximum((w * (kk - kx) ** 2).sum(-1, keepdims=True), 1e-12)
    return ph - px - sl * (kk - kx)
st5 = defaultdict(lambda: {0: [], 1: []})
for r in (r for p in sorted(S5.glob("s5_*.npy")) for r in np.load(p, allow_pickle=True)):
    if r["role"] == "empty":
        for f in (0, 1): st5[(r["st"], r["tx"])][f].append(r[f])
HW = {}
for f in (0, 1):
    kk = KC[FCOL[f]].astype(float)
    for ex in (1, 2, 3):
        ks = [k for k in st5 if k[1] != ex]; g = np.mean([np.mean([x["s"] for x in st5[k][f]], 0) for k in ks], 0); g /= g.mean()
        z = np.mean([np.exp(1j * wline(kk, np.unwrap(np.angle(np.mean([np.exp(1j * x["th"]) for x in st5[k][f]], 0))), np.ones(len(kk)))) for k in ks], 0)
        HW[(f, ex)] = (g, wline(kk, np.unwrap(np.angle(z)), np.ones(len(kk))))


def moving_mean(x, w=301):
    c = np.cumsum(np.vstack([np.zeros((1, x.shape[1])), x]), 0); n = len(x); h = w // 2
    lo = np.clip(np.arange(n) - h, 0, n); hi = np.clip(np.arange(n) + h + 1, 0, n)
    return (c[hi] - c[lo]) / (hi - lo)[:, None]


def plane_share(a, H, tx, pairs):
    out = []
    for f in (0, 1):
        cols = FCOL[f]; af = a[:, cols]; s = af.mean(0); s = s / s.mean(); kk = KC[cols].astype(float); amp = np.abs(H[:, cols])
        res = wline(kk[None, :], np.unwrap(np.angle(H[:, cols]), axis=1), amp ** 2); m = (amp * np.exp(1j * res)).mean(0)
        th = wline(kk, np.unwrap(np.angle(m)), np.abs(m) ** 2)
        y = (af - moving_mean(af)) / s; C = (y[pairs].T @ y[pairs + 1]) / len(pairs); C = (C + C.T) / 2
        n = len(s); P = np.eye(n) - np.ones((n, n)) / n; Cp = P @ C @ P; ev = np.linalg.eigvalsh(Cp); den = ev[-1] + ev[-2]
        g, thw = HW[(f, tx)]; w = g / s; ph = 2 * np.pi * (kk * 312.5e3)[:, None] * TAUS[None, :] + (th - thw)[:, None]
        U1 = P @ (w[:, None] * np.cos(ph)); U2 = P @ (w[:, None] * np.sin(ph)); q1 = U1 / np.linalg.norm(U1, axis=0)
        U2 = U2 - (q1 * U2).sum(0) * q1; q2 = U2 / np.maximum(np.linalg.norm(U2, axis=0), 1e-12)
        cap = (q1 * (Cp @ q1)).sum(0) + (q2 * (Cp @ q2)).sum(0); out.append(float(cap.max() / den) if den > 0 else 0.0)
    return float(np.mean(out))


def curvature(H, cols):
    kk = KC[cols].astype(float); kk = (kk - kk.mean()) / kk.std(); Hc = H[:, cols]; w = np.abs(Hc) ** 2; ph = np.unwrap(np.angle(Hc), axis=1)
    X = np.column_stack([np.ones_like(kk), kk, kk ** 2]); A = np.einsum("nk,ki,kj->nij", w, X, X) + 1e-9 * np.eye(3); bv = np.einsum("nk,ki,nk->ni", w, X, ph)
    return np.linalg.solve(A, bv[..., None])[..., 0][:, 2]


def design(lvl, curv=None):
    lab = np.zeros(len(lvl[0]), np.int64)
    for f in (0, 1):
        db = 20 * np.log10(lvl[f]); lab = lab * 1000 + np.round((db - np.median(db)) / 0.5).astype(np.int64) + 500
    vals, cnt = np.unique(lab, return_counts=True); keep = vals[cnt >= 30]
    X = np.column_stack([(lab == v).astype(float) for v in keep]) if len(keep) else np.zeros((len(lab), 0))
    if curv is not None:
        X = np.column_stack([X, (curv - curv.mean()) / max(curv.std(), 1e-12)])
    return X


def correct(a, X, pairs, how):
    if X.shape[1] == 0: return a
    if how == "plain":
        b = np.linalg.lstsq(X, a - a.mean(0), rcond=None)[0]
    else:
        b = np.linalg.lstsq(X[pairs + 1] - X[pairs], a[pairs + 1] - a[pairs], rcond=None)[0]
    fit = X @ b; return a - (fit - fit.mean(0))


def stats(t, a, a0, b0):
    Xb = mm.blocks(t, a, a0, b0); return mm.lag1_mean(mm.highpass(Xb)), mm.lag1_mean(mm.highpass(Xb @ B3))


VARS = ("none", "steps-plain", "steps-diff", "steps+curv-plain", "steps+curv-diff")
rows = []
for i, (lab, wid, a0, b0) in enumerate(W):
    for tx, (t, seq, csi) in data.get(str(i), {}).items():
        if len(t) < 2000: continue
        seq = np.asarray(seq).astype(np.int64); o = np.argsort(seq, kind="stable"); t, seq, csi = np.asarray(t)[o], seq[o], csi[o]
        H = csi[:, GOOD].astype(np.complex128); A = np.abs(H); lvl = {f: A[:, LF == f].mean(1) for f in (0, 1)}
        ok = (lvl[0] > 0) & (lvl[1] > 0); H, A, t, seq = H[ok], A[ok], t[ok], seq[ok]; lvl = {f: lvl[f][ok] for f in (0, 1)}
        a = A.copy()
        for f in (0, 1): a[:, LF == f] /= lvl[f][:, None]
        cv = curvature(H, np.where(LF == 0)[0]); pairs = np.where(np.diff(seq) == 1)[0]
        r = dict(lab=lab, wid=wid, tx=tx)
        perm = rng.permutation(len(a)); spairs = np.arange(len(a) - 1)
        for kind, aa, ll, cc, pp, HH in (("real", a, lvl, cv, pairs, H), ("shuf", a[perm], {f: lvl[f][perm] for f in (0, 1)}, cv[perm], spairs, H[perm])):
            for v in VARS:
                if v == "none": ac = aa
                else:
                    X = design(ll, cc if "curv" in v else None); ac = correct(aa, X, pp, "plain" if v.endswith("plain") else "diff")
                r[(kind, v)] = stats(t, ac, a0, b0)
                if kind == "real":
                    r[("noise", v)] = float((((ac - ac.mean(0)) @ B3) ** 2).mean(0).sum())
                if lab in ("walking", "empty"):
                    r[(kind, v, "plane")] = plane_share(ac, HH, tx, pp)
        rows.append(r)


def auc(p, q): return float(np.mean([(x > y) + 0.5 * (x == y) for x in p for y in q]))
def best(lab, kind, v, j):
    g = defaultdict(list)
    for r in rows:
        if r["lab"] == lab: g[r["wid"]].append(r[(kind, v)][j] if j is not None else r[(kind, v, "plane")])
    return np.array([max(x) for x in g.values()])


print("smooth-subspace noise per packet (orders 1-3) in the nobody-home windows, after against before, median dB per link:")
for v in VARS[1:]:
    print(f"  {v:16s}: " + ", ".join(f"{NAME[tx]} {10 * np.log10(np.median([r[('noise', v)] / r[('noise', 'none')] for r in rows if r['lab'] == 'empty' and r['tx'] == tx])):+.1f} dB" for tx in (1, 2, 3)))
print("\nbest of 3 links, medians; AUC against nobody home; shuffled copies in brackets")
for v in VARS:
    for j, nm in enumerate(("plain slow", "projection")):
        e, es = best("empty", "real", v, j), best("empty", "shuf", v, j)
        parts = [f"nobody home {np.median(e):+.3f} [{np.median(es):+.3f}]"]
        for lab in ("sitting", "lying", "standing", "walking"):
            x, xs = best(lab, "real", v, j), best(lab, "shuf", v, j); parts.append(f"{lab} {np.median(x):+.3f} AUC {auc(x, e):.2f} [{np.median(xs):+.3f}]")
        print(f"  {v:16s} {nm:10s}: " + "; ".join(parts))
    pe, pw = best("empty", "real", v, None), best("walking", "real", v, None); pes = best("empty", "shuf", v, None)
    print(f"  {v:16s} plane (a)  : nobody home max {pe.max():.2f} (median {np.median(pe):.2f}; shuffled {np.median(pes):.2f}), walking min {pw.min():.2f} (median {np.median(pw):.2f}); margin {pw.min() - pe.max():+.2f}")
