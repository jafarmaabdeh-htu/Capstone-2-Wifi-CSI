"""Read-only: each link's packets inside given time windows of a raw recording (compact "C," lines, format 4).

Per packet: 108 subcarriers sent as (imaginary, real) int8 pairs: LLTF k = -26..-1, +1..+26 (indices 0-51), then
HT-LTF k = -28..-1, +1..+28 (indices 52-107). Index 26 (LLTF k = +1) is unreliable and left out by the page.
"""
import base64
import bisect
from collections import defaultdict

import numpy as np

K108 = np.array(list(range(-26, 0)) + list(range(1, 27)) + list(range(-28, 0)) + list(range(1, 29)))
LTF = np.array([0] * 52 + [1] * 56)
GOOD = np.array([i for i in range(108) if i != 26])          # the page's 107 usable subcarriers


def load(raw_path, windows):
    """windows: [(key, t0, t1)] (may overlap). Returns {key: {tx: (t, seq, csi complex64 (n, 108))}}."""
    w = sorted(windows, key=lambda x: x[1])
    starts = [x[1] for x in w]
    span = max(x[2] - x[1] for x in w)
    buf = defaultdict(lambda: defaultdict(list))
    with open(raw_path, "rb") as fh:
        for line in fh:
            sp = line.find(b" ")
            if sp < 0 or line[sp + 1:sp + 3] != b"C,":
                continue
            try:
                t = float(line[:sp])
            except ValueError:
                continue
            i = bisect.bisect_right(starts, t) - 1
            hit = []
            while i >= 0 and w[i][1] >= t - span:
                if t <= w[i][2]:
                    hit.append(w[i][0])
                i -= 1
            if not hit:
                continue
            p = line[sp + 1:].split(b",", 7)
            try:
                tx, seq, y = int(p[1]), int(p[2]), base64.b64decode(p[7].split(b"*")[0])
            except Exception:
                continue
            if len(y) != 216:
                continue
            for key in hit:
                buf[key][tx].append((t, seq, y))
    out = {}
    for key, d in buf.items():
        out[key] = {}
        for tx, rows in d.items():
            rows.sort()
            t = np.array([r[0] for r in rows]); seq = np.array([r[1] for r in rows], dtype=np.int64)
            a = np.frombuffer(b"".join(r[2] for r in rows), dtype=np.int8).reshape(-1, 108, 2).astype(np.float32)
            out[key][tx] = (t, seq, (a[..., 1] + 1j * a[..., 0]).astype(np.complex64))
    return out


def norm_db(csi):
    """Per-packet normalised amplitude in dB over the 107 usable subcarriers (removes the receiver's gain)."""
    amp = np.abs(csi[:, GOOD]).astype(np.float64)
    m = amp.mean(1, keepdims=True)
    ok = m[:, 0] > 0
    return 20 * np.log10(np.maximum(amp[ok] / m[ok], 1e-3))


def grid(t, x, t0, t1, hz=10.0):
    """Mean of rows of x in bins of 1/hz s from t0 to t1; empty bins filled by linear interpolation."""
    n = int(round((t1 - t0) * hz))
    idx = np.floor((t - t0) * hz).astype(int)
    ok = (idx >= 0) & (idx < n)
    s = np.zeros((n, x.shape[1])); c = np.zeros(n)
    np.add.at(s, idx[ok], x[ok]); np.add.at(c, idx[ok], 1)
    have = c > 0
    g = np.full((n, x.shape[1]), np.nan); g[have] = s[have] / c[have, None]
    if have.sum() >= 2 and not have.all():
        xs = np.arange(n)
        for j in range(x.shape[1]):
            g[~have, j] = np.interp(xs[~have], xs[have], g[have, j])
    return g, float(have.mean())
