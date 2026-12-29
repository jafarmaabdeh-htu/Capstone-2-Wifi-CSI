"""R3 (exploratory; plan docs/results/2026-12-23_r3_motion_source_plan.md, committed before running): does our no-setup
presence rule, and our walking rule, fire on a pet, a robot vacuum or a fan in a home with no person? And can the fast or
slow level tell a person from them where a place holds both?

    .venv-ml/bin/python -I phase1/analysis/2026-12-23_r3_motion_source.py CSIB_MOTION_JSON
"""
import json, sys
from collections import defaultdict
import numpy as np
Z, WALK = 5.0, 0.05


def auc(pos, neg):
    pos, neg = [x for x in pos if x is not None and np.isfinite(x)], [x for x in neg if x is not None and np.isfinite(x)]
    if not pos or not neg: return np.nan
    return float(np.mean([(p > q) + 0.5 * (p == q) for p in pos for q in neg]))


def main():
    R = [r for r in json.load(open(sys.argv[1])) if r.get("task") == "MotionSourceRecognition" and r.get("ok")]
    for r in R: r["place"] = r["building"].split()[-1]; r["src"] = r["label"]
    present = lambda r: (r.get("zf") or -9) > Z or (r.get("zs") or -9) > Z
    walking = lambda r: present(r) and (r.get("fast") or -9) > WALK
    print("=" * 110); print(f"R3: OUR RULES ON A PET, A ROBOT VACUUM AND A FAN (CSI-Bench motion source; {len(R)} samples)"); print("=" * 110)
    print("\n(i, ii) share of samples where the no-setup presence rule / our walking rule fires")
    for src in sorted({r["src"] for r in R}):
        S = [r for r in R if r["src"] == src]
        per = "; ".join(f"{p} {np.mean([present(r) for r in S if r['place'] == p]):.2f}/{np.mean([walking(r) for r in S if r['place'] == p]):.2f}" for p in sorted({r["place"] for r in S}))
        print(f"  {src:8s} pooled {np.mean([present(r) for r in S]):.2f} / {np.mean([walking(r) for r in S]):.2f} ({len(S)} samples) | per place {per}")
    print("\n(iii) human against each non-human source in the same place, AUC on the fast / slow statistic (0.5 = cannot tell)")
    res = defaultdict(list)
    for p in sorted({r["place"] for r in R}):
        H = [r for r in R if r["place"] == p and r["src"] == "human"]
        if not H: continue
        for src in sorted({r["src"] for r in R if r["place"] == p and r["src"] != "human"}):
            N = [r for r in R if r["place"] == p and r["src"] == src]
            a = (auc([r["fast"] for r in H], [r["fast"] for r in N]), auc([r["slow"] for r in H], [r["slow"] for r in N])); res[src].append(a)
            print(f"  {p} human against {src}: fast {a[0]:.2f}, slow {a[1]:.2f}")
    for src, v in res.items(): print(f"  median over places, human against {src}: fast {np.nanmedian([x[0] for x in v]):.2f}, slow {np.nanmedian([x[1] for x in v]):.2f} ({len(v)} places)")


if __name__ == "__main__":
    main()
