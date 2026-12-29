"""Study M follow-ups (exploratory, per-field scaling):
(1) M1d repeated on sitting and lying steps, and the smoothness of the empty house's slow shapes: why does the smooth
    projection help sitting but not lying?
(2) The leftover non-smooth white shape (30-47 %): does its per-packet score follow the packet's raw scale state (mean
    raw |CSI| per training field), and are its subcarriers the weak ones or those nearest a rounding edge?"""
import importlib.util, os, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import ampcache, rawwin
spec = importlib.util.spec_from_file_location("mm", ROOT / "phase1/analysis/2026-12-22_m_noise_anatomy.py"); mm = importlib.util.module_from_spec(spec); spec.loader.exec_module(mm)
nt = mm.nt; assert os.environ.get("CSI_PERFIELD") == "1"
STAMP = "2026-12-21_223210"; OWN = {"Room C": 0, "Room B": 1, "Room A": 2}
T = Path(sys.argv[1]); d = nt.load(T / f"rawtrace_{STAMP}.npz"); c = ampcache.load(Path(sys.argv[2]), STAMP)
_, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{STAMP}_session.json"); by = {g["id"]: g for g in segs}
print("(1) lag-1 covariance of the slow part (own link), per field: dimensions for 90 %, smoothness of the top shape (cosines <= 3 per field)")
for act in ("walking", "standing", "sitting", "lying"):
    dims, sm = [], []
    for g in segs:
        if g["kind"] == "teach" and g["id"] not in rep and g["act"] == act and g["place"] in OWN and g["t_stop"] - g["t_start"] >= 119:
            t, _, _, amp = ampcache.window(c, OWN[g["place"]] + 1, g["t_start"] + 10, g["t_stop"])
            X = mm.highpass(mm.blocks(t, amp, g["t_start"] + 10, g["t_stop"])); C1 = (X[:-1].T @ X[1:]) / len(X); C1 = (C1 + C1.T) / 2
            w, U = np.linalg.eigh(C1); w, U = w[::-1], U[:, ::-1]; wp = np.clip(w, 0, None)
            dims.append(int(np.searchsorted(np.cumsum(wp) / wp.sum(), 0.9) + 1)); sm.append(np.sum((mm.cosine_basis(3).T @ U[:, 0]) ** 2))
    print(f"  {act:8s} ({len(dims)} steps): dimensions median {np.median(dims):.0f} (range {min(dims)}-{max(dims)}), top shape smooth median {np.median(sm):.2f} (range {min(sm):.2f}-{max(sm):.2f})")
sm_e = []
for g in (by[1], by[2], by[33]):
    for k in range(3):
        t, _, _, amp = ampcache.window(c, k + 1, g["t_start"] + 10, g["t_stop"]); X = mm.highpass(mm.blocks(t, amp, g["t_start"] + 10, g["t_stop"]))
        C1 = (X[:-1].T @ X[1:]) / len(X); C1 = (C1 + C1.T) / 2; w, U = np.linalg.eigh(C1); sm_e.append(np.sum((mm.cosine_basis(3).T @ U[:, -1]) ** 2))
print(f"  nobody home (9 link-recordings): top lag-1 shape smooth median {np.median(sm_e):.2f} (range {min(sm_e):.2f}-{max(sm_e):.2f})")
# (2) the leftover white shape against the raw scale state
g = by[33]; data = rawwin.load(ROOT / "phase1/data/2026-12-21_223210_session.csi.txt", [("e", g["t_start"], g["t_stop"])])["e"]
print("\n(2) leftover white shape (per field) against the packet's raw scale state, Empty test #33")
for tx in (1, 2, 3):
    t, seq, csi = data[tx]; A = np.abs(csi[:, rawwin.GOOD]).astype(np.float64)
    raw_mean = np.column_stack([A[:, mm.L == f].mean(1) for f in (0, 1)])
    P = ampcache.perfield(A); p = np.where(np.diff(seq) == 1)[0]; D = P[p + 1] - P[p]
    C = D.T @ D / len(D) / 2; w, U = np.linalg.eigh(C); v = U[:, -1]
    score = (P - P.mean(0)) @ v                                   # per packet
    r_state = [np.corrcoef(score, raw_mean[:, f])[0, 1] for f in (0, 1)]
    dstate = np.diff(raw_mean, axis=0); r_jump = [np.corrcoef(D @ v, dstate[p, f])[0, 1] for f in (0, 1)]
    w8 = np.abs(v) > np.percentile(np.abs(v), 80)                # the group: top 20 % of the shape's weights
    mu = A.mean(0); frac = np.abs(csi[:, rawwin.GOOD].real) % 1                # raw re/im are integers: distance to a rounding edge is not observable directly
    print(f"  TX{tx}: share {w[-1] / w.sum():.2f}; corr of the shape's packet score with the raw mean |CSI| per field (legacy / HT) {r_state[0]:+.2f} / {r_state[1]:+.2f}; "
          f"its packet-to-packet change with the change of the raw mean {r_jump[0]:+.2f} / {r_jump[1]:+.2f}; "
          f"the group's raw mean |CSI| {mu[w8].mean():.1f} against the rest {mu[~w8].mean():.1f}; distinct raw means per field over the test: {len(np.unique(np.round(raw_mean[:, 0], 1)))}")
