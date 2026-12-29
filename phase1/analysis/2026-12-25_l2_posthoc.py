"""L2, POST HOC (written after L2's output, before reading it further): is 24 December's high gated S1 the 20 s cue grid?
Movements every 20 s leave a comb of lines at multiples of 0.05 Hz; S1 (P(f) + 0.5 P(2f) over 0.15-0.50 Hz) can pick a comb
line up. Per gated window: the frequency of S1's maximum; the share of maxima within 0.006 Hz of a multiple of 0.05 Hz (by
chance about 0.27 of the band); and S1 recomputed with the comb's bins left out (comb-free S1), AUC against the gated nulls.
The same for 21 December's natural steps (no cue grid) as a check of the code.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-25_l2_posthoc.py
"""
import contextlib, importlib.util, io, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("lres", HERE / "2026-12-25_l_resting.py"); LR = importlib.util.module_from_spec(spec); sys.modules["lres"] = LR
with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(LR)
ts, sns = LR.ts, LR.sns; NAME = LR.NAME


def full(t, amp, a, b, keep=None, fs=5.0):
    X = LR.blocks5(t, amp, a, b)
    if X is None: return None
    Y = X @ sns.B3; n = len(Y); keep = np.ones(n, bool) if keep is None else keep
    Y = Y - Y[keep].mean(0); Y[~keep] = 0.0
    f = np.fft.rfftfreq(n, 1 / fs); F = np.fft.rfft(Y, axis=0); F[f < 0.08] = 0; Y = np.fft.irfft(F, n=n, axis=0); Y[~keep] = 0.0
    w = np.hanning(n); N = 4 * n; fg = np.fft.rfftfreq(N, 1 / fs); P = np.abs(np.fft.rfft(Y * w[:, None], n=N, axis=0)) ** 2
    band = (fg >= 0.08) & (fg <= 1.0); Pw = P / np.maximum(np.median(P[band], axis=0), 1e-30)
    sel = (fg >= 0.15) & (fg <= 0.50); f1 = fg[sel]
    P2 = np.column_stack([np.interp(2 * f1, fg, Pw[:, k]) for k in range(Pw.shape[1])]); s = (Pw[sel] + 0.5 * P2).mean(1)
    comb = np.min(np.abs(f1[:, None] - 0.05 * np.arange(1, 21)[None, :]), axis=1) <= 0.006
    return float(s.max()), float(f1[np.argmax(s)]), float(s[~comb].max()), bool(comb[np.argmax(s)])


def main():
    out = ["L2 POST HOC: is 24 December's high gated S1 the 20 s cue grid? (orange, white, yellow; gated as in L2)"]
    seg24, d24, _ = LR.sess(LR.S24, list(LR.PMS.values()) + LR.NULLS[LR.S24])
    def mask(rel):
        tb = rel + np.arange(300) / 5.0; keep = np.ones(300, bool)
        for c in LR.CUES: keep &= ~((tb >= c + LR.CUT[0]) & (tb < c + LR.CUT[1]))
        return keep
    pat = {0: mask(60.0), 10: mask(30.0)}
    nul = {0: [], 10: []}
    for st, ids in LR.NULLS.items():
        segs, data, _ = LR.sess(st, ids)
        for i in ids:
            for a, b in LR.tiled(segs[i], 60.0, 60.0, 30.0):
                for ph in (0, 10): nul[ph].append({tx: full(data[i][tx][0], data[i][tx][2], a, b, keep=pat[ph]) for tx in (1, 2, 3) if tx in data[i]})
    for tx in (1, 2, 3):
        nn = [v[tx] for ph in (0, 10) for v in nul[ph] if v.get(tx)]
        out.append(f"\n  {NAME[tx]}: gated nulls ({len(nn)}): S1 max at a comb line in {np.mean([x[3] for x in nn]):.2f} of windows (chance about 0.27)")
        for s, i in LR.PMS.items():
            g = seg24[i]; rows = []
            for w0 in np.arange(30.0, 331.0, 30.0):
                ph = 10 if int(w0) % 20 == 10 else 0; r = full(d24[i][tx][0], d24[i][tx][2], g["t_start"] + w0, g["t_start"] + w0 + 60.0, keep=pat[ph]); rows.append((ph, r))
            a_full = np.mean([np.mean([n_[tx][0] < r[0] for n_ in nul[ph] if n_.get(tx)]) for ph, r in rows])
            a_free = np.mean([np.mean([n_[tx][2] < r[2] for n_ in nul[ph] if n_.get(tx)]) for ph, r in rows])
            out.append(f"    {s}: S1 AUC {a_full:.2f}, comb-free S1 AUC {a_free:.2f}; S1 maxima at comb lines {np.mean([r[3] for _, r in rows]):.2f}; "
                       f"peak frequencies " + " ".join(f"{r[1]:.3f}" for _, r in rows))
    seg21, d21, _ = LR.sess(LR.S21, LR.SIT21 + LR.LIE21 + LR.STAND21)
    nu = [{tx: full(data[i][tx][0], data[i][tx][2], a, b) for tx in (1, 2, 3) if tx in data[i]} for st, ids in LR.NULLS.items() for segs, data, _ in [LR.sess(st, ids)] for i in ids for a, b in LR.tiled(segs[i], 60.0, 60.0, 30.0)]
    out.append("\n  21 December, natural steps (no cue grid), orange: share of S1 maxima at comb lines, S1 and comb-free S1 AUC against all nulls")
    for name, ids in (("lying", LR.LIE21), ("sitting", LR.SIT21), ("standing", LR.STAND21)):
        for tx in (1,):
            rows = [full(d21[i][tx][0], d21[i][tx][2], seg21[i]["t_start"] + a, seg21[i]["t_start"] + a + 60.0) for i in ids for a in (10.0, 60.0)]
            nv = [v[tx] for v in nu if v.get(tx)]
            out.append(f"    {name}: comb share {np.mean([r[3] for r in rows]):.2f}; S1 AUC {LR.auc([r[0] for r in rows], [x[0] for x in nv]):.2f}; "
                       f"comb-free AUC {LR.auc([r[2] for r in rows], [x[2] for x in nv]):.2f}; peaks " + " ".join(f"{r[1]:.3f}" for r in rows))
    txt = "\n".join(out) + "\n"; print(txt); (HERE / "2026-12-25_l2_posthoc_output.txt").write_text(txt)


if __name__ == "__main__":
    main()
