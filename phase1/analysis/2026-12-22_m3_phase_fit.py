"""M3 as specified (exploratory; six measures reported, none selected): phase by a straight-line fit across subcarriers.
Per packet and training field: phase unwrapped across subcarriers, an amplitude-weighted straight line (offset and
timing slope) removed, the residual kept; subcarriers whose window-mean amplitude is under 0.3 of the field's mean are
dropped. Measures, each plain and with the smooth projection (cosines of orders 1-3 per field): (i) per-field amplitude,
(ii) residual phase (4 Hz block circular means), (iii) both together (the phase-corrected complex value relative to its
window mean, in-phase and quadrature as two series per subcarrier). Statistic: the slow statistic (high-pass 0.08 Hz,
lag-1, mean over series), best of 3 links. Windows (fixed): 30-100 s after each start, nobody-home chunks [30, 100] and
[140, 210] s. Outcomes: sitting and lying against nobody home (AUC, steps above the highest nobody-home value); for lying,
Study 2b's peak test on the residual phase; usability: packet-to-packet noise of the residual phase against the
amplitude's, and legacy against HT agreement."""
import importlib.util, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import rawwin
spec = importlib.util.spec_from_file_location("nt", ROOT / "phase1/analysis/2026-12-22_night_tracker_rule.py"); nt = importlib.util.module_from_spec(spec); spec.loader.exec_module(nt)
spec2 = importlib.util.spec_from_file_location("mm", ROOT / "phase1/analysis/2026-12-22_m_noise_anatomy.py"); mm = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(mm)
STAMP = "2026-12-21_223210"; G = rawwin.GOOD; K = rawwin.K108[G]; LF = rawwin.LTF[G]
d = nt.load(Path(sys.argv[1]) / f"rawtrace_{STAMP}.npz")
_, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{STAMP}_session.json")
OWN = ("Room A", "Room B", "Room C"); items = []
for g in segs:
    if g["kind"] == "teach" and g["id"] not in rep and g["act"] in ("sitting", "lying", "standing") and g["place"] in OWN and g["t_stop"] - g["t_start"] >= 119:
        items.append((g["act"], str(g["id"]), g["t_start"] + 30, g["t_start"] + 100))
    if g["kind"] in ("baseline", "test"):
        items += [("empty", f"{g['id']}_{x}", g["t_start"] + x, g["t_start"] + y) for x, y in ((30, 100), (140, 210))]
data = rawwin.load(ROOT / f"phase1/data/{STAMP}_session.csi.txt", [(k, a, b) for _, k, a, b in items])
def blocks(t, X, a, b):
    bi = np.floor(t / 0.25).astype(np.int64); sel = (bi >= int(np.ceil(a / 0.25))) & (bi < int(np.floor(b / 0.25))); idx = bi[sel]
    _, start = np.unique(idx, return_index=True)
    return np.add.reduceat(X[sel], start, axis=0) / np.diff(np.append(start, len(idx)))[:, None]
def slow(X):
    X = X - X.mean(0); f = np.fft.rfftfreq(len(X), 0.25); F = np.fft.rfft(X, axis=0); F[f < 0.08] = 0; X = np.fft.irfft(F, n=len(X), axis=0)
    return float(np.mean((X[:-1] * X[1:]).sum(0) / np.maximum((X ** 2).sum(0), 1e-12)))
def basis(cols):                         # cosines of orders 1-3 per field, over the kept columns
    out = []
    for f in (0, 1):
        m = LF[cols] == f; kk = K[cols][m]; x = (kk - kk.min()) / max(kk.max() - kk.min(), 1)
        for o in (1, 2, 3):
            v = np.zeros(len(cols)); v[m] = np.cos(np.pi * o * x); out.append(v)
    Q, _ = np.linalg.qr(np.column_stack(out)); return Q
def link_measures(t, seq, csi, a, b):
    H = csi[:, G].astype(np.complex128); amp = np.abs(H); keep = np.ones(len(G), bool)
    for f in (0, 1):
        m = LF == f; mu = amp[:, m].mean(0); keep[np.where(m)[0][mu < 0.3 * mu.mean()]] = False
    cols = np.where(keep)[0]
    A = amp.copy(); Hc = H.copy(); resid = np.zeros_like(amp)
    for f in (0, 1):
        m = np.where((LF == f) & keep)[0]
        A[:, m] /= np.maximum(A[:, m].mean(1, keepdims=True), 1e-9)
        ph = np.unwrap(np.angle(H[:, m]), axis=1); k = K[m].astype(float); w = amp[:, m] ** 2
        sw = w.sum(1); kx = (w * k).sum(1) / sw; px = (w * ph).sum(1) / sw
        slope = (w * (k - kx[:, None]) * (ph - px[:, None])).sum(1) / np.maximum((w * (k - kx[:, None]) ** 2).sum(1), 1e-12)
        fit = px[:, None] + slope[:, None] * (k - kx[:, None]); resid[:, m] = ph - fit
        Hc[:, m] = H[:, m] * np.exp(-1j * fit)
    Z = Hc[:, cols] / np.mean(Hc[:, cols], 0)                       # complex value relative to its window mean
    U = np.exp(1j * resid[:, cols]); Bph = np.angle(blocks(t, U, a, b))
    Bamp = blocks(t, A[:, cols], a, b); Bz = blocks(t, Z, a, b); Biq = np.concatenate([Bz.real, Bz.imag], 1)
    P = basis(cols)
    out = {"amp": slow(Bamp), "amp_proj": slow(Bamp @ P), "phase": slow(Bph), "phase_proj": slow(Bph @ P),
           "both": slow(Biq), "both_proj": slow(np.concatenate([Bz.real @ P, Bz.imag @ P], 1))}
    p = np.where(np.diff(seq) == 1)[0]
    dph = np.angle(U[p + 1] * np.conj(U[p])); da = A[p + 1][:, cols] - A[p][:, cols]
    out["noise_phase_db"] = 10 * np.log10(np.mean(dph ** 2) / 2); out["noise_amp_db"] = 10 * np.log10(np.mean(da ** 2) / 2)
    pairs = [(np.where((LF[cols] == 0) & (K[cols] == kk))[0], np.where((LF[cols] == 1) & (K[cols] == kk))[0]) for kk in range(-26, 27)]
    pairs = [(x[0], y[0]) for x, y in pairs if len(x) and len(y)]
    out["field_agree"] = float(np.median([np.corrcoef(dph[:, x], dph[:, y])[0, 1] for x, y in pairs])) if pairs else np.nan
    return out, Bph
res = {}
for lab, k, a, b in items:
    per = []
    for tx in (1, 2, 3):
        t, seq, csi = data[k][tx]
        if len(t) < 1000: continue
        per.append(link_measures(t, seq, csi, a, b))
    res[(lab, k)] = per
names = ("amp", "amp_proj", "phase", "phase_proj", "both", "both_proj")
best = lambda per, n: max(x[0][n] for x in per)
E = {n: [best(per, n) for (lab, _), per in res.items() if lab == "empty"] for n in names}
def auc(p, q): return float(np.mean([(x > y) + 0.5 * (x == y) for x in p for y in q]))
allw = [x[0] for per in res.values() for x in per]
print(f"usability: packet-to-packet noise, residual phase {np.median([x['noise_phase_db'] for x in allw]):.1f} dB re 1 rad^2 against per-field amplitude "
      f"{np.median([x['noise_amp_db'] for x in allw]):.1f} dB re the resting level; legacy against HT residual-phase changes, same subcarrier: correlation median {np.median([x['field_agree'] for x in allw]):+.2f}")
for lab in ("sitting", "lying", "standing"):
    V = {n: [best(per, n) for (l, _), per in res.items() if l == lab] for n in names}
    print(f"  {lab:8s}: " + "; ".join(f"{n} AUC {auc(V[n], E[n]):.2f} ({sum(v > max(E[n]) for v in V[n])}/{len(V[n])} above)" for n in names))
# SMARS-style peak test on the residual phase for lying (10 Hz would be better; the 4 Hz block angles are used: lags 2-7.5 s = 8-30 blocks)
def peak(Bph):
    X = Bph - Bph.mean(0); X -= np.outer(np.arange(len(X)) - (len(X) - 1) / 2, ((np.arange(len(X)) - (len(X) - 1) / 2) @ X) / np.sum((np.arange(len(X)) - (len(X) - 1) / 2) ** 2))
    den = (X ** 2).sum(0); R = np.array([(X[:len(X) - L] * X[L:]).sum(0) / np.maximum(den, 1e-12) for L in range(0, 31)])
    w = R[1]; pos = w > 0
    if not pos.any(): return -1.0
    C = (R[:, pos] * w[pos]).sum(1) / w[pos].sum()
    for L in range(8, 30):
        if C[L] > C[L - 1] and C[L] >= C[L + 1]: return float(C[L])
    return -1.0
pk = {lab: [max(peak(x[1]) for x in per) for (l, _), per in res.items() if l == lab] for lab in ("lying", "empty", "sitting")}
print(f"  lying, peak test on the residual phase (first peak of the combined autocorrelation at 2-7.5 s): AUC vs nobody home {auc(pk['lying'], pk['empty']):.2f}; sitting {auc(pk['sitting'], pk['empty']):.2f}")
