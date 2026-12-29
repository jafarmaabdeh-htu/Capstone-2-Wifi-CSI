"""Proposed descriptive readings for the next night (2026-12-25, written before any recording of Parts 2-3 or D-x; no pass mark;
no registered reading changes): the breathing detector S1 of the L plan (71c8d1c, unchanged) and the long-average z of its
addendum (af8695f, item A) on the lying steps B-8 (main 8), D_lie and DX_lie, with the Room B sittings beside them (main 5,
D_sit, DX_sit), against every nobody-home recording of the session.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-25_l_next_night.py MAIN_MAP.json [T_MAP.json]
    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-25_l_next_night.py --dry-run-old-data   (21 December stand-ins; exercises the code only)

Readings, per board and for the best board:
- S1 on 60 s windows from 60 s every 30 s: AUC against the nobody-home windows (the same windows), windows above their 99th
  percentile, the peak frequencies, and whether the median peak of the first half equals that of the second (within 0.02 Hz).
- The long-average z: per 2-minute stretch from 60 s (every 120 s), the mean J1b-z of ten 11 s windows (projection; plain);
  stretches above every nobody-home stretch of the session.
"""
import contextlib, importlib.util, io, json, sys, zlib
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("lres", HERE / "2026-12-25_l_resting.py"); LR = importlib.util.module_from_spec(spec); sys.modules["lres"] = LR
with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(LR)
import corrections  # noqa: E402
ts, sns = LR.ts, LR.sns; NAME = LR.NAME
TARGETS = [("B-8 (main 8)", "8", "lying"), ("A-5 (main 5)", "5", "sitting"), ("D_lie", "D_lie", "lying"), ("D_sit", "D_sit", "sitting"),
           ("DX_lie", "DX_lie", "lying"), ("DX_sit", "DX_sit", "sitting")]


def s1_windows(data_i, g, a0=60.0):
    out = []
    for a, b in LR.tiled(g, 60.0, a0, 30.0):
        out.append({tx: LR.det_window(data_i[tx][0], data_i[tx][2], a, b, sns.B3) for tx in (1, 2, 3) if tx in data_i})
    return out


def zstretch(data_i, g, a0=60.0):
    out = []; s0 = g["t_start"] + a0
    while s0 + 120.0 <= g["t_stop"] + 1e-6:
        z = {}
        for tx in (1, 2, 3):
            if tx not in data_i: continue
            P, Q = [], []
            for k in range(10):
                a = s0 + 5.0 + 11.0 * k; t, seq, amp, _ = ts.sel(data_i[tx], a, a + 11.0); r = np.random.default_rng(zlib.crc32(f"{g['id']}{a:.1f}{tx}".encode()))
                P.append(sns.zlink_arrays(t, seq, amp, a, a + 11.0, r, use_proj=True)[1]); Q.append(sns.zlink_arrays(t, seq, amp, a, a + 11.0, r, use_proj=False)[1])
            z[tx] = (float(np.nanmean(P)), float(np.nanmean(Q)))
        out.append(z); s0 += 120.0
    return out


def main():
    dry = "--dry-run-old-data" in sys.argv
    if dry:
        side_p = LR.side(LR.S21); steps = {"8": 5, "5": 7, "D_lie": 16, "D_sit": 19}
        print("DRY RUN on 21 December's recordings (stand-ins for B-8, A-5, D_lie and D_sit; 2-minute steps read from 0 s). Not a result.\n")
    else:
        maps = [json.loads(Path(x).read_text()) for x in sys.argv[1:3]]
        for m in maps:
            if "_draft" in m or m.get("_to_confirm"): print("STOP: a map is still a draft; confirm it first"); sys.exit(2)
        if len({m["session"] for m in maps}) > 1: print("STOP: the maps name different sessions"); sys.exit(2)
        side_p = ROOT / maps[0]["session"]; steps = {}
        for m in maps: steps.update({str(s): i for s, i in m["steps"].items()})
    side = json.loads(side_p.read_text()); rep = corrections.replaced(corrections.load(side_p))
    nob = [g["id"] for g in side["segments"] if not g.get("deleted") and g["id"] not in rep and g.get("t_start") is not None and g.get("t_stop") is not None
           and ((g["kind"] == "baseline" and g.get("activity") == "empty") or (g["kind"] == "test" and g.get("truth") == "Empty"))]
    want = {k: steps[k] for _, k, _ in TARGETS if k in steps}
    segs, data, _ = ts.load(side_p, sorted(set(want.values()) | set(nob)))
    a0 = 0.0 if dry else 60.0
    N1 = [w for i in nob for w in s1_windows(data[i], segs[i])]; NZ = [z for i in nob for z in zstretch(data[i], segs[i])]
    print(f"nobody-home recordings: {nob}; {len(N1)} S1 windows, {len(NZ)} 2-minute stretches")
    for lab, key, post in TARGETS:
        if key not in want: print(f"\n{lab}: not recorded"); continue
        i = want[key]; g = segs[i]; W = s1_windows(data[i], g, a0); Z = zstretch(data[i], g, a0)
        print(f"\n{lab} ({post}, segment {i}): {len(W)} S1 windows, {len(Z)} stretches")
        for tx in (1, 2, 3, "best"):
            f = (lambda v: max([v[x][0] for x in v if np.isfinite(v[x][0])], default=np.nan)) if tx == "best" else (lambda v, tx=tx: v.get(tx, (np.nan,))[0])
            nv = np.array([f(v) for v in N1]); nv = nv[np.isfinite(nv)]; p99 = np.percentile(nv, 99) if len(nv) else np.nan
            tv = [f(v) for v in W]
            zf = (lambda z, k: max(z[x][k] for x in z)) if tx == "best" else (lambda z, k, tx=tx: z[tx][k])
            zn = [zf(z, 0) for z in NZ]; zt = [zf(z, 0) for z in Z]
            print(f"  {('board ' + NAME[tx]) if tx != 'best' else 'best board':12s}: S1 AUC {LR.auc(tv, nv):.2f}, above the nulls' 99th pct {sum(x > p99 for x in tv)}/{len(tv)}; "
                  f"long-average z (projection) " + " ".join(f"{x:+.2f}" for x in zt) + f", above every nobody-home stretch {sum(x > max(zn) for x in zt)}/{len(zt)} (null max {max(zn):+.2f})")
        # peak frequencies on orange and white (the detector's maximum), halves
        for tx in (1, 2):
            pk = []
            for a, b in LR.tiled(g, 60.0, a0, 30.0):
                X = LR.blocks5(data[i][tx][0], data[i][tx][2], a, b)
                if X is None: continue
                Y = X @ sns.B3; Y = Y - Y.mean(0); n = len(Y); fr = np.fft.rfftfreq(n, 0.2); F = np.fft.rfft(Y, axis=0); F[fr < 0.08] = 0; Y = np.fft.irfft(F, n=n, axis=0)
                w = np.hanning(n); N = 4 * n; fg = np.fft.rfftfreq(N, 0.2); P = np.abs(np.fft.rfft(Y * w[:, None], n=N, axis=0)) ** 2
                Pw = P / np.maximum(np.median(P[(fg >= 0.08) & (fg <= 1.0)], axis=0), 1e-30); sel = (fg >= 0.15) & (fg <= 0.50); f1 = fg[sel]
                s = (Pw[sel] + 0.5 * np.column_stack([np.interp(2 * f1, fg, Pw[:, k]) for k in range(6)])).mean(1); pk.append(float(f1[np.argmax(s)]))
            h = len(pk) // 2
            same = abs(np.median(pk[:h]) - np.median(pk[h:])) <= 0.02 if h >= 1 and len(pk) - h >= 1 else False
            print(f"  peak frequencies, {NAME[tx]}: " + " ".join(f"{x:.3f}" for x in pk) + (f"; halves {np.median(pk[:h]):.3f} / {np.median(pk[h:]):.3f}: {'the same' if same else 'not the same'}" if h >= 1 else ""))


if __name__ == "__main__":
    main()
