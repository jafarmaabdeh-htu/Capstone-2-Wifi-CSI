"""S9 (exploratory): each link's level over the night of 2026-12-21 (22:32 to about 02:05).

One-minute medians of the reported RSSI per link, the share of packets lost, and the share of packets in yellow's (and
every link's) upper gain state (legacy/HT level ratio above 0.78). Ramp or steps: a straight line over the night (dB per
hour) and the largest minute-to-minute changes, with the nearest step boundary of the session (start or stop of a
segment). And the RSSI's own wander inside the nobody-home recordings: lag-1 autocorrelation of the per-packet RSSI,
the share of its variance below 0.1 Hz, and whether the three links wander together.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_s9_levels_night.py AMPCACHE_DIR
"""
import json, sys
from datetime import datetime
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import ampcache
STAMP = "2026-12-21_223210"; NAME = {1: "orange", 2: "white", 3: "yellow"}; LF = ampcache.LF
c = ampcache.load(Path(sys.argv[1]), STAMP); side = json.loads((ROOT / f"phase1/data/{STAMP}_session.json").read_text())
segs = sorted([g for g in side["segments"] if not g.get("deleted") and g.get("t_start")], key=lambda g: g["t_start"])
bounds = np.array(sorted([g["t_start"] for g in segs] + [g["t_stop"] for g in segs]))
clock = lambda ts: datetime.fromtimestamp(ts).strftime("%H:%M")
t0 = min(float(c[tx][0][0]) for tx in (1, 2, 3)); t1 = max(float(c[tx][0][-1]) for tx in (1, 2, 3))
edges = np.arange(t0, t1 + 60, 60.0)
M = {}
for tx in (1, 2, 3):
    t, seq, rssi, amp = c[tx]; t = np.asarray(t); seq = np.asarray(seq); rssi = np.asarray(rssi, float)
    # the legacy/HT ratio from the joint-scaled amplitudes, in chunks (memory)
    ratio = np.empty(len(t))
    for i in range(0, len(t), 200000):
        A = np.asarray(amp[i:i + 200000], dtype=np.float32); ratio[i:i + 200000] = A[:, LF == 0].mean(1) / np.maximum(A[:, LF == 1].mean(1), 1e-9)
    idx = np.searchsorted(edges, t) - 1; n = len(edges) - 1
    med = np.full(n, np.nan); up = np.full(n, np.nan); loss = np.full(n, np.nan)
    for k in range(n):
        s = idx == k
        if s.sum() > 300:
            med[k] = np.median(rssi[s]); up[k] = np.mean(ratio[s] > 0.78); q = seq[s]; loss[k] = 1 - len(q) / max(q.max() - q.min() + 1, 1)
    M[tx] = dict(med=med, up=up, loss=loss, t=t, rssi=rssi, seq=seq)
mid = (edges[:-1] + edges[1:]) / 2
print(f"night {clock(t0)} to {clock(t1)}, {len(mid)} minutes")
for tx in (1, 2, 3):
    m = M[tx]["med"]; ok = np.isfinite(m); b = np.polyfit((mid[ok] - t0) / 3600, m[ok], 1)
    q = np.nanpercentile(m, [5, 50, 95]); first = np.nanmedian(m[:15]); last = np.nanmedian(m[ok][-15:])
    d = np.diff(m); big = np.argsort(-np.nan_to_num(np.abs(d)))[:5]
    near = lambda ts: np.min(np.abs(bounds - ts))
    print(f"  {NAME[tx]:6s}: RSSI per minute 5/50/95 % {q[0]:.0f}/{q[1]:.0f}/{q[2]:.0f} dBm; first 15 min {first:.1f}, last 15 min {last:.1f}; straight line {b[0]:+.2f} dB per hour; "
          f"largest minute-to-minute changes: " + ", ".join(f"{d[k]:+.0f} dB at {clock(mid[k + 1])} ({near(edges[k + 1]):.0f} s from a step boundary)" for k in big))
    u = M[tx]["up"]; l = M[tx]["loss"]
    print(f"          upper gain state share per minute 5/50/95 % " + "/".join(f"{v:.2f}" for v in np.nanpercentile(u, [5, 50, 95])) + f"; first hour {np.nanmean(u[:60]):.2f}, second {np.nanmean(u[60:120]):.2f}, third {np.nanmean(u[120:180]):.2f}, after {np.nanmean(u[180:]):.2f}"
          f"; loss per minute median {100 * np.nanmedian(l):.1f} %, 95 % {100 * np.nanpercentile(l, 95):.1f} %")
# hour-by-hour medians to see a ramp or steps at a glance
print("\n  RSSI, 15-minute medians (orange / white / yellow):")
for k in range(0, len(mid), 15):
    print(f"    {clock(mid[k])}: " + " / ".join(f"{np.nanmedian(M[tx]['med'][k:k + 15]):.1f}" for tx in (1, 2, 3)) + "   upper share " + " / ".join(f"{np.nanmean(M[tx]['up'][k:k + 15]):.2f}" for tx in (1, 2, 3)))
# do the links wander together? correlation of minute medians after removing each link's straight line
R = np.array([M[tx]["med"] for tx in (1, 2, 3)]); ok = np.isfinite(R).all(0)
Rd = np.array([r[ok] - np.polyval(np.polyfit(mid[ok], r[ok], 1), mid[ok]) for r in R])
cc = np.corrcoef(Rd); print(f"\n  minute medians, detrended, correlation between links: orange-white {cc[0, 1]:+.2f}, orange-yellow {cc[0, 2]:+.2f}, white-yellow {cc[1, 2]:+.2f}")
# RSSI wander inside the nobody-home recordings
print("\n  RSSI inside the nobody-home recordings (#1, #2, #33): per-packet lag-1 autocorrelation, share of variance below 0.1 Hz (1 s means), SD")
for g in [g for g in segs if g["kind"] in ("baseline", "test")]:
    line = []
    S = {}
    for tx in (1, 2, 3):
        t, r = M[tx]["t"], M[tx]["rssi"]; s = (t >= g["t_start"] + 30) & (t < g["t_stop"]); x = r[s] - r[s].mean(); tt = t[s]
        ac = np.corrcoef(x[:-1], x[1:])[0, 1]; sec = np.floor(tt - tt[0]).astype(int); m1 = np.bincount(sec, x) / np.maximum(np.bincount(sec), 1)
        F = np.abs(np.fft.rfft(m1 - m1.mean())) ** 2; f = np.fft.rfftfreq(len(m1), 1.0); low = F[(f > 0) & (f < 0.1)].sum() / F[f > 0].sum()
        var1s = np.var(m1) / np.var(x); S[tx] = m1
        line.append(f"{NAME[tx]} lag-1 {ac:+.2f}, 1 s means hold {100 * var1s:.0f} % of the variance, {100 * low:.0f} % of that below 0.1 Hz, SD {np.std(x):.1f} dB")
    L = min(len(S[1]), len(S[2]), len(S[3])); cc = np.corrcoef([S[tx][:L] for tx in (1, 2, 3)])
    print(f"    #{g['id']} {g.get('start_wall')}: " + "; ".join(line) + f"; 1 s means between links r {cc[0, 1]:+.2f}/{cc[0, 2]:+.2f}/{cc[1, 2]:+.2f}")
