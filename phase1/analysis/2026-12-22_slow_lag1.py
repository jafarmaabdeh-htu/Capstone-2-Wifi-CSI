"""Exploratory (separate from the pre-registered Study 2): a slow version of the lag-1
motion statistic (WiDetect, IMWUT 2019) for a still person. Method fixed before running:

Per link: per-packet normalised amplitude of the 107 usable subcarriers, block-averaged to 4 Hz (white noise power
falls about 25 times; breathing and sway survive), trend below 0.08 Hz removed (FFT high-pass), then each
subcarrier's lag-1 autocorrelation over the whole chunk, averaged over subcarriers. No motion and white noise: about
0 (-1/T); a slow periodic movement at f: up to cos(2 pi f / 4 Hz) (0.89 at 0.3 Hz). Chunks: Part 1 still steps
(105 s from 10 s after the start; replaced steps out) against nobody-home chunks of 105 s (baseline and both Empty
tests, two each); Part 2 standing on marks (50 s) against nobody-home chunks of 50 s (six each). Score = highest of
the three links (primary) and the room's own board. ROC AUC still vs nobody home with a 10,000-shuffle permutation
test, per posture and per room; the share of room steps whose own board is the highest.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_slow_lag1.py phase1/data/2026-12-21_223210_session.json
"""
import json
import os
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


def slow_lag1(t, csi, t0, t1, hz=4.0, hp=0.08):
    amp = np.abs(csi[:, rawwin.GOOD]).astype(np.float64)
    if os.environ.get("CSI_PERFIELD") == "1":                  # the page's scaling (D-044): each training field by its own mean
        for fld in (0, 1):
            m_ = rawwin.LTF[rawwin.GOOD] == fld; amp[:, m_] /= np.maximum(amp[:, m_].mean(1, keepdims=True), 1e-9)
    else:
        amp /= np.maximum(amp.mean(1, keepdims=True), 1e-9)
    g, cover = rawwin.grid(t, amp, t0, t1, hz)
    x = g - g.mean(0)
    f = np.fft.rfftfreq(len(x), 1 / hz); F = np.fft.rfft(x, axis=0); F[f < hp] = 0; x = np.fft.irfft(F, n=len(x), axis=0)
    num = (x[:-1] * x[1:]).sum(0); den = (x ** 2).sum(0)
    return float(np.mean(num / np.maximum(den, 1e-12))), cover


def auc(pos, neg):
    pos, neg = np.asarray(pos), np.asarray(neg)
    return float(((pos[:, None] > neg[None]) + 0.5 * (pos[:, None] == neg[None])).mean())


def perm(pos, neg, n=10000):
    s = np.r_[pos, neg]; lab = np.r_[np.ones(len(pos), bool), np.zeros(len(neg), bool)]; obs = auc(pos, neg); hit = 0
    for _ in range(n):
        l = rng.permutation(lab); hit += auc(s[l], s[~l]) >= obs
    return obs, (hit + 1) / (n + 1)


def main():
    sp = Path(sys.argv[1]); side = json.loads(sp.read_text())
    corr = corrections.load(sp); rep = corrections.replaced(corr); relab = {r["segment"]: r["corrected"] for r in corr["relabel"]}
    segs = [g for g in side["segments"] if g.get("duration") and not g["deleted"]]
    for g in segs:
        g["activity"] = relab.get(g["id"], g.get("activity"))
    still = defaultdict(list)                                   # length -> [(key, t0, t1, posture, room, id)]
    for g in segs:
        if g["kind"] != "teach" or g["activity"] not in ("sitting", "standing", "lying"):
            continue
        if not g.get("mark"):
            grp = "redone original" if g["id"] in (9, 13, 17) else (None if g["id"] in rep else g["activity"])
            if grp:
                still[105].append((f"S{g['id']}", g["t_start"] + 10, g["t_start"] + 115, grp, g["place"], g["id"]))
        else:
            still[50].append((f"S{g['id']}", g["t_start"] + 10, g["t_start"] + 60, "standing on a mark", g["place"], g["id"]))
    empty = defaultdict(list)
    for g in segs:
        if g["kind"] in ("baseline", "test"):
            for L, k in ((105, 2), (50, 6)):
                for i in range(k):
                    empty[L].append((f"E{g['id']}.{L}.{i}", g["t_start"] + i * L, g["t_start"] + (i + 1) * L, "nobody home", None, g["id"]))
    wins = [(k, a, b) for L in (105, 50) for k, a, b, *_ in still[L] + empty[L]]
    data = rawwin.load(sp.parent / side["raw_file"], wins)
    for L in (105, 50):
        res = []
        for key, a, b, grp, room, sid in still[L] + empty[L]:
            v = [slow_lag1(data[key][tx][0], data[key][tx][2], a, b)[0] for tx in (1, 2, 3)]
            res.append((grp, room, sid, v))
        e = [r for r in res if r[0] == "nobody home"]; s = [r for r in res if r[0] not in ("nobody home", "redone original")]
        print(f"\n=== {L} s chunks: {len(s)} still, {len(e)} nobody home ===")
        print("  nobody home, slow lag-1 per link (TX1 TX2 TX3): " + "; ".join(f"#{r[2]} " + " ".join(f"{x:+.2f}" for x in r[3]) for r in e))
        for grp in sorted({r[0] for r in res}):
            rr = [r for r in res if r[0] == grp]
            print(f"  {grp:20s} n={len(rr):2d}: mean per link " + " ".join(f"{x:+.2f}" for x in np.mean([r[3] for r in rr], 0))
                  + f" | best link {np.mean([max(r[3]) for r in rr]):+.2f}")
        a, p = perm([max(r[3]) for r in s], [max(r[3]) for r in e])
        print(f"  PRIMARY: still vs nobody home (best of 3 links): AUC {a:.2f}, permutation p {p:.4f}")
        for grp in sorted({r[0] for r in s}):
            a, p = perm([max(r[3]) for r in s if r[0] == grp], [max(r[3]) for r in e])
            print(f"    {grp:20s} AUC {a:.2f} (p {p:.4f})")
        for room in ("Room A", "Room B", "Room C", "Entrance"):
            rr = [r for r in s if r[1] == room]
            if rr:
                a, p = perm([max(r[3]) for r in rr], [max(r[3]) for r in e])
                own = [r for r in rr if room in OWN]
                tops = sum(1 for r in own if int(np.argmax(r[3])) + 1 == OWN[room])
                print(f"    {room:8s} n={len(rr):2d}: AUC {a:.2f} (p {p:.4f})" + (f"; own board highest in {tops}/{len(own)}" if own else ""))
        if any(r[0] == "redone original" for r in res):
            print("  redone originals 9, 13, 17 (strong movement, cause not established): " + "; ".join(f"#{r[2]} " + " ".join(f"{x:+.2f}" for x in r[3]) for r in res if r[0] == "redone original"))


if __name__ == "__main__":
    main()
