"""Check (2026-12-22): the page's own code and the offline pipelines on the same recording, so that no second scaling
difference hides anywhere. For a stretch of tonight's raw stream, every 0.5 s and per link:
 - the page's fast statistic: session.parse_record (each training field divided by its own mean) -> Link -> link_acf(2 s);
 - the offline per-field trace (2026-12-22_perfield_trace.py) at the same tick;
 - the offline joint trace (2026-12-22_raw_trace.py: both fields divided together) at the same tick.
Also the per-packet amplitudes themselves: parse_record against the cache with CSI_PERFIELD=1 (should be equal up to
float16 rounding) and against the joint cache.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_pipeline_check.py TRACE_DIR CACHE_DIR [START_HH:MM:SS] [MINUTES]
"""
import os, sys
from datetime import datetime, timedelta
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "phase1/session")); sys.path.insert(0, str(Path(__file__).parent))
import session as S
import ampcache
STAMP = "2026-12-21_223210"
tdir, cache = Path(sys.argv[1]), Path(sys.argv[2])
hhmmss = sys.argv[3] if len(sys.argv) > 3 else "00:28:40"; minutes = float(sys.argv[4]) if len(sys.argv) > 4 else 6
day = datetime(2026, 12, 22) if hhmmss < "12" else datetime(2026, 12, 21)
t0 = (day + timedelta(hours=int(hhmmss[:2]), minutes=int(hhmmss[3:5]), seconds=int(hhmmss[6:]))).timestamp(); t1 = t0 + 60 * minutes
links = {tx: S.Link() for tx in (1, 2, 3)}; page = {tx: [] for tx in (1, 2, 3)}; pk = {tx: [] for tx in (1, 2, 3)}
next_tick = None
with open(ROOT / f"phase1/data/{STAMP}_session.csi.txt", "r", errors="replace") as fh:
    for line in fh:
        sp = line.find(" ")
        if sp < 0 or line[sp + 1:sp + 3] != "C,":
            continue
        t = float(line[:sp])
        if t < t0 - 3:
            continue
        if t > t1:
            break
        r = S.parse_record(line[sp + 1:].strip().split("*")[0])
        if r is None:
            continue
        tx, seq, rssi, amp = r
        if tx not in links:
            continue
        links[tx].add(t, seq, rssi, amp)
        if t >= t0:
            pk[tx].append((t, amp))
        if next_tick is None:
            next_tick = np.ceil(max(t, t0) * 2) / 2
        while t >= next_tick and next_tick <= t1:
            for k in (1, 2, 3):
                v = S.link_acf(links[k], next_tick, 2.0); page[k].append((next_tick, np.nan if v is None else v))
            next_tick += 0.5
pf = np.load(tdir / f"rawtrace_pf_{STAMP}.npz"); jt = np.load(tdir / f"rawtrace_{STAMP}.npz")
print(f"stretch {datetime.fromtimestamp(t0):%H:%M:%S} + {minutes:.0f} min; {sum(len(v) for v in page.values())} page values")
for k in (1, 2, 3):
    P = np.array(page[k]); idx = np.searchsorted(pf["t"], P[:, 0]); ok = (idx < len(pf["t"])) & np.isfinite(P[:, 1])
    idx = idx[ok]; same = np.abs(pf["t"][idx] - P[ok, 0]) < 0.01
    a, b, c_ = P[ok, 1][same], pf["fast"][idx[same], k - 1], jt["fast"][idx[same], k - 1]
    m = np.isfinite(b) & np.isfinite(c_)
    print(f"  TX{k}: page link_acf vs offline per-field: corr {np.corrcoef(a[m], b[m])[0, 1]:.4f}, median |diff| {np.median(np.abs(a[m] - b[m])):.4f}; "
          f"vs offline joint: corr {np.corrcoef(a[m], c_[m])[0, 1]:.4f}, median |diff| {np.median(np.abs(a[m] - c_[m])):.4f} (n={m.sum()})")
c = ampcache.load(cache, STAMP)
for k in (1, 2, 3):
    T = np.array([x[0] for x in pk[k]]); A = np.stack([x[1] for x in pk[k]])
    os.environ["CSI_PERFIELD"] = "1"; tc, _, _, ac = ampcache.window(c, k, t0, t1)
    os.environ["CSI_PERFIELD"] = "0"; _, _, _, aj = ampcache.window(c, k, t0, t1)
    n = min(len(T), len(tc)); same = np.abs(T[:n] - tc[:n]) < 1e-6
    print(f"  TX{k} packets: parse_record vs cache per-field: max |diff| {np.abs(A[:n][same] - ac[:n][same]).max():.4f} (float16 storage); "
          f"vs cache joint: median |diff| {np.median(np.abs(A[:n][same] - aj[:n][same])):.4f} ({same.sum()} packets)")
