"""S33 (exploratory; plan docs/results/2026-12-22_s33_plan.md, committed 478766a before any outcome): people count on a
public recording made with our kind of board (WiCount: one ESP32-S3 receiver, one transmitter 1.25 m away on a meeting
table, 0/1/2/3 people in 1/7/6/1 one-minute files, one evening). (a) our untrained statistics (one 52-subcarrier field),
the one-path plane share and block E's quiet-second share, per neighbouring pair of counts; (b) ML-6's model families
inside the files and grouped by file; (c) transfer between files; the numbers (d) rests on.

    .venv-ml/bin/python -I phase1/analysis/2026-12-22_s33_wicount.py CACHE_DIR
"""
import importlib.util, itertools, sys, warnings
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import wicount  # noqa: E402
_h = importlib.util.spec_from_file_location("hs", HERE / "score_helper_and_second_place.py"); hs = importlib.util.module_from_spec(_h); sys.modules["hs"] = hs; _h.loader.exec_module(hs)
sns = sys.modules["sns"]
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier, RandomForestClassifier  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.neural_network import MLPClassifier  # noqa: E402
from sklearn.pipeline import make_pipeline  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402
from sklearn.svm import SVC  # noqa: E402
warnings.filterwarnings("ignore")
DATA = ROOT / "data/external/wicount/unzipped"; CACHE = Path(sys.argv[1])
K = wicount.K52.astype(float); FREQ = K * 312.5e3; TAUS = np.arange(-100e-9, 100.5e-9, 1e-9); NK = 52
PC = np.eye(NK) - np.ones((NK, NK)) / NK
_x = (K - K.min()) / (K.max() - K.min()); Q3, _ = np.linalg.qr(np.column_stack([np.cos(np.pi * o * _x) for o in (1, 2, 3)]))
WIN10 = [(10.0 * k, 10.0 * k + 10.0) for k in range(6)]; WIN50 = (5.0, 55.0)
DIRN = {"fast": +1, "slow": +1, "proj": +1, "level": 0, "plane_a": -1, "top1_a": -1, "top2_a": -1, "plane_b": -1, "top1_b": -1, "top2_b": -1, "quiet": -1}
MODELS = {"logistic": lambda: LogisticRegression(max_iter=5000), "random forest": lambda: RandomForestClassifier(random_state=0),
          "extra trees": lambda: ExtraTreesClassifier(random_state=0), "gradient boosting": lambda: HistGradientBoostingClassifier(random_state=0),
          "SVM (RBF)": lambda: SVC(random_state=0), "network (32)": lambda: MLPClassifier(hidden_layer_sizes=(32,), max_iter=5000, random_state=0)}


def wline(kk, ph, w):
    sw = w.sum(-1, keepdims=True); kx = (w * kk).sum(-1, keepdims=True) / sw; px = (w * ph).sum(-1, keepdims=True) / sw
    sl = (w * (kk - kx) * (ph - px)).sum(-1, keepdims=True) / np.maximum((w * (kk - kx) ** 2).sum(-1, keepdims=True), 1e-12)
    return ph - px - sl * (kk - kx)


def moving_mean(x, w):
    c = np.cumsum(np.vstack([np.zeros((1, x.shape[1])), x]), 0); n = len(x); h = w // 2
    lo = np.clip(np.arange(n) - h, 0, n); hi = np.clip(np.arange(n) + h + 1, 0, n)
    return (c[hi] - c[lo]) / (hi - lo)[:, None]


def lag1(Y):
    C = (Y[:-1].T @ Y[1:]) / max(len(Y) - 1, 1); return (C + C.T) / 2


def shares(C, s, th):
    """S5c's measures for one covariance: the best one-path plane's share of the top two eigenvalues (flat hardware
    response, delay scanned -100..100 ns), and the hardware-free top1 and top2 shares of the absolute eigenvalues"""
    Cp = PC @ C @ PC; ev = np.linalg.eigvalsh(Cp); l1, l2 = ev[-1], ev[-2]; den = l1 + l2; tot = max(np.abs(ev).sum(), 1e-30)
    w = 1.0 / s; ph = 2 * np.pi * FREQ[:, None] * TAUS[None, :] + th[:, None]
    U1 = PC @ (w[:, None] * np.cos(ph)); U2 = PC @ (w[:, None] * np.sin(ph)); q1 = U1 / np.linalg.norm(U1, axis=0)
    U2 = U2 - (q1 * U2).sum(0) * q1; q2 = U2 / np.maximum(np.linalg.norm(U2, axis=0), 1e-12)
    cap = (q1 * (Cp @ q1)).sum(0) + (q2 * (Cp @ q2)).sum(0)
    return (float(np.max(cap) / den) if den > 0 else 0.0), float(l1 / tot), float((l1 + max(l2, 0)) / tot)


def quiet_parts(t, A, a0, n):
    """block E's quiet-second parts (score_helper_and_second_place.quiet_arrays, one link, any length n x 10 ms)"""
    g = a0 + np.arange(n) * hs.E_GRID; X = np.empty((n, A.shape[1]))
    for k in range(A.shape[1]): X[:, k] = np.interp(g, t, A[:, k])
    X -= X.mean(0); f = np.fft.rfftfreq(n, hs.E_GRID); kb = (f >= hs.E_BAND[0]) & (f <= hs.E_BAND[1]); kf = (f >= hs.E_FLOOR[0]) & (f <= hs.E_FLOOR[1])
    S = np.fft.rfft(X, axis=0); x = np.fft.irfft(np.where(kb[:, None], S, 0), n=n, axis=0); y = np.fft.irfft(np.where(kf[:, None], S, 0), n=n, axis=0)
    P = (x ** 2).mean(1).reshape(-1, int(round(1 / hs.E_GRID))).mean(1); FL = (y ** 2).mean()
    return P, FL, np.mean(np.sum(np.abs(S[kb]) ** 2, 0)) / n ** 2, np.mean(np.sum(np.abs(S[kf]) ** 2, 0)) / n ** 2


def window_stats(d, a, b):
    t, seq, H, rssi = d["t"], d["seq"], d["csi"], d["rssi"]; i, j = np.searchsorted(t, [a, b])
    Hc = H[i:j].astype(np.complex128); amp = np.abs(Hc); A = amp / np.maximum(amp.mean(1, keepdims=True), 1e-9); tt = t[i:j]
    X = sns.blocks(tt, A, a, b); out = dict(fast=sns.fast_stat(A, seq[i:j]), slow=sns.lag1_mean(sns.highpass(X)) if len(X) >= 20 else np.nan,
                                           proj=sns.lag1_mean(sns.highpass(X @ Q3)) if len(X) >= 20 else np.nan, level=float(np.median(rssi[i:j])))
    s = A.mean(0); s = s / s.mean()
    res = wline(K[None, :], np.unwrap(np.angle(Hc), axis=1), amp ** 2); m = (amp * np.exp(1j * res)).mean(0); th = wline(K, np.unwrap(np.angle(m)), np.abs(m) ** 2)
    rate = (j - i - 1) / max(tt[-1] - tt[0], 1e-9); w = int(round(3 * rate)) | 1
    y = (A - moving_mean(A, w)) / s; out["plane_a"], out["top1_a"], out["top2_a"] = shares(lag1(y), s, th)
    if len(X) >= 20: out["plane_b"], out["top1_b"], out["top2_b"] = shares(lag1(sns.highpass(X / s)), s, th)
    else: out["plane_b"] = out["top1_b"] = out["top2_b"] = np.nan
    out["sd"] = A.std(0); out["mean"] = A.mean(0); out["_q"] = quiet_parts(tt, A, a, int(round((b - a) / hs.E_GRID))); out["rate"] = rate
    return out


def auc(p, q):
    p = np.asarray(p, float); q = np.asarray(q, float); p = p[np.isfinite(p)]; q = q[np.isfinite(q)]
    return float(np.mean((p[:, None] > q[None, :]) + 0.5 * (p[:, None] == q[None, :]))) if len(p) and len(q) else np.nan


def ranks(x): o = np.argsort(x, kind="mergesort"); r = np.empty(len(x)); r[o] = np.arange(len(x)); return r


def spearman(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); m = np.isfinite(x) & np.isfinite(y)
    return float(np.corrcoef(ranks(x[m]), ranks(y[m]))[0, 1]) if m.sum() > 2 else np.nan


def exact_p(v1, v2, sign):
    """one-sided exact p of the AUC (2 above 1 in the expected direction) over every split of the file values"""
    allv = np.concatenate([v1, v2]) * sign; n2 = len(v2); obs = auc(v2 * sign, v1 * sign); cnt = tot = 0
    for c in itertools.combinations(range(len(allv)), n2):
        m = np.zeros(len(allv), bool); m[list(c)] = True; cnt += auc(allv[m], allv[~m]) >= obs - 1e-12; tot += 1
    return obs, cnt / tot


def fit_score(Xtr, ytr, Xte, yte):
    out = {}
    for name, mk in MODELS.items():
        clf = make_pipeline(StandardScaler(), mk()).fit(Xtr, ytr); p = clf.predict(Xte)
        acc = float(np.mean(p == yte)); bal = float(np.mean([np.mean(p[yte == c] == c) for c in np.unique(yte)])); out[name] = (acc, bal, p)
    return out


def main():
    recs = wicount.recordings(DATA); D = {}
    print("=" * 118); print("S33: people count on WiCount (exploratory; plan 478766a). One link, one 52-subcarrier field, per-packet scaling."); print("=" * 118)
    for r in recs:
        d = wicount.cached(r["path"], CACHE); D[r["name"]] = d
        print(f"  {r['clock']}  {r['people']} people  {r['name']}: {d['rows']} rows, {d['damaged']} damaged, span {d['t'][-1]:.1f} s, largest gap {np.diff(d['t']).max() * 1e3:.0f} ms")
    # quiet-second check against the frozen function (one 50 s window of the empty file)
    r0 = next(r for r in recs if r["people"] == 0); d0 = D[r0["name"]]; amp0 = np.abs(d0["csi"].astype(np.complex128)); A0 = amp0 / amp0.mean(1, keepdims=True)
    mine = quiet_parts(d0["t"], A0, WIN50[0], hs.E_N); ref = hs.quiet_arrays([(d0["t"], A0)], WIN50[0])
    print(f"  check: block E's quiet parts here equal the frozen function's: {np.allclose(mine[0], ref[0][0]) and np.isclose(mine[1], ref[1][0]) and np.isclose(mine[2], ref[2][0])}")

    W10, W50 = [], []
    for r in recs:
        d = D[r["name"]]
        for k, (a, b) in enumerate(WIN10): W10.append(dict(rec=r["name"], people=r["people"], start=r["start"], k=k, **window_stats(d, a, b)))
        W50.append(dict(rec=r["name"], people=r["people"], start=r["start"], **window_stats(d, *WIN50)))
    for W in (W10, W50):
        ratio = float(np.median([w["_q"][2] / w["_q"][3] for w in W if w["people"] == 0]))
        for w in W: w["quiet"] = float(np.mean(w["_q"][0] < hs.E_QUIET_K * ratio * w["_q"][1]))
    print(f"  packet rate in the 10 s windows: median {np.median([w['rate'] for w in W10]):.1f}/s (range {min(w['rate'] for w in W10):.1f}-{max(w['rate'] for w in W10):.1f})")

    # ---------------------------------------------------------------- (a)
    print("\n(a) DO THE UNTRAINED STATISTICS ORDER THE COUNTS? AUC in the expected direction (more people: fast, slow, projection up; plane, top1, top2, quiet share down;")
    print("    level read two-sided, shown as 'more people, higher level'). 10 s windows: 0 people 6, 1 person 42, 2 people 36, 3 people 6. Counts 0 and 3 are ONE recording each.")
    print(f"    {'statistic':9s} | medians 0 / 1 / 2 / 3 people           | AUC 0-1  1-2  2-3 | 0 vs >=1 | file level, 1 vs 2 (7 vs 6): AUC, exact p | rank of the 0 file among 1s, of the 3 file among 2s | time within 1 / within 2")
    for st, dr in DIRN.items():
        v = {c: np.array([w[st] for w in W10 if w["people"] == c]) for c in range(4)}; sg = dr if dr else 1
        a01, a12, a23 = auc(sg * v[1], sg * v[0]), auc(sg * v[2], sg * v[1]), auc(sg * v[3], sg * v[2])
        a0 = auc(sg * np.concatenate([v[1], v[2], v[3]]), sg * v[0])
        f = {c: np.array([w[st] for w in W50 if w["people"] == c]) for c in range(4)}; obs, p = exact_p(f[1], f[2], sg)
        r0_ = int(np.sum(sg * f[1] < sg * f[0][0])) if len(f[0]) else -1; r3_ = int(np.sum(sg * f[2] < sg * f[3][0])) if len(f[3]) else -1
        t1 = spearman([w[st] for w in W50 if w["people"] == 1], [w["start"].timestamp() for w in W50 if w["people"] == 1])
        t2 = spearman([w[st] for w in W50 if w["people"] == 2], [w["start"].timestamp() for w in W50 if w["people"] == 2])
        med = " / ".join(f"{np.nanmedian(v[c]):+.3f}" if st != "level" else f"{np.nanmedian(v[c]):.1f}" for c in range(4))
        print(f"    {st:9s} | {med:38s} | {a01:.2f}  {a12:.2f}  {a23:.2f} |   {a0:.2f}   | {obs:.2f}, p {p:.3f}{'':24s} | {r0_} of 7 below the 0 file; {r3_} of 6 below the 3 file | {t1:+.2f} / {t2:+.2f}")
    print("    (rank columns: how many 1-person files sit on the 'fewer people' side of the single 0 file, and how many 2-person files on the 'fewer' side of the single 3 file, in the")
    print("     expected direction: 7 of 7 and 6 of 6 = perfectly ordered; time = Spearman of the file value with the clock, within one count)")
    print("\n    per file (50 s windows, 5-55 s), in recording order:")
    for w in W50: print(f"      {w['start'].strftime('%H:%M')} {w['people']} people: fast {w['fast']:+.3f} slow {w['slow']:+.3f} proj {w['proj']:+.3f} level {w['level']:.0f} plane a/b {w['plane_a']:.2f}/{w['plane_b']:.2f} top2 a/b {w['top2_a']:.2f}/{w['top2_b']:.2f} quiet {w['quiet']:.2f}")

    # ---------------------------------------------------------------- (b), (c)
    MOV = ["fast", "slow", "proj", "plane_a", "top1_a", "top2_a", "plane_b", "top1_b", "top2_b", "quiet"]
    def feats(W, kind): return np.array([[w[s] for s in MOV] + list(w["sd"]) + ([w["level"]] + list(w["mean"]) if kind == "all" else []) for w in W], float)
    y = np.array([w["people"] for w in W10]); kk = np.array([w["k"] for w in W10]); recn = np.array([w["rec"] for w in W10])
    print("\n(b) TRAINED MODELS (ML-6's families, defaults, scaled). Features 'movement': the 10 statistics + each subcarrier's spread (62); 'all': + level + each subcarrier's mean (115)")
    for kind in ("movement", "all"):
        X = np.nan_to_num(feats(W10, kind))
        print(f"  [{kind}] (b1) inside each file: the first five 10 s windows train, the last one tests (the paper's kind of split; the same minutes in training and test)")
        tr, te = kk < 5, kk == 5; R = fit_score(X[tr], y[tr], X[te], y[te])
        print("      4 classes, 15 test windows (majority rate 7/15 = 0.47): " + "; ".join(f"{n} {a:.2f} (bal. {b:.2f})" for n, (a, b, _) in R.items()))
        s12 = (y == 1) | (y == 2); R = fit_score(X[tr & s12], y[tr & s12], X[te & s12], y[te & s12]); B1 = {n: a for n, (a, b, _) in R.items()}
        print("      1 vs 2, 13 test windows (majority 7/13 = 0.54): " + "; ".join(f"{n} {a:.2f}" for n, (a, b, _) in R.items()))
        print(f"  [{kind}] (b2) grouped: 1 vs 2, one file left out at a time (13 folds, 78 windows; majority 42/78 = 0.54)")
        files = sorted(set(recn[s12])); P = {n: np.empty(0) for n in MODELS}; YT = np.empty(0); FV = {n: [] for n in MODELS}
        for fo in files:
            trm, tem = s12 & (recn != fo), s12 & (recn == fo); R = fit_score(X[trm], y[trm], X[tem], y[tem]); YT = np.concatenate([YT, y[tem]])
            for n in MODELS: P[n] = np.concatenate([P[n], R[n][2]]); FV[n].append(int(np.round(np.mean(R[n][2] == y[tem]) >= 0.5)))
        print("      windows: " + "; ".join(f"{n} {np.mean(P[n] == YT):.2f} (bal. {np.mean([np.mean(P[n][YT == c] == c) for c in (1, 2)]):.2f})" for n in MODELS))
        print("      files right by majority of their windows: " + "; ".join(f"{n} {sum(FV[n])}/13" for n in MODELS))
        print(f"  [{kind}] (c) time-forward: train on the first four 1-person and first three 2-person files, test on the last three of each (36 windows)")
        order = {c: [w["rec"] for w in W50 if w["people"] == c] for c in (1, 2)}; trf = set(order[1][:4] + order[2][:3]); tef = set(order[1][4:] + order[2][3:])
        trm = np.array([r in trf for r in recn]); tem = np.array([r in tef for r in recn]); R = fit_score(X[trm], y[trm], X[tem], y[tem])
        print("      " + "; ".join(f"{n} {a:.2f} (bal. {b:.2f}; lost against (b1) {B1[n] - a:+.2f})" for n, (a, b, _) in R.items()))

    # the paper's unit: 1 s samples, per-subcarrier mean and spread
    print("\n  1 s samples (the paper's unit), features per second: each subcarrier's mean and spread of the scaled amplitude (104); 'movement' = the spread only (52)")
    S, Ys, Ks, Rs = [], [], [], []
    for r in recs:
        d = D[r["name"]]; amp = np.abs(d["csi"].astype(np.complex128)); A = amp / amp.mean(1, keepdims=True)
        for k in range(60):
            i, j = np.searchsorted(d["t"], [k, k + 1])
            if j - i < 20: continue
            S.append(np.concatenate([A[i:j].std(0), A[i:j].mean(0)])); Ys.append(r["people"]); Ks.append(k); Rs.append(r["name"])
    S, Ys, Ks, Rs = np.array(S), np.array(Ys), np.array(Ks), np.array(Rs)
    for kind, cols in (("movement", slice(0, 52)), ("all", slice(0, 104))):
        tr, te = Ks < 54, Ks >= 54; R = fit_score(S[tr][:, cols], Ys[tr], S[te][:, cols], Ys[te])
        print(f"    [{kind}] inside each file, seconds 0-53 train, 54-59 test ({int(te.sum())} test samples, majority {np.max(np.bincount(Ys[te])) / te.sum():.2f}): " + "; ".join(f"{n} {a:.2f} (bal. {b:.2f})" for n, (a, b, _) in R.items()))
        s12 = (Ys == 1) | (Ys == 2); P = {n: np.empty(0) for n in MODELS}; YT = np.empty(0)
        for fo in sorted(set(Rs[s12])):
            trm, tem = s12 & (Rs != fo), s12 & (Rs == fo); R = fit_score(S[trm][:, cols], Ys[trm], S[tem][:, cols], Ys[tem]); YT = np.concatenate([YT, Ys[tem]])
            for n in MODELS: P[n] = np.concatenate([P[n], R[n][2]])
        print(f"    [{kind}] 1 vs 2, one file left out ({len(YT)} samples): " + "; ".join(f"{n} {np.mean(P[n] == YT):.2f}" for n in MODELS))
    print("\n  published (paper, Table V, original data, 4 classes, 1 s samples, first 90 % train / last 10 % test): CSI-BERT2 94.3 %, CSI-BERT 89.7 %, RNN 80.9 %, LSTM 80.7 %, CNN 69.7 %, MLP 56.8 %, WiGRUNT 49.5 %, Chen et al. 48.3 %")


if __name__ == "__main__":
    main()
