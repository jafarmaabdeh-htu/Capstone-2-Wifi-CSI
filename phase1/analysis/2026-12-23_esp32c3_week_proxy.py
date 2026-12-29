"""ESP32-C3 home week, one label-free PROXY (plan in docs/results/2026-12-23_esp32c3_home_week_note.md, committed before
running): per link, the V1-style line from 2 January's quietest high-rate hour, and whether later days' quietest hours
sit under it; with the still channel's drift. Reads `tar -xzOf ARCHIVE` from standard input (no unpacked file is written);
only lines in the first 10 minutes of each hour, and only hours at the high rate, are parsed.

    tar -xzOf csi_week1_jan01-07.tar.gz | ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-23_esp32c3_week_proxy.py OUT_JSON
"""
import json, sys
from collections import Counter, defaultdict
import numpy as np
BLOCK, HP, WIN = 0.5, 0.08, 50.0


def slow_stat(t, A):
    """our slow statistic with 0.5 s blocks: block means, high-pass 0.08 Hz (FFT), lag-1 mean over subcarriers"""
    if len(t) < 50: return None
    b = ((t - t[0]) // BLOCK).astype(int); nb = int(b.max()) + 1
    if nb < 40: return None
    X = np.zeros((nb, A.shape[1])); n = np.bincount(b, minlength=nb)
    for j in range(A.shape[1]): X[:, j] = np.bincount(b, weights=A[:, j], minlength=nb)
    ok = n > 0
    if ok.mean() < 0.8: return None
    X[ok] /= n[ok, None]
    for j in range(A.shape[1]): X[~ok, j] = np.interp(np.flatnonzero(~ok), np.flatnonzero(ok), X[ok, j])
    X = X - X.mean(0); f = np.fft.rfftfreq(nb, BLOCK); S = np.fft.rfft(X, axis=0); S[f < HP] = 0; Y = np.fft.irfft(S, n=nb, axis=0)
    return float(np.mean(np.sum(Y[1:] * Y[:-1], 0) / np.maximum(np.sum(Y * Y, 0), 1e-12)))


def flush(buf, out):
    """one clock hour's first 10 minutes can sit in two files (restarts; files that start mid-hour): the pieces are merged"""
    for (day, hour, link), v in buf.items():
        v.sort(key=lambda x: x[0]); t = np.array([x[0] for x in v]); A0 = np.array([x[1] for x in v])
        keep = A0.mean(0) > 0; A = A0[:, keep] / A0[:, keep].mean(1, keepdims=True)
        vals = []; a0 = t[0]
        while a0 + WIN <= t[-1]:
            m = (t >= a0) & (t < a0 + WIN); s = slow_stat(t[m], A[m])
            if s is not None: vals.append(s)
            a0 += WIN
        r = out.setdefault(f"{day} {hour} {link}", dict(day=day, hour=hour, link=link, vals=[], psum=np.zeros(A0.shape[1]), n=0))
        r["vals"] += vals; r["n"] += len(v); r["psum"] = r["psum"] + (A0 / A0.mean(1, keepdims=True)).sum(0)
    buf.clear()


def drift_of(p, q):
    """1 - the correlation of two mean amplitude profiles, over the subcarriers present in both"""
    p, q = np.asarray(p), np.asarray(q); m = (p > 0) & (q > 0)
    return 1 - float(np.corrcoef(p[m], q[m])[0, 1])


def main():
    buf = defaultdict(list); out = {}; cur = None          # one clock hour's first 10 minutes at a time (one archive member each), then flushed
    for line in sys.stdin:
        i = line.rfind('"received_at": "')
        if i < 0 or line[i + 30:i + 32] >= "10": continue          # only the first 10 minutes of each hour (the minute's digits)
        try: d = json.loads(line)
        except Exception: continue
        c = d["csi_data"]; ra = d["received_at"]          # isoformat: no fraction when the microseconds are 0
        if len(c) != 104 or len(ra) < 19: continue
        z = np.array(c[0::2], float) + 1j * np.array(c[1::2], float); a = np.abs(z)
        if a.sum() <= 0: continue
        day, hour = ra[:10], ra[11:13]; sec = int(ra[14:16]) * 60 + float(ra[17:])
        if cur is not None and (day, hour) != cur: flush(buf, out)
        cur = (day, hour)
        buf[(day, hour, d["tx_mac"][-5:] + ">" + d["rx_mac"][-5:])].append((sec, a))
    flush(buf, out)
    kept = {}
    for k, r in out.items():          # the high rate only: at least about 6 packets a second over 5 minutes of the hour's first 10
        if r["n"] >= 6 * 300 and r["vals"]: kept[k] = dict(day=r["day"], hour=r["hour"], link=r["link"], vals=r["vals"], n=r["n"], profile=[float(x) for x in r["psum"] / r["n"]])
    out = kept
    json.dump(out, open(sys.argv[1], "w"))
    days = sorted(set(r["day"] for r in out.values())); links = sorted(set(r["link"] for r in out.values()))
    print(f"PROXY (residents at home; 'empty' not known). High-rate hour-links kept: {len(out)}; days {days}; links {len(links)}")
    base_day = next((d for d in days if len({r['hour'] for r in out.values() if r['day'] == d}) >= 12), None)
    print("high-rate hours per day: " + ", ".join(f"{d} {len({r['hour'] for r in out.values() if r['day'] == d})}" for d in days))
    print(f"line from the quietest high-rate hour of {base_day}, per link (median + 5 robust spreads of its 50 s windows)")
    res = defaultdict(list); drift = defaultdict(list); qh = defaultdict(list)
    for L in links:
        q = {}
        for d in days:
            hrs = [r for r in out.values() if r["link"] == L and r["day"] == d]
            if hrs: q[d] = min(hrs, key=lambda r: np.median(r["vals"]))
        if base_day not in q: continue
        for d in q: qh[d].append(q[d]["hour"])
        bv = np.array(q[base_day]["vals"]); m = np.median(bv); s = 1.4826 * np.median(np.abs(bv - m)); line = m + 5 * s
        for d in days:
            if d in q and d > base_day:
                res[d].append(float(np.mean(np.array(q[d]["vals"]) > line)))
                drift[d].append(drift_of(q[d]["profile"], q[base_day]["profile"]))
    common = lambda d: "%s:00 (%d links)" % Counter(qh[d]).most_common(1)[0] if qh[d] else "-"
    print(f"  {base_day}'s quietest hour, most often: {common(base_day)}")
    print("  later day  links  quietest hour's windows above the old line (median over links; share of links with more than half above)  still-channel drift (median 1 - corr)  quietest hour, most often")
    for d in sorted(res):
        r = np.array(res[d]); print(f"  {d}  {len(r):5d}  {np.median(r):.2f}; {np.mean(r > 0.5):.2f}  {np.median(drift[d]):.4f}  {common(d)}")


if __name__ == "__main__":
    main()
