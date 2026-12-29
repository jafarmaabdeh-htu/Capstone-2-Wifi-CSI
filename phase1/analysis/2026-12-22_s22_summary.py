"""S22 summary: how much the shuffle test's random seed moves each count (from 2026-12-22_s22_seed.py's results).

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_s22_summary.py S22_RESULTS.json
"""
import json, sys
from pathlib import Path
import numpy as np
R = json.loads(Path(sys.argv[1]).read_text()); Z = 5.0
KINDS = (("walks present", "walking", "present"), ("standing present", "standing", "present"), ("sitting, plain statistic", "sitting", "plain"),
         ("sitting, projection", "sitting", "proj"), ("nobody home, rule fires (fast or plain)", "nobody", "present"), ("nobody home, projection fires", "nobody", "proj"))


def deciding(r, setting, k, what):
    zs = []
    for tx, v in r["links"].items():
        if v is None: continue
        zf, zsl, zp = v[setting][k]
        zs.append(max(zf, zsl) if what == "present" else (zsl if what == "plain" else zp))
    return max(zs) if zs else np.nan


def main():
    print("S22: 2026-12-21, per field; the cold-start rule J1b-z with 20 seeds; A = the registered 100 fast and 500 slow shuffles, B = 100 fast and 2,000 slow\n")
    print("| Decision | windows | count per seed, A: lowest / median / highest | decisions that change with the seed, A | the same, B (2,000) | within 0.5 of the cut (A, median z) |")
    print("|---|---|---|---|---|---|")
    for name, lab, what in KINDS:
        ws = [r for r in R if r["w"]["lab"] == lab]
        cnt = {s: [sum(deciding(r, s, k, what) > Z for r in ws) for k in range(20)] for s in ("A", "B")}
        chg = {s: sum(len({deciding(r, s, k, what) > Z for k in range(20)}) > 1 for r in ws) for s in ("A", "B")}
        near = sum(abs(np.median([deciding(r, "A", k, what) for k in range(20)]) - Z) <= 0.5 for r in ws)
        print(f"| {name} | {len(ws)} | {min(cnt['A'])} / {int(np.median(cnt['A']))} / {max(cnt['A'])} | {chg['A']} | {chg['B']} (counts {min(cnt['B'])}-{max(cnt['B'])}) | {near} |")
    print("\nthe windows whose decision depends on the seed (A), with their deciding z over the 20 seeds (lowest / median / highest):")
    for name, lab, what in KINDS:
        for r in [r for r in R if r["w"]["lab"] == lab]:
            z = [deciding(r, "A", k, what) for k in range(20)]
            if len({x > Z for x in z}) > 1:
                zb = [deciding(r, "B", k, what) for k in range(20)]
                print(f"  {name}: segment #{r['w']['id']} at {r['w']['a'] - min(x['w']['a'] for x in R if x['w']['id'] == r['w']['id']):.0f} s into its windows: A {min(z):.2f} / {np.median(z):.2f} / {max(z):.2f}; "
                      f"B {min(zb):.2f} / {np.median(zb):.2f} / {max(zb):.2f}; fires in {sum(x > Z for x in z)} of 20 seeds (A), {sum(x > Z for x in zb)} of 20 (B)")


if __name__ == "__main__":
    main()
