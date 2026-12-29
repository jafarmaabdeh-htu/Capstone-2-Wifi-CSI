"""B6 (exploratory; plan docs/results/2026-12-23_b6_plan.md, committed before any outcome): the line from a new place's
empty recording. V1 (median + 5 robust spreads of the base) against B6.1 (the base's own largest value + 1 robust
spread), per place, on the windows not in the base; the place's own best number of spreads is shown as a hindsight
ceiling only.

    .venv-ml/bin/python -I phase1/analysis/2026-12-23_b6_t1_line.py A1_JSON FEATURE_JSON...
"""
import importlib.util, json, sys
from collections import Counter
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("bsc", HERE / "2026-12-23_b_score.py"); bsc = importlib.util.module_from_spec(_s); _s.loader.exec_module(bsc)


def main():
    rows = bsc.house(json.load(open(sys.argv[1])))
    for p in sys.argv[2:]: rows += json.load(open(p))
    W = bsc.windows_of(rows)
    places = [b for b in sorted(set(w["building"] for w in W), key=lambda b: (b != "Our house", b))
              if not b.startswith("TU Wien DA") and b != "WiCount" and any(w["count"] == 0 for w in W if w["building"] == b) and any((w["count"] or 0) > 0 for w in W if w["building"] == b)]
    print("=" * 120); print("B6: the line from a new place's empty recording: V1 (median + 5 spreads) against B6.1 (the base's largest value + 1 spread); scored on the windows not in the base"); print("=" * 120)
    tot = Counter()
    for b in places:
        ws = [w for w in W if w["building"] == b and w["count"] is not None]
        emp = sorted([w for w in ws if w["count"] == 0], key=lambda w: (w["rec"], w["A"], w["links"][0].get("img") or 0)); nb = max(1, int(round(0.4 * len(emp)))); base = emp[:nb]; ids = {id(w) for w in base}
        rest = [w for w in ws if id(w) not in ids]; y = np.array([w["count"] > 0 for w in rest])
        keys = [k for k in ("fast", "slow") if any(w[k] is not None for w in base)]
        st = {k: bsc.rob([w[k] for w in base]) for k in keys}; mx = {k: max(w[k] for w in base if w[k] is not None) for k in keys}
        def fire(w, line): return any(w[k] is not None and w[k] > line[k] for k in keys)
        lines = {"V1 (5 spreads)": {k: st[k][0] + 5 * st[k][1] for k in keys}, "B6.1 (largest + 1 spread)": {k: mx[k] + st[k][1] for k in keys}}
        print(f"\n  {b}  (base: {nb} empty windows; scored: {int((~y).sum())} empty, {int(y.sum())} with people; statistics: {', '.join(keys)})")
        for name, line in lines.items():
            p = np.array([fire(w, line) for w in rest]); bal = (np.mean(p[y]) + np.mean(~p[~y])) / 2 if y.any() and (~y).any() else np.nan; fa = int(p[~y].sum())
            per = "; ".join(f"{lab} {sum(fire(w, line) for w in rest if w['label'] == lab)}/{sum(w['label'] == lab for w in rest)}" for lab in sorted(set(w["label"] for w in rest if w["count"] > 0)))
            print(f"    {name:28s}: balanced {bal:.2f}, false alarms {fa}/{int((~y).sum())}; found: {per}")
            tot[(name, "fa")] += fa; tot[(name, "n")] += int((~y).sum())
        best = max((((np.mean(pp[y]) + np.mean(~pp[~y])) / 2), k) for k in np.arange(1.0, 10.01, 0.5) for pp in [np.array([fire(w, {kk: st[kk][0] + k * st[kk][1] for kk in keys}) for w in rest])])
        print(f"    {'(hindsight) own best spreads':28s}: {best[1]:.1f} -> balanced {best[0]:.2f}")
    print("\n  TOTAL false alarms over all places: " + "; ".join(f"{name} {tot[(name, 'fa')]}/{tot[(name, 'n')]}" for name in ("V1 (5 spreads)", "B6.1 (largest + 1 spread)")))


if __name__ == "__main__":
    main()
