"""S5c stage 1 (exploratory): the lag-1 covariance across subcarriers per window, link and field, at two time scales,
with time-shuffled copies, for the plane-share presence test.

Windows: the cold-start study's windows (pf_j1.json: 50 s; walking, standing, sitting, lying, nobody home; four
sessions) and, on 2026-12-21, 30-100 s after the start of the sitting, lying and standing steps and the nobody-home
chunks [30, 100] and [140, 210] s.
Per window, link and field: the static shape s and non-linear static phase th (as in S5); (a) packet rate: y = (a - 3 s
moving mean) / s, lag-1 covariance over consecutive packets, and the same after shuffling the packet order; (b) slow:
4 Hz block means of a / s, FFT high-pass at 0.08 Hz, lag-1 covariance over consecutive blocks, and the same after
shuffling the block order (shuffle, then high-pass). Also the packet loss and the share of packets whose
legacy-to-HT level ratio is above 0.78 (yellow's upper gain state sits near 1.05, the lower near 0.52).

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_s5c_extract.py PF_J1_JSON OUT_DIR
"""
import json, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import rawwin, corrections
G = rawwin.GOOD; K = rawwin.K108; LT = rawwin.LTF
FIELDS = {f: G[LT[G] == f][np.argsort(K[G[LT[G] == f]])] for f in (0, 1)}
J = json.loads(Path(sys.argv[1]).read_text()); OUT = Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)


def windows():
    W = [dict(stamp=w["stamp"], label=w["label"], a=w["a"], b=w["b"], set="j1", sid=w.get("sid"), room=w.get("room")) for w in J["windows"] if not w["label"].startswith("replaced")]
    st = "2026-12-21_223210"; side_p = ROOT / f"phase1/data/{st}_session.json"; side = json.loads(side_p.read_text())
    corr = corrections.load(side_p); rep = corrections.replaced(corr); relab = {r["segment"]: r["corrected"] for r in corr.get("relabel", []) if r.get("field") == "activity"}
    for g in side["segments"]:
        if g.get("deleted") or g["id"] in rep: continue
        act = relab.get(g["id"], g.get("activity")); t0 = g["t_start"]
        if g["kind"] in ("baseline", "test"):
            W += [dict(stamp=st, label="empty", a=t0 + x, b=t0 + y, set="70s", sid=g["id"], room=None) for x, y in ((30, 100), (140, 210))]
        elif g["kind"] == "teach" and act in ("sitting", "lying", "standing") and g["t_stop"] - t0 >= 119 and g.get("place") in ("Room A", "Room B", "Room C"):
            W.append(dict(stamp=st, label=act, a=t0 + 30, b=t0 + 100, set="70s", sid=g["id"], room=g.get("place")))
    return W


def moving_mean(x, w=301):
    c = np.cumsum(np.vstack([np.zeros((1, x.shape[1])), x]), 0); n = len(x); h = w // 2
    lo = np.clip(np.arange(n) - h, 0, n); hi = np.clip(np.arange(n) + h + 1, 0, n)
    return (c[hi] - c[lo]) / (hi - lo)[:, None]


def wline(kk, ph, w):
    sw = w.sum(-1, keepdims=True); kx = (w * kk).sum(-1, keepdims=True) / sw; px = (w * ph).sum(-1, keepdims=True) / sw
    sl = (w * (kk - kx) * (ph - px)).sum(-1, keepdims=True) / np.maximum((w * (kk - kx) ** 2).sum(-1, keepdims=True), 1e-12)
    return ph - px - sl * (kk - kx)


def highpass(X, dt=0.25, fc=0.08):
    X = X - X.mean(0); f = np.fft.rfftfreq(len(X), dt); F = np.fft.rfft(X, axis=0); F[f < fc] = 0
    return np.fft.irfft(F, n=len(X), axis=0)


def lag1(Y):
    C = (Y[:-1].T @ Y[1:]) / max(len(Y) - 1, 1); return (C + C.T) / 2


def field(t, seq, csi, cols, a0, b0, rng):
    H = csi[:, cols].astype(np.complex128); amp = np.abs(H); kk = K[cols].astype(float)
    a = amp / amp.mean(1, keepdims=True); s = a.mean(0); s = s / s.mean()
    res = wline(kk[None, :], np.unwrap(np.angle(H), axis=1), amp ** 2); m = (amp * np.exp(1j * res)).mean(0)
    th = wline(kk, np.unwrap(np.angle(m)), np.abs(m) ** 2)
    y = (a - moving_mean(a)) / s; p = np.where(np.diff(seq) == 1)[0]
    Ca = (y[p].T @ y[p + 1]) / max(len(p), 1); Ca = (Ca + Ca.T) / 2
    ys = y[rng.permutation(len(y))]; Cas = lag1(ys)
    bi = np.floor(t / 0.25).astype(np.int64); sel = (bi >= int(np.ceil(a0 / 0.25))) & (bi < int(np.floor(b0 / 0.25)))
    idx = bi[sel]; _, start = np.unique(idx, return_index=True)
    X = np.add.reduceat(a[sel], start, axis=0) / np.diff(np.append(start, len(idx)))[:, None] / s
    Cb = lag1(highpass(X)); Cbs = lag1(highpass(X[rng.permutation(len(X))]))
    return dict(s=s, th=th, Ca=Ca, Cas=Cas, Cb=Cb, Cbs=Cbs, nb=len(X))


def run(stamp):
    rng = np.random.default_rng(11)
    W = [w for w in windows() if w["stamp"] == stamp]
    data = rawwin.load(ROOT / f"phase1/data/{stamp}_session.csi.txt", [(str(i), w["a"], w["b"]) for i, w in enumerate(W)])
    rows = []
    for i, w in enumerate(W):
        for tx, (t, seq, csi) in data.get(str(i), {}).items():
            if len(t) < 1000: continue
            seq = np.asarray(seq).astype(np.int64); o = np.argsort(seq, kind="stable"); t, seq, csi = np.asarray(t)[o], seq[o], csi[o]
            keep = np.concatenate([[True], np.diff(seq) > 0]); t, seq, csi = t[keep], seq[keep], csi[keep]
            amp = np.abs(csi); ok = (amp[:, FIELDS[0]].mean(1) > 0) & (amp[:, FIELDS[1]].mean(1) > 0) & np.isfinite(amp).all(1)
            t, seq, csi, amp = t[ok], seq[ok], csi[ok], amp[ok]
            ratio = amp[:, FIELDS[0]].mean(1) / amp[:, FIELDS[1]].mean(1)
            r = dict(w, tx=int(tx), loss=float(1 - len(seq) / max(seq[-1] - seq[0] + 1, 1)), upper=float(np.mean(ratio > 0.78)), ratio_med=float(np.median(ratio)))
            for f in (0, 1):
                r[f] = field(t, seq, csi, FIELDS[f], w["a"], w["b"], rng)
            rows.append(r)
    np.save(OUT / f"s5c_{stamp}.npy", np.array(rows, dtype=object), allow_pickle=True)
    return stamp, len(W), len(rows)


if __name__ == "__main__":
    with Pool(4) as pool:
        for st, nw, nr in pool.imap_unordered(run, sorted({w["stamp"] for w in windows()})):
            print(st, nw, "windows,", nr, "link-windows", flush=True)
