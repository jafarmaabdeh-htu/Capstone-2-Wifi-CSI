"""L3x, items A-D (exploratory; plan addendum af8695f in docs/results/2026-12-25_l_resting_person_plan.md,
committed before any of their numbers): A the long-average z on 21 December's uncued steps, B aftermath inside 24 December,
C orange's own state (PM_E) as the null, D time to find.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-25_l3x_aftermath.py
"""
import contextlib, importlib.util, io, json, math, sys, zlib
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("lres", HERE / "2026-12-25_l_resting.py"); LR = importlib.util.module_from_spec(spec); sys.modules["lres"] = LR
with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(LR)
ts, sns = LR.ts, LR.sns; NAME = LR.NAME; CUES, GAP = LR.CUES, LR.GAP
WIFI = {(LR.S21, 1): "on", (LR.S21, 2): "on", (LR.S21, 33): "off", (LR.S24, 1): "off", (LR.S24, 20): "off", (LR.S24, 33): "off", (LR.S24, 40): "off"}


def zpair(d, a, b, key):
    t, seq, amp, _ = ts.sel(d, a, b); r = np.random.default_rng(zlib.crc32(key.encode()))
    return sns.zlink_arrays(t, seq, amp, a, b, r, use_proj=True)[1], sns.zlink_arrays(t, seq, amp, a, b, r, use_proj=False)[1]


def mean_z(data_i, a0, key):
    """ten 11 s windows from a0 + 5 s: per board (mean projection z, mean plain z)"""
    out = {}
    for tx in (1, 2, 3):
        d = data_i.get(tx); P, Q = [], []
        for k in range(10):
            a = a0 + 5.0 + 11.0 * k; p, q = zpair(d, a, a + 11.0, f"{key}{tx}{k}"); P.append(p); Q.append(q)
        out[tx] = (float(np.nanmean(P)), float(np.nanmean(Q)))
    return out


def part_a():
    print("A. THE LONG-AVERAGE z ON 21 DECEMBER'S UNCUED STEPS (ten 11 s windows, 5-115 s; mean z per board; projection / plain)")
    nulls = []
    for st, ids in ((LR.S20A, [1]), (LR.S20B, [2]), (LR.S20C, [1]), (LR.S21, LR.NULLS[LR.S21]), (LR.S24, LR.NULLS[LR.S24])):
        segs, data, _ = LR.sess(st, ids)
        for i in ids:
            g = segs[i]; dur = g["t_stop"] - g["t_start"]
            starts = [0.0] if dur < 160 else list(np.arange(30.0, dur - 120.0 + 1e-6, 120.0))
            for s0 in starts:
                nulls.append(dict(st=st, seg=i, s0=s0, who="out of the building" if st == LR.S24 else "user upstairs", wifi=WIFI.get((st, i), "not recorded"),
                                  z=mean_z(data[i], g["t_start"] + s0, f"N{st}{i}{s0}")))
    print(f"  null stretches: {len(nulls)} ({sum(n['st'] == LR.S24 for n in nulls)} from 24 December, truly empty)")
    for n in nulls:
        print(f"    {n['st']} seg {n['seg']:2d} from {n['s0']:5.0f} s ({n['who']}, Wi-Fi {n['wifi']}): proj z " + " / ".join(f"{n['z'][tx][0]:+.2f}" for tx in (1, 2, 3))
              + "   plain z " + " / ".join(f"{n['z'][tx][1]:+.2f}" for tx in (1, 2, 3)))
    segs, data, _ = LR.sess(LR.S21, LR.SIT21 + LR.LIE21)
    steps = {i: mean_z(data[i], segs[i]["t_start"], f"S{i}") for i in LR.SIT21 + LR.LIE21}
    for k, lab in ((0, "projection"), (1, "plain")):
        print(f"\n  {lab}: orange / white / yellow / best board (the largest of the three)")
        for tx in (1, 2, 3, "best"):
            f = (lambda z: max(z[x][k] for x in (1, 2, 3))) if tx == "best" else (lambda z, tx=tx: z[tx][k])
            na = max(f(n["z"]) for n in nulls); n24 = max(f(n["z"]) for n in nulls if n["st"] == LR.S24)
            cells = []
            for grp, ids in (("sitting", LR.SIT21), ("lying", LR.LIE21)):
                v = [f(steps[i]) for i in ids]
                cells.append(f"{grp} " + " ".join(f"{x:+.2f}" for x in v) + f" -> above every null {sum(x > na for x in v)}/6, above every 24 Dec null {sum(x > n24 for x in v)}/6")
            print(f"    {('board ' + NAME[tx]) if tx != 'best' else 'best board':12s} (null max {na:+.2f}, 24 Dec max {n24:+.2f}): " + "; ".join(cells))
    print("\n  cued 24 December, for comparison (L3 c): projection mean z per gap, orange +4.1 / +4.0, white +3.5 / +2.3, yellow +3.4 / +2.0 (sitting / lying)")


def gaps24():
    segs, data, _ = LR.sess(LR.S24, list(LR.PMS.values()) + LR.NULLS[LR.S24])
    real = {}
    for s, i in LR.PMS.items():
        g = segs[i]; rows = []
        for c in CUES:
            A = g["t_start"] + c; r = {}
            for tx in (1, 2, 3):
                d = data[i][tx]
                r[tx] = dict(z=zpair(d, A + GAP[0], A + GAP[1], f"G{i}{c}{tx}"), late=zpair(d, A + 10.0, A + 19.0, f"L{i}{c}{tx}")[0],
                             resp=LR.mdb(ts.slow_proj(d, A - 2.0, A + 6.0)[1]), db=LR.mdb(ts.slow_proj(d, A + GAP[0], A + GAP[1])[1]))
            rows.append(r)
        real[s] = rows
    return segs, data, real


def spearman(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); ok = np.isfinite(x) & np.isfinite(y); x, y = x[ok], y[ok]
    rx, ry = np.argsort(np.argsort(x)), np.argsort(np.argsort(y)); return float(np.corrcoef(rx, ry)[0, 1]), int(ok.sum())


def part_b(real):
    print("\nB. AFTERMATH INSIDE 24 DECEMBER: per gap, the late z (+10..+19 s, projection) against the cue response just before it (projection, -2..+6 s, dB of m)")
    rng = np.random.default_rng(LR.SEED)
    for s, rows in real.items():
        posture = "sitting" if s == "PM_sit" else "lying"; kinds = ts.PM_TYPES[posture] * 3
        for tx in (1, 2, 3):
            late = [r[tx]["late"] for r in rows]; resp = [r[tx]["resp"] for r in rows]; rho, n = spearman(resp, late)
            nullr = []
            for _ in range(10000):
                p = rng.permutation(len(late)); nullr.append(spearman(np.asarray(resp)[p], late)[0])
            pr = float(np.mean(np.asarray(nullr) >= rho))
            km = {k: np.mean([late[j] for j in range(len(late)) if kinds[j] == k]) for k in ts.PM_TYPES[posture]}
            def fstat(lab):
                g = {}; [g.setdefault(lab[j], []).append(late[j]) for j in range(len(late))]
                return float(np.var([np.mean(v) for v in g.values()]))
            obs = fstat(kinds); cnt = sum(fstat(list(rng.permutation(kinds))) >= obs for _ in range(10000))
            print(f"  {s} {NAME[tx]:6s}: Spearman {rho:+.2f} (n {n}, one-sided p {pr:.3f}); late z by kind " + ", ".join(f"{k} {v:+.1f}" for k, v in km.items())
                  + f"; kind labels p {(cnt + 1) / 10001:.3f}")


def null_grid(segs, data, ids, a0=60.0):
    """{(seg, phase): [per gap {tx: (z_proj, z_plain, dB)}]} on L3's grid"""
    out = {}
    for i in ids:
        g = segs[i]
        for ph in (0.0, 5.0, 10.0, 15.0):
            c = g["t_start"] + a0 + ph; seq = []
            while c + GAP[1] <= g["t_stop"] + 1e-9:
                seq.append({tx: zpair(data[i][tx], c + GAP[0], c + GAP[1], f"N{i}{c:.1f}{tx}") + (LR.mdb(ts.slow_proj(data[i][tx], c + GAP[0], c + GAP[1])[1]),) for tx in (1, 2, 3)})
                c += 20.0
            out[(i, ph)] = seq
    return out


def part_c(segs, data, real):
    print("\nC. ORANGE'S OWN STATE AS THE NULL: PM_E alone (gaps on L3's grid from 10 s, four phases)")
    G = null_grid(segs, data, [40], a0=10.0); allg = [x for v in G.values() for x in v]
    for tx in (1, 2, 3):
        pe = (np.nanmean([x[tx][0] for x in allg]), np.nanmean([x[tx][2] for x in allg]))
        cells = [f"{s} z {np.nanmean([r[tx]['z'][0] for r in rows]):+.2f}, dB {np.nanmean([r[tx]['db'] for r in rows]):+.1f}" for s, rows in real.items()]
        print(f"  {NAME[tx]:6s}: PM_E ({len(allg)} gaps) z {pe[0]:+.2f}, dB {pe[1]:+.1f}; " + "; ".join(cells))
    sd = json.loads(LR.side(LR.S24).read_text()); raw = LR.side(LR.S24).with_name(sd["raw_file"])
    rs = ts.read_rssi(raw, [(i, segs[i]["t_start"], segs[i]["t_stop"]) for i in LR.NULLS[LR.S24] + list(LR.PMS.values())])
    print("  median RSSI orange / white / yellow (dBm): " + "; ".join(f"seg {i} " + " / ".join(f"{rs[i].get(tx, np.nan):.0f}" for tx in (1, 2, 3)) for i in LR.NULLS[LR.S24] + list(LR.PMS.values())))


def part_d(segs, data, real):
    print("\nD. TIME TO FIND: share of PM's contiguous N-gap stretches whose mean projection z is above EVERY contiguous N-gap stretch of the nulls")
    G24 = null_grid(segs, data, LR.NULLS[LR.S24])
    Gall = dict(G24)
    for st, ids in ((LR.S20A, [1]), (LR.S20B, [2]), (LR.S20C, [1]), (LR.S21, LR.NULLS[LR.S21])):
        s2, d2, _ = LR.sess(st, ids); g2 = null_grid(s2, d2, ids); Gall.update({(st, k): v for k, v in g2.items()})
    mins24 = sum((segs[i]["t_stop"] - segs[i]["t_start"] - 60.0) for i in LR.NULLS[LR.S24]) / 60.0
    for lab, G in (("24 December's nulls (truly empty)", G24), ("every night's nulls", Gall)):
        print(f"  against {lab}: {sum(len(v) for v in G.values())} null gaps on {len(G)} recording-phase grids" + (f" ({mins24:.0f} min of empty time)" if G is G24 else ""))
        for N in (1, 2, 3, 5, 9, 18):
            cells = []
            for tx in (1, 2, 3, "best"):
                def m(seq, j):
                    if tx == "best": return max(np.nanmean([seq[j + q][x][0] for q in range(N)]) for x in (1, 2, 3))
                    return float(np.nanmean([seq[j + q][tx][0] for q in range(N)]))
                nm = [m(v, j) for v in G.values() for j in range(len(v) - N + 1)]
                if not nm: cells.append(f"{tx if tx == 'best' else NAME[tx]}: no null stretch"); continue
                top = max(nm); sh = []
                for s, rows in real.items():
                    seq = [{x: (r[x]["z"][0],) for x in (1, 2, 3)} for r in rows]; vals = [m(seq, j) for j in range(len(seq) - N + 1)]
                    sh.append(f"{s[3:]} {sum(v > top for v in vals)}/{len(vals)}")
                cells.append(f"{tx if tx == 'best' else NAME[tx]} (null top {top:+.2f}, {len(nm)} stretches): " + ", ".join(sh))
            print(f"    N {N:2d} ({N * 11 if N > 1 else 11} s of gaps, {20 * N} s of watching): " + "; ".join(cells))


def main():
    part_a()
    segs, data, real = gaps24()
    part_b(real); part_c(segs, data, real); part_d(segs, data, real)


if __name__ == "__main__":
    buf = io.StringIO()
    class Tee:
        def write(self, s): sys.__stdout__.write(s); buf.write(s)
        def flush(self): sys.__stdout__.flush()
    sys.stdout = Tee(); main(); sys.stdout = sys.__stdout__
    (HERE / "2026-12-25_l3x_output.txt").write_text(buf.getvalue())
