"""CSI-Bench activity set (exploratory; addendum 4 of docs/results/2026-12-23_b3_group3_csibench_adaptation.md, committed
before running): walking against sitting still with our fixed walking cut (fast statistic above 0.05, alone, as in C8),
per place with devices pooled (each sample one device's link); walking against every other activity (labelled secondary);
walking found by distance; a seated person found by the no-setup rule (no empty class, so found only).

    .venv-ml/bin/python -I phase1/analysis/2026-12-23_csibench_activity.py CSIB_ACTIVITY_JSON
"""
import json, sys
from collections import defaultdict
import numpy as np
WALK, Z, DIST = 0.05, 5.0, ("0.5", "1.5", "2.5", "3.5")


def main():
    R = [r for r in json.load(open(sys.argv[1])) if r.get("task") == "Multitask" and r.get("ok") and r.get("fast") is not None]
    by = defaultdict(list)
    for r in R: by[r["building"]].append(r)
    walks = lambda r: r["fast"] > WALK
    t0 = lambda r: (r.get("zf") or -9) > Z or (r.get("zs") or -9) > Z
    print("=" * 120); print("CSI-BENCH ACTIVITY SET: walking against sitting still (fast statistic above 0.05, alone); walking found by distance; a seated person by the no-setup rule"); print("=" * 120)
    rows = list(sorted(by.items())) + [("ALL PLACES POOLED", R)]
    for b, ws in rows:
        wk = [r for r in ws if r["label"] == "walking"]; st = [r for r in ws if r["label"] == "sitting still"]; ot = [r for r in ws if r["label"] not in ("walking", "sitting still")]
        if not wk or not st: print(f"  {b}: walking {len(wk)}, sitting {len(st)}: not scored"); continue
        rw, fs, fo = np.mean([walks(r) for r in wk]), np.mean([walks(r) for r in st]), np.mean([walks(r) for r in st + ot])
        bydist = "; ".join(f"{d} m {np.mean([walks(r) for r in wk if r['distance'] == d]):.2f} (median {np.median([r['fast'] for r in wk if r['distance'] == d]):+.3f}, {sum(r['distance'] == d for r in wk)})" for d in DIST if any(r["distance"] == d for r in wk))
        print(f"  {b:26s} walking found {sum(walks(r) for r in wk)}/{len(wk)} ({rw:.2f}); sitters called walking {sum(walks(r) for r in st)}/{len(st)} ({fs:.2f}); balanced {(rw + 1 - fs) / 2:.2f}"
              f" | [secondary] against every other activity: {(rw + 1 - fo) / 2:.2f} (others called walking {fo:.2f}) | seated person found by the no-setup rule {sum(t0(r) for r in st)}/{len(st)}")
        print(f"  {'':26s} walking found by distance: {bydist}")


if __name__ == "__main__":
    main()
