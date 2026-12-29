"""L, finding a resting person and telling sitting from lying (exploratory; plan docs/results/2026-12-25_l_resting_person_plan.md,
71c8d1c, committed before any of its numbers). Parts l1 (inventory), l3 (between the movements), l4 (truly empty nulls), l2
(a breathing detector, known-answer check first), l5 (sitting, one number), l6 (which board answers), l7 (mirror points).

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-25_l_resting.py l1|l3|l4|l5|l6|l7
    .venv-ml/bin/python -I phase1/analysis/2026-12-25_l_resting.py l2 CACHE_DIR        (h5py, for CSI-Bench)

Implementation notes written with the code, before any number:
- L2, 24 December PM: the gated 60 s windows are those starting at 30, 60, ..., 330 s (11 windows), so that every window's
  cut-outs repeat the 20 s cue grid and match one of the two null patterns (window start = 0 or 10 s modulo 20 against the
  grid); the plan's 0-420 s would give windows with fewer cut-outs than any null pattern.
- L2, CSI-Bench E09 is one set: the decision uses the four devices' samples pooled; per device is printed as description.
"""
import contextlib, csv, importlib.util, io, json, math, sys, zlib
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
def _load(name, path, quiet=True):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m
    if quiet:
        with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(m)
    else: spec.loader.exec_module(m)
    return m
S6 = _load("s6c", HERE / "2026-12-24_s6c_common_mode.py"); ts, sns = S6.ts, S6.sns; hs = ts.hs
import corrections, rawwin  # noqa: E402
SEED = 20261225
NAME = {1: "orange", 2: "white", 3: "yellow"}
S24, S21, S20C, S20A, S20B = "2026-12-24_205425", "2026-12-21_223210", "2026-12-20_222340", "2026-12-20_013941", "2026-12-20_020702"
NULLS = {S24: [1, 20, 33, 40], S21: [1, 2, 33], S20C: [1] + list(range(2, 17)), S20A: [1], S20B: [2]}
SIT21, LIE21, STAND21 = [3, 7, 11, 19, 22, 26], [5, 8, 12, 16, 21, 25], [4, 20, 24, 29, 30, 31]
PMS = {"PM_sit": 38, "PM_lie": 39}
CUES = [30.0 + 20.0 * k for k in range(18)]
CUT = (-1.0, 8.0); GAP = (8.0, 19.0)
LOCAL = timezone(timedelta(hours=3))
OUT = {}


def side(stamp): return ROOT / f"phase1/data/{stamp}_session.json"
def mdb(r):
    if r is None or not np.isfinite(r): return np.nan
    r = min(max(float(r), 1e-4), 1 - 1e-4); return 10 * np.log10(r / (1 - r))
FLOOR = mdb(-1.0)
def fmt(x, d=1):
    if x is None or not np.isfinite(x): return "  n/a"
    return "floor" if abs(x - FLOOR) < 1e-9 else f"{x:+.{d}f}"
def auc(pos, neg):
    pos = np.asarray([x for x in pos if np.isfinite(x)]); neg = np.asarray([x for x in neg if np.isfinite(x)])
    if not len(pos) or not len(neg): return np.nan
    return float(np.mean((pos[:, None] > neg[None, :]) + 0.5 * (pos[:, None] == neg[None, :])))
def cp(k, n):
    return hs.clopper_pearson(k, n) if n else (np.nan, np.nan)


_SESS = {}
def sess(stamp, ids):
    """segments and data of a session, loaded once per id set (ts.load: packet cleaning, per-field scaling)"""
    key = (stamp, tuple(sorted(ids)))
    if key not in _SESS: _SESS[key] = ts.load(side(stamp), sorted(ids))
    return _SESS[key]


def spans(stamp, wins):
    """arbitrary windows of the raw stream: {key: {tx: (t, seq, amp, csi)}} (the same cleaning as ts.load)"""
    sd = json.loads(side(stamp).read_text()); raw = side(stamp).with_name(sd["raw_file"])
    D = rawwin.load(raw, wins)
    return {k: {tx: hs.prep(*v, keep_complex=True) for tx, v in d.items()} for k, d in D.items()}


def fast2(d, a, b):
    t, seq, amp, _ = ts.sel(d, a, b); n = len(t)
    return sns.fast_stat(amp, seq, L=n, step=n) if n >= 100 else np.nan


def slow_plain_proj(d, a, b):
    s, p = ts.slow_proj(d, a, b); return s, p


# ====================================================================================================== L1
def l1():
    print("L1. INVENTORY OF EVERY SECOND OF A SITTING OR LYING PERSON (plan 71c8d1c)")
    rows = []
    for stamp in (S20A, S20B, S20C, S21, S24):
        sd = json.loads(side(stamp).read_text()); rep = corrections.replaced(corrections.load(side(stamp)))
        for g in sd["segments"]:
            if g.get("deleted") or g["id"] in rep or g.get("activity") not in ("sitting", "lying"): continue
            rows.append((stamp, g))
    print(f"  segments labelled sitting or lying (deleted and replaced out): {len(rows)}")
    radio = {S21: "Wi-Fi on before 00:28 and 00:51-00:59, off 00:28-00:51 and 00:59-02:04 (D-039's evidence); Bluetooth not recorded",
             S24: "Wi-Fi off from 21:04, Bluetooth off from 21:13 (the Mac's log; both until 00:19)"}
    tot = defaultdict(float)
    for stamp in sorted({s for s, _ in rows}):
        gs = [g for s, g in rows if s == stamp]; sd = json.loads(side(stamp).read_text()); raw = side(stamp).with_name(sd["raw_file"])
        rssi = ts.read_rssi(raw, [(g["id"], g["t_start"], g["t_stop"]) for g in gs])
        ext = spans(stamp, [(g["id"], g["t_start"] - 60.0, g["t_stop"] + 60.0) for g in gs])
        print(f"\n  {stamp}: {radio.get(stamp, 'not recorded')}")
        print("    seg  room    posture  kind    start (local)  length  RSSI o/w/y dBm   pkt/s o/w/y    loss o/w/y %    still before start / after end (s)")
        for g in gs:
            i = g["id"]; dur = g["t_stop"] - g["t_start"]; cued = stamp == S24
            lt = datetime.fromtimestamp(g["t_start"], LOCAL).strftime("%H:%M:%S")
            d = ext.get(i, {}); rates, loss = [], []
            for tx in (1, 2, 3):
                v = d.get(tx)
                if v is None: rates.append(np.nan); loss.append(np.nan); continue
                t, seq = v[0], v[1]; m = (t >= g["t_start"]) & (t < g["t_stop"]); q = seq[m]
                rates.append(m.sum() / dur); loss.append(100 * (1 - len(np.unique(q)) / max(q.max() - q.min() + 1, 1)) if len(q) > 1 else np.nan)
            def still(t0, direction):
                n = 0; s = t0
                while abs(s - t0) < 59.0:
                    c = s - 0.5 if direction < 0 else s + 0.5
                    f = [fast2(d[tx], c - 1.0, c + 1.0) for tx in (1, 2, 3) if tx in d]; f = [x for x in f if np.isfinite(x)]
                    if not f or max(f) > sns.WALK_FAST: break
                    n += 1; s += direction
                return n
            b, a = still(g["t_start"], -1), still(g["t_stop"], +1)
            r = rssi.get(i, {})
            print(f"    {i:3d}  {g['place']:7s} {g['activity']:8s} {'cued' if cued else 'natural':7s} {lt}       {dur:5.0f}   "
                  + " / ".join(f"{r.get(tx, np.nan):.0f}" for tx in (1, 2, 3)) + "     " + " / ".join(f"{x:.0f}" for x in rates) + "     "
                  + " / ".join(f"{x:.1f}" for x in loss) + f"     {b:2d} / {a:2d}")
            key = ("cued " if cued else "natural ") + g["activity"]; tot[key] += dur; tot[key + " (still outside the step)"] += b + a
            if cued:
                inside = [(1.0, CUES[0] + CUT[0])] + [(c + GAP[0], c + GAP[1]) for c in CUES[:-1]] + [(CUES[-1] + CUT[1], dur)]
                tot[key + " between movements"] += sum(max(0.0, min(y, dur) - x) for x, y in inside)
                print(f"         outside the cut-outs: 0-29 s, 17 gaps of 11 s + the last gap to 389 s, 378-{dur:.0f} s: {sum(max(0.0, min(y, dur) - x) for x, y in inside):.0f} s")
    print("\n  TOTALS (minutes)")
    for k in sorted(tot): print(f"    {k}: {tot[k] / 60:.1f}")
    print("\n  Also held: the 21 December standing steps and marks (not counted here); the person at the Mac between steps (not a room posture).")


# ====================================================================================================== L3
def null_ids24(): return NULLS[S24]


def l3():
    rng = np.random.default_rng(SEED)
    segs, data, _ = sess(S24, list(PMS.values()) + null_ids24())
    print("L3. BETWEEN THE MOVEMENTS (24 December, Room B; plan 71c8d1c)")
    # (a) time course
    TAU = np.arange(-4, 17)
    print("\n(a) TIME COURSE AROUND THE CUES: mean over the 18 cues, dB of m; fast statistic over 2 s, projection's slow statistic over 6 s")
    nullw = {("fast", tx): [] for tx in (1, 2, 3)}; nullw.update({("proj", tx): [] for tx in (1, 2, 3)})
    for i in null_ids24():
        g = segs[i]
        for c in np.arange(g["t_start"] + 63.0, g["t_stop"] - 3.0 + 1e-9, 1.0):
            for tx in (1, 2, 3):
                d = data[i].get(tx)
                if d is None: continue
                nullw[("fast", tx)].append(mdb(fast2(d, c - 1.0, c + 1.0))); nullw[("proj", tx)].append(mdb(slow_plain_proj(d, c - 3.0, c + 3.0)[1]))
    for k in nullw: nullw[k] = np.array([x for x in nullw[k] if np.isfinite(x)])
    def mean_band(pool, m, n=20000):
        idx = rng.integers(0, len(pool) - m + 1, size=(n, 18)); x = np.array([[pool[j:j + m].mean() for j in row] for row in idx]).mean(1)
        return np.percentile(x, [2.5, 97.5])
    for st in ("fast", "proj"):
        print(f"  {st}: empty level (median) / line (99th pct) / 95 % band of an 18-cue mean (single windows): " + "; ".join(
            f"{NAME[tx]} {np.median(nullw[(st, tx)]):+.1f} / {np.percentile(nullw[(st, tx)], 99):+.1f} / {mean_band(nullw[(st, tx)], 1, 4000)[0]:+.1f}..{mean_band(nullw[(st, tx)], 1, 4000)[1]:+.1f}" for tx in (1, 2, 3)))
        for s, i in PMS.items():
            g = segs[i]
            for tx in (1, 2, 3):
                d = data[i].get(tx); M = np.full((18, len(TAU)), np.nan)
                for a, c in enumerate(CUES):
                    for b, tau in enumerate(TAU):
                        x = g["t_start"] + c + tau
                        M[a, b] = mdb(fast2(d, x - 1.0, x + 1.0)) if st == "fast" else mdb(slow_plain_proj(d, x - 3.0, x + 3.0)[1])
                mean = np.nanmean(M, axis=0); late = np.nanmean(M[:, (TAU >= 10) & (TAU <= 16)], axis=1)
                lo1, hi1 = mean_band(nullw[(st, tx)], 1, 4000); _, hi7 = mean_band(nullw[(st, tx)], 7, 4000)
                back = next((int(t) for t, m in zip(TAU, mean) if t >= 6 and m <= hi1), None)
                verdict = "NOT back to the empty level by +16 s" if np.nanmean(late) > hi7 else "back to the empty level"
                print(f"    {s} {NAME[tx]:6s}: " + " ".join(f"{t:+d}:{fmt(m)}" for t, m in zip(TAU, mean)))
                print(f"      late mean (+10..+16) {np.nanmean(late):+.1f} against the null 97.5th pct of a 7 s stretch's 18-mean {hi7:+.1f}: {verdict}; "
                      f"first second from +6 inside the 95 % band: {back if back is not None else 'none'}")
    # (b), (c) gaps
    print("\n(b) THE 18-GAP MEAN (gaps +8..+19 s) AGAINST GATED NULL GAPS (24 December nulls, grid at 4 phases from 60 s); 20,000 draws of 18")
    def gap_vals(i, a, b):
        v = S6.window_values(data[i], a, b)
        z = {}
        for tx in (1, 2, 3):
            d = data[i].get(tx); t, seq, amp, _ = ts.sel(d, a, b)
            r1 = np.random.default_rng(zlib.crc32(f"{i}{a:.1f}{tx}".encode()))
            zp = sns.zlink_arrays(t, seq, amp, a, b, r1, use_proj=False)[1]; zq = sns.zlink_arrays(t, seq, amp, a, b, r1, use_proj=True)[1]
            z[tx] = (zp, zq)
        return v, z
    real = {}
    for s, i in PMS.items():
        g = segs[i]; real[s] = [gap_vals(i, g["t_start"] + c + GAP[0], g["t_start"] + c + GAP[1]) for c in CUES]
    nullg = []
    for i in null_ids24():
        g = segs[i]
        for ph in (0.0, 5.0, 10.0, 15.0):
            c = g["t_start"] + 60.0 + ph
            while c + GAP[1] <= g["t_stop"] + 1e-9: nullg.append(gap_vals(i, c + GAP[0], c + GAP[1])); c += 20.0
    print(f"  null gaps: {len(nullg)} (overlapping across phases)")
    keys = [("plain", lambda v, z, tx: v[tx]["raw_plain"] if v else np.nan), ("projection", lambda v, z, tx: v[tx]["raw_proj"] if v else np.nan),
            ("CM2 projection", lambda v, z, tx: v[tx]["cm2_proj"] if v else np.nan),
            ("J1b-z plain (c)", lambda v, z, tx: z[tx][0]), ("J1b-z projection (c)", lambda v, z, tx: z[tx][1])]
    for lab, f in keys:
        print(f"  {lab}:")
        for tx in (1, 2, 3):
            pool = np.array([f(v, z, tx) for v, z in nullg]); pool = pool[np.isfinite(pool)]
            draws = np.array([rng.choice(pool, 18, replace=False).mean() for _ in range(20000)])
            cells = []
            for s in PMS:
                x = np.array([f(v, z, tx) for v, z in real[s]]); m = np.nanmean(x)
                cells.append(f"{s} {m:+.2f} (pct {100 * np.mean(draws < m):.1f}, {(m - draws.mean()) / max(draws.std(), 1e-9):+.1f} SD)")
            print(f"    {NAME[tx]:6s}: null mean {draws.mean():+.2f} sd {draws.std():.2f}; " + "; ".join(cells))
    # (d) still time outside the cues
    print("\n(d) STILL TIME OUTSIDE THE CUES: projection (dB of m) and its J1b-z, against null windows of the same length (every 5 s from 60 s)")
    for s, i in PMS.items():
        g = segs[i]; dur = g["t_stop"] - g["t_start"]
        for a0, b0 in ((1.0, CUES[0] + CUT[0]), (CUES[-1] + CUT[1], dur)):
            L = b0 - a0; cells = []
            for tx in (1, 2, 3):
                d = data[i].get(tx); A, B = g["t_start"] + a0, g["t_start"] + b0; t, seq, amp, _ = ts.sel(d, A, B)
                p = mdb(slow_plain_proj(d, A, B)[1]); z = sns.zlink_arrays(t, seq, amp, A, B, np.random.default_rng(7 + tx), use_proj=True)[1]
                nv, nz = [], []
                for j in null_ids24():
                    h = segs[j]; dj = data[j].get(tx)
                    for a in np.arange(h["t_start"] + 60.0, h["t_stop"] - L + 1e-9, 5.0):
                        nv.append(mdb(slow_plain_proj(dj, a, a + L)[1]))
                        tt, qq, aa, _ = ts.sel(dj, a, a + L); nz.append(sns.zlink_arrays(tt, qq, aa, a, a + L, np.random.default_rng(int(a) % 100000), use_proj=True)[1])
                nv, nz = np.array([x for x in nv if np.isfinite(x)]), np.array([x for x in nz if np.isfinite(x)])
                cells.append(f"{NAME[tx]} {fmt(p)} (null max {fmt(nv.max())}, pct {100 * np.mean(nv < p):.0f}) z {z:+.1f} (null max {nz.max():+.1f})")
            print(f"    {s} {a0:.0f}-{b0:.0f} s ({L:.0f} s): " + "; ".join(cells))
    print("    still time before the step's start (the start delay): see L1; stretches under 10 s are not read.")


# ====================================================================================================== L4
def tiled(g, L, a0, step):
    out, a = [], g["t_start"] + a0
    while a + L <= g["t_stop"] + 1e-6: out.append((a, a + L)); a += step
    return out


def stat_of(v, key, tx): return v[tx][key] if v else np.nan
def any_of(v, key): return max([v[tx][key] for tx in (1, 2, 3) if np.isfinite(v[tx][key])], default=np.nan) if v else np.nan
KEYS = (("plain", "raw_plain"), ("projection", "raw_proj"), ("CM2 projection", "cm2_proj"))


def l4():
    print("L4. TRULY EMPTY NULLS: lines from 24 December's nulls only, 21 December scored against them (plan 71c8d1c; dB of m)")
    s24, d24, _ = sess(S24, NULLS[S24]); s21, d21, _ = sess(S21, SIT21 + LIE21 + NULLS[S21])
    for (wa, wb), lab in (((30.0, 100.0), "30-100 s"), ((10.0, 120.0), "10-120 s, the whole step")):
        L = wb - wa
        nv = [S6.window_values(d24[i], a, b) for i in NULLS[S24] for a, b in tiled(s24[i], L, 30.0, 10.0)]; nv = [v for v in nv if v]
        print(f"\n  WINDOW {lab}: {len(nv)} truly empty windows (24 December, every 10 s from 30 s)")
        sc = {}
        for grp, ids in (("sitting", SIT21), ("lying", LIE21), ("21 Dec null", NULLS[S21])):
            sc[grp] = [(i, S6.window_values(d21[i], s21[i]["t_start"] + wa, s21[i]["t_start"] + wb)) for i in ids]
        rate = [S6.window_values(d21[i], a, b) for i in NULLS[S21] for a, b in tiled(s21[i], L, 30.0, 10.0)]; rate = [v for v in rate if v]
        for name, key in KEYS:
            for tx in (1, 2, 3, "any"):
                f = (lambda v: any_of(v, key)) if tx == "any" else (lambda v, tx=tx: stat_of(v, key, tx))
                line = max(f(v) for v in nv if np.isfinite(f(v)))
                cells = []
                for grp in ("sitting", "lying", "21 Dec null"):
                    vals = [(i, f(v)) for i, v in sc[grp]]; k = sum(1 for _, x in vals if np.isfinite(x) and x > line)
                    short = sorted(line - x for _, x in vals if np.isfinite(x) and x <= line)
                    cells.append(f"{grp} {k}/{len(vals)}" + (f" (others short by {', '.join(f'{s:.1f}' for s in short)} dB)" if short else ""))
                kr = sum(1 for v in rate if np.isfinite(f(v)) and f(v) > line)
                print(f"    {name:15s} {('board ' + NAME[tx]) if tx != 'any' else 'any board':13s} line {fmt(line)}: " + "; ".join(cells) + f"; 21 Dec tiled null windows above {kr}/{len(rate)}")


# ====================================================================================================== L5
def l5():
    print("L5. SITTING, ONE CONSOLIDATED NUMBER (plan 71c8d1c): lines from the other nights only; best of 3 boards; dB of m")
    nights = {S20A: NULLS[S20A], S20B: NULLS[S20B], S20C: [1], S21: NULLS[S21], S24: NULLS[S24]}
    loaded = {st: sess(st, ids + (SIT21 if st == S21 else []) + ([38] if st == S24 else [])) for st, ids in nights.items()}
    def nullwins(st, L):
        segs, data, _ = loaded[st]; out = []
        for i in nights[st]:
            g = segs[i]; a0 = 30.0 if (st == S24 and i in (20, 33)) else 60.0
            out += [S6.window_values(data[i], a, b) for a, b in tiled(g, L, a0, L)]
        return [v for v in out if v]
    for L in (30.0, 60.0, 100.0):
        NW = {st: nullwins(st, L) for st in nights}
        print(f"\n  WINDOWS OF {L:.0f} s (null windows: " + ", ".join(f"{st[:10]} {st[11:]} {len(NW[st])}" for st in nights) + ")")
        for name, key in KEYS:
            cells = []
            for target, rec in ((S21, SIT21), (S24, [38])):
                others = [v for st in nights if not (st == target or (target == S21 and st == S21)) for v in NW[st]]
                if target == S24: others = [v for st in (S20A, S20B, S20C, S21) for v in NW[st]]
                else: others = [v for st in (S20A, S20B, S20C, S24) for v in NW[st]]
                line = max(any_of(v, key) for v in others if np.isfinite(any_of(v, key)))
                segs, data, _ = loaded[target]; k = n = recs = 0
                for i in rec:
                    g = segs[i]; ws = [S6.window_values(data[i], a, b) for a, b in tiled(g, L, 10.0, L)]; xs = [any_of(v, key) for v in ws if v]
                    kk = sum(1 for x in xs if np.isfinite(x) and x > line); k += kk; n += len(xs); recs += kk > 0
                own = NW[target]; kf = sum(1 for v in own if np.isfinite(any_of(v, key)) and any_of(v, key) > line); nf = len(own)
                lo, hi = cp(kf, nf); per_h = 3600.0 / L
                lab = "21 Dec natural sittings" if target == S21 else "24 Dec PM_sit (cued)"
                cells.append(f"{lab}: found {k}/{n} windows, {recs}/{len(rec)} recordings; false alarms {kf}/{nf} own null windows = {kf / max(nf, 1) * per_h:.1f}/h (95 % up to {hi * per_h:.1f}/h); line {fmt(line)}")
            print(f"    {name}:\n      " + "\n      ".join(cells))
    # natural rate
    S9 = _load("s9", HERE / "2026-12-25_s9_part1_dig2.py")
    lines = json.loads((HERE / "2026-12-25_s9_3_lines.json").read_text()); L1h = lines["any|1.0"][0]; HIGH = 9.8
    segs, data, _ = sess(S21, SIT21 + LIE21 + [1])
    ref = S9.ref_scale(data, segs, [1])
    print(f"\n  NATURAL RATE, 21 December (8 s windows every 8 s; s = max(z_fast, z_slow) on the night's own baseline scale; any board): "
          f"one-per-hour line {L1h:.1f}{' (extrapolated)' if lines['any|1.0'][1] else ''}, high line {HIGH}")
    for a0 in (60.0, 10.0):
        for grp, ids in (("sitting", SIT21), ("lying", LIE21)):
            W = [w for i in ids for w in S9.windows_of(data, segs, i, ref, 8.0, a0=a0)]; x = np.array([w["any"] for w in W])
            mins = len(W) * 8.0 / 60.0; k1, kh = int(np.sum(x > L1h)), int(np.sum(x > HIGH))
            print(f"    from {a0:.0f} s, {grp}: {len(W)} windows ({mins:.1f} min); above the 1/h line {k1} ({k1 / mins:.2f}/min), above the high line {kh} ({kh / mins:.2f}/min); "
                  f"median s {np.nanmedian(x):+.1f}, max {np.nanmax(x):+.1f}")


# ====================================================================================================== L6
def l6():
    print("L6. SITTING AGAINST LYING IN ROOM B BY WHICH BOARD ANSWERS (24 December; post hoc, one night, one room; plan 71c8d1c)")
    segs, data, _ = sess(S24, list(PMS.values()))
    rows = []
    for s, i in PMS.items():
        g = segs[i]; posture = "sitting" if s == "PM_sit" else "lying"; types = ts.PM_TYPES[posture] * 3
        for k, (c, typ) in enumerate(zip(CUES, types)):
            A = g["t_start"] + c - 2.0; B = g["t_start"] + c + 6.0
            v = {tx: mdb(ts.slow_proj(data[i][tx], A, B)[0]) for tx in (1, 2, 3)}
            rows.append(dict(post=posture, typ=typ, rep=k // 6, o=v[1], w=v[2], y=v[3], D=v[1] - v[2], size=max(v[1], v[2])))
    for p in ("sitting", "lying"):
        R = [r for r in rows if r["post"] == p]
        print(f"  {p}: median D (orange - white) {np.median([r['D'] for r in R]):+.1f} dB; orange median {np.median([r['o'] for r in R]):+.1f}, white {np.median([r['w'] for r in R]):+.1f} "
              f"(difference of medians {np.median([r['o'] for r in R]) - np.median([r['w'] for r in R]):+.1f}); size median {np.median([r['size'] for r in R]):+.1f}")
        for typ in ts.PM_TYPES[p]:
            T = [r for r in R if r["typ"] == typ]
            print(f"    {typ:20s} D " + " ".join(f"{r['D']:+5.1f}" for r in T) + "   size " + " ".join(f"{r['size']:+5.1f}" for r in T))
    print("  quoted for comparison: +5.4 dB lying, +1.9 dB sitting (orange minus white, slow statistic)")
    y = np.array([r["post"] == "lying" for r in rows]); D = np.array([r["D"] for r in rows]); Z = np.array([r["size"] for r in rows]); rep = np.array([r["rep"] for r in rows])
    def rule(train, test, which):
        tr_l, tr_s = train & y, train & ~y
        if which in ("D", "size"):
            x = D if which == "D" else Z; ml, ms = np.median(x[tr_l]), np.median(x[tr_s]); cut = (ml + ms) / 2
            return np.where(ml > ms, x[test] > cut, x[test] < cut)
        X = np.column_stack([D, Z]); sd = np.sqrt(0.5 * (X[tr_l].var(0) + X[tr_s].var(0))); cl, cs = X[tr_l].mean(0), X[tr_s].mean(0)
        dl = (((X[test] - cl) / sd) ** 2).sum(1); ds = (((X[test] - cs) / sd) ** 2).sum(1); return dl < ds
    n = len(rows)
    for which in ("D", "size", "both"):
        pred = np.zeros(n, bool)
        for j in range(n):
            tr = np.ones(n, bool); tr[j] = False; te = ~tr; pred[te] = rule(tr, te, which)
        k = int(np.sum(pred == y)); p = sum(math.comb(n, m) for m in range(k, n + 1)) / 2 ** n
        pr = np.zeros(n, bool)
        for r0 in range(3):
            te = rep == r0; pr[te] = rule(~te, te, which)
        k2 = int(np.sum(pr == y)); p2 = sum(math.comb(n, m) for m in range(k2, n + 1)) / 2 ** n
        print(f"  {which:5s}: leave one cue out {k}/{n} ({k / n:.2f}, one-sided p {p:.4f}); leave one repetition out {k2}/{n} ({k2 / n:.2f}, p {p2:.4f}); "
              f"against 8 of 12 = 0.67")


# ====================================================================================================== L7
PINK = np.array([3.05, -1.0, 0.75])
def mirror_test(head, axis, boards, z=0.85, s_rng=(0.3, 1.0)):
    out = {}
    a = np.asarray(axis, float); a = a / np.linalg.norm(a)
    for name, S in boards.items():
        S = np.asarray(S, float); f = []
        ss = np.linspace(s_rng[0], s_rng[1], 141)
        for s in ss:
            P = np.array([head[0], head[1], z]) + s * a
            uS = (S - P) / np.linalg.norm(S - P); uR = (PINK_ACTIVE - P) / np.linalg.norm(PINK_ACTIVE - P); f.append(float((uS + uR) @ a))
        f = np.array(f); cross = ss[np.where(np.diff(np.sign(f)) != 0)[0]]
        out[name] = (f[0], f[-1], cross)
    return out
PINK_ACTIVE = PINK


def l7():
    global PINK_ACTIVE
    print("L7. MIRROR POINTS ON A LYING BODY (geometry only; plan 71c8d1c). Trunk as a horizontal cylinder at 0.85 m, 0.3-1.0 m from the head end;")
    print("    a specular point exists where (u_board + u_pink) . a = 0 (a = head to feet). Printed: the value at 0.3 m and at 1.0 m, and the crossing if any.")
    for zb in (1.0, 2.0):
        B = {"orange": (0.05, 4.05, zb), "white": (0.05, 0.75, zb), "yellow": (3.75, 0.75, zb)}
        print(f"\n  BOARDS AT {zb} m, pink (3.05, -1.00, 0.75)")
        PINK_ACTIVE = PINK
        for g, w in [(g, w) for g in (1.0, 1.4) for w in (1.6, 2.0)]:
            for lab, y in (("middle", g + w / 2), ("0.4 m from the south edge", g + 0.4), ("0.4 m from the north edge", g + w - 0.4)):
                r = mirror_test((-0.05, y), (-1, 0, 0), B)
                print(f"    Room B bed (gap {g}, width {w}), body along the {lab} (y {y:.2f}): " + "; ".join(
                    f"{k} {v[0]:+.2f}/{v[1]:+.2f}" + (f" crossing at {', '.join(f'{c:.2f}' for c in v[2])} m" if len(v[2]) else " none") for k, v in r.items()))
        r = mirror_test((-1.35, 5.6), (-1, 0, 0), B)
        print("    Room C bed (head end x -1.35, along y 5.6): " + "; ".join(f"{k} {v[0]:+.2f}/{v[1]:+.2f}" + (f" crossing at {', '.join(f'{c:.2f}' for c in v[2])} m" if len(v[2]) else " none") for k, v in r.items()))
        for y in (1.5, 3.5):
            r = mirror_test((8.75, y), (-1, 0, 0), B)
            print(f"    Room A single bed (head end x 8.75, along y {y}): " + "; ".join(f"{k} {v[0]:+.2f}/{v[1]:+.2f}" + (f" crossing at {', '.join(f'{c:.2f}' for c in v[2])} m" if len(v[2]) else " none") for k, v in r.items()))
    print("\n  THE APPROVED ROOM B TEST: white (0.05, 2.10, 0.90), pink (-2.00, -0.05, 0.75), body along y 1.70 (the taped chest spot)")
    PINK_ACTIVE = np.array([-2.00, -0.05, 0.75]); W = np.array([0.05, 2.10, 0.90])
    r = mirror_test((-0.05, 1.70), (-1, 0, 0), {"white (D-x)": tuple(W)})
    for k, v in r.items(): print(f"    {k}: {v[0]:+.2f}/{v[1]:+.2f}" + (f", crossing at {', '.join(f'{c:.2f}' for c in v[2])} m from the head end" if len(v[2]) else ", no crossing"))
    R = PINK_ACTIVE; n = np.linalg.norm(R - W); u = (R - W) / n
    def fz(P):
        t = float(np.clip((P - W) @ u, 0, n)); foot = W + t * u; return float(np.linalg.norm(P - foot)), (math.sqrt(0.125 * t * (n - t) / n) if 0 < t < n else 0.0)
    chest = np.array([-0.55, 1.70, 0.85]); dist, r1 = fz(chest)
    print(f"    chest spot (-0.55, 1.70, 0.85): {dist:.2f} m from the direct line, first Fresnel radius there {r1:.2f} m: {'INSIDE' if dist < r1 else 'outside'}")
    ss = np.linspace(0.3, 1.0, 71); inside = [fz(np.array([-0.05 - s, 1.70, 0.85])) for s in ss]
    print(f"    trunk axis 0.3-1.0 m from the head end: {100 * np.mean([d < r for d, r in inside]):.0f} % of its length inside the first Fresnel zone "
          f"(distance {min(d for d, _ in inside):.2f}-{max(d for d, _ in inside):.2f} m, radius {min(r for _, r in inside):.2f}-{max(r for _, r in inside):.2f} m)")
    for y in (1.5, 1.9, 2.3):
        ins = [fz(np.array([-0.05 - s, y, 0.85])) for s in ss]
        print(f"      body along y {y}: {100 * np.mean([d < r for d, r in ins]):.0f} % of the trunk inside")


# ====================================================================================================== L2
def periodo(Y, keep, fs=5.0):
    """S1 and S2 of one window: Y (n, series), keep (n,) bool (False = cut out)"""
    n = len(Y); Y = Y.copy(); Y -= Y[keep].mean(0); Y[~keep] = 0.0
    f = np.fft.rfftfreq(n, 1 / fs); F = np.fft.rfft(Y, axis=0); F[f < 0.08] = 0; Y = np.fft.irfft(F, n=n, axis=0); Y[~keep] = 0.0
    w = np.hanning(n); N = 4 * n; fg = np.fft.rfftfreq(N, 1 / fs)
    P = np.abs(np.fft.rfft(Y * w[:, None], n=N, axis=0)) ** 2
    band = (fg >= 0.08) & (fg <= 1.0); med = np.median(P[band], axis=0); Pw = P / np.maximum(med, 1e-30)
    sel = (fg >= 0.15) & (fg <= 0.50); f1 = fg[sel]
    P2 = np.column_stack([np.interp(2 * f1, fg, Pw[:, k]) for k in range(Pw.shape[1])])
    S1 = float(np.max((Pw[sel] + 0.5 * P2).mean(1)))
    _, _, Vt = np.linalg.svd(Y, full_matrices=False); pc = Y @ Vt[0]
    Pp = np.abs(np.fft.rfft(pc * w, n=N)) ** 2; b2 = (fg >= 0.1) & (fg <= 0.6); S2 = float(Pp[b2].max() / max(Pp[b2].sum(), 1e-30))
    return S1, S2


def blocks5(t, amp, a, b, fs=5.0):
    nb = int(round((b - a) * fs)); idx = np.floor((t - a) * fs).astype(np.int64); sel = (idx >= 0) & (idx < nb)
    X = np.zeros((nb, amp.shape[1])); cnt = np.bincount(idx[sel], minlength=nb); np.add.at(X, idx[sel], amp[sel]); ok = cnt > 0
    if ok.sum() < 0.8 * nb: return None
    X[ok] /= cnt[ok][:, None]
    if (~ok).any():
        xi, xo = np.where(~ok)[0], np.where(ok)[0]
        for k in range(X.shape[1]): X[~ok, k] = np.interp(xi, xo, X[ok, k])
    return X


def det_window(t, amp, a, b, basis, keep=None):
    X = blocks5(t, amp, a, b)
    if X is None: return (np.nan, np.nan)
    Y = X @ basis; keep = np.ones(len(Y), bool) if keep is None else keep
    return periodo(Y, keep)


def _parse3do(path_cache):
    path, cache = path_cache; sys.path.insert(0, str(HERE)); import extdata
    d = extdata.cached(path, cache); return path
def l2():
    import extdata
    cache = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/tmp/l2cache")
    rng = np.random.default_rng(SEED)
    print("L2. A KNOWN-ANSWER CHECK OF A BREATHING DETECTOR (fixed in plan 71c8d1c before any of our recordings was read with it)")
    print("  S1: max over 0.15-0.50 Hz of the mean over the projection series of P(f) + 0.5 P(2f), each series whitened by its median over 0.08-1.0 Hz;")
    print("  S2: share of the 0.1-0.6 Hz power of the window's first principal component in its strongest bin. 5 Hz blocks, trend under 0.08 Hz removed.\n")
    results = {}
    # ---- 3DO
    root = ROOT / "data/external/3DO/unzipped/3DO"
    recs = [dict(day=p.parent.parent.name, rec=p.parent.name, kind={"b": "nobody", "w": "walking", "s": "sitting", "l": "lying"}[p.parent.name[0]], path=str(p))
            for p in sorted(root.glob("d*/*/csiposreg.csv"))]
    recs = [r for r in recs if r["kind"] in ("nobody", "lying")]
    from multiprocessing import get_context
    with get_context("spawn").Pool(4) as pool: pool.map(_parse3do, [(r["path"], str(cache)) for r in recs])
    win3 = []
    for r in recs:
        d = extdata.cached(r["path"], cache); csi = d["csi"]
        t, seq, amp = hs.prep(d["t"], d["seq"], csi); cls = d["cls"]
        cut = np.where(cls[1:] != cls[:-1])[0] + 1; st = np.concatenate([[0], cut]); en = np.concatenate([cut, [len(cls)]])
        # cls is per raw packet; prep reorders/drops packets, so map bouts by time on the raw t
        traw = d["t"]
        for i0, i1 in zip(st, en):
            c = int(cls[i0]); t0, t1 = traw[i0], traw[i1 - 1]
            if r["kind"] == "lying" and c == 3: a = t0 + 30.0
            elif r["kind"] == "nobody" and c == 0: a = t0 + 60.0
            else: continue
            while a + 60.0 <= t1 + 1e-9:
                s1, s2 = det_window(t, amp, a, a + 60.0, sns.B3); win3.append(dict(day=r["day"], rec=r["rec"], lab=r["kind"], S1=s1, S2=s2)); a += 30.0
    def rec_perm(W, pos_lab, key, n=10000):
        recs_ = sorted({w["rec"] + w["day"] for w in W}); lab = {k: any(w["lab"] == pos_lab for w in W if w["rec"] + w["day"] == k) for k in recs_}
        obs = auc([w[key] for w in W if w["lab"] == pos_lab], [w[key] for w in W if w["lab"] != pos_lab])
        ks = np.array(list(lab.keys())); npos = sum(lab.values()); cnt = 0
        for _ in range(n):
            pl = set(rng.choice(ks, npos, replace=False))
            a_ = auc([w[key] for w in W if w["rec"] + w["day"] in pl], [w[key] for w in W if w["rec"] + w["day"] not in pl]); cnt += a_ >= obs - 1e-12
        return obs, (cnt + 1) / (n + 1)
    print(f"  3DO (ESP32-S3, one person lying on the floor between directional antennas, through plasterboard): {sum(w['lab'] == 'lying' for w in win3)} lying and "
          f"{sum(w['lab'] == 'nobody' for w in win3)} empty 60 s windows")
    for key in ("S1", "S2"):
        a_, p_ = rec_perm(win3, "lying", key, 2000)
        per = "; ".join(f"{dy} {auc([w[key] for w in win3 if w['lab'] == 'lying' and w['day'] == dy], [w[key] for w in win3 if w['lab'] == 'nobody' and w['day'] == dy]):.2f}" for dy in ("d1", "d2", "d3"))
        print(f"    {key}: AUC lying against empty {a_:.3f} (p by recordings {p_:.4f}); by day {per}; medians lying {np.nanmedian([w[key] for w in win3 if w['lab'] == 'lying']):.3f}, "
              f"empty {np.nanmedian([w[key] for w in win3 if w['lab'] == 'nobody']):.3f}")
        results[("3DO", key)] = (a_, p_)
    # ---- CSI-Bench E09
    try:
        import h5py
        sys.modules.setdefault("hs", hs); bf = _load("bfeat", HERE / "2026-12-23_b_features.py")
        jobs = bf.rows_csibreath(None); W = []
        for j in jobs:
            with h5py.File(j["path"], "r") as h: a = np.asarray(h["CSI_amps"][()], dtype=np.float64)[:, :, 0].T
            keep = a.mean(0) > 0; amp = bf.scale1(a[:, keep] + 1e-9); t = np.arange(len(amp)) / 30.0
            s1, s2 = det_window(t, amp, 0.0, 10.0, bf.basis(amp.shape[1])); W.append(dict(dev=j["building"], lab=j["label"], S1=s1, S2=s2))
        print(f"\n  CSI-Bench E09 (a home, 5 GHz, 30 packets/s, 10 s samples): {sum(w['lab'] == 'asleep' for w in W)} asleep, {sum(w['lab'] == 'nobody' for w in W)} empty")
        for key in ("S1", "S2"):
            pos = [w[key] for w in W if w["lab"] == "asleep"]; neg = [w[key] for w in W if w["lab"] == "nobody"]; obs = auc(pos, neg)
            allv = np.array(pos + neg); lab = np.array([1] * len(pos) + [0] * len(neg)); cnt = 0
            for _ in range(10000):
                pl = rng.permutation(lab); cnt += auc(allv[pl == 1], allv[pl == 0]) >= obs - 1e-12
            per = "; ".join(f"{dv.split()[-1]} {auc([w[key] for w in W if w['lab'] == 'asleep' and w['dev'] == dv], [w[key] for w in W if w['lab'] == 'nobody' and w['dev'] == dv]):.2f}"
                            for dv in sorted({w["dev"] for w in W}))
            print(f"    {key}: AUC asleep against empty, pooled {obs:.3f} (p {(cnt + 1) / 10001:.4f}); per device (description): {per}")
            results[("CSI-Bench", key)] = (obs, (cnt + 1) / 10001)
    except ImportError:
        print("\n  CSI-Bench E09: h5py missing in this interpreter; not read")
    # ---- Intel
    root = ROOT / "data/external/intel_resp_20122379"; WI = []
    for p in sorted(root.glob("*20MHz_OneSitting_IFcomputer.csv")) + sorted(root.glob("*20MHz_Empty.csv")):
        rows = [r for r in csv.reader(open(p))][1:]; rows = [r for r in rows if r and r[0]]
        tt = np.array([float(r[0]) for r in rows]); M = np.array([[float(x) for x in r[2:]] for r in rows]); H = M[:, 0::2] + 1j * M[:, 1::2]
        t = tt - tt[0]; A_ = np.abs(H); amp = A_ / np.maximum(A_.mean(1, keepdims=True), 1e-9); lab = "nobody" if "Empty" in p.stem else "sitting"
        B = _load("bfeat2", HERE / "2026-12-23_b_features.py").basis(amp.shape[1]) if "bfeat" not in sys.modules else sys.modules["bfeat"].basis(amp.shape[1])
        a = 10.0
        while a + 60.0 <= t[-1] + 1e-9:
            s1, s2 = det_window(t, amp, a, a + 60.0, B); WI.append(dict(lab=lab, S1=s1, S2=s2, rec=p.stem, day="")); a += 30.0
        print(f"\n  Intel ({p.stem}): {len(t)} packets over {t[-1]:.0f} s ({len(t) / max(t[-1], 1):.0f}/s)")
    if WI:
        for key in ("S1", "S2"):
            a_ = auc([w[key] for w in WI if w["lab"] == "sitting"], [w[key] for w in WI if w["lab"] == "nobody"])
            print(f"    {key}: AUC sitting at the computer against empty {a_:.3f} ({sum(w['lab'] == 'sitting' for w in WI)} vs {sum(w['lab'] == 'nobody' for w in WI)} windows; "
                  f"one recording each, so no p)")
    passed = any(v[0] >= 0.80 and v[1] < 0.05 for k, v in results.items() if k[1] == "S1")
    print(f"\n  PASS (S1 AUC >= 0.80 with p < 0.05 on 3DO lying or CSI-Bench E09): {'YES' if passed else 'NO'}")
    if not passed:
        print("  The detector fails the known-answer check: our house is not read (the point stops here, as planned)."); return
    # ---- our house
    print("\n  OUR HOUSE (read only after the pass)")
    nul = []
    for st, ids in NULLS.items():
        segs, data, _ = sess(st, ids)
        for i in ids:
            g = segs[i]
            for a, b in tiled(g, 60.0, 60.0, 30.0):
                v = {tx: det_window(data[i][tx][0], data[i][tx][2], a, b, sns.B3) for tx in (1, 2, 3) if tx in data[i]}; nul.append(v)
    segs, data, _ = sess(S21, SIT21 + LIE21 + STAND21)
    grp = {}
    for name, ids in (("lying", LIE21), ("sitting", SIT21), ("standing", STAND21)):
        grp[name] = [{tx: det_window(data[i][tx][0], data[i][tx][2], segs[i]["t_start"] + a, segs[i]["t_start"] + a + 60.0, sns.B3) for tx in (1, 2, 3)} for i in ids for a in (10.0, 60.0)]
    print(f"  nulls: {len(nul)} 60 s windows of every night (from 60 s, every 30 s)")
    for key, kk in (("S1", 0), ("S2", 1)):
        for tx in (1, 2, 3, "best"):
            f = (lambda v: max([v[x][kk] for x in v if np.isfinite(v[x][kk])], default=np.nan)) if tx == "best" else (lambda v, tx=tx: v.get(tx, (np.nan, np.nan))[kk])
            nv = np.array([f(v) for v in nul]); nv = nv[np.isfinite(nv)]; p99 = np.percentile(nv, 99)
            cells = [f"{name} AUC {auc([f(v) for v in G], nv):.2f}, above the nulls' 99th pct {sum(f(v) > p99 for v in G)}/{len(G)}" for name, G in grp.items()]
            print(f"    {key} {('board ' + NAME[tx]) if tx != 'best' else 'best board':12s}: " + "; ".join(cells))
    # gated PM
    segs24, data24, _ = sess(S24, list(PMS.values()) + NULLS[S24])
    def mask(rel_start):
        tb = rel_start + np.arange(300) / 5.0; keep = np.ones(300, bool)
        for c in CUES: keep &= ~((tb >= c + CUT[0]) & (tb < c + CUT[1]))
        return keep
    pat = {0: mask(60.0), 10: mask(30.0)}
    nulg = {0: [], 10: []}
    for st, ids in NULLS.items():
        segs, data, _ = sess(st, ids)
        for i in ids:
            for a, b in tiled(segs[i], 60.0, 60.0, 30.0):
                for ph in (0, 10): nulg[ph].append({tx: det_window(data[i][tx][0], data[i][tx][2], a, b, sns.B3, keep=pat[ph]) for tx in (1, 2, 3) if tx in data[i]})
    print("\n  24 December PM, gated (cut-outs -1..+8 s around each cue; windows from 30 to 330 s every 30 s; nulls with the same cut-outs)")
    for s, i in PMS.items():
        g = segs24[i]; vals = []
        for w0 in np.arange(30.0, 331.0, 30.0):
            ph = 10 if int(w0) % 20 == 10 else 0
            vals.append((ph, {tx: det_window(data24[i][tx][0], data24[i][tx][2], g["t_start"] + w0, g["t_start"] + w0 + 60.0, sns.B3, keep=pat[ph]) for tx in (1, 2, 3)}))
        for key, kk in (("S1", 0), ("S2", 1)):
            cells = []
            for tx in (1, 2, 3, "best"):
                f = (lambda v: max([v[x][kk] for x in v if np.isfinite(v[x][kk])], default=np.nan)) if tx == "best" else (lambda v, tx=tx: v.get(tx, (np.nan, np.nan))[kk])
                a_ = np.mean([np.mean([f(n_) < f(v) for n_ in nulg[ph] if np.isfinite(f(n_))]) for ph, v in vals])
                p99 = {ph: np.percentile([f(n_) for n_ in nulg[ph] if np.isfinite(f(n_))], 99) for ph in (0, 10)}
                cells.append(f"{('' + NAME[tx]) if tx != 'best' else 'best'} AUC {a_:.2f}, above 99th pct {sum(f(v) > p99[ph] for ph, v in vals)}/{len(vals)}")
            print(f"    {s} {key}: " + "; ".join(cells))


if __name__ == "__main__":
    part = sys.argv[1] if len(sys.argv) > 1 else ""
    fn = {"l1": l1, "l3": l3, "l4": l4, "l2": l2, "l5": l5, "l6": l6, "l7": l7}.get(part)
    if fn is None: print(__doc__); sys.exit(1)
    buf = io.StringIO()
    class Tee:
        def write(self, s): sys.__stdout__.write(s); buf.write(s)
        def flush(self): sys.__stdout__.flush()
    sys.stdout = Tee(); fn(); sys.stdout = sys.__stdout__
    (HERE / f"2026-12-25_{part}_output.txt").write_text(buf.getvalue())
