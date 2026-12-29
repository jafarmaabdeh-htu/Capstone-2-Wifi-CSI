"""L, items E-G (exploratory; plan addendum 2, 9da6ecd, in docs/results/2026-12-25_l_resting_person_plan.md,
committed before any of their numbers): E could 21 December have seen the peak (size, injection, band level per night),
F is it one rhythm (fields, odd/even halves, the chance of the peaks' clustering), G does the peak need the movements
(a rhythm running through the cut-outs against a transient locked to the cue).

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-25_lefg.py
"""
import contextlib, importlib.util, io, math, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("lres", HERE / "2026-12-25_l_resting.py"); LR = importlib.util.module_from_spec(spec); sys.modules["lres"] = LR
with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(LR)
ts, sns = LR.ts, LR.sns
OR = 1; FS = 5.0


def basis_half(par):
    cols = []
    for blk in (0, 1):
        idx = np.where(sns.LF == blk)[0]; idx = idx[np.argsort(sns.KC[idx])]; idx = idx[par::2]; kk = sns.KC[idx]; x = (kk - kk.min()) / (kk.max() - kk.min())
        for o in (1, 2, 3):
            v = np.zeros(len(sns.GOOD)); v[idx] = np.cos(np.pi * o * x); cols.append(v)
    Q, _ = np.linalg.qr(np.column_stack(cols)); return Q
BASES = {"full": sns.B3, "legacy": sns.B3[:, :3], "HT": sns.B3[:, 3:], "odd": basis_half(1), "even": basis_half(0)}


def series(d, a, b, basis):
    X = LR.blocks5(d[0], d[2], a, b)
    return None if X is None else X @ basis


def detect(Y, keep, tone=None):
    """the fixed detector of L2 on projection series Y (blocks x series); tone: (amplitude per series, Hz) added first.
    Returns S1, the frequency of its maximum, the processed series (gated, high-passed)"""
    n = len(Y); Y = Y.copy()
    if tone is not None:
        amp, f0 = tone; tt = np.arange(n) / FS; Y = Y + np.outer(np.cos(2 * np.pi * f0 * tt), amp)
    Y -= Y[keep].mean(0); Y[~keep] = 0.0
    f = np.fft.rfftfreq(n, 1 / FS); F = np.fft.rfft(Y, axis=0); F[f < 0.08] = 0; Y = np.fft.irfft(F, n=n, axis=0); Y[~keep] = 0.0
    w = np.hanning(n); N = 4 * n; fg = np.fft.rfftfreq(N, 1 / FS); P = np.abs(np.fft.rfft(Y * w[:, None], n=N, axis=0)) ** 2
    band = (fg >= 0.08) & (fg <= 1.0); Pw = P / np.maximum(np.median(P[band], axis=0), 1e-30)
    sel = (fg >= 0.15) & (fg <= 0.50); f1 = fg[sel]
    P2 = np.column_stack([np.interp(2 * f1, fg, Pw[:, k]) for k in range(Pw.shape[1])]); s = (Pw[sel] + 0.5 * P2).mean(1)
    bandpow = float(np.mean(P[(fg >= 0.15) & (fg <= 0.50)]) / max(np.sum(w ** 2), 1e-9))
    return float(s.max()), float(f1[np.argmax(s)]), Y, bandpow


def fit_amp(Y, keep, f0):
    tt = (np.arange(len(Y)) / FS)[keep]; D = np.column_stack([np.cos(2 * np.pi * f0 * tt), np.sin(2 * np.pi * f0 * tt)])
    c, *_ = np.linalg.lstsq(D, Y[keep], rcond=None); return np.hypot(c[0], c[1])


def mask(rel):
    tb = rel + np.arange(300) / FS; keep = np.ones(300, bool)
    for c in LR.CUES: keep &= ~((tb >= c + LR.CUT[0]) & (tb < c + LR.CUT[1]))
    return keep
PAT = {0: mask(60.0), 10: mask(30.0)}
CUEREL = {0: [10.0, 30.0, 50.0], 10: [0.0, 20.0, 40.0]}


def pm_windows(seg, data, i, basis):
    g = seg[i]; out = []
    for w0 in np.arange(30.0, 331.0, 30.0):
        ph = 10 if int(w0) % 20 == 10 else 0; Y = series(data[i][OR], g["t_start"] + w0, g["t_start"] + w0 + 60.0, basis); out.append((ph, Y))
    return out


def null_windows(basis):
    out = []
    for st, ids in LR.NULLS.items():
        segs, data, _ = LR.sess(st, ids)
        for i in ids:
            for a, b in LR.tiled(segs[i], 60.0, 60.0, 30.0):
                Y = series(data[i][OR], a, b, basis)
                if Y is not None: out.append((st, i, Y))
    return out


def main():
    print("E-G. THE BREATHING-BAND PEAK BETWEEN THE CUED MOVEMENTS (orange; plan addendum 2, 9da6ecd)")
    seg24, d24, _ = LR.sess(LR.S24, list(LR.PMS.values()) + LR.NULLS[LR.S24])
    NW = null_windows(sns.B3); NW24 = [x for x in NW if x[0] == LR.S24]
    # ---------------- E
    print("\nE. COULD 21 DECEMBER HAVE SEEN THE SAME PEAK?")
    def namp(src):
        v = []
        for _, _, Y in src:
            for ph in (0, 10):
                s1, f0, Yh, _ = detect(Y, PAT[ph]); v.append(fit_amp(Yh, PAT[ph], f0))
        return np.median(np.array(v), axis=0)
    nullamp = namp(NW24); nall = namp(NW)
    print("  null amplitudes: 24 December's gated empties (used below) " + " ".join(f"{x:.2e}" for x in nullamp)
          + "; every night's gated empties (L2's null set) " + " ".join(f"{x:.2e}" for x in nall))
    size = {}
    for s, i in LR.PMS.items():
        A = []
        for ph, Y in pm_windows(seg24, d24, i, sns.B3):
            s1, f0, Yh, _ = detect(Y, PAT[ph]); A.append(fit_amp(Yh, PAT[ph], f0))
        A = np.median(np.array(A), axis=0); ex = np.sqrt(np.maximum(A ** 2 - nullamp ** 2, 0)); size[s] = ex
        print(f"  {s}: fitted amplitude per series (median over windows) " + " ".join(f"{x:.2e}" for x in A) + "; gated nulls " + " ".join(f"{x:.2e}" for x in nullamp)
              + "; excess " + " ".join(f"{x:.2e}" for x in ex) + f" (RMS {np.sqrt(np.mean(ex ** 2)):.2e})")
    tone = size["PM_lie"]
    nulls_all = []
    for st, i, Y in NW: nulls_all.append(detect(Y, np.ones(len(Y), bool))[0])
    nulls_all = np.array(nulls_all); p99 = np.percentile(nulls_all, 99)
    s21, d21, _ = LR.sess(LR.S21, LR.LIE21 + LR.NULLS[LR.S21])
    lie_Y = [series(d21[i][OR], s21[i]["t_start"] + a, s21[i]["t_start"] + a + 60.0, sns.B3) for i in LR.LIE21 for a in (10.0, 60.0)]
    emp_Y = [Y for st, i, Y in NW if st == LR.S21]
    print(f"  injection: PM_lie's excess per series, in phase, at 0.24 Hz; S1 against {len(nulls_all)} uninjected null windows of every night (99th pct {p99:.2f})")
    for k, lab in ((0.0, "no tone"), (0.5, "half"), (1.0, "the measured size"), (2.0, "twice")):
        cells = []
        for nm, YY in (("21 Dec lying", lie_Y), ("21 Dec empties", emp_Y)):
            v = [detect(Y, np.ones(len(Y), bool), tone=(k * tone, 0.24) if k > 0 else None) for Y in YY if Y is not None]
            s1 = [x[0] for x in v]; fr = [x[1] for x in v]
            cells.append(f"{nm}: AUC {LR.auc(s1, nulls_all):.2f}, above the 99th pct {sum(x > p99 for x in s1)}/{len(s1)}, peaks within 0.02 Hz of 0.24 {sum(abs(x - 0.24) <= 0.02 for x in fr)}/{len(fr)}")
        print(f"    {lab:18s}: " + "; ".join(cells))
    print("  orange's band level (mean unwhitened power 0.15-0.50 Hz of its six series, dB) in each night's empty windows:")
    wifi = {(LR.S21, 1): "on", (LR.S21, 2): "on", (LR.S21, 33): "off"}
    groups = {}
    for st, i, Y in NW:
        key = f"{st} ({'out of the building' if st == LR.S24 else 'user upstairs'}; Wi-Fi {'off' if st == LR.S24 else wifi.get((st, i), 'not recorded')})"
        groups.setdefault(key, []).append(10 * np.log10(detect(Y, np.ones(len(Y), bool))[3]))
    for key, v in groups.items(): print(f"    {key}: {np.mean(v):+.1f} dB over {len(v)} windows (spread {np.std(v):.1f})")
    lv = [10 * np.log10(detect(Y, np.ones(len(Y), bool))[3]) for Y in lie_Y if Y is not None]
    print(f"    21 Dec natural lying (Wi-Fi on): {np.mean(lv):+.1f} dB over {len(lv)} windows")
    for s, i in LR.PMS.items():
        v = [10 * np.log10(detect(Y, PAT[ph])[3]) for ph, Y in pm_windows(seg24, d24, i, sns.B3)]
        print(f"    24 Dec {s}, gated: {np.mean(v):+.1f} dB (gated windows hold fewer samples; compare with 24 Dec's gated nulls below)")
    v = [10 * np.log10(detect(Y, PAT[ph])[3]) for _, _, Y in NW24 for ph in (0, 10)]
    print(f"    24 Dec gated nulls: {np.mean(v):+.1f} dB")
    # ---------------- F
    print("\nF. IS IT ONE RHYTHM? orange's peak frequency from independent halves (agreement within 0.02 Hz)")
    pk = {}
    for nm in ("legacy", "HT", "odd", "even", "full"):
        B = BASES[nm]; pk[nm] = {}
        for s, i in LR.PMS.items(): pk[nm][s] = [detect(Y, PAT[ph])[1] for ph, Y in pm_windows(seg24, d24, i, B)]
        pk[nm]["null"] = [detect(Y, PAT[ph])[1] for _, _, Y in null_windows(B) if True for ph in (0, 10)] if nm != "full" else [detect(Y, PAT[ph])[1] for _, _, Y in NW for ph in (0, 10)]
    for a, b in (("legacy", "HT"), ("odd", "even")):
        cells = []
        for s in ("PM_lie", "PM_sit", "null"):
            x, y = np.array(pk[a][s]), np.array(pk[b][s]); cells.append(f"{s} {np.sum(np.abs(x - y) <= 0.02)}/{len(x)} ({np.mean(np.abs(x - y) <= 0.02):.2f})")
        print(f"  {a} against {b}: " + "; ".join(cells))
        for s in ("PM_lie", "PM_sit"): print(f"    {s}: {a} " + " ".join(f"{v:.3f}" for v in pk[a][s]) + f" | {b} " + " ".join(f"{v:.3f}" for v in pk[b][s]))
    pn = np.mean([(0.21 <= v <= 0.28) for v in pk["full"]["null"]]); pu = 0.07 / 0.35
    def tail(k, n, p): return sum(math.comb(n, j) * p ** j * (1 - p) ** (n - j) for j in range(k, n + 1))
    print(f"  peaks inside 0.21-0.28 Hz: gated nulls {pn:.2f} of windows (an even spread would give {pu:.2f})")
    for s in ("PM_lie", "PM_sit"):
        k = sum(0.21 <= v <= 0.28 for v in pk["full"][s]); n = len(pk["full"][s])
        print(f"    {s}: {k}/{n}; chance of at least {k} of {n}: even spread {tail(k, n, pu):.4f}, nulls' own rate {tail(k, n, pn):.4f} (windows overlap by half: not independent)")
    print(f"    7 of 10: even spread {tail(7, 10, pu):.4f}, nulls' own rate {tail(7, 10, pn):.4f}")
    # ---------------- G
    print("\nG. DOES THE PEAK NEED THE MOVEMENTS? R^2 at the window's peak on orange's first component: (i) one running phase, (ii) a phase restarting at each cue, (iii) free phases per gap")
    def models(Yh, keep, f0, cues):
        U, S, Vt = np.linalg.svd(Yh[keep], full_matrices=False); y = Yh[:, :] @ Vt[0]; tt = np.arange(len(y)) / FS; yk = y[keep]; tk = tt[keep]
        ss = float(np.sum(yk ** 2))
        def r2(D):
            c, *_ = np.linalg.lstsq(D, yk, rcond=None); return 1 - float(np.sum((yk - D @ c) ** 2)) / max(ss, 1e-30)
        run = r2(np.column_stack([np.cos(2 * np.pi * f0 * tk), np.sin(2 * np.pi * f0 * tk)]))
        prev = np.array([max([c for c in cues if c <= x] or [cues[0] - 20.0]) for x in tk]); tc = tk - prev
        cue = r2(np.column_stack([np.cos(2 * np.pi * f0 * tc), np.sin(2 * np.pi * f0 * tc)]))
        gid = np.searchsorted(np.array(cues) + LR.CUT[1], tk); cols = []
        for gg in np.unique(gid):
            m = gid == gg; cols += [np.where(m, np.cos(2 * np.pi * f0 * tk), 0.0), np.where(m, np.sin(2 * np.pi * f0 * tk), 0.0)]
        free = r2(np.column_stack(cols)); return run, cue, free
    for lab, src in (("PM_lie", [(ph, Y) for ph, Y in pm_windows(seg24, d24, LR.PMS["PM_lie"], sns.B3)]), ("PM_sit", [(ph, Y) for ph, Y in pm_windows(seg24, d24, LR.PMS["PM_sit"], sns.B3)]),
                     ("gated nulls", [(ph, Y) for _, _, Y in NW24 for ph in (0, 10)])):
        res, amb = [], 0
        for ph, Y in src:
            s1, f0, Yh, _ = detect(Y, PAT[ph])
            if abs(f0 / 0.05 - round(f0 / 0.05)) * 0.05 <= 0.005: amb += 1; continue
            res.append(models(Yh, PAT[ph], f0, CUEREL[ph]))
        r = np.array(res)
        print(f"  {lab}: {len(r)} windows ({amb} ambiguous set apart); running better than cue-locked in {np.sum(r[:, 0] > r[:, 1])}/{len(r)}; "
              f"median R^2 running {np.median(r[:, 0]):.3f}, cue-locked {np.median(r[:, 1]):.3f}, free {np.median(r[:, 2]):.3f}; "
              f"ratios to free {np.median(r[:, 0] / np.maximum(r[:, 2], 1e-9)):.2f} / {np.median(r[:, 1] / np.maximum(r[:, 2], 1e-9)):.2f}")


if __name__ == "__main__":
    buf = io.StringIO()
    class Tee:
        def write(self, s): sys.__stdout__.write(s); buf.write(s)
        def flush(self): sys.__stdout__.flush()
    sys.stdout = Tee(); main(); sys.stdout = sys.__stdout__
    (HERE / "2026-12-25_lefg_output.txt").write_text(buf.getvalue())
