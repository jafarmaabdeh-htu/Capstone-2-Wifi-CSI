"""Rebuild a raw-stream trace with PER-FIELD normalisation (each training field of a packet divided by its own mean, as
the page's parse_record does), from the per-packet cache. Same format as 2026-12-22_raw_trace.py: the ticks, packet loss,
slow-variation columns and metadata are copied from the joint-normalisation trace; the fast lag-1 per tick (last 2 s) and
the 4 Hz blocks are recomputed.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_perfield_trace.py OLD_TRACE.npz CACHE_DIR STAMP OUT.npz
"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import ampcache, rawwin
LF = rawwin.LTF[rawwin.GOOD]
old, cache, stamp, out = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4])
z = np.load(old); T = z["t"]; c = ampcache.load(cache, stamp)
fast = np.full((len(T), 3), np.nan); Bs = {}
for k in range(3):
    t, seq, _, amp = c[k + 1]; t = np.asarray(t); seq = np.asarray(seq)
    A = np.empty(amp.shape, dtype=np.float32)
    for s in range(0, len(t), 200000):
        a = np.asarray(amp[s:s + 200000], dtype=np.float32)
        for f in (0, 1):
            m = LF == f; a[:, m] = a[:, m] / np.maximum(a[:, m].mean(1, keepdims=True), 1e-9)
        A[s:s + 200000] = a
    i1 = np.searchsorted(t, T, side="right"); i0 = np.searchsorted(t, T - 2.0, side="right")
    for n, (i, j) in enumerate(zip(i0, i1)):
        if j - i < 60:
            continue
        q = seq[i:j]
        if (np.diff(q) <= 0).any():                                   # a reset sequence number: keep the part after it
            cut = np.where(np.diff(q) <= 0)[0][-1] + 1; i += cut; q = seq[i:j]
            if j - i < 60:
                continue
        x = A[i:j].astype(np.float64); x -= x.mean(0); tt = (q - q.mean()).astype(float); den = tt @ tt
        if den > 0:
            x -= np.outer(tt, (tt @ x) / den)
        p = np.where(np.diff(q) == 1)[0]
        if len(p) < 30:
            continue
        var = (x ** 2).mean(0); fast[n, k] = np.mean((x[p] * x[p + 1]).mean(0) / np.maximum(var, 1e-12))
    bi = np.floor(t / 0.25).astype(np.int64); u, start = np.unique(bi, return_index=True)
    Bs[k] = (u, np.add.reduceat(A, start, axis=0) / np.diff(np.append(start, len(bi)))[:, None])
    print(f"TX{k + 1}: fast done, {len(u)} blocks")
allb = np.unique(np.concatenate([Bs[k][0] for k in range(3)])); pos = {b: i for i, b in enumerate(allb)}
B = np.full((len(allb), 3, len(rawwin.GOOD)), np.nan, dtype=np.float32)
for k in range(3):
    u, v = Bs[k]; B[np.searchsorted(allb, u), k] = v
np.savez_compressed(out, t=T, fast=fast, svar=z["svar"], loss=z["loss"], base_med=z["base_med"], tb=allb * 0.25, B=B, meta=z["meta"])
print(f"{stamp}: {len(T)} ticks -> {out}")
