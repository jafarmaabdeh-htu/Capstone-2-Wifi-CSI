"""Figure (exploratory, per field): what each activity looks like on the slow smooth projection, 21 December, 30-100 s
after each step's start (best of 3 links), with the two cuts of S1: present above the 99 % level of the nobody-home
windows, standing above the cut chosen on round 1 (midway between round 1's lowest standing and highest sitting).
Walking is told apart by the fast statistic (above 0.05), shown as its own row.

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_fig_activity_size.py PF_TRACE_DIR AMPCACHE_DIR
"""
import importlib.util, os, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import ampcache, svgplot
spec = importlib.util.spec_from_file_location("mm", ROOT / "phase1/analysis/2026-12-22_m_noise_anatomy.py"); mm = importlib.util.module_from_spec(spec); spec.loader.exec_module(mm)
nt = mm.nt; assert os.environ.get("CSI_PERFIELD") == "1"
STAMP = "2026-12-21_223210"; T, CACHE = Path(sys.argv[1]), Path(sys.argv[2]); B3 = mm.cosine_basis(3); c = ampcache.load(CACHE, STAMP)
d = nt.load(T / f"rawtrace_{STAMP}.npz"); _, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{STAMP}_session.json")
R1 = {3, 4, 5, 6, 7, 8, 10, 11, 12, 14, 15, 29, 30}


def proj(a, b):
    out = []
    for k in range(3):
        t, _, _, amp = ampcache.window(c, k + 1, a, b); out.append(mm.lag1_mean(mm.highpass(mm.blocks(t, amp, a, b) @ B3)))
    return max(out)


rows = {}
for g in segs:
    if g["kind"] == "teach" and g["id"] not in rep and g["act"] in ("walking", "standing", "sitting", "lying") and g["t_stop"] - g["t_start"] >= 99.5:
        rows.setdefault(g["act"], []).append((proj(g["t_start"] + 30, g["t_start"] + 100), g["id"] in R1, float(np.nanmax(nt.fast_med(d, g["t_start"] + 30, g["t_start"] + 100)))))
E = [proj(g["t_start"] + x, g["t_start"] + x + 70) for g in segs if g["kind"] in ("baseline", "test") for x in (30, 100, 170)]
pres = float(np.percentile(E, 99))
cut = (min(v for v, r1, _ in rows["standing"] if r1) + max(v for v, r1, _ in rows["sitting"] if r1)) / 2
fig = svgplot.Fig(w=820, h=380, title="21 December, 30-100 s after the start: the slow smooth projection by activity (best of 3 links)",
                  xlabel="slow statistic on the smooth projection (lag-1 at 4 Hz)", ylabel="", xlim=(-0.15, 1.0), ylim=(0.4, 5.6))
fig.yticks = False; fig.m["l"] = 110
COL = {"walking": "#E69F00", "standing": "#0072B2", "sitting": "#009E73", "lying": "#CC79A7", "nobody home": "#777777"}
rng = np.random.default_rng(3)
for i, (lab, vals) in enumerate((("walking", rows["walking"]), ("standing", rows["standing"]), ("sitting", rows["sitting"]), ("lying", rows["lying"]))):
    y = 5 - i; xs = [v for v, _, _ in vals]
    fig.points(xs, y + 0.15 * rng.uniform(-1, 1, len(xs)), color=COL[lab], r=5, label=f"{lab} ({len(xs)})")
    fig.text(-0.17, y - 0.08, lab, size=11, anchor="end")
fig.points(E, 1 + 0.15 * rng.uniform(-1, 1, len(E)), color=COL["nobody home"], r=5, label=f"nobody home ({len(E)} windows)")
fig.text(-0.17, 0.92, "nobody home", size=11, anchor="end")
fig.line([pres, pres], [0.5, 5.5], color="#333333", width=1.5, dash="4,3"); fig.text(pres + 0.01, 5.35, f"present above {pres:+.2f} (99 % of nobody home)", size=10)
fig.line([cut, cut], [0.5, 5.5], color="#0072B2", width=1.5, dash="6,3"); fig.text(cut + 0.01, 4.55, f"standing above {cut:+.2f} (cut from round 1)", size=10)
fig.text(0.62, 0.62, "walking: told apart by the fast statistic (above 0.05)", size=10)
p = ROOT / "docs/results/img/2026-12-21_activity_by_size.svg"; fig.save(p); print(svgplot.to_png(p))
print(f"presence level {pres:+.3f}, size cut {cut:+.3f}; walking fast above 0.05: {sum(f > 0.05 for _, _, f in rows['walking'])}/{len(rows['walking'])}")
for lab, vals in rows.items(): print(f"  {lab}: " + ", ".join(f"{v:+.2f}" for v, _, _ in sorted(vals)))
print("  nobody home: " + ", ".join(f"{v:+.2f}" for v in sorted(E)))
