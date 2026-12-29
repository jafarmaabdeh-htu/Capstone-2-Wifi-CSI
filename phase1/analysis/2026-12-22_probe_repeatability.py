"""Layout-block design numbers (exploratory, per field): (1) how repeatable is a still person's slow-statistic S/N,
m = rho / (1 - rho) in dB, on the room's own board between the two rounds of 2026-12-21 (same room, same spot)? standing
next to the bed and on each floor mark, and sitting; (2) how dominant is each link's direct path: a Rician K from the
spread of the empty house's mean amplitude across the HT-LTF subcarriers (for a Rician channel, the squared coefficient
of variation of |h| across frequency is about (1 + 2K) / (1 + K)^2) and the share of the strongest delay tap (inverse FFT
of the mean HT-LTF channel)."""
import importlib.util, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import rawwin
spec = importlib.util.spec_from_file_location("nt", ROOT / "phase1/analysis/2026-12-22_night_tracker_rule.py"); nt = importlib.util.module_from_spec(spec); spec.loader.exec_module(nt)
STAMP = "2026-12-21_223210"; OWN = {"Room C": 0, "Room B": 1, "Room A": 2}
d = nt.load(Path(sys.argv[1]) / f"rawtrace_{STAMP}.npz"); _, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{STAMP}_session.json")
mdb = lambda p: 10 * np.log10(max(p / (1 - p), 1e-4)) if p < 0.999 else 30.0
def own(g): return nt.slow_lag1(d, g["t_start"] + 10, g["t_start"] + 60)[OWN[g["place"]]]
pairs = []
# posture standing next to the bed (round 1 and round 2; redos take their originals' place) and sitting
r1 = {3, 4, 5, 6, 7, 8, 10, 11, 12, 14, 15, 29, 30}
for act in ("standing", "sitting"):
    for room in OWN:
        gs = [g for g in segs if g["kind"] == "teach" and g["id"] not in rep and g["act"] == act and g["place"] == room and not g.get("mark")]
        a = [g for g in gs if g["id"] in r1]; b = [g for g in gs if g["id"] not in r1]
        if a and b: pairs.append((act, room, "bed", mdb(own(a[0])), mdb(own(b[0]))))
for mark in sorted({g["mark"] for g in segs if g.get("mark") and g.get("place") in OWN}):
    gs = sorted([g for g in segs if g.get("mark") == mark and g["act"] == "standing" and g["id"] not in rep], key=lambda g: g["t_start"])
    if len(gs) == 2: pairs.append(("standing", gs[0]["place"], mark, mdb(own(gs[0])), mdb(own(gs[1]))))
print("(1) round 1 against round 2, own board, m in dB (slow statistic, 50 s):")
for act in ("standing", "sitting"):
    P = [p for p in pairs if p[0] == act]; diff = np.array([p[4] - p[3] for p in P])
    print(f"  {act:8s} ({len(P)} pairs): " + "; ".join(f"{p[1][-1]}{'' if p[2] == 'bed' else ' ' + p[2]} {p[3]:+.1f} -> {p[4]:+.1f}" for p in P)
          + f" | difference SD {np.std(diff, ddof=1):.1f} dB, median |difference| {np.median(np.abs(diff)):.1f} dB")
# (2) Rician K per link from nobody-home CSI
g = next(s for s in segs if s["id"] == 33); data = rawwin.load(ROOT / f"phase1/data/{STAMP}_session.csi.txt", [("e", g["t_start"] + 30, g["t_start"] + 90)])["e"]
print("\n(2) direct-path dominance, nobody home (#33, 60 s), HT-LTF")
ht = np.where(rawwin.LTF == 1)[0]; kk = rawwin.K108[ht]; order = np.argsort(kk)
for tx, name in ((1, "orange"), (2, "white"), (3, "yellow")):
    t, seq, csi = data[tx]; H = csi[:, ht][:, order].astype(np.complex128)
    a = np.abs(H); a = a / a.mean(1, keepdims=True); prof = a.mean(0); cv2 = np.var(prof) / np.mean(prof) ** 2
    # solve cv2 = (1 + 2K) / (1 + K)^2 for K >= 0 (cv2 <= 1)
    K = np.nan
    for Kc in np.linspace(0, 100, 100001):
        if (1 + 2 * Kc) / (1 + Kc) ** 2 <= cv2: K = Kc; break
    # delay profile: mean over packets of |IFFT|^2 of the per-packet channel (phase per packet removed by aligning to the strongest tap)
    full = np.zeros((len(H), 64), complex); idx = (kk[order] % 64); full[:, idx] = H
    p = (np.abs(np.fft.ifft(full, axis=1)) ** 2).mean(0); share = p.max() / p.sum()
    print(f"  {name}: profile CV^2 across frequency {cv2:.3f} -> Rician K about {K:.1f} ({10 * np.log10(max(K, 1e-3)):.1f} dB); strongest delay tap holds {100 * share:.0f} % of the power")
