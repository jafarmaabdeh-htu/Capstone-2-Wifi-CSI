"""S5 stage 1 (exploratory): per link-window and training field, the quantities the excess-path fit needs, so the fit
can be redone without reading the raw files again.

For every window: per-packet per-field normalised amplitude a (each field divided by its own mean, the page's way); the
static shape s(f) = window mean of a (scaled to mean 1); the static non-linear phase th_meas(f) (per packet: phase
unwrapped across k, a power-weighted line removed, the aligned channel averaged over the window, its angle, a weighted
line removed again); y = (a - its 3 s moving mean) / s, the relative change above about 0.3 Hz; the lag-1 (one packet)
covariance of y across subcarriers (symmetrised) for the whole window and for each half; and R(k), the subcarrier-pooled
autocorrelation of y at lags of 1-100 packets on the sequence-number grid.

Windows: nobody-home (static states), walking and standing steps (10-60 s after the start), and 22:23's blind tests
with a person (5-55 s), from the four sessions of 20 and 21 December.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_s5_extract.py OUT_DIR
"""
import json, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import rawwin, corrections
G = rawwin.GOOD; K = rawwin.K108; LT = rawwin.LTF
FIELDS = {f: G[LT[G] == f][np.argsort(K[G[LT[G] == f]])] for f in (0, 1)}
STAMPS = ["2026-12-20_013941", "2026-12-20_020702", "2026-12-20_222340", "2026-12-21_223210"]
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
NLAG = 100


def windows_for(st):
    side_p = ROOT / f"phase1/data/{st}_session.json"; side = json.loads(side_p.read_text())
    corr = corrections.load(side_p); rep = corrections.replaced(corr); relab = {r["segment"]: r["corrected"] for r in corr.get("relabel", []) if r.get("field") == "activity"}
    out = []
    for g in side["segments"]:
        if g.get("deleted") or g.get("t_start") is None or g["id"] in rep: continue
        t0, dur = g["t_start"], g["t_stop"] - g["t_start"]; act = relab.get(g["id"], g.get("activity"))
        meta = dict(st=st, id=g["id"], kind=g["kind"], place=g.get("place"), act=act, truth=g.get("truth"), mark=g.get("mark"),
                    mark_dist=(list(g["mark_dist"].values())[0] if g.get("mark_dist") else None))
        if g["kind"] == "baseline" or (g["kind"] == "test" and g.get("truth") == "Empty"):
            if dur >= 200:
                out += [(dict(meta, role="empty", part="a"), t0 + 30, t0 + 90), (dict(meta, role="empty", part="b"), t0 + 150, t0 + 210)]
            else:
                out.append((dict(meta, role="empty", part="a"), t0, t0 + 60))
        elif g["kind"] == "teach" and act in ("walking", "standing") and dur >= 59:
            out.append((dict(meta, role=act, part="a"), t0 + 10, t0 + 60))
        elif g["kind"] == "test" and g.get("truth") not in (None, "Empty"):
            out.append((dict(meta, role="test", part="a", place=g.get("truth")), t0 + 5, t0 + 55))
    return out


def moving_mean(x, w=301):
    c = np.cumsum(np.vstack([np.zeros((1, x.shape[1])), x]), 0); n = len(x); h = w // 2
    lo = np.clip(np.arange(n) - h, 0, n); hi = np.clip(np.arange(n) + h + 1, 0, n)
    return (c[hi] - c[lo]) / (hi - lo)[:, None]


def wline(kk, ph, w):
    sw = w.sum(-1, keepdims=True); kx = (w * kk).sum(-1, keepdims=True) / sw; px = (w * ph).sum(-1, keepdims=True) / sw
    sl = (w * (kk - kx) * (ph - px)).sum(-1, keepdims=True) / np.maximum((w * (kk - kx) ** 2).sum(-1, keepdims=True), 1e-12)
    return ph - px - sl * (kk - kx)


def field_stats(seq, csi, cols):
    H = csi[:, cols].astype(np.complex128); amp = np.abs(H); ok = np.isfinite(amp).all(1) & (amp.mean(1) > 0)
    H, amp, seq = H[ok], amp[ok], seq[ok]; kk = K[cols].astype(float)
    a = amp / amp.mean(1, keepdims=True); s = a.mean(0); s = s / s.mean()
    res = wline(kk[None, :], np.unwrap(np.angle(H), axis=1), amp ** 2)
    m = (amp * np.exp(1j * res)).mean(0); th = wline(kk, np.unwrap(np.angle(m)), np.abs(m) ** 2)
    y = (a - moving_mean(a)) / s
    p = np.where(np.diff(seq) == 1)[0]
    def c1(idx):
        C = (y[idx].T @ y[idx + 1]) / max(len(idx), 1); return (C + C.T) / 2
    half = len(y) // 2
    C = c1(p); Ca = c1(p[p < half - 1]); Cb = c1(p[p >= half])
    # autocorrelation on the sequence grid
    q = (seq - seq[0]).astype(np.int64); n = int(q[-1]) + 1; Y = np.zeros((n, y.shape[1])); M = np.zeros(n, bool); Y[q] = y; M[q] = True
    R = np.zeros(NLAG + 1)
    for k in range(NLAG + 1):
        mm = M[:n - k] & M[k:]; R[k] = (Y[:n - k][mm] * Y[k:][mm]).sum() / max(mm.sum(), 1)
    return dict(s=s, th=th, C=C, Ca=Ca, Cb=Cb, R=R / max(R[0], 1e-12), var=float(R[0]), n=int(len(y)), npairs=int(len(p)))


def run(st):
    W = windows_for(st)
    data = rawwin.load(ROOT / f"phase1/data/{st}_session.csi.txt", [(str(i), a, b) for i, (_, a, b) in enumerate(W)])
    rows = []
    for i, (meta, a, b) in enumerate(W):
        for tx, (t, seq, csi) in data.get(str(i), {}).items():
            if len(t) < 2000: continue
            seq = np.asarray(seq).astype(np.int64); o = np.argsort(seq, kind="stable"); seq, csi = seq[o], csi[o]
            keep = np.concatenate([[True], np.diff(seq) > 0]); seq, csi = seq[keep], csi[keep]
            r = dict(meta, tx=int(tx), a=a, b=b)
            for f in (0, 1):
                r[f] = field_stats(seq, csi, FIELDS[f])
            rows.append(r)
    np.save(OUT / f"s5_{st}.npy", np.array(rows, dtype=object), allow_pickle=True)
    return st, len(W), len(rows)


if __name__ == "__main__":
    with Pool(4) as pool:
        for st, nw, nr in pool.imap_unordered(run, STAMPS):
            print(st, nw, "windows,", nr, "link-windows", flush=True)
