"""S32b (POST HOC, added after S32's first output; descriptive): per window, beta (projected and plain), its z against 300
block shuffles and the peak's frequency, for the six lying steps (all three links) and the N1 nobody-home windows; the
standing and sitting steps of 2026-12-21 for comparison; and, per room and link, the exact one-sided rank p of the room's
two lying windows against the null windows (N1, plus N2 for the own board), with the number of comparisons beside it.

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-22_s32b_peaks.py phase1/analysis AMPCACHE EXTCACHE
"""
import importlib.util, os, sys, zlib
from pathlib import Path
import numpy as np
HERE = Path(sys.argv[1]); sys.path.insert(0, str(HERE))
_m = importlib.util.spec_from_file_location("s32", HERE / "2026-12-22_s32_lying.py"); s32 = importlib.util.module_from_spec(_m); sys.argv = [sys.argv[0], sys.argv[2], sys.argv[3]]; _m.loader.exec_module(s32)
sns, ampcache = s32.sns, s32.ampcache


def peak(Y):
    n = len(Y); w = np.hanning(n); P = np.abs(np.fft.rfft(Y * w[:, None], axis=0)) ** 2; f = np.fft.rfftfreq(n, 0.25)
    nm = P[(f > 0.08) & (f <= 2.0)].mean(0); avg = (P / nm).mean(1); b = (f >= 0.15) & (f <= 0.40)
    i = np.argmax(avg[b]); fb = f[b]; return float(avg[b][i]), float(fb[i]), avg, f


def one(st, tx, a, b, label):
    c = ampcache.load(sys.argv[1], st); t, seq, rssi, amp = ampcache.window(c, tx, a, b); X = sns.blocks(t, amp, a, b)
    Hq = sns.highpass(X @ sns.B3); Hp = sns.highpass(X); bq, fq, avg, f = peak(Hq); bp, fp, _, _ = peak(Hp)
    rng = np.random.default_rng(zlib.crc32(label.encode())); sh = [s32.beta(sns.highpass(X[p] @ sns.B3)) for p in (rng.permutation(len(X)) for _ in range(300))]
    m, sd = s32.rob(sh); z = (bq - m) / sd
    # second harmonic check: the averaged spectrum at twice the peak frequency against its neighbourhood
    h2 = np.argmin(np.abs(f - 2 * fq)); nb = (np.abs(f - 2 * fq) > 0.03) & (np.abs(f - 2 * fq) < 0.15)
    return bq, fq, z, bp, fp, float(avg[h2] / np.median(avg[nb])) if nb.any() else np.nan


T21 = s32.seg_times(s32.ST21); REC = {}
print("lying steps (20-120 s): per link beta_proj (z against 300 shuffles, peak Hz) | beta_plain (peak Hz) | 2nd-harmonic ratio")
for sid, room in sorted(s32.LYING.items(), key=lambda kv: T21[kv[0]][0]):
    t0 = T21[sid][0]; parts = []
    for tx in (1, 2, 3):
        bq, fq, z, bp, fp, h2 = one(s32.ST21, tx, t0 + 20, t0 + 120, f"ly{sid}{tx}"); REC[("ly", sid, tx)] = (bq, bp)
        parts.append(f"{s32.NAME[tx]} {bq:.2f} (z {z:+.1f}, {fq:.3f} Hz) | {bp:.2f} ({fp:.3f}) | h2 {h2:.1f}")
    print(f"  #{sid:2d} {room}: " + "; ".join(parts))
print("N1 nobody home (60-160, 160-260 s):")
for st, sid in s32.N1:
    t0 = s32.seg_times(st)[sid][0]
    for a in (60, 160):
        parts = []
        for tx in (1, 2, 3):
            bq, fq, z, bp, fp, h2 = one(st, tx, t0 + a, t0 + a + 100, f"n{st}{sid}{a}{tx}"); REC[("n", st, sid, a, tx)] = (bq, bp)
            parts.append(f"{s32.NAME[tx]} {bq:.2f} (z {z:+.1f}, {fq:.3f} Hz)")
        print(f"  {st} #{sid} {a}-{a + 100} s: " + "; ".join(parts))
print("standing and sitting steps of 2026-12-21 (20-120 s), projected beta and peak, own board and orange:")
for sid, room in list(s32.STAND.items()) + [(3, "Room A"), (7, "Room B"), (11, "Room C"), (19, "Room B"), (22, "Room C"), (26, "Room A")]:
    t0 = T21[sid][0]; kind = "standing" if sid in s32.STAND else "sitting"; parts = []
    for tx in sorted({s32.OWN[room], 1}):
        bq, fq, z, bp, fp, h2 = one(s32.ST21, tx, t0 + 20, t0 + 120, f"x{sid}{tx}")
        parts.append(f"{s32.NAME[tx]} {bq:.2f} (z {z:+.1f}, {fq:.3f} Hz)")
    print(f"  #{sid:2d} {kind} {room}: " + "; ".join(parts))

from itertools import combinations
print("rank test (post hoc): the room's two lying windows against the null windows; exact one-sided p of their rank sum; 3 rooms x 3 links x 2 versions = 18 comparisons")
for room in ("Room A", "Room B", "Room C"):
    for tx in (1, 2, 3):
        for vi, ver in enumerate(("projected", "plain")):
            ly = [REC[("ly", sid, tx)][vi] for sid, r in s32.LYING.items() if r == room]
            nul = [v[vi] for k, v in REC.items() if k[0] == "n" and k[-1] == tx]
            if tx == s32.OWN[room]: nul += [REC[("ly", sid, tx)][vi] for sid, r in s32.LYING.items() if r != room]
            allv = np.array(ly + nul); rk = np.argsort(np.argsort(allv)); obs = rk[:2].sum()
            cnt = sum(rk[list(c)].sum() >= obs for c in combinations(range(len(allv)), 2)); tot = len(allv) * (len(allv) - 1) // 2
            print(f"  {room} {s32.NAME[tx]:6s} {ver:9s}: lying {', '.join(f'{x:.2f}' for x in ly)}; null n {len(nul)}, max {max(nul):.2f}, median {np.median(nul):.2f}; p {cnt / tot:.4f}" + ("  (own board)" if tx == s32.OWN[room] else ""))
