#!/usr/bin/env python3
"""Reaction times of the session page (D-030), per response setting.

1. Synthetic: three links at 50 or 100 Hz; someone moves near TX2 for 4 s, then 6 s still,
   8 times; exact onsets known.
2. Real: the 2026-12-19 home recording (setup 2, 50 Hz), reference onsets from an offline,
   centred 0.5 s window.
Drives phase1/session/session.py's Session headless on data time (no web page; the page adds
up to 0.25 s for its refresh).

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-19_latency.py [recording.csi.txt]
"""
import base64, binascii, sys, tempfile, types
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "session"))
import session as S

def make_args(resp):
    return types.SimpleNamespace(response=resp, model_file=Path(tempfile.mkdtemp()) / "m.json", no_model=True, doors="closed")

def crc_line(body):
    return f"{body}*{binascii.crc_hqx(body.encode(), 0xFFFF):04X}"

def synthetic_lines(rate, seed=3):
    """(t, line) for 30 s still, then 8 x (4 s motion near TX2, 6 s still). Returns lines and onsets/offsets."""
    rng = np.random.default_rng(seed)
    base = (np.abs(np.sin(np.arange(108) / 4.0)) * 25 + 10)
    out, on, off = [], [], []
    t, seq = 0.0, {1: 0, 2: 0, 3: 0}
    timeline = [(0, 30, False)] + [(30 + 10 * i, 34 + 10 * i, True) for i in range(8)]
    for i in range(8):
        on.append(30 + 10 * i); off.append(34 + 10 * i)
    end = 30 + 80
    dt = 1.0 / rate
    while t < end:
        moving = any(a <= t < b for a, b, m in timeline if m)
        for tx in (1, 2, 3):
            lvl = (0.30 if tx == 2 else 0.05) if moving else 0.02
            a = base * np.abs(1 + rng.normal(0, lvl, 108))
            iq = np.zeros((108, 2), dtype=np.int8); iq[:, 1] = np.clip(a, 1, 127).astype(np.int8)
            body = f"C,{tx},{seq[tx]},{int(t * 1e6) % 2**32},-50,-96,003009," + base64.b64encode(iq.tobytes()).decode()
            out.append((t + tx * 0.002, crc_line(body))); seq[tx] += 1
        t += dt
    return out, on, off

def run(lines, resp, baseline_span, start_t=None):
    sess = S.Session(make_args(resp), lambda m: None, None)
    tick = S.RESPONSE[resp]["tick"]; next_tick = lines[0][0]
    b0, b1 = baseline_span; started = stopped = False
    for t, line in lines:
        sess.add_line(t, line)
        while sess.data_time >= next_tick:
            if not started and sess.data_time >= b0:
                sess.start({"kind": "baseline", "delay": 0}); started = True
            if started and not stopped and sess.data_time >= b1:
                sess.stop(); stopped = True
            sess.tick(); next_tick += tick
    return sess

def latencies(sess, onsets, offsets, want=None):
    tr = sess.transitions
    m_on = [t for t, w, v in tr if w == "motion" and v is True]
    m_off = [t for t, w, v in tr if w == "motion" and v is False]
    pl = [(t, v) for t, w, v in tr if w == "place"]
    lat_m, lat_p, lat_s, right = [], [], [], 0
    for a, b in zip(onsets, offsets):
        x = [t - a for t in m_on if a - 0.2 <= t <= b + 1]
        y = [(t - a, v) for t, v in pl if a - 0.2 <= t <= b + 1]
        z = [t - b for t in m_off if b - 0.5 <= t <= b + 4]
        if x: lat_m.append(x[0])
        if y:
            lat_p.append(y[0][0]); right += (want is None or y[0][1] == want)
        if z: lat_s.append(z[0])
    med = lambda v: f"{np.median(v):5.2f} s" if v else "   - "
    return med(lat_m), med(lat_p), med(lat_s), f"{len(lat_m)}/{len(onsets)}", f"{right}/{len(lat_p)}"

print("== Synthetic: someone moving near TX2 (Room B) 4 s, still 6 s, 8 times ==")
print("rate  response   to MOTION   to room   to STILL   detected  room right")
for rate in (50, 100):
    lines, on, off = synthetic_lines(rate)
    for resp in ("fast", "balanced", "steady"):
        sess = run(lines, resp, (2, 27))
        a, b, c, d, e = latencies(sess, on, off, "Room B")
        print(f"{rate:4d}  {resp:<9} {a:>10} {b:>9} {c:>9}   {d:>8}  {e:>9}")

if len(sys.argv) > 1:
    from datetime import datetime
    day = datetime(2026, 12, 19)
    T = lambda h: day.replace(hour=int(h[:2]), minute=int(h[3:5]), second=int(h[6:8])).timestamp()
    rec = []
    for line in open(sys.argv[1], encoding="ascii", errors="replace"):
        if line.startswith("#"): continue
        t, _, text = line.partition(" ")
        tt = float(t)
        if T("21:26:00") <= tt < T("21:32:55"):
            rec.append((tt, text.strip()))
    print("\n== Real recording, setup 2 (50 Hz): reference onsets from a centred 0.5 s window ==")
    # reference: per link score on centred 0.5 s windows every 0.05 s, thresholds from the same baseline
    ref_sess = run(rec, "fast", (T("21:26:19"), T("21:26:44")))
    thr = {tx: ref_sess.base[tx]["thr_w"][0.5] for tx in ref_sess.base}
    pk = {}
    for t, text in rec:
        b, ok = S.check_crc(text)
        r = S.parse_record(b) if ok else None
        if r: pk.setdefault(r[0], []).append((t, r[3]))
    grid = np.arange(T("21:26:50"), T("21:32:50"), 0.05)
    act = np.zeros(len(grid), dtype=bool)
    for tx, rows in pk.items():
        tt = np.array([x[0] for x in rows]); aa = np.stack([x[1] for x in rows])
        for i, c in enumerate(grid):
            m = (tt > c - 0.25) & (tt <= c + 0.25)
            if m.sum() >= 8:
                w = aa[m]; act[i] |= np.median(w.std(0) / w.mean(0)) > thr[tx]
    onsets, offsets, i = [], [], 0
    quiet = int(1.5 / 0.05)
    while i < len(act):
        if act[i] and not act[max(0, i - quiet):i].any():
            j = i
            while j < len(act) and act[j:j + quiet].any():
                j += 1
            onsets.append(grid[i]); offsets.append(grid[min(j, len(grid) - 1)]); i = j
        i += 1
    print(f"reference episodes: {len(onsets)}")
    print("response   to MOTION   to room   to STILL   detected")
    for resp in ("fast", "balanced", "steady"):
        sess = run(rec, resp, (T("21:26:19"), T("21:26:44")))
        a, b, c, d, _ = latencies(sess, onsets, offsets)
        print(f"{resp:<9} {a:>10} {b:>9} {c:>9}   {d:>8}")
