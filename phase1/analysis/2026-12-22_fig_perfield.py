"""Two figures for the per-field correction and the sitting result (tonight's session, read-only):
1. 2026-12-21_field_contrast: yellow's packet-to-packet noise, share of variance per eigen-shape, joint against per-field
   scaling (nobody home, Empty test #33), and the floor after removing the top shapes;
2. 2026-12-21_sitting_perfield: the smooth-projection slow statistic (85 s windows, settling cut, best of 3 links) for
   standing, sitting, lying and nobody home (tonight), plus the nobody-home windows of the 2026-12-20 sessions."""
import importlib.util, json, os, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import ampcache, svgplot
spec = importlib.util.spec_from_file_location("mm", ROOT / "phase1/analysis/2026-12-22_m_noise_anatomy.py"); mm = importlib.util.module_from_spec(spec); spec.loader.exec_module(mm)
nt = mm.nt; T = Path(sys.argv[1]); cache = Path(sys.argv[2]); STAMP = "2026-12-21_223210"
d = nt.load(T / f"rawtrace_{STAMP}.npz"); c = ampcache.load(cache, STAMP)
_, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{STAMP}_session.json"); by = {g["id"]: g for g in segs}
# 1. eigen-spectrum of yellow's white part, joint vs per field
fig = svgplot.Fig(w=760, h=430, title="Yellow (TX3), nobody home: the packet-to-packet noise, shape by shape",
                  xlabel="shape number (largest first)", ylabel="noise power of the shape (dB re the resting level)", xlim=(0.5, 20.5), ylim=(-35, 10))
g = by[33]
for pf, col, lab in ((False, "#D55E00", "joint scaling (as run)"), (True, "#0072B2", "per field (the page)")):
    os.environ["CSI_PERFIELD"] = "1" if pf else "0"
    t, seq, _, amp = ampcache.window(c, 3, g["t_start"], g["t_stop"]); D = mm.diffs(t, seq, amp)
    w = np.linalg.eigvalsh(D.T @ D / len(D) / 2)[::-1]; sh = w / w.sum()
    db = 10 * np.log10(w[:20]); fig.line(np.arange(1, 21), db, color=col, width=2, label=lab); fig.points(np.arange(1, 21), db, color=col, r=3)
    print(f"{'per field' if pf else 'joint'}: top share {sh[0]:.2f}, floor {10 * np.log10(w.sum() / len(w)):.1f} dB")
fig.text(2.0, 6.5, "joint: shape 1 = legacy against HT field, 92 % of the noise", size=11)
p = ROOT / "docs/results/img/2026-12-21_field_contrast.svg"; fig.save(p); print(svgplot.to_png(p))
# 2. sitting per field, projection, 85 s settling-cut windows
os.environ["CSI_PERFIELD"] = "1"; B3 = mm.cosine_basis(3)
def stat(cc, a, b):
    out = []
    for k in range(3):
        t, _, _, amp = ampcache.window(cc, k + 1, a, b)
        if len(t) < 400: continue
        out.append(mm.lag1_mean(mm.highpass(mm.blocks(t, amp, a, b) @ B3)))
    return max(out)
OWN = ("Room A", "Room B", "Room C")
groups = {}
for act in ("standing", "sitting", "lying"):
    groups[act] = [stat(c, g["t_start"] + 30, g["t_stop"] - 5) for g in segs if g["kind"] == "teach" and g["id"] not in rep and g["act"] == act and g["place"] in OWN and g["t_stop"] - g["t_start"] >= 119]
groups["nobody home, tonight"] = [stat(c, g["t_start"] + x, g["t_start"] + y) for g in segs if g["kind"] in ("baseline", "test") for x, y in ((30, 115), (140, 225))]
other = []
for st in ("2026-12-20_013941", "2026-12-20_020702", "2026-12-20_222340"):
    side = json.load(open(ROOT / f"phase1/data/{st}_session.json")); cc = ampcache.load(cache, st)
    for g2 in side["segments"]:
        if g2.get("deleted") or not g2.get("duration"): continue
        if g2["kind"] == "baseline" or (g2["kind"] == "test" and g2.get("truth") == "Empty"):
            L = g2["t_stop"] - g2["t_start"]
            other += [stat(cc, g2["t_start"] + x, g2["t_start"] + x + 85) for x in np.arange(30, L - 85 - 5 + 1e-9, 85)]
groups["nobody home, 20 Dec nights"] = other
names = list(groups); cols = {"standing": svgplot.PALETTE["still"], "sitting": "#56B4E9", "lying": "#0072B2", "nobody home, tonight": "#999999", "nobody home, 20 Dec nights": "#BBBBBB"}
short = {"standing": "standing", "sitting": "sitting", "lying": "lying", "nobody home, tonight": "empty, tonight", "nobody home, 20 Dec nights": "empty, 20 Dec"}
fig = svgplot.Fig(w=760, h=430, title="Natural sitting per field: smooth-projection slow statistic, 85 s windows",
                  xlabel="standing · sitting · lying · empty tonight · empty 20 Dec", ylabel="lag-1 of the smooth components", xlim=(0.4, len(names) + 0.6), ylim=(-0.1, 0.95))
rng = np.random.default_rng(3)
for i, n in enumerate(names):
    v = np.array(groups[n]); x = i + 1 + rng.uniform(-0.15, 0.15, len(v))
    fig.points(x, v, color=cols[n], r=5, label=f"{short[n]} ({len(v)})"); fig.line([i + 0.7, i + 1.3], [np.median(v)] * 2, color="#333333", width=2)
fig.line([0.4, len(names) + 0.6], [max(groups["nobody home, tonight"])] * 2, color="#999999", width=1, dash="4,3", label="highest empty, tonight")
p = ROOT / "docs/results/img/2026-12-21_sitting_perfield.svg"; fig.save(p); print(svgplot.to_png(p))
for n, v in groups.items(): print(f"  {n}: median {np.median(v):+.3f}, range {min(v):+.3f} to {max(v):+.3f}")
