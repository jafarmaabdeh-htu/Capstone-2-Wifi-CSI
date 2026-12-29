"""NOTE (D-044, 2026-12-22): this builder scales the two training fields of a packet TOGETHER; the page scales each
field by its own mean. Kept as it was run for the night's joint results; new work uses 2026-12-22_perfield_trace.py.
A gap-free per-tick trace computed straight from a raw recording, in one pass with constant memory (read-only).

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_raw_trace.py phase1/data/STAMP_session.json OUT.npz

Used instead of the page's review replay for the whole-night tracker: that replay skips data far from steps, and
without skipping it ran too slowly and grew past 10 GB of memory (deviation from amendment 3, recorded in the
pre-registration file). Definitions follow the page where it matters:
- per packet: amplitude of the 107 usable subcarriers divided by the packet's mean amplitude (cancels the ESP32's
  automatic per-packet scaling);
- fast lag-1 (WiDetect; D-032's statistic), per link every 0.5 s over the last 2 s: each subcarrier's lag-1
  autocorrelation over consecutive sequence numbers, mean and linear trend removed, averaged over subcarriers;
- slow variation (D-034's ingredient), per link every 0.5 s: the spread of 0.5 s block means over the last 5 s,
  averaged over subcarriers, log; the room features are this minus its median during the session's baseline;
- packet loss per link over the last 3 s (from sequence numbers);
- 4 Hz block means of the normalised amplitude per link (for the slow lag-1 over any window, computed later).
"""
import base64
import json
import re
import sys
from collections import deque
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
GOOD = np.array([i for i in range(108) if i != 26])
TXS = (1, 2, 3)


def fast_lag1(ts, seqs, A):
    if len(seqs) < 60:
        return np.nan
    q = np.asarray(seqs); x = np.asarray(A, dtype=np.float64); x = x - x.mean(0)
    tt = (q - q.mean()).astype(float); den = tt @ tt
    if den > 0:
        x -= np.outer(tt, (tt @ x) / den)
    i = np.where(np.diff(q) == 1)[0]
    if len(i) < 30:
        return np.nan
    var = (x ** 2).mean(0)
    return float(np.mean((x[i] * x[i + 1]).mean(0) / np.maximum(var, 1e-12)))


def main():
    side_path, out = Path(sys.argv[1]), Path(sys.argv[2])
    side = json.loads(side_path.read_text()); raw = side_path.parent / side["raw_file"]
    buf = {tx: deque() for tx in TXS}                       # (t, seq, amp) over the last 5 s
    blk = {tx: [None, np.zeros(107), 0] for tx in TXS}       # current 0.25 s block: (index, sum, count)
    b4 = {tx: [] for tx in TXS}                              # finished 4 Hz blocks: (index, mean)
    ticks, next_tick = [], None
    with open(raw, "rb") as fh:
        for line in fh:
            sp = line.find(b" ")
            if sp < 0 or line[sp + 1:sp + 3] != b"C,":
                continue
            try:
                t = float(line[:sp]); p = line[sp + 1:].split(b",", 7)
                tx = int(p[1]); seq = int(p[2]); y = base64.b64decode(p[7].split(b"*")[0])
            except Exception:
                continue
            if len(y) != 216 or tx not in buf:
                continue
            a = np.frombuffer(y, dtype=np.int8).reshape(108, 2).astype(np.float32)
            amp = np.hypot(a[GOOD, 0], a[GOOD, 1]); m = amp.mean()
            if m <= 0:
                continue
            amp = amp / m
            if buf[tx] and (seq <= buf[tx][-1][1] or seq - buf[tx][-1][1] > 1000):
                buf[tx].clear()                              # a corrupted or reset sequence number: start fresh
            buf[tx].append((t, seq, amp))
            while buf[tx] and t - buf[tx][0][0] > 5.0:
                buf[tx].popleft()
            bi = int(t // 0.25)
            cur = blk[tx]
            if cur[0] is None:
                cur[0] = bi
            if bi != cur[0]:
                if cur[2]:
                    b4[tx].append((cur[0], (cur[1] / cur[2]).astype(np.float32)))
                cur[0], cur[1], cur[2] = bi, np.zeros(107), 0
            cur[1] += amp; cur[2] += 1
            if next_tick is None:
                next_tick = np.ceil(t * 2) / 2
            while t >= next_tick:
                row = [next_tick]
                for k in TXS:
                    b = [r for r in buf[k] if r[0] > next_tick - 2.0]
                    row.append(fast_lag1([r[0] for r in b], [r[1] for r in b], [r[2] for r in b]))
                for k in TXS:
                    b = list(buf[k])
                    if len(b) < 300:
                        row.append(np.nan); continue
                    tt = np.array([r[0] for r in b]); A = np.stack([r[2] for r in b])
                    edges = next_tick - 5.0 + 0.5 * np.arange(11)
                    means = [A[(tt >= edges[j]) & (tt < edges[j + 1])].mean(0) for j in range(10) if ((tt >= edges[j]) & (tt < edges[j + 1])).sum() >= 10]
                    row.append(float(np.log(np.mean(np.std(np.stack(means), 0)) + 1e-9)) if len(means) >= 8 else np.nan)
                for k in TXS:
                    q = [r[1] for r in buf[k] if r[0] > next_tick - 3.0]
                    row.append(1 - len(q) / max(q[-1] - q[0] + 1, 1) if len(q) > 10 else np.nan)
                ticks.append(row); next_tick += 0.5
    T = np.array(ticks)
    segs = [{k: g.get(k) for k in ("id", "kind", "place", "activity", "mark", "t_start", "t_stop", "deleted", "truth", "baseline_id", "start_wall", "mark_dist")}
            for g in side["segments"] if g.get("duration")]
    base = next((g for g in segs if g["kind"] == "baseline" and not g["deleted"]), None)
    sel = (T[:, 0] >= base["t_start"]) & (T[:, 0] <= base["t_stop"]) if base else np.zeros(len(T), bool)
    base_med = np.nanmedian(T[sel, 4:7], 0) if sel.any() else np.full(3, np.nan)
    day = datetime.fromisoformat(side["started"]).date(); press = {}
    logp = ROOT / "phase1/logs" / (side.get("run_log") or "")
    if logp.is_file():
        for m_ in re.finditer(r"^(\d\d):(\d\d):(\d\d)\s+page: /start -> #(\d+) .*?starts in", logp.read_text(errors="replace"), re.M):
            h, mi, s_ = int(m_[1]), int(m_[2]), int(m_[3])
            press[int(m_[4])] = (datetime.combine(day, datetime.min.time()) + timedelta(days=1 if h < 12 else 0, hours=h, minutes=mi, seconds=s_)).timestamp()
    bidx = sorted({i for tx in TXS for i, _ in b4[tx]})
    pos = {i: j for j, i in enumerate(bidx)}
    B = np.full((len(bidx), 3, 107), np.nan, dtype=np.float32)
    for k, tx in enumerate(TXS):
        for i, v in b4[tx]:
            B[pos[i], k] = v
    np.savez_compressed(out, t=T[:, 0], fast=T[:, 1:4], svar=T[:, 4:7], loss=T[:, 7:10], base_med=base_med,
                        tb=np.array(bidx) * 0.25, B=B, meta=json.dumps({"session": side_path.name, "segments": segs, "press": press, "started": side["started"]}))
    print(f"{side_path.name}: {len(T)} ticks, {len(bidx)} 4 Hz blocks, {len(press)} presses -> {out}")


if __name__ == "__main__":
    main()
