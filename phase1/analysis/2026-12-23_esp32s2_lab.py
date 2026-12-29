"""ESP32-S2 lab, three weeks (exploratory; note docs/results/2026-12-23_b3_esp32s2_lab_adaptation.md, committed before
computing): how long a first night's empty recording stays valid, with the note's stand-ins on 5-minute windows.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-23_esp32s2_lab.py LAB_CSV WEATHER_CSV CACHE_DIR
"""
import datetime as dt, os, sys
from multiprocessing import get_context
from pathlib import Path
import numpy as np
W5 = 300_000                      # 5 minutes in ms
MADRID_DST = dt.datetime(2023, 3, 26, 1, 0, tzinfo=dt.timezone.utc)      # Spain: UTC+1 until 26 March 01:00 UTC (02:00 local)


def local(ms):
    u = dt.datetime.fromtimestamp(ms / 1000, tz=dt.timezone.utc)
    return u + dt.timedelta(hours=2 if u >= MADRID_DST else 1)


def parse_part(args):
    path, a, b, out = args
    if os.path.exists(out + "_ts.npy"): return out
    ts, csi = [], []
    with open(path, "rb") as fh:
        fh.seek(a)
        if a: fh.readline()                                   # the line under way belongs to the part before
        while fh.tell() <= b:
            line = fh.readline()
            if not line: break
            f = line.decode("ascii", "replace").rstrip("\r\n").split(",")
            if len(f) != 155 or f[1] != "CSI_DATA": continue
            try:
                ts.append(int(f[-1])); csi.append([int(x) for x in f[26:154]])
            except ValueError:
                continue
    np.save(out + "_csi.npy", np.array(csi, dtype=np.int8)); np.save(out + "_ts.npy", np.array(ts, dtype=np.int64))
    return out


def window_stats(ts, amp):
    """per 5-minute window: n, M (median over consecutive pairs <= 1 s apart of the mean absolute change of the scaled profile), S (mean scaled profile)"""
    k = ts // W5; edges = np.flatnonzero(np.diff(k)) + 1; starts = np.r_[0, edges]; ends = np.r_[edges, len(ts)]
    out = []
    for s, e in zip(starts, ends):
        if e - s < 150: continue
        t, x = ts[s:e], amp[s:e]; d = np.diff(t) <= 1000
        if d.sum() < 50: continue
        ch = np.abs(np.diff(x, axis=0)).mean(1)[d]
        out.append((int(k[s]) * W5, e - s, float(np.median(ch)), x.mean(0)))
    return out


def main():
    path, weather, cache = sys.argv[1], sys.argv[2], sys.argv[3]; os.makedirs(cache, exist_ok=True)
    size = os.path.getsize(path); n = 8; cuts = [size * i // n for i in range(n + 1)]
    with get_context("fork").Pool(n) as pool: parts = pool.map(parse_part, [(path, cuts[i], cuts[i + 1] - 1, os.path.join(cache, f"part{i}")) for i in range(n)])
    ts = np.concatenate([np.load(p + "_ts.npy", allow_pickle=False) for p in parts]); C = np.concatenate([np.load(p + "_csi.npy", allow_pickle=False) for p in parts]).astype(np.float32)
    o = np.argsort(ts, kind="stable"); ts, C = ts[o], C[o]
    H = C[:, 1::2] + 1j * C[:, 0::2]; A = np.abs(H); keep = A.mean(0) > 1e-6; A = A[:, keep]
    good = A.mean(1) > 0; ts, A = ts[good], A[good]; A = A / A.mean(1, keepdims=True)
    print(f"packets {len(ts)}, subcarriers kept {int(keep.sum())}, from {local(ts[0]):%d %b %H:%M} to {local(ts[-1]):%d %b %H:%M} (local)")
    WS = window_stats(ts, A)
    T = np.array([w[0] for w in WS]); N = np.array([w[1] for w in WS]); M = np.array([w[2] for w in WS]); S = np.array([w[3] for w in WS])
    L = [local(t) for t in T]; hours = np.array([x.hour for x in L]); days = np.array([x.date() for x in L])
    night = (hours >= 1) & (hours < 5)
    workweeks = {dt.date(2023, 3, 6) + dt.timedelta(days=i) for i in range(5)} | {dt.date(2023, 3, 20) + dt.timedelta(days=i) for i in range(5)}
    work = np.array([d in workweeks for d in days]) & (((hours >= 10) & (hours < 13)) | ((hours >= 15) & (hours < 18)))
    print(f"5-minute windows kept: {len(T)}; nights {int(night.sum())}; working daytime {int(work.sum())}; packets per window median {np.median(N):.0f}")
    # hourly profile of M by kind of day, to see when the lab is busy (read, not used to choose anything)
    wd = np.array([x.weekday() for x in L])
    for name, sel in (("working weeks, Mon-Fri", np.array([d in workweeks for d in days])), ("week of 13 March (holiday)", np.array([dt.date(2023, 3, 13) <= d <= dt.date(2023, 3, 17) for d in days])), ("weekends", wd >= 5)):
        print(f"  M median by hour, {name:28s}: " + " ".join(f"{np.median(M[sel & (hours == h)]) * 1e3:.0f}" if (sel & (hours == h)).any() else "-" for h in range(24)) + "  (x 1000)")
    nights = sorted(set(d for d, is_n in zip(days, night) if is_n)); first = nights[0]
    def line(sel):
        m = np.median(M[sel]); s = 1.4826 * np.median(np.abs(M[sel] - m)); return m + 5 * s
    base = night & (days == first); L0 = line(base); P0 = S[base].mean(0)
    temp = {}
    for row in open(weather).read().splitlines()[4:]:
        p = row.split(",")
        if len(p) >= 2 and p[1]: temp[p[0][:13]] = float(p[1])
    print(f"\nT1 = the night of {first} ({int(base.sum())} windows); line M > {L0 * 1e3:.2f} (x 1000)")
    print("  night       days  windows  above T1's line  above the night-before line  still-channel change (1 - corr with T1)  outdoor temp at 03:00 UTC")
    prev = None
    for d in nights:
        sel = night & (days == d); fa = np.mean(M[sel] > L0); fa_prev = np.mean(M[sel] > line(night & (days == prev))) if prev else np.nan
        r = 1 - np.corrcoef(S[sel].mean(0), P0)[0, 1]; tk = f"{d.isoformat()}T03"
        print(f"  {d}  {(d - first).days:4d}  {int(sel.sum()):7d}  {fa:15.2f}  {fa_prev:27.2f}  {r:38.5f}  {temp.get(tk, float('nan')):5.1f}")
        prev = d
    for name, sel in (("working daytime, weeks of 6 and 20 March", work),):
        print(f"\n  {name}: windows {int(sel.sum())}; above T1's line {np.mean(M[sel] > L0):.2f}")
        for d in sorted(set(days[sel])): print(f"    {d}: above T1's line {np.mean(M[sel & (days == d)] > L0):.2f} ({int((sel & (days == d)).sum())} windows)")


if __name__ == "__main__":
    main()
