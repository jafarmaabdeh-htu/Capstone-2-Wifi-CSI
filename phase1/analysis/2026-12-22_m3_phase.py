"""M3 (exploratory, counted): phase as a second look at a resting person, single antenna. Per link and packet, the
ratio of adjacent subcarriers inside one training field (R = H[k+1] / H[k]; cancels the packet's common phase and gain,
after SA-WiSense), its phase relative to the packet's mean over the field's pairs (removes the timing slope common to all
pairs); per pair the 4 Hz block mean of exp(i phase), its angle as the series; the slow statistic (high-pass 0.08 Hz,
lag-1, mean over pairs), best of 3 links. Windows: tonight's sitting, lying and standing steps and the nobody-home chunks,
85 s with the settling removed (as the sitting checks). Compared with the per-field amplitude statistic (plain) and their
combination (the larger of the two z against the nobody-home chunks). Also the white floor of the cleaned phase."""
import importlib.util, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import rawwin
spec = importlib.util.spec_from_file_location("nt", ROOT / "phase1/analysis/2026-12-22_night_tracker_rule.py"); nt = importlib.util.module_from_spec(spec); spec.loader.exec_module(nt)
STAMP = "2026-12-21_223210"; G = rawwin.GOOD; K = rawwin.K108; F = rawwin.LTF
pairs = [(G[j], G[j + 1]) for j in range(len(G) - 1) if G[j + 1] - G[j] == 1 and F[G[j]] == F[G[j + 1]] and K[G[j + 1]] - K[G[j]] == 1]
fieldof = np.array([F[a] for a, _ in pairs])
d = nt.load(Path(sys.argv[1]) / f"rawtrace_{STAMP}.npz")
_, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{STAMP}_session.json")
OWN = ("Room A", "Room B", "Room C")
items = []
for g in segs:
    if g["kind"] == "teach" and g["id"] not in rep and g["act"] in ("sitting", "lying", "standing") and g["place"] in OWN and g["t_stop"] - g["t_start"] >= 119:
        items.append((g["act"], g["id"], g["t_start"] + 30, g["t_stop"] - 5))
    if g["kind"] in ("baseline", "test"):
        items += [("empty", (g["id"], x), g["t_start"] + x, g["t_start"] + y) for x, y in ((30, 115), (140, 225))]
data = rawwin.load(ROOT / f"phase1/data/{STAMP}_session.csi.txt", [(str(k), a, b) for _, k, a, b in items])
def blocks(t, X, a, b):
    bi = np.floor(t / 0.25).astype(np.int64); sel = (bi >= int(np.ceil(a / 0.25))) & (bi < int(np.floor(b / 0.25))); idx = bi[sel]
    _, start = np.unique(idx, return_index=True)
    return np.add.reduceat(X[sel], start, axis=0) / np.diff(np.append(start, len(idx)))[:, None]
def lag1_hp(X):
    X = X - X.mean(0); f = np.fft.rfftfreq(len(X), 0.25); Fx = np.fft.rfft(X, axis=0); Fx[f < 0.08] = 0; X = np.fft.irfft(Fx, n=len(X), axis=0)
    return float(np.mean((X[:-1] * X[1:]).sum(0) / np.maximum((X ** 2).sum(0), 1e-12)))
def stats(t, seq, csi, a, b):
    R = csi[:, [q for _, q in pairs]] / np.where(np.abs(csi[:, [p for p, _ in pairs]]) > 0, csi[:, [p for p, _ in pairs]], 1)
    U = R / np.maximum(np.abs(R), 1e-9)
    for f in (0, 1):                                              # remove the packet's mean phase over the field's pairs
        m = fieldof == f; c = U[:, m].mean(1, keepdims=True); U[:, m] = U[:, m] * np.conj(c / np.maximum(np.abs(c), 1e-9))
    ph = np.angle(blocks(t, U, a, b))                            # block mean of the unit vectors, then the angle
    amp = np.abs(csi[:, G]).astype(np.float64)
    for f in (0, 1):
        m = F[G] == f; amp[:, m] /= np.maximum(amp[:, m].mean(1, keepdims=True), 1e-9)
    p = np.where(np.diff(seq) == 1)[0]; dph = np.angle(U[p + 1] * np.conj(U[p]))
    return lag1_hp(ph), lag1_hp(blocks(t, amp, a, b)), 10 * np.log10(np.mean(dph ** 2) / 2), 10 * np.log10(np.mean((amp[p + 1] - amp[p]) ** 2) / 2)
res = {}
for lab, k, a, b in items:
    v = [stats(*data[str(k)][tx], a, b) for tx in (1, 2, 3)]
    res[(lab, k)] = (max(x[0] for x in v), max(x[1] for x in v), np.mean([x[2] for x in v]), np.mean([x[3] for x in v]))
E = np.array([v for (lab, _), v in res.items() if lab == "empty"])
print(f"white floor per packet, nobody home: phase of the adjacent ratio {np.median(E[:, 2]):.1f} dB re 1 rad^2; per-field amplitude {np.median(E[:, 3]):.1f} dB re the resting level")
def auc(p, q): return float(np.mean([(x > y) + 0.5 * (x == y) for x in p for y in q]))
zp = lambda x, j: (x - np.median(E[:, j])) / max(1.4826 * np.median(np.abs(E[:, j] - np.median(E[:, j]))), 1e-9)
for lab in ("sitting", "lying", "standing"):
    V = np.array([v for (l, _), v in res.items() if l == lab])
    comb = [max(zp(v[0], 0), zp(v[1], 1)) for v in V]; ce = [max(zp(v[0], 0), zp(v[1], 1)) for v in E]
    print(f"  {lab:8s}: phase AUC {auc(V[:, 0], E[:, 0]):.2f}, amplitude AUC {auc(V[:, 1], E[:, 1]):.2f}, both (larger z) AUC {auc(comb, ce):.2f}; "
          f"phase above the highest nobody-home value {sum(V[:, 0] > E[:, 0].max())}/{len(V)}")
print("  nobody home: phase values " + ", ".join(f"{x:+.3f}" for x in E[:, 0]))
