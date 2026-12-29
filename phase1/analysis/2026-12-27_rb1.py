"""RB-1 (plan docs/results/2026-12-27_rb_plan.md, e4fd7eb; exploratory, after the test): lying - what is the signal, and
does it hold against more empty time? Yellow alone. L2's breathing detector imported unchanged. Prints only.

    .venv-ml/bin/python -I phase1/analysis/2026-12-27_rb1.py > phase1/analysis/2026-12-27_rb1_output.txt
"""
import binascii, contextlib, importlib.util, io, json, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m
    with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(m)
    return m


ra = _load("ra", HERE / "2026-12-27_ra.py"); rs, bs, ts, sns, sw = ra.rs, ra.bs, ra.ts, ra.sns, ra.sw
lr = _load("lr", HERE / "2026-12-25_l_resting.py")
TX = 3
TODAY = "2026-12-27_084520"; S21 = "2026-12-21_223210"; S24 = "2026-12-24_205425"


def periodo_rate(Y, keep, fs=5.0):
    """a copy of lr.periodo (L2) that also returns the frequency of S1's maximum; S1 is checked equal to lr.periodo's"""
    n = len(Y); Y = Y.copy(); Y -= Y[keep].mean(0); Y[~keep] = 0.0
    f = np.fft.rfftfreq(n, 1 / fs); F = np.fft.rfft(Y, axis=0); F[f < 0.08] = 0; Y = np.fft.irfft(F, n=n, axis=0); Y[~keep] = 0.0
    w = np.hanning(n); N = 4 * n; fg = np.fft.rfftfreq(N, 1 / fs)
    P = np.abs(np.fft.rfft(Y * w[:, None], n=N, axis=0)) ** 2
    band = (fg >= 0.08) & (fg <= 1.0); med = np.median(P[band], axis=0); Pw = P / np.maximum(med, 1e-30)
    sel = (fg >= 0.15) & (fg <= 0.50); f1 = fg[sel]
    P2 = np.column_stack([np.interp(2 * f1, fg, Pw[:, k]) for k in range(Pw.shape[1])])
    m = (Pw[sel] + 0.5 * P2).mean(1); k = int(np.argmax(m))
    _, _, Vt = np.linalg.svd(Y, full_matrices=False); pc = Y @ Vt[0]
    lags = np.arange(int(2.5 * fs), int(6.7 * fs) + 1); pcz = pc - pc.mean(); den = float(np.sum(pcz ** 2)) or 1e-30
    acf = max(float(np.sum(pcz[:-L] * pcz[L:]) / den) for L in lags)
    return float(m[k]), 60.0 * float(f1[k]), acf


def breath(d, g, a, b):
    t, amp = d[0], d[2]; A, B = g["t_start"] + a, g["t_start"] + b
    X = lr.blocks5(t, amp, A, B)
    if X is None: return None
    Y = X @ sns.B3; keep = np.ones(len(Y), bool)
    s1, s2 = lr.periodo(Y, keep); s1b, rate, acf = periodo_rate(Y, keep)
    assert abs(s1 - s1b) < 1e-9 * max(1.0, abs(s1)), "the copy of periodo differs from L2's"
    return dict(S1=s1, S2=s2, rate=rate, acf=acf)


def events(d, g, a, b):
    t, seq, amp, _ = ts.sel(d, g["t_start"] + a, g["t_start"] + b); sub = sw.subwindows(amp, seq) > bs.WALK_CUT
    return int(np.sum(sub[1:] & ~sub[:-1]) + (1 if len(sub) and sub[0] else 0)), int(len(sub))


def rawstats(stamp, wins):
    """yellow's packets per window from the raw file: median RSSI, median noise floor, inter-packet time (receiver clock)
    median and spread in ms, loss from the counter; wins = {key: (t0, t1)}"""
    side = json.loads((ROOT / f"phase1/data/{stamp}_session.json").read_text()); raw = ROOT / "phase1/data" / side["raw_file"]
    acc = {k: [] for k in wins}; tmax = max(b for _, b in wins.values())
    with open(raw, "rb") as fh:
        for line in fh:
            sp = line.find(b" ")
            if sp < 0 or line[sp + 1:sp + 3] != b"C,": continue
            try: t = float(line[:sp])
            except ValueError: continue
            if t > tmax: break
            body = line[sp + 1:].rstrip(b"\r\n"); txt, star, crc = body.rpartition(b"*")
            try:                                     # only lines whose checksum holds (as tools/check_stream.py)
                if not star or len(crc) != 4 or int(crc, 16) != binascii.crc_hqx(txt, 0xFFFF): continue
                p = txt.split(b",", 6)
                if len(p) != 7 or p[1] != b"3": continue
                row = (int(p[2]), int(p[3]), int(p[4]), int(p[5]))
            except ValueError:
                continue
            for k, (a, b) in wins.items():
                if a <= t <= b: acc[k].append(row)
    out = {}
    for k, rows in acc.items():
        if not rows: out[k] = None; continue
        a = np.array(rows); seq, us, rssi, nf = a[:, 0], a[:, 1].astype(np.int64), a[:, 2], a[:, 3]
        d = np.diff(us); d[d < 0] += 2 ** 32; d = d / 1000.0
        span = int(seq.max() - seq.min() + 1)
        out[k] = dict(rssi=float(np.median(rssi)), nf=float(np.median(nf)), dt_med=float(np.median(d)), dt_sd=float(np.std(d)),
                      dt_p99=float(np.percentile(d, 99)), loss=100.0 * (1 - len(np.unique(seq)) / span), n=len(seq))
    return out


def main():
    print("RB-1, after the test (plan e4fd7eb). Yellow alone. L2's detector unchanged (S1 checked equal to lr.periodo's).\n")
    side = json.loads((ROOT / f"phase1/data/{TODAY}_session.json").read_text())
    L = {e["trial"]: e for e in json.loads(ra.LIST.read_text())["trials"]}
    seg = {g["plan_step"]: g for g in side["segments"] if not g.get("deleted")}
    trials = {n: (ra.KIND[L[n]["kind"]], seg[f"BT_{n:02d}"]["id"]) for n in range(1, 29)}
    ids = [i for _, i in trials.values()] + [seg["main 2"]["id"]]
    segs, data, _ = ts.load(ROOT / f"phase1/data/{TODAY}_session.json", ids)

    # a) the spectrum
    print("=== a) L2's breathing detector on today's still trials and nobody-home trials (60 s windows 30-90 and 60-120 s)")
    print("    trial class     window   S1     S2    rate/min  acf(2.5-6.7 s)   | events (runs of moving sub-windows, 30-120 s)")
    res = {}
    for cls in ("lying", "sitting", "standing", "empty"):
        for n, (c, i) in trials.items():
            if c != cls: continue
            d = data[i][TX]; g = segs[i]; ev, nsub = events(d, g, 30.0, 120.0)
            rows = [breath(d, g, a, a + 60.0) for a in (30.0, 60.0)]; res[n] = (cls, rows, ev)
            for a, r in zip((30, 60), rows):
                print(f"    #{n:2d} {cls:8s} {a:3d}-{a + 60:3d} s {r['S1']:6.2f} {r['S2']:6.3f} {r['rate']:7.1f}   {r['acf']:+.2f}" + (f"            | {ev} events in {nsub} sub-windows" if a == 30 else ""))
    gm = segs[seg["main 2"]["id"]]; dm = data[seg["main 2"]["id"]][TX]
    nullm = [breath(dm, gm, a, a + 60.0) for a in np.arange(60.0, 541.0, 30.0)]
    nullt = [r for n, (c, rows, _) in res.items() if c == "empty" for r in rows]
    s1m = np.array([r["S1"] for r in nullm]); s1t = np.array([r["S1"] for r in nullt])
    print(f"  today's empty-house recording, 60 s windows from 60 s every 30 s ({len(s1m)}): S1 median {np.median(s1m):.2f}, largest {s1m.max():.2f}; "
          f"rates of its maxima {sorted(round(r['rate'], 1) for r in nullm)}")
    print(f"  the four nobody-home trials' 8 windows: S1 median {np.median(s1t):.2f}, largest {s1t.max():.2f}")
    top = max(s1m.max(), s1t.max())
    for cls in ("lying", "sitting", "standing"):
        v = [r["S1"] for n, (c, rows, _) in res.items() if c == cls for r in rows]
        print(f"  {cls}: S1 {', '.join(f'{x:.2f}' for x in v)}; above every empty window ({top:.2f}): {sum(x > top for x in v)}/{len(v)}")

    # b) the floor
    print("\n=== b) the projection without the clamp (raw lag-1 r; the registered dB clamps r at 1e-4 = -40 dB)")
    for cls in ("empty", "lying"):
        for n, (c, i) in trials.items():
            if c != cls: continue
            r100 = rs.proj_r1(data[i], segs[i]["t_start"] + 30, segs[i]["t_start"] + 100)[TX]
            r120 = rs.proj_r1(data[i], segs[i]["t_start"] + 30, segs[i]["t_start"] + 120)[TX]
            print(f"    #{n:2d} {cls:6s} r (30-100 s) {r100:+.4f}  dB {bs.mdb(r100):+6.1f} | r (30-120 s) {r120:+.4f}")

    # c) more empty time
    print("\n=== c) more empty time: 70 s windows every 10 s from 30 s, yellow's projection (dB as registered, clamped)")
    s21, d21, _ = ts.load(bs.side(S21), [1, 2, 33]); s24, d24, _ = ts.load(bs.side(S24), [1, 20, 33, 40])
    groups = [("today main 2", [(segs[seg['main 2']['id']], data[seg['main 2']['id']])]),
              ("today nobody-home trials", [(segs[i], data[i]) for n, (c, i) in trials.items() if c == "empty"]),
              ("24 Dec empties #1 #20 #33 #40", [(s24[i], d24[i]) for i in (1, 20, 33, 40)]),
              ("21 Dec empties #1 #2 #33", [(s21[i], d21[i]) for i in (1, 2, 33)])]
    for name, recs in groups:
        vals, rr = [], []
        for g, d in recs:
            for A, B in bs.tiles(g, 70.0, 30.0, 10.0):
                r = rs.proj_r1(d, A, B)
                if r is None: continue
                vals.append(bs.mdb(r[TX])); rr.append(r[TX])
        v = np.array(vals)
        print(f"  {name}: {len(v)} windows; above -27 dB {int(np.sum(v > -27))}, above -14.2 dB {int(np.sum(v > -14.2))}, above -12.16 dB {int(np.sum(v > -12.16))}; "
              f"highest {v.max():+.1f} dB (r {max(rr):+.4f}); share at the -40 dB floor {np.mean(v <= -39.99):.2f}")

    # d) why today and not 21 December
    print("\n=== d) 21 December's Room A steps against today's (yellow; 30-100 s)")
    R21 = {12: "lying", 21: "lying", 3: "sitting", 26: "sitting", 29: "standing", 31: "standing", 6: "walking", 23: "walking"}
    s21b, d21b, _ = ts.load(bs.side(S21), sorted(R21))
    side21 = json.loads(bs.side(S21).read_text()); L21 = {g["id"]: g for g in side21["segments"]}
    w21 = {i: (s21b[i]["t_start"] + 30, s21b[i]["t_start"] + 100) for i in R21}
    wt = {n: (segs[i]["t_start"] + 30, segs[i]["t_start"] + 100) for n, (c, i) in trials.items() if c in ("lying", "sitting", "standing")}
    r21 = rawstats(S21, w21); rt = rawstats(TODAY, wt)
    print("    night  step  class     RSSI   noise  dt med/sd/p99 ms    loss %  page loss %  Wi-Fi  boards  r      S1(30-90)")
    for i, cls in sorted(R21.items(), key=lambda x: (x[1], x[0])):
        st = r21[i]; r = rs.proj_r1(d21b[i], *w21[i]); b = breath(d21b[i][TX], s21b[i], 30.0, 90.0)
        wifi = "off" if i >= 29 else "on"
        print(f"    21Dec  #{i:2d}  {cls:8s} {st['rssi']:5.0f}  {st['nf']:5.0f}  {st['dt_med']:5.2f}/{st['dt_sd']:5.2f}/{st['dt_p99']:6.1f}  {st['loss']:6.2f}  {L21[i]['links']['3']['loss']:6.1f}      {wifi:4s}   3      {r[TX] if r else float('nan'):+.3f}  {b['S1']:.2f}")
    for n, (c, i) in sorted(((n, v) for n, v in trials.items() if v[0] in ("lying", "sitting", "standing")), key=lambda x: (x[1][0], x[0])):
        st = rt[n]; r = rs.proj_r1(data[i], *wt[n]); b = breath(data[i][TX], segs[i], 30.0, 90.0)
        print(f"    27Dec  #{n:2d}  {c:8s} {st['rssi']:5.0f}  {st['nf']:5.0f}  {st['dt_med']:5.2f}/{st['dt_sd']:5.2f}/{st['dt_p99']:6.1f}  {st['loss']:6.2f}  {seg[f'BT_{n:02d}']['links']['3']['loss']:6.1f}      off    1      {r[TX]:+.3f}  {b['S1']:.2f}")


if __name__ == "__main__":
    main()
