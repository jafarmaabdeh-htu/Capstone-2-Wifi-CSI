"""S8 / S8b (exploratory): what drives the per-packet smooth fluctuation of the amplitude shape across the band (shared
by both training fields, white in time), and yellow's two gain states.

Nobody-home recordings (the channel is fixed): 2026-12-21 #1, #2, #33 and 2026-12-20 22:25 #1, 300 s each.
Targets, per packet and field: the coefficients of the per-field normalised amplitude (minus its recording mean) on
cosine orders 1, 2, 3 across the band (orthonormal, orthogonal to the constant).
Predictors, per packet: the raw level of each field before normalisation (mean |H|), the legacy/HT level ratio, RSSI,
the noise floor, the packed flags (first_word_invalid, ...), the receiver timestamp gap to the link's previous packet,
the slope and the curvature of the per-packet phase across k (after unwrapping; slope = timing offset).
Explained share: fitted on the first half of a recording, scored on the second half (R^2 on held-out packets); discrete
or binned predictors by their bin means (steps), continuous ones also by a straight line; then fitted on one recording
and scored on another. Yellow: the mean shape per gain state (ratio below / above 0.78) and field, inside one recording.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_s8_jitter.py
"""
import base64, bisect, json, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import rawwin
G = rawwin.GOOD; K = rawwin.K108; LT = rawwin.LTF
FIELDS = {f: G[LT[G] == f][np.argsort(K[G[LT[G] == f]])] for f in (0, 1)}
NAME = {1: "orange", 2: "white", 3: "yellow"}; FN = {0: "legacy", 1: "HT"}


def load_full(raw_path, windows):
    """Like rawwin.load, also keeping the receiver timestamp, RSSI, noise floor and flags of each packet."""
    w = sorted(windows, key=lambda x: x[1]); starts = [x[1] for x in w]; span = max(x[2] - x[1] for x in w)
    buf = defaultdict(lambda: defaultdict(list))
    with open(raw_path, "rb") as fh:
        for line in fh:
            sp = line.find(b" ")
            if sp < 0 or line[sp + 1:sp + 3] != b"C,": continue
            try: t = float(line[:sp])
            except ValueError: continue
            i = bisect.bisect_right(starts, t) - 1; hit = []
            while i >= 0 and w[i][1] >= t - span:
                if t <= w[i][2]: hit.append(w[i][0])
                i -= 1
            if not hit: continue
            p = line[sp + 1:].split(b",", 7)
            try:
                tx, seq, rx_us, rssi, nf, fl = int(p[1]), int(p[2]), int(p[3]), int(p[4]), int(p[5]), int(p[6], 16); y = base64.b64decode(p[7].split(b"*")[0])
            except Exception: continue
            if len(y) != 216: continue
            for key in hit: buf[key][tx].append((t, seq, rx_us, rssi, nf, fl, y))
    out = {}
    for key, d in buf.items():
        out[key] = {}
        for tx, rows in d.items():
            rows.sort(key=lambda r: r[1])
            a = np.frombuffer(b"".join(r[6] for r in rows), dtype=np.int8).reshape(-1, 108, 2).astype(np.float32)
            out[key][tx] = dict(t=np.array([r[0] for r in rows]), seq=np.array([r[1] for r in rows], np.int64), rx_us=np.array([r[2] for r in rows], np.int64),
                                rssi=np.array([r[3] for r in rows], float), nf=np.array([r[4] for r in rows], float), fl=np.array([r[5] for r in rows], np.int64),
                                csi=(a[..., 1] + 1j * a[..., 0]).astype(np.complex64))
    return out


def basis(f):
    kk = K[FIELDS[f]].astype(float); x = (kk - kk.min()) / (kk.max() - kk.min()); n = len(kk)
    Q, _ = np.linalg.qr(np.column_stack([np.ones(n)] + [np.cos(np.pi * o * x) for o in (1, 2, 3)])); return Q[:, 1:]
BAS = {f: basis(f) for f in (0, 1)}


def packets(d):
    """Per packet: targets (field x order 1-3) and predictors."""
    csi = d["csi"]; out = {}
    for f in (0, 1):
        H = csi[:, FIELDS[f]].astype(np.complex128); amp = np.abs(H); lvl = amp.mean(1); a = amp / lvl[:, None]
        out[f"lvl{f}"] = lvl; out[f"y{f}"] = (a - a.mean(0)) @ BAS[f]
        kk = K[FIELDS[f]].astype(float); ph = np.unwrap(np.angle(H), axis=1); w = amp ** 2
        X = np.column_stack([np.ones_like(kk), kk, kk ** 2]); coef = np.array([np.linalg.lstsq(X * np.sqrt(wi)[:, None], phi * np.sqrt(wi), rcond=None)[0] for wi, phi in zip(w, ph)])
        out[f"slope{f}"] = coef[:, 1]; out[f"curv{f}"] = coef[:, 2]
    out["ratio"] = out["lvl0"] / out["lvl1"]; out["rssi"] = d["rssi"]; out["nf"] = d["nf"]; out["fwi"] = ((d["fl"] >> 3) & 1).astype(float)
    out["rxstate"] = ((d["fl"] >> 4) & 1).astype(float); g = np.diff(d["rx_us"]).astype(float); out["gap"] = np.concatenate([[np.median(g)], g])
    return out


def r2_steps(xtr, ytr, xte, yte, nb=8, discrete=False):
    """Held-out R^2 of a step function of x (bins from the training quantiles, or the distinct values)."""
    if discrete:
        vals = np.unique(xtr); bins = None
        idx_tr = np.searchsorted(vals, xtr); idx_te = np.clip(np.searchsorted(vals, xte), 0, len(vals) - 1); nbin = len(vals)
    else:
        edges = np.unique(np.quantile(xtr, np.linspace(0, 1, nb + 1)[1:-1])); idx_tr = np.searchsorted(edges, xtr); idx_te = np.searchsorted(edges, xte); nbin = len(edges) + 1
    mu = np.array([ytr[idx_tr == b].mean(0) if np.any(idx_tr == b) else ytr.mean(0) for b in range(nbin)])
    pred = mu[np.clip(idx_te, 0, nbin - 1)]; yc = yte - ytr.mean(0)
    return 1 - ((yte - pred) ** 2).sum(0) / np.maximum((yc ** 2).sum(0), 1e-30)


def r2_line(xtr, ytr, xte, yte):
    X = np.column_stack([np.ones(len(xtr)), xtr]); b = np.linalg.lstsq(X, ytr, rcond=None)[0]; pred = np.column_stack([np.ones(len(xte)), xte]) @ b
    return 1 - ((yte - pred) ** 2).sum(0) / np.maximum(((yte - ytr.mean(0)) ** 2).sum(0), 1e-30)


RECS = [("2026-12-21_223210", 1), ("2026-12-21_223210", 2), ("2026-12-21_223210", 33), ("2026-12-20_222340", 1)]
data = {}
for st in sorted({s for s, _ in RECS}):
    side = json.loads((ROOT / f"phase1/data/{st}_session.json").read_text()); segs = {g["id"]: g for g in side["segments"]}
    wins = [(f"{st}|{i}", segs[i]["t_start"] + 30, segs[i]["t_stop"]) for s, i in RECS if s == st]
    for key, v in load_full(ROOT / f"phase1/data/{st}_session.csi.txt", wins).items(): data[key] = v
P = {key: {tx: packets(d) for tx, d in v.items()} for key, v in data.items()}

print("raw levels before the scaling, per link (21 Dec #33, nobody home): distinct values and the spread")
for tx in (1, 2, 3):
    p = P["2026-12-21_223210|33"][tx]
    for f in (0, 1):
        l = p[f"lvl{f}"]; db = 20 * np.log10(l); hist, edges = np.histogram(db, bins=40)
        peaks = [f"{(edges[i] + edges[i + 1]) / 2:.1f}" for i in range(1, 39) if hist[i] > hist[i - 1] and hist[i] >= hist[i + 1] and hist[i] > 0.03 * len(db)]
        print(f"  {NAME[tx]:6s} {FN[f]:6s}: level {np.median(db):.1f} dB (5-95 % {np.percentile(db, 5):.1f} to {np.percentile(db, 95):.1f}); histogram peaks at {', '.join(peaks)} dB")
    r = p["ratio"]; print(f"  {NAME[tx]:6s} ratio legacy/HT: 5/25/50/75/95 % " + " ".join(f"{v:.2f}" for v in np.percentile(r, [5, 25, 50, 75, 95])) + f"; share above 0.78 {np.mean(r > 0.78):.2f}; "
          f"RSSI values {sorted(set(p['rssi'].astype(int)))[:12]}; noise floor {sorted(set(p['nf'].astype(int)))}; first_word_invalid share {p['fwi'].mean():.2f}; rx_state set {p['rxstate'].mean():.2f}")

PRED = [("lvl0", "steps"), ("lvl1", "steps"), ("ratio", "steps"), ("rssi", "discrete"), ("nf", "discrete"), ("fwi", "discrete"), ("gap", "steps"),
        ("slope0", "steps"), ("slope1", "steps"), ("curv0", "steps"), ("curv1", "steps")]
print("\nheld-out share of the order-1/2/3 coefficients explained (R^2, fitted on the first half of the recording, scored on the second half), median over the four recordings")
for tx in (1, 2, 3):
    print(f"  {NAME[tx]}")
    for f in (0, 1):
        line = []
        for name, kind in PRED:
            vals = []
            for key in P:
                p = P[key][tx]; n = len(p[name]); h = n // 2; x = p[name]; y = p[f"y{f}"]
                if np.std(x[:h]) == 0: vals.append(np.zeros(3)); continue
                vals.append(r2_steps(x[:h], y[:h], x[h:], y[h:], discrete=(kind == "discrete")))
            v = np.median(vals, 0); line.append(f"{name} {' '.join(f'{100 * max(z, -9.99):.0f}' for z in v)}")
        print(f"    {FN[f]:6s} target orders 1/2/3, % explained: " + " | ".join(line))
    # all predictors together (steps on the two levels jointly + lines on the rest)
    for f in (0, 1):
        vals = []
        for key in P:
            p = P[key][tx]; n = len(p["lvl0"]); h = n // 2
            Xc = np.column_stack([p[k] for k in ("ratio", "rssi", "gap", "slope0", "slope1", "curv0", "curv1")] + [np.log(p["lvl0"]), np.log(p["lvl1"])])
            Xc = (Xc - Xc[:h].mean(0)) / np.maximum(Xc[:h].std(0), 1e-12); X = np.column_stack([np.ones(n), Xc, Xc ** 2])
            y = p[f"y{f}"]; b = np.linalg.lstsq(X[:h], y[:h], rcond=None)[0]; pred = X[h:] @ b
            vals.append(1 - ((y[h:] - pred) ** 2).sum(0) / ((y[h:] - y[:h].mean(0)) ** 2).sum(0))
        print(f"    {FN[f]:6s} all predictors together (quadratic), % explained orders 1/2/3: " + " ".join(f"{100 * z:.0f}" for z in np.median(vals, 0)))
    # transfer: fitted on #1 of 21 Dec, scored on #33
    p1, p3 = P["2026-12-21_223210|1"][tx], P["2026-12-21_223210|33"][tx]
    for f in (0, 1):
        best = []
        for name, kind in PRED:
            if np.std(p1[name]) == 0: continue
            best.append((np.mean(r2_steps(p1[name], p1[f"y{f}"], p3[name], p3[f"y{f}"], discrete=(kind == "discrete"))), name))
        best.sort(reverse=True)
        print(f"    {FN[f]:6s} fitted on 21 Dec #1, scored on #33: best predictors " + ", ".join(f"{n} {100 * v:.0f} %" for v, n in best[:3]))

print("\nshare of each field's normalised amplitude variance in orders 1-3 (per packet, nobody home), and the shared part between the fields")
for tx in (1, 2, 3):
    p = P["2026-12-21_223210|33"][tx]
    c = [np.corrcoef(p["y0"][:, o], p["y1"][:, o])[0, 1] for o in range(3)]
    print(f"  {NAME[tx]:6s}: legacy x HT correlation of orders 1/2/3: " + " ".join(f"{v:+.2f}" for v in c) + "; their lag-1 autocorrelation (HT): " + " ".join(f"{np.corrcoef(p['y1'][:-1, o], p['y1'][1:, o])[0, 1]:+.2f}" for o in range(3)))

print("\nyellow's two gain states inside one recording (21 Dec #33): mean shape per state and field")
d = data["2026-12-21_223210|33"][3]; p = P["2026-12-21_223210|33"][3]; up = p["ratio"] > 0.78
for f in (0, 1):
    amp = np.abs(d["csi"][:, FIELDS[f]]).astype(float); a = amp / amp.mean(1, keepdims=True)
    m0, m1 = a[~up].mean(0), a[up].mean(0); diff = 20 * np.log10(m1 / m0)
    print(f"  {FN[f]:6s}: packets lower state {np.sum(~up)}, upper {np.sum(up)}; shape difference upper - lower in dB: RMS {np.sqrt(np.mean(diff ** 2)):.2f}, range {diff.min():+.2f} to {diff.max():+.2f}; "
          f"projection of the difference on orders 1-3 holds {100 * np.sum(((m1 - m0) @ BAS[f]) ** 2) / np.sum((m1 - m0 - (m1 - m0).mean()) ** 2):.0f} % of it; "
          f"raw level lower/upper {20 * np.log10(np.median(amp.mean(1)[~up])):.1f}/{20 * np.log10(np.median(amp.mean(1)[up])):.1f} dB")
    print(f"     difference per subcarrier from the lowest k up (dB): " + " ".join(f"{v:+.1f}" for v in diff[::4]))
