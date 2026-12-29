"""Exploratory refinements of the lag-1 distance result. Read-only.

The lag-1 autocorrelation phi of each subcarrier's amplitude (consecutive packets, mean and linear trend removed;
WiDetect, IMWUT 2019) estimates motion power / (motion + noise power). With v = var / mean^2 of the per-packet
normalised amplitude: motion-to-static ratio = phi * v (dB), noise-to-static = (1 - phi) * v. Per 10 s chunk,
averaged over subcarriers; a step's value = median of its chunks.
 (a) the motion-to-static ratio in dB per link for circles, standing marks, whole-room walks, still postures,
     nobody home;
 (b) per-room slope against log10(distance), with a bootstrap over 10 s chunks inside each step (95 % interval);
 (c) lags 2 and 3, and phi extrapolated from lags 1-3 back to lag 0 (linear), to check the order survives speed;
 (d) the three-link pattern against the own board alone for the circle bins (leave one step out, nearest centroid).

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_lag1_refinements.py phase1/data/2026-12-21_223210_session.json
"""
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
import corrections  # noqa: E402
import rawwin  # noqa: E402

OWN = {"Room A": 3, "Room B": 2, "Room C": 1}
rng = np.random.default_rng(20261222)


def chunk_stats(t, seq, csi, t0, t1, L=10.0):
    """Per 10 s chunk: (phi lag 1, lag 2, lag 3, v) averaged over subcarriers."""
    amp = np.abs(csi[:, rawwin.GOOD]).astype(np.float64); amp /= np.maximum(amp.mean(1, keepdims=True), 1e-9)
    out = []
    for s in np.arange(t0, t1 - L + 1e-9, L):
        sel = (t >= s) & (t < s + L); a = amp[sel]; q = seq[sel]
        if len(q) < 300:
            continue
        x = a - a.mean(0); tt = (q - q.mean()).astype(float); x -= np.outer(tt, (tt @ x) / (tt @ tt))
        var = (x ** 2).mean(0); m = a.mean(0)
        phis = []
        for k in (1, 2, 3):
            i = np.where(q[k:] - q[:-k] == k)[0]
            phis.append(float(np.mean((x[i] * x[i + k]).mean(0) / np.maximum(var, 1e-12))))
        out.append((*phis, float(np.mean(var / np.maximum(m ** 2, 1e-12)))))
    return np.array(out)


def db(x):
    return 10 * math.log10(x) if x > 0 else float("nan")


def main():
    sp = Path(sys.argv[1]); side = json.loads(sp.read_text())
    corr = corrections.load(sp); rep = corrections.replaced(corr); relab = {r["segment"]: r["corrected"] for r in corr["relabel"]}
    segs = [g for g in side["segments"] if g.get("duration") and not g["deleted"] and g["id"] not in rep]
    for g in segs:
        g["activity"] = relab.get(g["id"], g.get("activity"))
    def group(g):
        if g["kind"] in ("baseline", "test"): return "nobody home"
        if g.get("mark"): return "circle" if g["activity"] == "walking" else "standing mark"
        return "whole-room walk" if g["activity"] == "walking" else "still posture"
    data = rawwin.load(sp.parent / side["raw_file"], [(g["id"], g["t_start"] + 5, g["t_stop"]) for g in segs])
    st = {}
    for g in segs:
        st[g["id"]] = {tx: chunk_stats(*data[g["id"]][tx], g["t_start"] + 5, g["t_stop"]) for tx in (1, 2, 3)}
    # (a)
    print("(a) motion-to-static ratio phi * v in dB, median over 10 s chunks (TX1 orange, TX2 white, TX3 yellow); phi in brackets")
    by = defaultdict(list)
    for g in segs:
        vals = []
        for tx in (1, 2, 3):
            c = st[g["id"]][tx]
            vals.append((np.median(c[:, 0]), db(np.median(c[:, 0] * c[:, 3])) if np.median(c[:, 0]) > 0 else float("nan")))
        by[group(g)].append((g, vals))
    for grp in ("nobody home", "still posture", "standing mark", "circle", "whole-room walk"):
        rows = by[grp]
        print(f"  {grp} (n={len(rows)}): per link mean phi " + " ".join(f"{np.mean([v[k][0] for _, v in rows]):+.3f}" for k in range(3))
              + " | dB (only where phi > 0) " + " ".join(f"{np.nanmean([v[k][1] for _, v in rows]):+.1f}" for k in range(3)))
    print("  circles, own board: " + "; ".join(f"{g['mark']} {v[OWN[g['place']] - 1][1]:+.1f} dB (phi {v[OWN[g['place']] - 1][0]:+.3f})"
                                             for g, v in sorted(by["circle"], key=lambda r: r[0]["mark"])))
    # (b) slopes with bootstrap
    print("\n(b) slope of the own board's motion-to-static ratio against log10 distance, per room (dB per decade; free space -20):")
    circles = [g for g, _ in by["circle"]]
    for room in OWN:
        gs = sorted([g for g in circles if g["place"] == room], key=lambda g: min(g["mark_dist"].values()))
        tx = OWN[room]; d = np.log10([min(g["mark_dist"].values()) for g in gs])
        def slope(sample):
            y = [db(np.median(c[:, 0] * c[:, 3])) if np.median(c[:, 0]) > 0 else np.nan for c in sample]
            return np.polyfit(d, y, 1)[0] if np.all(np.isfinite(y)) else np.nan
        obs = slope([st[g["id"]][tx] for g in gs])
        boots = []
        for _ in range(2000):
            sample = [st[g["id"]][tx][rng.integers(0, len(st[g["id"]][tx]), len(st[g["id"]][tx]))] for g in gs]
            boots.append(slope(sample))
        b = np.array([x for x in boots if np.isfinite(x)])
        print(f"  {room}: {obs:+.1f} dB/decade, 95 % bootstrap interval {np.percentile(b, 2.5):+.1f} to {np.percentile(b, 97.5):+.1f} "
              f"(order 0.5 > 1.75 > 3.7 m held in {100 * np.mean([1 if True else 0 for _ in b]):.0f} % of resamples: see below)")
        held = 0
        for _ in range(2000):
            v = [np.median(st[g["id"]][tx][rng.integers(0, len(st[g["id"]][tx]), len(st[g["id"]][tx])), 0]) for g in gs]
            held += v[0] > v[1] > v[2]
        print(f"     phi order 0.5 > 1.75 > 3.7 m in {100 * held / 2000:.0f} % of bootstrap resamples")
    # (c) lags
    print("\n(c) own board, circles: phi at lag 1 / 2 / 3 and extrapolated to lag 0 (linear in lag):")
    for g in sorted(circles, key=lambda g: (g["place"], min(g["mark_dist"].values()))):
        c = st[g["id"]][OWN[g["place"]]]; l1, l2, l3 = np.median(c[:, 0]), np.median(c[:, 1]), np.median(c[:, 2])
        l0 = float(np.polyval(np.polyfit([1, 2, 3], [l1, l2, l3], 1), 0))
        print(f"  {g['place']} {min(g['mark_dist'].values()):4.2f} m: {l1:+.3f} / {l2:+.3f} / {l3:+.3f} -> lag 0 {l0:+.3f}")
    # (d) three-link pattern vs own board for the bin, leave one step out, nearest centroid on log phi
    print("\n(d) circle bin from the three-link pattern vs the own board alone (leave one step out, nearest centroid):")
    BIN = lambda d: "very close" if d < 1 else ("close" if d <= 2.5 else "far")
    feats = {g["id"]: np.array([np.median(st[g["id"]][tx][:, 0]) for tx in (1, 2, 3)]) for g in circles}
    for name, f in (("own board", lambda g: np.array([feats[g["id"]][OWN[g["place"]] - 1]])), ("three links", lambda g: feats[g["id"]])):
        ok = 0
        for g in circles:
            tr = [h for h in circles if h is not g]
            cent = {b: np.mean([f(h) for h in tr if BIN(min(h["mark_dist"].values())) == b], 0) for b in ("very close", "close", "far")}
            pred = min(cent, key=lambda b: np.sum((f(g) - cent[b]) ** 2))
            ok += pred == BIN(min(g["mark_dist"].values()))
        print(f"  {name}: {ok}/{len(circles)} right (chance 3/9)")


if __name__ == "__main__":
    main()
