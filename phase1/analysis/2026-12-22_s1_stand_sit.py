"""S1 (exploratory, per field): standing against sitting by the SIZE of the slow measure. Windows 10-60 s (50 s) and
30-100 s after the start; best of 3 links; plain slow statistic and the smooth projection. AUC standing against sitting
and against lying; a cut chosen on round 1 (midpoint between round 1's lowest standing and highest sitting value) and
scored on round 2 and on the floor-mark standing steps; the four-way table of 2026-12-21 (walking / standing / sitting /
nothing seen) with walking = fast above 0.05, standing = slow above the cut, sitting = present (slow above the
nobody-home 99 % level) but below the cut, else nothing seen."""
import importlib.util, os, sys
from collections import Counter
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import ampcache
spec = importlib.util.spec_from_file_location("mm", ROOT / "phase1/analysis/2026-12-22_m_noise_anatomy.py"); mm = importlib.util.module_from_spec(spec); spec.loader.exec_module(mm)
nt = mm.nt; assert os.environ.get("CSI_PERFIELD") == "1"
STAMP = "2026-12-21_223210"; T = Path(sys.argv[1]); c = ampcache.load(Path(sys.argv[2]), STAMP); B3 = mm.cosine_basis(3)
d = nt.load(T / f"rawtrace_{STAMP}.npz"); _, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{STAMP}_session.json")
r1 = {3, 4, 5, 6, 7, 8, 10, 11, 12, 14, 15, 29, 30}
def proj(a, b):
    out = []
    for k in range(3):
        t, _, _, amp = ampcache.window(c, k + 1, a, b); out.append(mm.lag1_mean(mm.highpass(mm.blocks(t, amp, a, b) @ B3)))
    return max(out)
def auc(p, q): return float(np.mean([(x > y) + 0.5 * (x == y) for x in p for y in q]))
steps = [g for g in segs if g["kind"] == "teach" and g["id"] not in rep and g["act"] in ("standing", "sitting", "lying", "walking")]
nob = [g for g in segs if g["kind"] in ("baseline", "test")]
for (o0, o1, lab) in ((10, 60, "10-60 s"), (30, 100, "30-100 s")):
    L = o1 - o0
    rows = []
    for g in steps:
        if g["t_stop"] - g["t_start"] < o1 - 0.5: continue
        a, b = g["t_start"] + o0, g["t_start"] + o1
        rows.append(dict(act=g["act"], part="mark" if g.get("mark") else ("r1" if g["id"] in r1 else "r2"), plain=np.nanmax(nt.slow_lag1(d, a, b)), proj=proj(a, b), fast=np.nanmax(nt.fast_med(d, a, b))))
    E = [(np.nanmax(nt.slow_lag1(d, x, x + L)), proj(x, x + L)) for g in nob for x in np.arange(g["t_start"] + o0, g["t_stop"] - L + 1e-9, L)]
    pres = {"plain": np.percentile([e[0] for e in E], 99), "proj": np.percentile([e[1] for e in E], 99)}
    print(f"\n{lab} windows ({L} s); presence level (99 % of {len(E)} nobody-home windows): plain {pres['plain']:+.3f}, projection {pres['proj']:+.3f}")
    for m in ("plain", "proj"):
        st = [r[m] for r in rows if r["act"] == "standing"]; si = [r[m] for r in rows if r["act"] == "sitting"]; ly = [r[m] for r in rows if r["act"] == "lying"]
        cut = (min(r[m] for r in rows if r["act"] == "standing" and r["part"] == "r1") + max(r[m] for r in rows if r["act"] == "sitting" and r["part"] == "r1")) / 2
        test = [r for r in rows if r["part"] != "r1" and r["act"] in ("standing", "sitting")]
        ok_st = sum(r[m] > cut for r in test if r["act"] == "standing"); n_st = sum(r["act"] == "standing" for r in test)
        ok_si = sum(r[m] <= cut for r in test if r["act"] == "sitting"); n_si = sum(r["act"] == "sitting" for r in test)
        print(f"  {m:5s}: AUC standing vs sitting {auc(st, si):.2f}, vs lying {auc(st, ly):.2f}; standing median {np.median(st):+.3f} (min {min(st):+.3f}), sitting {np.median(si):+.3f} (max {max(si):+.3f}); "
              f"cut from round 1 {cut:+.3f} -> round 2 and marks: standing {ok_st}/{n_st}, sitting {ok_si}/{n_si}")
        tab = Counter()
        for r in rows:
            if r["fast"] > 0.05: out = "walking"
            elif r[m] > cut: out = "standing"
            elif r[m] > pres[m]: out = "sitting"
            else: out = "nothing seen"
            tab[(r["act"], out)] += 1
        for e in E:
            v = e[0] if m == "plain" else e[1]
            tab[("empty", "standing" if v > cut else ("sitting" if v > pres[m] else "nothing seen"))] += 1
        print(f"     four-way (rows truth; columns walking / standing / sitting / nothing seen): " + "; ".join(
            f"{a} " + "/".join(str(tab.get((a, o), 0)) for o in ("walking", "standing", "sitting", "nothing seen")) for a in ("walking", "standing", "sitting", "lying", "empty")))
