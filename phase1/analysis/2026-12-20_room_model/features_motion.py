"""Drift-free motion features per link and 0.5 s step (5 s and 2 s windows) for a session's baselines and walks.
Per link and window: log spread per 8 subcarrier bands, autocorrelation at lags 1/2/5/10/25 packets (mean over
subcarriers) and lag 1 per band, motion spectrum (relative power in 0.2-0.5-1-2-4-8-16-50 Hz bands, and log
absolute power), slow variation, RSSI."""
import sys, json, time, types, tempfile
from collections import deque
from pathlib import Path
import numpy as np
sys.path.insert(0, "/Users/camel/Documents/University/CSIWifi/phase1/session")
import session as S
side_path, side, raw_path, _, _ = S.open_review(Path(sys.argv[1])); out = sys.argv[2]
tmp = Path(tempfile.mkdtemp())
args = types.SimpleNamespace(response="balanced", model_file=tmp / "m.json", no_model=True, doors="closed", mute=True, replay=None)
sess = S.Session(args, lambda m: None, None)
sess.review = {"file": side_path.name, "edits_path": tmp / "e.json", "progress": 0.0, "done": False}
sess.rebuild(side, raw_path, {})
segs = []
for s in sess.segments:
    tr = s.get("trim") if any(s.get("trim") or [0, 0]) else None
    sug = s.get("trim_suggested") or {"start": 0, "end": 0}
    a, b = (tr if tr else [sug["start"], sug["end"]])
    segs.append({"id": s["id"], "kind": s["kind"], "place": s.get("place"), "t0": s["t_start"], "t1": s["t_stop"],
                 "lo": s["t_start"] + a, "hi": s["t_stop"] - b, "base_id": s["baseline_id"], "deleted": s["deleted"]})
spans = [(g["t0"] - 7, g["t1"] + 1) for g in segs]
BANDS_HZ = [0.2, 0.5, 1, 2, 4, 8, 16, 50]
LAGS = [1, 2, 5, 10, 25]
def win_feats(pts):
    """pts: list of (t, seq, amp) in time order -> feature list for this window."""
    seq = np.array([p[1] for p in pts], dtype=np.int64); a = np.stack([p[2] for p in pts]).astype(np.float64)
    keep = np.r_[True, np.diff(seq) > 0]; seq, a = seq[keep], a[keep]
    if len(seq) < 30 or seq[-1] - seq[0] > 3 * len(seq): return None
    grid = np.arange(seq[0], seq[-1] + 1)
    x = np.empty((len(grid), a.shape[1]))
    for k in range(a.shape[1]):
        x[:, k] = np.interp(grid, seq, a[:, k])
    mean = x.mean(0)
    cv = x.std(0) / np.maximum(mean, 1e-6)
    f = [np.log(max(float(cv[g].mean()), 1e-5)) for g in S.GROUPS]
    n = len(grid); tt = np.arange(n) - (n - 1) / 2
    xd = x - mean; xd -= np.outer(tt, (tt @ xd) / (tt @ tt))
    var = (xd ** 2).sum(0)
    acfs = []
    for L in LAGS:
        r = (xd[:-L] * xd[L:]).sum(0) / np.maximum(var, 1e-12)
        acfs.append(r)
    f += [float(r.mean()) for r in acfs]
    f += [float(acfs[0][g].mean()) for g in S.GROUPS]
    w = np.hanning(n)[:, None]
    P = np.abs(np.fft.rfft(xd * w, axis=0)) ** 2
    fr = np.fft.rfftfreq(n, d=0.01)
    bp = np.array([P[(fr >= lo) & (fr < hi)].sum(0) for lo, hi in zip(BANDS_HZ[:-1], BANDS_HZ[1:])])   # bands x subcarriers
    tot = bp.sum(0)
    rel = (bp / np.maximum(tot, 1e-12)).mean(1)
    f += [float(v) for v in rel]
    f += [float(np.log(max(v, 1e-12))) for v in (bp / np.maximum(mean ** 2, 1e-9)).mean(1)]
    return f
buf = {tx: deque() for tx in (1, 2, 3)}; rows = {tx: [] for tx in (1, 2, 3)}; T = []; next_t = None; t0w = time.time()
NF5 = 8 + len(LAGS) + 8 + 7 + 7
with open(raw_path, encoding="ascii", errors="replace") as fh:
    for line in fh:
        if line[0] == "#": continue
        ts, _, text = line.partition(" ")
        try: t = float(ts)
        except ValueError: continue
        if not any(a <= t <= b for a, b in spans):
            next_t = None; continue
        body, ok = S.check_crc(text.strip())
        r = S.parse_record(body) if ok else None
        if r is None: continue
        tx, seq, rssi, amp = r
        if tx not in buf: continue
        b = buf[tx]; b.append((t, seq, amp, rssi))
        while b and t - b[0][0] > 5.05: b.popleft()
        if next_t is None: next_t = t + 0.5
        while t >= next_t:
            T.append(next_t)
            for k in (1, 2, 3):
                pts = [(p[0], p[1], p[2]) for p in buf[k] if p[0] > next_t - 5.0]
                pts2 = [p for p in pts if p[0] > next_t - 2.0]
                f5 = win_feats(pts) if len(pts) >= 300 else None
                f2 = win_feats(pts2) if len(pts2) >= 120 else None
                rs = [p[3] for p in buf[k] if p[0] > next_t - 1.0]
                row = (f5 if f5 else [np.nan] * NF5) + (f2 if f2 else [np.nan] * NF5) + [float(np.mean(rs)) if rs else np.nan]
                rows[k].append(row)
            next_t += 0.5
np.savez(out, T=np.array(T), F1=np.array(rows[1]), F2=np.array(rows[2]), F3=np.array(rows[3]), segs=json.dumps(segs))
print(f"{len(T)} steps, {np.array(rows[1]).shape} per link, {time.time() - t0w:.0f} s")
