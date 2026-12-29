"""Per-step (0.5 s) candidate motion features per link, for the baselines and teach segments of a session (with
the suggested trims): the page's raw ingredients (link_raw), CV medians for several windows, the lag-1..3
autocorrelation of each subcarrier's amplitude (consecutive sequence numbers only, linear detrend), and the
share of variance in the first principal component (detrended, 5-packet smoothing)."""
import sys, json, time, types, tempfile
from collections import deque
from pathlib import Path
import numpy as np
sys.path.insert(0, "/Users/camel/Documents/University/CSIWifi/phase1/session")
import session as S
side_path, side, raw_path, _, _ = S.open_review(Path(sys.argv[1]))
out = sys.argv[2]
tmp = Path(tempfile.mkdtemp())
args = types.SimpleNamespace(response="balanced", model_file=tmp / "m.json", no_model=True, doors="closed", mute=True, replay=None)
sess = S.Session(args, lambda m: None, None)
sess.review = {"file": side_path.name, "edits_path": tmp / "e.json", "progress": 0.0, "done": False}
sess.rebuild(side, raw_path, {})
segs = []
for s in sess.segments:
    sug = s.get("trim_suggested") or {"start": 0, "end": 0}
    segs.append({"id": s["id"], "kind": s["kind"], "place": s.get("place"), "activity": s.get("activity"),
                 "t0": s["t_start"], "t1": s["t_stop"], "lo": s["t_start"] + sug["start"], "hi": s["t_stop"] - sug["end"],
                 "base_id": s["baseline_id"], "baseline": s.get("baseline")})
spans = [(g["t0"] - 7, g["t1"] + 1) for g in segs]
CVW = (0.5, 0.75, 1.0, 2.0, 3.0, 5.0)
ACW = (1.0, 2.0, 5.0)

def acf_feats(a, seq):
    x = a - a.mean(0)
    tt = (seq - seq.mean()).astype(float)
    den = float((tt ** 2).sum())
    if den > 0:
        x = x - np.outer(tt, (tt @ x) / den)
    var = (x ** 2).mean(0)
    res = []
    for L in (1, 2, 3):
        j = np.searchsorted(seq, seq + L)
        ok = (j < len(seq))
        ok[ok] &= seq[j[ok]] == seq[ok] + L
        i = np.where(ok)[0]
        if len(i) < 10:
            res += [np.nan, np.nan]; continue
        acf = (x[i] * x[j[i]]).mean(0) / np.maximum(var, 1e-12)
        res += [float(acf.mean()), float(np.median(acf))]
    # PC1 share after 5-packet smoothing
    if len(x) >= 20:
        k = 5
        c = np.cumsum(np.vstack([np.zeros((1, x.shape[1])), x]), 0)
        xs = (c[k:] - c[:-k]) / k
        sv = np.linalg.svd(xs - xs.mean(0), compute_uv=False)
        res.append(float(sv[0] ** 2 / max((sv ** 2).sum(), 1e-12)))
    else:
        res.append(np.nan)
    return res   # acf1 mean, acf1 med, acf2 mean, acf2 med, acf3 mean, acf3 med, pc1 share

links = {tx: S.Link() for tx in (1, 2, 3)}
buf = {tx: deque() for tx in (1, 2, 3)}
rows = {tx: [] for tx in (1, 2, 3)}; T = []
next_t = None; t0w = time.time()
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
        links[tx].add(t, seq, rssi, amp)
        b = buf[tx]; b.append((t, seq, amp))
        while b and t - b[0][0] > 5.05: b.popleft()
        if next_t is None: next_t = t + 0.5
        while t >= next_t:
            T.append(next_t)
            for k in (1, 2, 3):
                raw, m, rs = S.link_raw(links[k], next_t)
                row = list(raw) if raw is not None else [np.nan] * S.NR
                pts = list(buf[k])
                tt = np.array([p[0] for p in pts]) if pts else np.array([])
                for w in CVW:
                    msk = tt > next_t - w
                    if msk.sum() >= max(8, int(30 * w)):
                        a = np.stack([pts[i][2] for i in np.where(msk)[0]])
                        row.append(float(np.median(a.std(0) / np.maximum(a.mean(0), 1e-6))))
                    else:
                        row.append(np.nan)
                for w in ACW:
                    msk = tt > next_t - w
                    if msk.sum() >= max(20, int(30 * w)):
                        idx = np.where(msk)[0]
                        a = np.stack([pts[i][2] for i in idx]).astype(np.float64)
                        sq = np.array([pts[i][1] for i in idx], dtype=np.int64)
                        o = np.argsort(sq, kind="stable"); a, sq = a[o], sq[o]
                        keep = np.r_[True, np.diff(sq) > 0]
                        row += acf_feats(a[keep], sq[keep])
                    else:
                        row += [np.nan] * 7
                rows[k].append(row)
            next_t += 0.5
np.savez(out, T=np.array(T), F1=np.array(rows[1]), F2=np.array(rows[2]), F3=np.array(rows[3]),
         CVW=np.array(CVW), ACW=np.array(ACW), segs=json.dumps(segs))
print(f"{len(T)} steps, {np.array(rows[1]).shape} per link, {time.time()-t0w:.0f} s")
