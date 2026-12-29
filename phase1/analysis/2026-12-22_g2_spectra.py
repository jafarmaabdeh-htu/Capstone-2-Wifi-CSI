"""G2 (descriptive): the spectral fingerprint of each activity, tonight's session, each room on its own board. Read-only.

Per link: the per-packet normalised amplitude of the 107 subcarriers, put on a 100 Hz grid (linear interpolation in time),
Welch power spectrum (50 s Hann segments, half overlap, so 0.02 Hz resolution), the median over subcarriers. Each step from
10 s after its start to its stop; nobody home = the baseline and both Empty tests. A group's line is the median over its
steps. Table: each group's level relative to nobody home in four bands, in dB.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_g2_spectra.py TRACE_DIR CACHE_DIR
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
import ampcache  # noqa: E402
import svgplot  # noqa: E402

spec = importlib.util.spec_from_file_location("nt", ROOT / "phase1/analysis/2026-12-22_night_tracker_rule.py")
nt = importlib.util.module_from_spec(spec); spec.loader.exec_module(nt)
STAMP = "2026-12-21_223210"
OWN = {"Room A": 3, "Room B": 2, "Room C": 1}
BANDS = ((0.05, 0.15), (0.15, 0.5), (0.5, 3.0), (3.0, 30.0))
SEG = 5000


def psd(c, tx, a, b):
    t, _, _, amp = ampcache.window(c, tx, a, b)
    if len(t) < SEG // 2:
        return None
    g = np.arange(a, b, 0.01); X = np.empty((len(g), amp.shape[1]))
    for k in range(amp.shape[1]):
        X[:, k] = np.interp(g, t, amp[:, k])
    if len(g) < SEG:
        return None
    w = np.hanning(SEG); starts = range(0, len(g) - SEG + 1, SEG // 2); P = []
    for s in starts:
        x = X[s:s + SEG]; x = x - x.mean(0)
        F = np.fft.rfft(x * w[:, None], axis=0); P.append((np.abs(F) ** 2) / (100.0 * (w ** 2).sum()))
    return np.median(np.mean(P, 0), axis=1)                     # median over subcarriers of the Welch average


def main():
    tdir, cache = Path(sys.argv[1]), Path(sys.argv[2])
    d = nt.load(tdir / f"rawtrace_{STAMP}.npz"); c = ampcache.load(cache, STAMP)
    _, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{STAMP}_session.json")
    f = np.fft.rfftfreq(SEG, 0.01)
    nob = [g for g in segs if g["kind"] in ("baseline", "test")]
    res = {}
    for room, tx in OWN.items():
        res[room] = {"nobody home": [p for p in (psd(c, tx, g["t_start"] + 10, g["t_stop"]) for g in nob) if p is not None]}
        for act in ("lying", "sitting", "standing", "walking"):
            gs = [g for g in segs if g["kind"] == "teach" and g["id"] not in rep and g["act"] == act and g["place"] == room]
            res[room][act] = [p for p in (psd(c, tx, g["t_start"] + 10, g["t_stop"]) for g in gs) if p is not None]
    cols = {"nobody home": "#999999", "lying": "#0072B2", "sitting": "#56B4E9", "standing": svgplot.PALETTE["still"], "walking": svgplot.PALETTE["walking"]}
    edges = 10 ** np.linspace(np.log10(0.02), np.log10(50), 41); mid = np.sqrt(edges[:-1] * edges[1:])
    fl = (f >= 20) & (f <= 40)
    def logbin(P):
        return np.array([P[(f >= a) & (f < b)].mean() if ((f >= a) & (f < b)).any() else np.nan for a, b in zip(edges[:-1], edges[1:])])
    def band(P, lo, hi):
        return P[(f >= lo) & (f < hi)].mean()
    for norm in ("raw", "floor"):
        print(("G2. level relative to nobody home (dB), own board, median over steps" if norm == "raw" else
               "G2. the same after dividing each recording by its own 20-40 Hz noise floor (removes link-state changes such as white's)"))
        print("  " + " " * 18 + "".join(f"{f'{lo}-{hi} Hz':>13s}" for lo, hi in BANDS))
        for room in OWN:
            N = {k: [P / (np.median(P[fl]) if norm == "floor" else 1.0) for P in v] for k, v in res[room].items()}
            base = np.median(N["nobody home"], 0)
            for name in ("lying", "sitting", "standing", "walking"):
                if N[name]:
                    m = np.median(N[name], 0)
                    print(f"  {room} {name:9s} n={len(N[name]):2d}" + "".join(f"{10 * np.log10(band(m, lo, hi) / band(base, lo, hi)):+13.1f}" for lo, hi in BANDS))
            if norm == "floor":
                fig = svgplot.Fig(w=760, h=470, title=f"G2. Where each activity lives: {room} on its own board (TX{OWN[room]})",
                                  xlabel="frequency (Hz, log scale)", ylabel="power above the recording's 20-40 Hz floor (dB)", xlim=(0.02, 50), ylim=(-6, 24), logx=True)
                fig.band(0.15, 0.5, -6, 24, "#FFF3B0", label="breathing band 0.15-0.5 Hz")
                for name in ("nobody home", "lying", "sitting", "standing", "walking"):
                    if N[name]:
                        y = 10 * np.log10(logbin(np.median(N[name], 0))); ok = np.isfinite(y)
                        fig.line(mid[ok], y[ok], color=cols[name], width=3 if name == "nobody home" else 2, dash="5,3" if name == "nobody home" else None, label=f"{name} ({len(N[name])})")
                import os
                suffix = "_perfield" if os.environ.get("CSI_PERFIELD") == "1" else ""
                out = ROOT / f"docs/results/img/2026-12-21_G2_spectrum_{room.replace(' ', '')}{suffix}.svg"; fig.save(out); print("  " + str(svgplot.to_png(out)))


if __name__ == "__main__":
    main()
