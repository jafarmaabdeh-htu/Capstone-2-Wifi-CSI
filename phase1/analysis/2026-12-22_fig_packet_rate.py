"""Figures (S20): what the packet rate buys, from thinning the 2026-12-21 recording (every phase; medians and the range
over the phases). (1) The slow measures' S/N m = r / (1 - r) in dB against the packet rate, with the straight-line fit in
log rate over 10-98 per second and its EXTRAPOLATION to 250 per second marked as such. (2) The AUC of natural sitting
and of standing against the same night's nobody-home windows against the packet rate.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_fig_packet_rate.py
"""
import importlib.util, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import svgplot  # noqa: E402
sys.argv = [sys.argv[0], str(HERE / "frozen/s20_packet_rate_2026-12-22_results.json")]
spec = importlib.util.spec_from_file_location("s20s", HERE / "2026-12-22_s20_summary.py"); s20s = importlib.util.module_from_spec(spec); spec.loader.exec_module(s20s)


def series(key):
    rates, med, lo, hi = [], [], [], []
    for n in s20s.NS:
        v = np.array([s20s.per_copy(r, "A")[key] for r in s20s.R if r["n"] == n], float)
        rates.append(s20s.RATE0 / n); med.append(np.nanmedian(v)); lo.append(np.nanmin(v)); hi.append(np.nanmax(v))
    return np.array(rates), np.array(med), np.array(lo), np.array(hi)


def main():
    cols = {"sitting, smooth projection": "#0072B2", "standing, plain slow": "#D55E00", "standing, smooth projection": "#009E73"}
    keys = {"sitting, smooth projection": "sitting projection m (dB)", "standing, plain slow": "standing plain m (dB)", "standing, smooth projection": "standing projection m (dB)"}
    fig = svgplot.Fig(w=1000, h=520, title="What the packet rate buys: the slow measures' S/N against the rate (21 December, thinned)",
                      xlabel="packets per second per link (log scale)", ylabel="S/N of the slow measure, m = r / (1 - r) (dB)", xlim=(8, 320), ylim=(-24, 14), logx=True)
    fig.m["r"] = 270
    for name, key in keys.items():
        x, m, lo, hi = series(key); c = cols[name]
        for xi, a, b in zip(x, lo, hi): fig.line([xi, xi], [a, b], color=c, width=1.5)
        fig.points(x, m, color=c, r=5, label=name); fig.line(x, m, color=c, width=2)
        ok = np.isfinite(m); b, a = np.polyfit(10 * np.log10(x[ok]), m[ok], 1)
        xe = np.array([98.0, 250.0]); fig.line(xe, a + b * 10 * np.log10(xe), color=c, width=2, dash="6,4")
        y250 = a + b * 10 * np.log10(250); fig.points([250], [y250], color=c, r=6, hollow=True)
        fig.text(150, y250 + 1.2, f"250/s: {y250:+.1f} dB (slope {b:.2f})", size=10, color=c)
    fig.line([100, 100], [-24, 14], color="#999999", width=1, dash="2,3", label="100 per second (used)")
    fig.line([250, 250], [-24, 14], color="#555555", width=1, dash="6,4", label="250/s: extrapolated, not recorded")
    fig.text(9, 12.5, "vertical bars: the range over the thinning phases; dashed: the fit in log rate (10-98 per second) carried to 250", size=10)
    fig.text(9, -22.8, "assumes the noise stays white, loss does not rise, and the link carries it (white at 250 with the others at 100 = 450 lines per second, the serial link's measured ceiling)", size=9)
    p1 = ROOT / "docs/results/img/2026-12-22_packet_rate_snr.svg"; fig.save(p1); print(svgplot.to_png(p1))
    fig = svgplot.Fig(w=1000, h=480, title="What the packet rate buys: a person against the empty house (AUC, 21 December, thinned)",
                      xlabel="packets per second per link (log scale)", ylabel="AUC", xlim=(8, 130), ylim=(0.2, 1.05), logx=True)
    fig.m["r"] = 230
    for name, key, c in (("sitting, smooth projection", "sitting projection AUC", "#0072B2"), ("sitting, plain slow", "sitting plain AUC", "#56B4E9"),
                         ("standing, plain slow", "standing plain AUC", "#D55E00")):
        x, m, lo, hi = series(key)
        for xi, a, b in zip(x, lo, hi): fig.line([xi, xi], [a, b], color=c, width=1.5)
        fig.points(x, m, color=c, r=5, label=name); fig.line(x, m, color=c, width=2)
    fig.line([8, 130], [0.5, 0.5], color="#333333", width=1, dash="4,3", label="chance")
    fig.line([100, 100], [0.2, 1.05], color="#999999", width=1, dash="2,3", label="100 per second (used)")
    fig.text(9, 0.23, "sitting at 30-100 s and standing at 10-60 s (6 steps each) against the same night's nobody-home windows; bars: range over the phases", size=9)
    p2 = ROOT / "docs/results/img/2026-12-22_packet_rate_auc.svg"; fig.save(p2); print(svgplot.to_png(p2))


if __name__ == "__main__":
    main()
