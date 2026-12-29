"""S23 summary (counts only, from the per-window file of 2026-12-22_s23_no_baseline.py; plan e4c96ce).

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-22_s23_summary.py S23_WINDOWS.json
"""
import importlib.util, json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
_h = importlib.util.spec_from_file_location("hs", HERE / "score_helper_and_second_place.py"); hs = importlib.util.module_from_spec(_h); sys.modules["hs"] = hs; _h.loader.exec_module(hs)
sns = sys.modules["sns"]
DS = ("ours", "3DO", "Wallhack"); Z = sns.J1_Z; CUT = sns.WALK_FAST
LABS = {"ours": ("empty", "walking", "standing", "sitting", "lying"), "3DO": ("empty", "walking", "sitting", "lying"), "Wallhack": ("empty", "walking")}
CANDS = (("reg", "registered (high-pass 0.08 Hz, block shuffles)"), ("a", "(a) trend removed"), ("b", "(b) high-pass 0.1 Hz"), ("c", "(c) high-pass 0.2 Hz"),
         ("e", "(e) 5 s segment shuffle"))


def kn(k, n):
    if n == 0: return "0 of 0"
    lo, hi = hs.clopper_pearson(k, n); return f"{k} of {n} ({100 * k / n:.0f} %, {100 * lo:.0f}-{100 * hi:.0f})"


def main():
    R = [r for r in json.loads(Path(sys.argv[1]).read_text()) if r["links"]]
    def sel(ds, lab): return [r for r in R if r["w"]["ds"] == ds and r["w"]["lab"] == lab]
    def best_fast(r): return max(l["fast"] for l in r["links"].values())
    print("S23 (exploratory; plan e4c96ce)\n\n1. THE WALKING HALF: the best link's fast statistic above 0.05, nothing else")
    for ds in DS:
        parts = []
        for lab in LABS[ds]:
            rr = sel(ds, lab); k = sum(best_fast(r) > CUT for r in rr)
            parts.append(f"{lab} {kn(k, len(rr))}" + (f" (largest {max(best_fast(r) for r in rr):+.3f})" if lab == "empty" else ""))
        print(f"  {ds}: " + "; ".join(parts))
    over = [(r["w"]["ds"], r["w"]["rec"], r["w"]["a"], best_fast(r)) for r in R if r["w"]["lab"] == "empty" and best_fast(r) > CUT]
    print("  empty windows above the cut: " + ("; ".join(f"{d} {rec} {a:.0f} s ({f:+.3f})" for d, rec, a, f in over) or "none"))

    print("\n2. TIME SCALES of the block series (medians; power per Hz relative to 1-2 Hz; trend and single-step shares)")
    for ver, key in (("plain", "shape"), ("projection", "shape_proj")):
        print(f"  {ver}:")
        for ds in DS:
            for lab in LABS[ds]:
                if lab == "walking": continue
                rr = sel(ds, lab)
                for which in (("all links", lambda r: list(r["links"].values())), ("the link with the largest plain slow value", lambda r: [max(r["links"].values(), key=lambda l: l["plain"]["reg"][0])])):
                    if ds != "ours" and which[0] != "all links": continue
                    L = [l for r in rr for l in which[1](r)]
                    d = {b: np.median([l[key]["dens"][b] for l in L]) for b in ("0-0.05", "0.05-0.2", "0.2-2")}
                    print(f"    {ds:8s} {lab:8s} ({which[0]}; {len(L)}): 0-0.05 Hz {d['0-0.05']:8.1f}, 0.05-0.2 Hz {d['0.05-0.2']:7.1f}, 0.2-2 Hz {d['0.2-2']:5.2f}; "
                          f"trend {np.median([l[key]['trend'] for l in L]):.2f}, step {np.median([l[key]['step'] for l in L]):.2f}")

    print("\n3. CANDIDATES: windows where the reading fires (any link), per data set")
    def fires(r, cand, ver, floor=None):
        for l in r["links"].values():
            if cand == "d":
                v, z = l[ver]["reg"]
                if z > Z and v > floor[ver]: return True
            elif l[ver][cand][1] > Z: return True
        return False
    def reg_j1(r): return any((l["zf"] > Z) or (l["plain"]["reg"][1] > Z) for l in r["links"].values())
    def table(name, f):
        out = {}
        for ds in DS:
            out[ds] = {lab: (sum(f(r) for r in sel(ds, lab)), len(sel(ds, lab))) for lab in LABS[ds]}
        print(f"  {name}")
        for ds in DS:
            print(f"     {ds:8s} " + "; ".join(f"{lab} {kn(*out[ds][lab])}" for lab in LABS[ds]))
        return out
    print("  reference, the registered J1b-z (fast z or plain slow z) and the projection's z:")
    REF = table("registered J1b-z", reg_j1); table("registered projection z", lambda r: fires(r, "reg", "proj"))
    ref_stand = REF["ours"]["standing"][0]
    verdicts = {}
    for cand, cname in CANDS[1:]:
        print(f"\n  == {cname}")
        tp = table("plain", lambda r, c=cand: fires(r, c, "plain")); tq = table("projection", lambda r, c=cand: fires(r, c, "proj"))
        te = table("resting reading: plain OR projection", lambda r, c=cand: fires(r, c, "plain") or fires(r, c, "proj"))
        table("full no-baseline rule: fast cut OR resting reading", lambda r, c=cand: best_fast(r) > CUT or fires(r, c, "plain") or fires(r, c, "proj"))
        verdicts[cname] = te
    print("\n  == (d) the registered z above 5 AND an effect-size floor (the largest value among one data set's empty windows)")
    floors = {ds: {ver: max(l[ver]["reg"][0] for r in sel(ds, "empty") for l in r["links"].values()) for ver in ("plain", "proj")} for ds in DS}
    dres = {}
    for c in DS:
        print(f"   chosen on {c}: floors plain {floors[c]['plain']:+.3f}, projection {floors[c]['proj']:+.3f}")
        out = {}
        for ds in DS:
            if ds == c: continue
            out[ds] = {lab: (sum(fires(r, "d", "plain", floors[c]) or fires(r, "d", "proj", floors[c]) for r in sel(ds, lab)), len(sel(ds, lab))) for lab in LABS[ds]}
            print(f"     scored on {ds:8s} (plain OR projection): " + "; ".join(f"{lab} {kn(*out[ds][lab])}" for lab in LABS[ds]))
        dres[c] = out

    print("\n  VERDICT (plan): ours at most 1 of 24 empty windows, standing at least the registered count minus 1 "
          f"({ref_stand} - 1 = {ref_stand - 1}), sitting at least 3 of 6; 3DO and Wallhack at most 5 % of their empty windows")
    def ok_ours(t): return t["empty"][0] <= 1 and t["standing"][0] >= ref_stand - 1 and t["sitting"][0] >= 3
    def ok_other(t): return t["empty"][0] <= 0.05 * t["empty"][1]
    for cname, te in verdicts.items():
        o, a, b = ok_ours(te["ours"]), ok_other(te["3DO"]), ok_other(te["Wallhack"])
        print(f"  {cname}: ours {'yes' if o else 'NO'} (empty {te['ours']['empty'][0]}, standing {te['ours']['standing'][0]}, sitting {te['ours']['sitting'][0]}); "
              f"3DO {'yes' if a else 'NO'} ({te['3DO']['empty'][0]} of {te['3DO']['empty'][1]}); Wallhack {'yes' if b else 'NO'} ({te['Wallhack']['empty'][0]} of {te['Wallhack']['empty'][1]}) "
              f"-> {'CLEARLY WORKS' if o and a and b else 'does not'}")
    ways = []
    for c, out in dres.items():
        okw = all((ok_ours(t) if ds == "ours" else ok_other(t)) for ds, t in out.items()); ways.append(okw)
        print(f"  (d) chosen on {c}: " + "; ".join(f"{ds} {'yes' if (ok_ours(t) if ds == 'ours' else ok_other(t)) else 'NO'}" for ds, t in out.items()) + f" -> {'passes' if okw else 'fails'}")
    print(f"  (d) overall: {'CLEARLY WORKS' if all(ways) else 'does not'}")


if __name__ == "__main__":
    main()
