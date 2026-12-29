"""S7 (exploratory, per field): yellow's steady slow excess in the nobody-home recordings (U1: median -0.023 against
-0.050 for the lying steps, 70 s windows). Three questions that tell "a person moving a little upstairs" from "a
property of the link":
(1) its band: power of yellow's high-passed 4 Hz block series in 0.08-0.2, 0.2-0.5, 0.5-1 and 1-2 Hz (summed over
    subcarriers, plain and smooth projection), nobody home against lying, in dB;
(2) the gain states: the slow statistic from the packets of the lower state only and of the upper state only (each its own
    4 Hz blocks), nobody home against lying; and the correlation of the blocks' upper-state share with the projection;
(3) level, loss and gain mix: across the nobody-home windows of all four sessions and the lying steps, the Spearman
    correlation of yellow's slow statistic with yellow's RSSI, loss and upper-state share, and with the clock time.
Also the same band and state checks on white and orange for comparison.

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_s7_yellow_excess.py PF_TRACE_DIR AMPCACHE_DIR
"""
import importlib.util, json, os, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import ampcache
spec = importlib.util.spec_from_file_location("mm", ROOT / "phase1/analysis/2026-12-22_m_noise_anatomy.py"); mm = importlib.util.module_from_spec(spec); spec.loader.exec_module(mm)
nt = mm.nt; assert os.environ.get("CSI_PERFIELD") == "1"
T, CACHE = Path(sys.argv[1]), Path(sys.argv[2]); B3 = mm.cosine_basis(3); LF = ampcache.LF
NAME = {1: "orange", 2: "white", 3: "yellow"}; OWN = {"Room C": 0, "Room B": 1, "Room A": 2}
STAMPS = ["2026-12-20_013941", "2026-12-20_020702", "2026-12-20_222340", "2026-12-21_223210"]
C = {st: ampcache.load(CACHE, st) for st in STAMPS}


def raw_window(st, tx, a, b):
    """Packets in [a, b): time, seq, rssi, the joint-scaled amplitude (for the field ratio) and the per-field scaled one."""
    t, seq, rssi, amp = C[st][tx]; i, j = np.searchsorted(t, [a, b]); A = np.asarray(amp[i:j], dtype=np.float64)
    ratio = A[:, LF == 0].mean(1) / np.maximum(A[:, LF == 1].mean(1), 1e-9)
    return np.asarray(t[i:j]), np.asarray(seq[i:j]), np.asarray(rssi[i:j], float), ratio, ampcache.perfield(A)


def bands(X):
    X = X - X.mean(0); f = np.fft.rfftfreq(len(X), 0.25); F = np.abs(np.fft.rfft(X, axis=0)) ** 2 / len(X); P = F.sum(1)
    return {bnd: float(P[(f >= bnd[0]) & (f < bnd[1])].mean()) for bnd in ((0.08, 0.2), (0.2, 0.5), (0.5, 1.0), (1.0, 2.0))}


def state_stat(t, a, keep, a0, b0, P=None):
    if keep.sum() < 500: return np.nan
    X = mm.blocks(t[keep], a[keep], a0, b0)
    if len(X) < 40: return np.nan
    return mm.lag1_mean(mm.highpass(X if P is None else X @ P))


# windows: nobody home (70 s, from 30 s after the start, and later chunks), lying steps (30-100 s), 2026-12-21; plus the
# nobody-home windows of the other sessions for (3)
win = []
for st in STAMPS:
    side = json.loads((ROOT / f"phase1/data/{st}_session.json").read_text())
    for g in side["segments"]:
        if g.get("deleted") or g.get("t_start") is None: continue
        if g["kind"] == "baseline" or (g["kind"] == "test" and g.get("truth") == "Empty"):
            dur = g["t_stop"] - g["t_start"]
            for x in ((30, 100), (140, 210)) if dur >= 200 else ((0, 60),):
                win.append(dict(st=st, lab="empty", sid=g["id"], a=g["t_start"] + x[0], b=g["t_start"] + x[1], clock=g.get("start_wall")))
st21 = "2026-12-21_223210"; d21 = nt.load(T / f"rawtrace_{st21}.npz"); _, _, _, segs, rep = nt.truth_of(d21, ROOT / f"phase1/data/{st21}_session.json")
for g in segs:
    if g["kind"] == "teach" and g["id"] not in rep and g["act"] in ("lying", "sitting") and g["place"] in OWN and g["t_stop"] - g["t_start"] >= 119:
        win.append(dict(st=st21, lab=g["act"], sid=g["id"], a=g["t_start"] + 30, b=g["t_start"] + 100, clock=None, room=g["place"]))

res = []
for w in win:
    for tx in (1, 2, 3):
        t, seq, rssi, ratio, a = raw_window(w["st"], tx, w["a"], w["b"])
        if len(t) < 1000: continue
        up = ratio > 0.78; X = mm.blocks(t, a, w["a"], w["b"]); Xh = mm.highpass(X)
        r = dict(w, tx=tx, plain=mm.lag1_mean(Xh), proj=mm.lag1_mean(mm.highpass(X @ B3)), bands_plain=bands(Xh), bands_proj=bands(mm.highpass(X @ B3)),
                 low=state_stat(t, a, ~up, w["a"], w["b"]), high=state_stat(t, a, up, w["a"], w["b"]), up=float(up.mean()), rssi=float(np.median(rssi)),
                 loss=float(1 - len(seq) / max(seq[-1] - seq[0] + 1, 1)))
        # the blocks' upper-state share against the projection (yellow's switching as a slow modulation?)
        bi = np.floor(t / 0.25).astype(np.int64); sel = (bi >= int(np.ceil(w["a"] / 0.25))) & (bi < int(np.floor(w["b"] / 0.25)))
        idx = bi[sel]; _, start = np.unique(idx, return_index=True); ush = np.add.reduceat(up[sel].astype(float), start) / np.diff(np.append(start, len(idx)))
        Pj = mm.highpass(X @ B3); u = ush[:len(Pj)] - ush[:len(Pj)].mean()
        r["ushare_corr"] = float(np.max(np.abs([np.corrcoef(u, Pj[:, k])[0, 1] for k in range(Pj.shape[1])]))) if u.std() > 0 else 0.0
        r["ushare_lag1"] = float(np.corrcoef(u[:-1], u[1:])[0, 1]) if u.std() > 0 else np.nan
        res.append(r)

print("(1) band powers, 2026-12-21: nobody home against lying, median over windows, in dB (positive = nobody home has more)")
for tx in (1, 2, 3):
    E = [r for r in res if r["st"] == st21 and r["lab"] == "empty" and r["tx"] == tx]; L = [r for r in res if r["lab"] == "lying" and r["tx"] == tx]
    for kind in ("plain", "proj"):
        line = []
        for bnd in ((0.08, 0.2), (0.2, 0.5), (0.5, 1.0), (1.0, 2.0)):
            e = np.median([r[f"bands_{kind}"][bnd] for r in E]); l = np.median([r[f"bands_{kind}"][bnd] for r in L]); line.append(f"{bnd[0]}-{bnd[1]} Hz {10 * np.log10(e / l):+.1f}")
        # spectral shape inside nobody home: low band against the 1-2 Hz floor
        sh = np.median([10 * np.log10(r[f"bands_{kind}"][(0.08, 0.2)] / r[f"bands_{kind}"][(1.0, 2.0)]) for r in E]); shl = np.median([10 * np.log10(r[f"bands_{kind}"][(0.08, 0.2)] / r[f"bands_{kind}"][(1.0, 2.0)]) for r in L])
        print(f"  {NAME[tx]:6s} {kind:5s}: " + "; ".join(line) + f" | 0.08-0.2 Hz over 1-2 Hz: nobody home {sh:+.1f} dB, lying {shl:+.1f} dB")
print("\n(2) the slow statistic from each gain state's packets alone (plain, 70 s), 2026-12-21, median: nobody home / lying")
for tx in (1, 2, 3):
    E = [r for r in res if r["st"] == st21 and r["lab"] == "empty" and r["tx"] == tx]; L = [r for r in res if r["lab"] == "lying" and r["tx"] == tx]
    f = lambda rr, k: np.nanmedian([r[k] for r in rr])
    print(f"  {NAME[tx]:6s}: all packets {f(E, 'plain'):+.3f} / {f(L, 'plain'):+.3f}; lower state {f(E, 'low'):+.3f} / {f(L, 'low'):+.3f}; upper state {f(E, 'high'):+.3f} / {f(L, 'high'):+.3f}; "
          f"upper share {f(E, 'up'):.2f} / {f(L, 'up'):.2f}; blocks' upper share vs projection |r| max {f(E, 'ushare_corr'):.2f} / {f(L, 'ushare_corr'):.2f}; upper share lag-1 {f(E, 'ushare_lag1'):+.2f} / {f(L, 'ushare_lag1'):+.2f}")
print("\n(3) yellow's slow statistic across windows: Spearman correlation with RSSI, loss, upper-state share (all nobody-home windows of four sessions; and nobody home + lying of 2026-12-21)")
def spear(x, y):
    x, y = np.asarray(x), np.asarray(y); ok = np.isfinite(x) & np.isfinite(y); rx = np.argsort(np.argsort(x[ok])); ry = np.argsort(np.argsort(y[ok])); return float(np.corrcoef(rx, ry)[0, 1])
for tx in (1, 2, 3):
    E = [r for r in res if r["lab"] == "empty" and r["tx"] == tx]; EL = [r for r in res if r["st"] == st21 and r["lab"] in ("empty", "lying") and r["tx"] == tx]
    print(f"  {NAME[tx]:6s}: nobody home ({len(E)}): RSSI {spear([r['plain'] for r in E], [r['rssi'] for r in E]):+.2f}, loss {spear([r['plain'] for r in E], [r['loss'] for r in E]):+.2f}, upper share {spear([r['plain'] for r in E], [r['up'] for r in E]):+.2f}"
          f" | 21 Dec nobody home + lying ({len(EL)}): RSSI {spear([r['plain'] for r in EL], [r['rssi'] for r in EL]):+.2f}, loss {spear([r['plain'] for r in EL], [r['loss'] for r in EL]):+.2f}, upper share {spear([r['plain'] for r in EL], [r['up'] for r in EL]):+.2f}")
    for r in sorted(E, key=lambda r: (r["st"], r["a"])):
        pass
print("\n  yellow per nobody-home window (session, recording, start): plain slow, RSSI, loss, upper share")
for r in sorted([r for r in res if r["lab"] == "empty" and r["tx"] == 3], key=lambda r: (r["st"], r["a"])):
    print(f"    {r['st'][5:16]} #{r['sid']:2d} {r['clock']}: {r['plain']:+.3f}, {r['rssi']:.0f} dBm, loss {100 * r['loss']:.0f} %, upper {r['up']:.2f}")
print("  yellow per lying step: " + "; ".join(f"#{r['sid']} {r['room']} {r['plain']:+.3f} ({r['rssi']:.0f} dBm, upper {r['up']:.2f})" for r in res if r["lab"] == "lying" and r["tx"] == 3))
print("  yellow per sitting step: " + "; ".join(f"#{r['sid']} {r['room']} {r['plain']:+.3f} ({r['rssi']:.0f} dBm, upper {r['up']:.2f})" for r in res if r["lab"] == "sitting" and r["tx"] == 3))
