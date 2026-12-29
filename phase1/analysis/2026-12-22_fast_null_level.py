"""Exploratory (amendment 4): why does the fast lag-1 statistic's nobody-home level move between and within sessions?
Per nobody-home recording (baselines, Empty tests), per link and 2 s window: the standard statistic (all consecutive
pairs) and a gap-robust one (only pairs inside runs of at least 5 consecutive packets), with the window's packet loss.
Theory (WiDetect): about -1/T with T the number of pairs, whatever the noise level."""
import json, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import rawwin
def stats(t, seq, csi, t0, t1):
    amp = np.abs(csi[:, rawwin.GOOD]).astype(np.float64); amp /= np.maximum(amp.mean(1, keepdims=True), 1e-9)
    out = []
    for s in np.arange(t0, t1 - 2, 2.0):
        sel = (t >= s) & (t < s + 2); x = amp[sel]; q = seq[sel]
        if len(q) < 100: continue
        x = x - x.mean(0); tt = (q - q.mean()).astype(float); x -= np.outer(tt, (tt @ x) / (tt @ tt)); var = (x ** 2).mean(0)
        d = np.diff(q); i = np.where(d == 1)[0]
        run_ok = np.zeros(len(q), bool)                           # packets inside runs of >= 5 consecutive sequence numbers
        start = 0
        for k in range(1, len(q) + 1):
            if k == len(q) or q[k] - q[k - 1] != 1:
                if k - start >= 5: run_ok[start:k] = True
                start = k
        j = np.array([p for p in i if run_ok[p] and run_ok[p + 1]])
        loss = 1 - len(q) / max(q[-1] - q[0] + 1, 1)
        std = float(np.mean((x[i] * x[i + 1]).mean(0) / np.maximum(var, 1e-12)))
        rob = float(np.mean((x[j] * x[j + 1]).mean(0) / np.maximum(var, 1e-12))) if len(j) > 50 else np.nan
        out.append((std, rob, loss, len(i)))
    return np.array(out)
rows = []
for name in ("2026-12-20_013941", "2026-12-20_020702", "2026-12-20_222340", "2026-12-21_223210"):
    sp = ROOT / f"phase1/data/{name}_session.json"; side = json.loads(sp.read_text())
    segs = [g for g in side["segments"] if g.get("duration") and not g["deleted"] and (g["kind"] == "baseline" or (g["kind"] == "test" and g.get("truth") == "Empty"))]
    data = rawwin.load(sp.parent / side["raw_file"], [(g["id"], g["t_start"], g["t_stop"]) for g in segs])
    for g in segs:
        for tx in (1, 2, 3):
            st = stats(*data[g["id"]][tx], g["t_start"], g["t_stop"])
            rows.append((name, g["id"], g["kind"], g.get("start_wall"), tx, st))
print("per nobody-home recording and link: standard / gap-robust lag-1 (median of 2 s windows), 99th percentile, loss, theory -1/T")
for name, gid, kind, wall, tx, st in rows:
    print(f"  {name[:17]} #{gid:2d} {kind:8s} {wall} TX{tx}: std {np.median(st[:, 0]):+.4f} (p99 {np.percentile(st[:, 0], 99):+.3f}) | robust {np.nanmedian(st[:, 1]):+.4f} "
          f"(p99 {np.nanpercentile(st[:, 1], 99):+.3f}) | loss {100 * np.median(st[:, 2]):4.1f} % (max {100 * st[:, 2].max():4.1f}) | -1/T {-1 / np.median(st[:, 3]):+.4f}")
allst = np.vstack([r[5] for r in rows]); ok = np.isfinite(allst[:, 1])
print(f"\nall nobody-home 2 s windows: corr(std, loss) {np.corrcoef(allst[:, 0], allst[:, 2])[0, 1]:+.2f}; corr(robust, loss) {np.corrcoef(allst[ok, 1], allst[ok, 2])[0, 1]:+.2f}")
for lo, hi in ((0, 0.01), (0.01, 0.03), (0.03, 0.1), (0.1, 1)):
    m = (allst[:, 2] >= lo) & (allst[:, 2] < hi)
    if m.any():
        print(f"  loss {100 * lo:.0f}-{100 * hi:.0f} %: n={m.sum():4d} std median {np.median(allst[m, 0]):+.4f}, robust median {np.nanmedian(allst[m & ok, 1]):+.4f}")
