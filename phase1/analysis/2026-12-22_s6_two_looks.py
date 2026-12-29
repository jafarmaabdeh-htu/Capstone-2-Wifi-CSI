"""S6 (exploratory, per-field scaling): two looks per packet. The legacy and HT training fields of one packet measure the
same channel at the same instant with nearly independent noise, so the lag-0 correlation of a subcarrier's legacy
series with its HT series keeps the movement (also movement that decorrelates within 250 ms) and cancels the noise
without a time lag.

Statistics per window and link (51 subcarriers present in both fields, matched by k):
  xblock: 4 Hz blocks, FFT high-pass at 0.08 Hz, lag-0 correlation legacy x HT per subcarrier, averaged;
  xpkt:   packet rate, 3 s moving mean removed, the same;
  xproj:  the smooth projection (cosine orders 1-3 per field) at 4 Hz, legacy order o against HT order o, averaged.
Sitting and lying against nobody home, 30-100 s after the start (nobody-home chunks [30, 100] and [140, 210] s of the
three 5-minute recordings of 2026-12-21), best of 3 links and own board; next to the plain slow statistic (0.83) and the
projection (1.00). Then what the empty house's common part is made of: the packet-rate cross-field correlation per
cosine order across the band (0 = the field's level, already removed by the scaling; 1-3 smooth; up to 25), per link.

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_s6_two_looks.py PF_TRACE_DIR AMPCACHE_DIR
"""
import importlib.util, itertools, os, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import ampcache, rawwin
spec = importlib.util.spec_from_file_location("mm", ROOT / "phase1/analysis/2026-12-22_m_noise_anatomy.py"); mm = importlib.util.module_from_spec(spec); spec.loader.exec_module(mm)
nt = mm.nt; assert os.environ.get("CSI_PERFIELD") == "1"
T, CACHE = Path(sys.argv[1]), Path(sys.argv[2]); STAMP = "2026-12-21_223210"; B3 = mm.cosine_basis(3)
KC = rawwin.K108[ampcache.GOOD]; LF = ampcache.LF
iL = [i for i in range(len(KC)) if LF[i] == 0 and any((LF == 1) & (KC == KC[i]))]
iH = [int(np.where((LF == 1) & (KC == KC[i]))[0][0]) for i in iL]
OWN = {"Room C": 0, "Room B": 1, "Room A": 2}; NAME = {0: "orange", 1: "white", 2: "yellow"}
c = ampcache.load(CACHE, STAMP); d = nt.load(T / f"rawtrace_{STAMP}.npz"); _, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{STAMP}_session.json")


def moving_mean(x, w=301):
    cs = np.cumsum(np.vstack([np.zeros((1, x.shape[1])), x]), 0); n = len(x); h = w // 2
    lo = np.clip(np.arange(n) - h, 0, n); hi = np.clip(np.arange(n) + h + 1, 0, n)
    return (cs[hi] - cs[lo]) / (hi - lo)[:, None]


def corr_cols(A, B):
    A = A - A.mean(0); B = B - B.mean(0)
    return (A * B).sum(0) / np.sqrt(np.maximum((A ** 2).sum(0) * (B ** 2).sum(0), 1e-30))


def stats(tx, a, b):
    t, seq, _, amp = ampcache.window(c, tx, a, b)
    if len(t) < 500: return np.full(4, np.nan)
    X = mm.highpass(mm.blocks(t, amp, a, b)); xb = float(np.mean(corr_cols(X[:, iL], X[:, iH])))
    y = amp - moving_mean(amp); xp = float(np.mean(corr_cols(y[:, iL], y[:, iH])))
    Pj = mm.highpass(mm.blocks(t, amp, a, b) @ B3); xj = float(np.mean(corr_cols(Pj[:, :3], Pj[:, 3:])))
    sl = mm.lag1_mean(mm.highpass(mm.blocks(t, amp, a, b)))
    return np.array([xb, xp, xj, sl])


def auc(p, q): return float(np.mean([(x > y) + 0.5 * (x == y) for x in p for y in q]))
def perm_p(pos, neg):
    allv = np.concatenate([pos, neg]); n, m = len(allv), len(neg); obs = auc(pos, neg); ge = cnt = 0
    for comb in itertools.combinations(range(n), m):
        mask = np.zeros(n, bool); mask[list(comb)] = True; cnt += 1; ge += auc(allv[~mask], allv[mask]) >= obs - 1e-12
    return ge / cnt


nob = [g for g in segs if g["kind"] in ("baseline", "test")]
NW = [(g["t_start"] + x, g["t_start"] + y) for g in nob for x, y in ((30, 100), (140, 210))]
E = np.array([[stats(k + 1, a, b) for k in range(3)] for a, b in NW])          # (windows, links, 4)
steps = {act: [g for g in segs if g["kind"] == "teach" and g["id"] not in rep and g["act"] == act and g["place"] in OWN and g["t_stop"] - g["t_start"] >= 119]
         for act in ("sitting", "lying", "standing")}
V = {act: np.array([[stats(k + 1, g["t_start"] + 30, g["t_start"] + 100) for k in range(3)] for g in gs]) for act, gs in steps.items()}
names = ("cross-field, 4 Hz blocks", "cross-field, packet rate", "cross-field, smooth projection", "plain slow (lag-1, for reference)")
print(f"{len(NW)} nobody-home windows, sitting {len(steps['sitting'])}, lying {len(steps['lying'])}, standing {len(steps['standing'])} (30-100 s)")
for j, nm in enumerate(names):
    Eb = np.nanmax(E[:, :, j], 1)
    print(f"\n{nm}: nobody home best of 3 " + ", ".join(f"{v:+.3f}" for v in Eb) + "; per link median " + "/".join(f"{np.nanmedian(E[:, k, j]):+.3f}" for k in range(3)))
    for act, gs in steps.items():
        vb = np.nanmax(V[act][:, :, j], 1); vo = np.array([V[act][i, OWN[g["place"]], j] for i, g in enumerate(gs)])
        eo = [np.nanmax(E[:, OWN[g["place"]], j]) for g in gs]
        print(f"  {act:8s}: best of 3 AUC {auc(vb, Eb):.2f} (exact p {perm_p(vb, Eb):.3f}), above every nobody-home value {sum(v > Eb.max() for v in vb)}/{len(vb)}; "
              f"own board above its link's highest {sum(v > e for v, e in zip(vo, eo))}/{len(vo)}; values " + ", ".join(f"{v:+.3f}" for v in vb))
    vs, vl = np.nanmax(V["sitting"][:, :, j], 1), np.nanmax(V["lying"][:, :, j], 1)
    print(f"  sitting against lying AUC {auc(vs, vl):.2f}; lying against nobody home AUC {auc(vl, Eb):.2f}")

# what the empty house's common part is made of: cross-field correlation per cosine order (packet rate)
print("\nnobody home, packet rate: the legacy x HT correlation per cosine order across the band (orthonormal per field), median over the 6 windows")
def basis(kk, n):
    x = (kk - kk.min()) / (kk.max() - kk.min()); Bm = np.column_stack([np.cos(np.pi * o * x) for o in range(n)]); Q, _ = np.linalg.qr(Bm); return Q
kl, kh = KC[LF == 0], KC[LF == 1]; QL, QH = basis(kl.astype(float), 26), basis(kh.astype(float), 26)
orders = list(range(1, 26)); res = np.zeros((len(NW), 3, len(orders))); allc = np.zeros((len(NW), 3)); tot = np.zeros((len(NW), 3, 2))
for wi, (a, b) in enumerate(NW):
    for k in range(3):
        t, seq, _, amp = ampcache.window(c, k + 1, a, b); y = amp - moving_mean(amp)
        cl = y[:, LF == 0] @ QL; ch = y[:, LF == 1] @ QH
        res[wi, k] = corr_cols(cl[:, orders], ch[:, orders]); allc[wi, k] = np.mean(corr_cols(y[:, iL], y[:, iH]))
        vl = (cl[:, orders] ** 2).mean(0); tot[wi, k] = [vl[:3].sum() / vl.sum(), (ch[:, orders] ** 2).mean(0)[:3].sum() / (ch[:, orders] ** 2).mean(0).sum()]
for k in range(3):
    m = np.median(res[:, k], 0)
    print(f"  {NAME[k]:6s}: per subcarrier {np.median(allc[:, k]):+.3f}; by order 1-3 " + " ".join(f"{v:+.2f}" for v in m[:3]) + "; 4-8 " + " ".join(f"{v:+.2f}" for v in m[3:8])
          + f"; 9-25 median {np.median(m[8:]):+.2f}; share of each field's variance in orders 1-3: legacy {100 * np.median(tot[:, k, 0]):.0f} %, HT {100 * np.median(tot[:, k, 1]):.0f} %")
