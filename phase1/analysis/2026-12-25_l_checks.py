"""L, the checks of 04:32 (after the L plan 71c8d1c, not in it): geometry and empty recordings only,
no sitting or lying recording is read here.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-25_l_checks.py

(1) Mirror points on the lying trunk in block D, white on its door, pink on the Entrance side of Room B's south wall at
    x = -2.0 (the foot end), -1.0 and -0.6 (y = -0.3), the body along y = 2.2 (the coordinator's chest), boards at 1.0 and
    1.95 m; and the same for orange.
(2) The walls on white's direct path and on its echo legs in block D and in the Room B test (the two-leg model's walls).
(3) A single knife edge for the Room B test: the chest's top edge over the white-to-pink line; the level against the empty
    bed and the ripple of a 5 mm rise, against the coordinator's Kirchhoff sum.
(4) S14's fine level (raw level + c(RSSI)) in 24 December's nobody-home recordings: SD per packet and per 4 Hz block
    (after the trend under 0.08 Hz is removed), white, yellow and orange.
"""
import contextlib, importlib.util, io, math, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m
    with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(m)
    return m
LR = _load("lres", HERE / "2026-12-25_l_resting.py"); ts, sns = LR.ts, LR.sns
DX = _load("dxm3", HERE / "2026-12-24_dx_crossing_link.py"); L = DX.L
S14 = _load("s14", HERE / "2026-12-25_s14_s15.py")
NAME = {1: "orange", 2: "white", 3: "yellow"}


def mirror(head_xy, boards, pink, z=0.85, s_rng=(0.3, 1.0)):
    a = np.array([-1.0, 0.0, 0.0]); ss = np.linspace(*s_rng, 141); out = {}
    for name, S in boards.items():
        S = np.asarray(S, float); f = []
        for s in ss:
            P = np.array([head_xy[0], head_xy[1], z]) + s * a
            f.append(float(((S - P) / np.linalg.norm(S - P) + (pink - P) / np.linalg.norm(pink - P)) @ a))
        f = np.array(f); cr = ss[np.where(np.diff(np.sign(f)) != 0)[0]]
        out[name] = (f[0], f[-1], [(-0.05 - c) for c in cr])
    return out


def main():
    print("THE CHECKS OF 04:32 (geometry and empty recordings only)")
    print("\n(1) MIRROR POINTS ON THE LYING TRUNK IN BLOCK D (body along y 2.2, axis 0.85 m, trunk 0.3-1.0 m from the head end at x -0.05)")
    for zb in (1.0, 1.95):
        for px in (-2.0, -1.0, -0.6):
            pink = np.array([px, -0.3, 0.75]); B = {"white": (0.05, 0.75, zb), "orange": (0.05, 4.05, zb)}
            r = mirror((-0.05, 2.2), B, pink)
            print(f"  boards at {zb} m, pink ({px}, -0.30, 0.75): " + "; ".join(
                f"{k} {v[0]:+.2f} / {v[1]:+.2f}" + (f", mirror point at x = {', '.join(f'{c:.2f}' for c in v[2])}" if v[2] else ", none") for k, v in r.items()))
    print("\n(2) WALLS (two-leg model, plan view; wall 10 dB, door 3 dB): direct path and echo legs via a lying chest (-0.55, 2.2)")
    chest = (-0.55, 2.2)
    for lab, tx, rx in (("block D, white on its door, pink at the foot end (-2.0, -0.3)", (0.05, 0.75), (-2.0, -0.3)),
                        ("block D, pink across from the bed's middle (-1.0, -0.05)", (0.05, 0.75), (-1.0, -0.05)),
                        ("block D, orange, pink at the foot end", (0.05, 4.05), (-2.0, -0.3)),
                        ("present layout, white", (0.05, 0.75), (3.05, -1.0)), ("present layout, orange", (0.05, 4.05), (3.05, -1.0)),
                        ("Room B test, white behind the head (0.05, 2.10), pink (-2.00, -0.05)", (0.05, 2.10), (-2.00, -0.05))):
        d, l1, l2 = L.loss(tx, rx), L.loss(tx, chest), L.loss(chest, rx)
        print(f"  {lab}: direct {d:.0f} dB; echo legs {l1:.0f} + {l2:.0f} = {l1 + l2:.0f} dB; echo minus direct {l1 + l2 - d:+.0f} dB")
    print("\n(3) ONE KNIFE EDGE, THE ROOM B TEST (white (0.05, 2.10, 0.90), pink (-2.00, -0.05, 0.75); chest top 0.70 + 0.22 m)")
    W, R = np.array([0.05, 2.10, 0.90]), np.array([-2.00, -0.05, 0.75]); n = np.linalg.norm(R - W); u = (R - W) / n
    def J(v): return 6.9 + 20 * math.log10(math.sqrt((v - 0.1) ** 2 + 1) + v - 0.1) if v > -0.78 else 0.0
    for top in (0.90, 0.92, 0.95):
        x = -0.55; t = (0.05 - x) / (0.05 + 2.00); P = W + t * (R - W); d1 = t * n; d2 = n - d1
        k = math.sqrt(2 * n / (0.125 * d1 * d2)); h = top - P[2]; v = h * k; dv = 0.005 * k
        lev = J(v); rip = J(v + dv) - lev; rel = 10 ** (rip / 20) - 1
        print(f"  chest top {top:.2f} m, line at {P[2]:.3f} m there (d1 {d1:.2f}, d2 {d2:.2f} m): v {v:+.2f}, level {-lev:.1f} dB against the empty bed; "
              f"5 mm rise {rip:.2f} dB = {20 * math.log10(abs(rel)):.0f} dB re the received amplitude = {20 * math.log10(abs(rel)) - lev:.0f} dB re the free path")
    print("\n(4) S14's FINE LEVEL IN 24 DECEMBER'S NOBODY-HOME RECORDINGS (from 60 s; DM Empty tests from 30 s): SD in dB")
    segs, data, raw = ts.load(LR.side(LR.S24), LR.NULLS[LR.S24]); arr = S14.raw_arrays(raw)
    for i in LR.NULLS[LR.S24]:
        g = segs[i]; a0 = 30.0 if i in (20, 33) else 60.0; cells = []
        for tx in (2, 3, 1):
            A, B = g["t_start"] + a0, g["t_stop"]; seq, amp, rssi, rawl, f0, f1 = S14.series(data[i][tx], arr, tx, A, B); fine = S14.fine_level(rssi, rawl)
            t = ts.sel(data[i][tx], A, B)[0]; ok = np.isfinite(fine); fine, t = fine[ok], t[ok]
            sd_pkt = float(np.std(fine - np.median(fine)))
            bi = np.floor((t - A) / 0.25).astype(int); nb = bi.max() + 1; cnt = np.bincount(bi, minlength=nb); s = np.bincount(bi, weights=fine, minlength=nb)
            X = (s[cnt > 0] / cnt[cnt > 0])[:, None]; Xh = sns.highpass(X)[:, 0]
            Fp = np.fft.rfft(fine - fine.mean()); fp = np.fft.rfftfreq(len(fine), 0.01); Fp[fp < 0.08] = 0; fine_h = np.fft.irfft(Fp, n=len(fine))
            cells.append(f"{NAME[tx]} per packet {sd_pkt:.2f} ({np.std(fine_h):.2f} after the high-pass), per 4 Hz block {np.std(Xh):.3f}")
        print(f"  segment {i} ({g['t_stop'] - g['t_start']:.0f} s): " + "; ".join(cells))


if __name__ == "__main__":
    buf = io.StringIO()
    class Tee:
        def write(self, s): sys.__stdout__.write(s); buf.write(s)
        def flush(self): sys.__stdout__.flush()
    sys.stdout = Tee(); main(); sys.stdout = sys.__stdout__
    (HERE / "2026-12-25_l_checks_output.txt").write_text(buf.getvalue())
