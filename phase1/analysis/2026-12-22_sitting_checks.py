"""Item 2 (exploratory, PER-FIELD scaling): checks of the sitting result before it counts. Tonight's session.
Slow statistic = 4 Hz blocks, high-pass at 0.08 Hz, lag-1 per subcarrier averaged (the per-field trace's blocks).
(a) sitting and lying against nobody home with the Mac's Wi-Fi ON only (#1, #2: the same condition as the steps), and
    nobody home with Wi-Fi on against off; (b) which windows, by room and round, and is the own board the highest;
(c) cold start from the per-field J1 run (z against the window's own shuffles); (d) effect sizes per link and the
distance to the threshold; (e) separation against observation time 10-110 s; (f) lying: smooth projection (cosine
orders 1-3 per training field) and 50 against 110 s.

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_sitting_checks.py PF_TRACE_DIR CACHE_DIR PF_J1_JSON
"""
import importlib.util, json, os, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import ampcache
spec = importlib.util.spec_from_file_location("nt", ROOT / "phase1/analysis/2026-12-22_night_tracker_rule.py"); nt = importlib.util.module_from_spec(spec); spec.loader.exec_module(nt)
spec2 = importlib.util.spec_from_file_location("mm", ROOT / "phase1/analysis/2026-12-22_m_noise_anatomy.py"); mm = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(mm)
assert os.environ.get("CSI_PERFIELD") == "1", "run with CSI_PERFIELD=1"
STAMP = "2026-12-21_223210"; OWN = {"Room C": 0, "Room B": 1, "Room A": 2}; OWN_ROOM = {v: k for k, v in OWN.items()}
d = nt.load(Path(sys.argv[1]) / f"rawtrace_{STAMP}.npz"); c = ampcache.load(Path(sys.argv[2]), STAMP); J = json.loads(Path(sys.argv[3]).read_text())
_, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{STAMP}_session.json"); by = {g["id"]: g for g in segs}
round1 = {3, 4, 5, 6, 7, 8, 10, 11, 12, 14, 15, 29, 30}
def auc(p, q): return float(np.mean([(x > y) + 0.5 * (x == y) for x in p for y in q])) if len(p) and len(q) else np.nan
steps = {a: [g for g in segs if g["kind"] == "teach" and g["id"] not in rep and g["act"] == a and g["place"] in OWN and g["t_stop"] - g["t_start"] >= 119] for a in ("sitting", "lying", "standing")}
def nobw(ids, L):
    return [(g["t_start"] + x, g["t_start"] + x + L) for g in segs if g["id"] in ids for x in np.arange(0, g["t_stop"] - g["t_start"] - L + 1e-9, L)]
# (a)
print("(a) slow statistic, best of 3 links, 50 s windows (two per step: 10-60 and 60-110 s)")
E_on = np.array([nt.slow_lag1(d, a, b) for a, b in nobw({1, 2}, 50)]); E_off = np.array([nt.slow_lag1(d, a, b) for a, b in nobw({33}, 50)])
print(f"  nobody home, Wi-Fi on (#1, #2): {len(E_on)} windows, best-of-3 median {np.median(E_on.max(1)):+.3f}, 99th {np.percentile(E_on.max(1), 99):+.3f}; per link median " + "/".join(f"{v:+.3f}" for v in np.median(E_on, 0)))
print(f"  nobody home, Wi-Fi off (#33):   {len(E_off)} windows, best-of-3 median {np.median(E_off.max(1)):+.3f}, 99th {np.percentile(E_off.max(1), 99):+.3f}; per link median " + "/".join(f"{v:+.3f}" for v in np.median(E_off, 0)))
thr = np.max(E_on.max(1))
for act, gs in steps.items():
    W = [(g, i, nt.slow_lag1(d, g["t_start"] + 10 + 50 * i, g["t_start"] + 60 + 50 * i)) for g in gs for i in range(2)]
    best = [w.max() for _, _, w in W]
    print(f"  {act:8s} ({len(gs)} steps, {len(W)} windows): AUC vs Wi-Fi-on nobody home {auc(best, E_on.max(1)):.2f}; above every Wi-Fi-on nobody-home window ({thr:+.3f}): {sum(b > thr for b in best)}/{len(best)}")
    if act in ("sitting", "lying"):
        # (b) which windows
        for g, i, w in W:
            k = int(np.argmax(w))
            print(f"     #{g['id']:2d} {g['place']} round {1 if g['id'] in round1 else 2} part {i + 1}: best {w.max():+.3f} on TX{k + 1} ({OWN_ROOM[k]}){' ABOVE' if w.max() > thr else ''}; own board {w[OWN[g['place']]]:+.3f}")
        own_hi = sum(int(np.argmax(np.mean([w for gg, _, w in W if gg is g], 0))) == OWN[g["place"]] for g in gs)
        print(f"     own board highest (step mean of its two windows): {own_hi}/{len(gs)}")
# (c) cold start, per field
print("\n(c) cold start, per field (z > 5 against the window's own shuffles, max over links; slow / fast)")
for lab in ("walking", "standing", "sitting", "lying", "empty"):
    ws = [w for w in J["windows"] if w["label"] == lab]
    zs = [max((L["s"] - L["sm"]) / max(L["ss"], 1e-9) for L in w["links"]) for w in ws]; zf = [max((L["f"] - L["fm"]) / max(L["fs"], 1e-9) for L in w["links"]) for w in ws]
    print(f"  {lab:8s} n={len(ws):2d}: slow z > 5 {sum(z > 5 for z in zs)}, fast z > 5 {sum(z > 5 for z in zf)}; slow z median {np.median(zs):+.1f}, max {np.max(zs):+.1f}")
# (d) effect sizes, 110 s, per link
print("\n(d) slow statistic over 110 s (10 s after the start to the stop); m = phi/(1-phi) excess over the nobody-home median, dB")
E110 = np.array([nt.slow_lag1(d, a, b) for a, b in nobw({1, 2, 33}, 110)]); med = np.median(E110, 0); spr = 1.4826 * np.median(np.abs(E110 - med), 0)
mm_ = lambda x: x / (1 - x)
thr_db = [10 * np.log10(max(mm_(med[k] + 5 * spr[k]) - mm_(med[k]), 1e-4)) for k in range(3)]
print("  nobody home (6 chunks): per link median " + "/".join(f"{v:+.3f}" for v in med) + "; threshold (median + 5 robust spreads) " + "/".join(f"{med[k] + 5 * spr[k]:+.3f}" for k in range(3)) + " = " + "/".join(f"{v:+.1f}" for v in thr_db) + " dB")
for act, gs in steps.items():
    V = np.array([nt.slow_lag1(d, g["t_start"] + 10, g["t_stop"]) for g in gs]); own = np.array([V[i, OWN[g["place"]]] for i, g in enumerate(gs)])
    ex = [10 * np.log10(max(mm_(v) - mm_(med[OWN[g["place"]]]), 1e-4)) for v, g in zip(own, gs)]
    print(f"  {act:8s}: per link median " + "/".join(f"{v:+.3f}" for v in np.median(V, 0)) + f"; own board median {np.median(own):+.3f}, excess {np.median(ex):+.1f} dB (range {min(ex):+.1f} to {max(ex):+.1f}); over the own link's threshold {sum(o > med[OWN[g['place']]] + 5 * spr[OWN[g['place']]] for o, g in zip(own, gs))}/{len(gs)}")
# (e) time
print("\n(e) separation against observation time (best of 3 links; windows from 10 s after the start; nobody-home windows of the same length)")
for L in (10, 20, 30, 50, 70, 90, 110):
    E = np.array([nt.slow_lag1(d, a, b).max() for a, b in nobw({1, 2, 33}, L)]); line = []
    for act in ("sitting", "lying", "standing"):
        v = [nt.slow_lag1(d, g["t_start"] + 10, g["t_start"] + 10 + L).max() for g in steps[act]]
        line.append(f"{act} AUC {auc(v, E):.2f}, above the 99th pct {sum(x > np.percentile(E, 99) for x in v)}/{len(v)}")
    print(f"  {L:3d} s ({len(E)} nobody-home windows): " + "; ".join(line))
# (f) lying: smooth projection
print("\n(f) smooth projection (cosine orders 1-3 per training field) against plain, raw value, best of 3 links")
B3 = mm.cosine_basis(3)
def proj_slow(a, b, P):
    out = []
    for k in range(3):
        t, _, _, amp = ampcache.window(c, k + 1, a, b); X = mm.blocks(t, amp, a, b)
        out.append(mm.lag1_mean(mm.highpass(X @ P)))
    return max(out)
for L in (50, 110):
    E_p = [nt.slow_lag1(d, a, b).max() for a, b in nobw({1, 2, 33}, L)]; E_s = [proj_slow(a, b, B3) for a, b in nobw({1, 2, 33}, L)]
    for act in ("sitting", "lying"):
        wins = [(g["t_start"] + 10 + L * i, g["t_start"] + 10 + L * (i + 1)) for g in steps[act] for i in range(int(110 // L))]
        vp = [nt.slow_lag1(d, a, b).max() for a, b in wins]; vs = [proj_slow(a, b, B3) for a, b in wins]
        print(f"  {L:3d} s, {act:7s}: plain AUC {auc(vp, E_p):.2f}, smooth projection AUC {auc(vs, E_s):.2f} ({len(wins)} vs {len(E_p)} windows)")
