"""RB-2 (plan docs/results/2026-12-27_rb_plan.md, 5564048; exploratory, after the test): carrying a model to another
night without posture training. Yellow alone, 30-100 s. Prints only.

    .venv-ml/bin/python -I phase1/analysis/2026-12-27_rb2.py > phase1/analysis/2026-12-27_rb2_output.txt
"""
import contextlib, importlib.util, io, json, sys
from collections import Counter
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m
    with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(m)
    return m


ra = _load("ra", HERE / "2026-12-27_ra.py"); rs, bs, ts, sns, sw = ra.rs, ra.bs, ra.ts, ra.sns, ra.sw
ra2 = _load("ra2", HERE / "2026-12-27_ra2.py")
TX = 3; CLS = ra.CLS
TODAY = ROOT / "phase1/data/2026-12-27_084520_session.json"
R21C = {6: "walking", 23: "walking", 29: "standing", 31: "standing", 3: "sitting", 26: "sitting", 12: "lying", 21: "lying",
        1: "empty", 2: "empty", 33: "empty"}                                    # the corrected set
R21RA = dict(ra.R21)                                                             # RA's set: with #9 and #17
FLOOR = {"F1": 0.01, "r": 0.01, "F3": 0.01, "F4": 0.02}


def empty_ref(recs):
    vals = {k: [] for k in FLOOR}
    for g, d in recs:
        for A, B in bs.tiles(g, 70.0, 30.0, 10.0):
            x = ra.feats(d, g, A - g["t_start"], B - g["t_start"])
            for k in FLOOR: vals[k].append(x[k])
    ref = {}
    for k, v in vals.items():
        v = np.array([x for x in v if np.isfinite(x)]); med = float(np.median(v)); mad = 1.4826 * float(np.median(np.abs(v - med)))
        ref[k] = (med, max(mad, FLOOR[k]), len(v))
    return ref


def znorm(x, ref):
    z = dict(x)
    for k in FLOOR: z[k] = (x[k] - ref[k][0]) / ref[k][1]
    z["F2"] = z["r"]                           # the plain rule's presence and lying cuts read F2; here it is z(r)
    return z


def run(name, Rtr, ytr, Rte):
    return ra2.fp(name, Rtr, ytr, Rte)


def show(tag, y, p):
    if p is None: print(f"    {tag}: cannot be fitted"); return
    y, p = np.array(y), np.array(p); k = int(np.sum(y == p))
    ss = np.isin(y, ["standing", "sitting"]); kss = int(np.sum((y == p) & ss))
    cm = Counter(zip(y, p))
    print(f"    {tag}: five classes {ra.ci(k, len(y))}; standing/sitting named right {kss}/{int(ss.sum())}; "
          + "; ".join(f"{t}: " + ", ".join(f"{a} {cm[(t, a)]}" for a in CLS if cm[(t, a)]) for t in CLS if any(cm[(t, a)] for a in CLS)))


def main():
    print("RB-2, after the test (plan 5564048). Yellow alone, 30-100 s.\n")
    side = json.loads(TODAY.read_text()); L = {e["trial"]: e for e in json.loads(ra.LIST.read_text())["trials"]}
    seg = {g["plan_step"]: g for g in side["segments"] if not g.get("deleted")}
    ids = [seg[f"BT_{n:02d}"]["id"] for n in range(1, 29)]
    s27, d27, _ = ts.load(TODAY, ids + [seg["main 2"]["id"]])
    y27 = [ra.KIND[L[n]["kind"]] for n in range(1, 29)]
    X27 = [ra.feats(d27[i][TX], s27[i], 30.0, 100.0) for i in ids]
    all21 = sorted(set(R21C) | set(R21RA))
    s21, d21, _ = ts.load(bs.side(bs.S21), all21)
    X21 = {i: ra.feats(d21[i][TX], s21[i], 30.0, 100.0) for i in all21}
    ref27 = empty_ref([(s27[seg["main 2"]["id"]], d27[seg["main 2"]["id"]][TX])])
    ref21 = empty_ref([(s21[i], d21[i][TX]) for i in (1, 2, 33)])
    print("  empty references (median, robust spread, windows):")
    for nm, ref in (("today main 2", ref27), ("21 Dec #1 #2 #33", ref21)):
        print(f"    {nm}: " + "; ".join(f"{k} {m:+.4f} / {s:.4f} ({n})" for k, (m, s, n) in ref.items()))
    print("  21 December, the Mac's Wi-Fi: off for #29, #31 and #33; on for #1, #2, #3, #6, #12, #21, #23, #26 (and #9, #17).")

    # RA's original cross-night test, both ways (unnormalised)
    print("\n=== RA's cross-night test rerun (unnormalised features)")
    for tag, R21 in (("RA's set with #9, #17", R21RA), ("the corrected set (#29, #31 only)", R21C)):
        ids21 = sorted(R21); Xa = [X21[i] for i in ids21]; ya = [R21[i] for i in ids21]
        print(f"  {tag} ({len(ids21)} steps):")
        for name in ("C1", "C2", "C3", "C4", "C6"):
            show(f"{name} 21 Dec -> today", y27, run(name, Xa, ya, X27))
            p = run(name, X27, y27, Xa)
            if p is None: print(f"    {name} today -> 21 Dec: cannot be fitted")
            else: print(f"    {name} today -> 21 Dec: {ra.ci(int(np.sum(np.array(p) == np.array(ya))), len(ya))}")

    # normalised against each session's own empty recording
    print("\n=== Features as robust z against each session's own empty recording (corrected 21 Dec set)")
    ids21 = sorted(R21C); Z21 = [znorm(X21[i], ref21) for i in ids21]; y21 = [R21C[i] for i in ids21]
    Z27 = [znorm(x, ref27) for x in X27]
    print("  z values (z F1, z r, z F3, z F4):")
    for i, z, c in zip(ids21, Z21, y21): print(f"    21 Dec #{i:2d} {c:8s} {z['F1']:+8.1f} {z['r']:+8.1f} {z['F3']:+8.1f} {z['F4']:+8.1f}")
    for n, z, c in zip(range(1, 29), Z27, y27): print(f"    27 Dec #{n:2d} {c:8s} {z['F1']:+8.1f} {z['r']:+8.1f} {z['F3']:+8.1f} {z['F4']:+8.1f}")
    for name in ("C1", "C2", "C3", "C4", "C6"):
        show(f"{name} 21 Dec -> today", y27, run(name, Z21, y21, Z27))
        p = run(name, Z27, y27, Z21)
        if p is None: print(f"    {name} today -> 21 Dec: cannot be fitted")
        else:
            k = int(np.sum(np.array(p) == np.array(y21))); print(f"    {name} today -> 21 Dec: {ra.ci(k, len(y21))}; " + ", ".join(f"#{i} {t}->{a}" for i, t, a in zip(ids21, y21, p)))

    # walking distance with the walk as reference
    print("\n=== Walking distance across nights, fast level over the session's walk moving median")
    M = json.loads(bs.T24_MAP.read_text()); steps = M["steps"]
    dm = [(s, int(s.split("_")[1][1])) for s in steps if s.startswith("DM") and s[2].isdigit() and s.split("_")[1][0] == "A"]
    s24, d24, _ = ts.load(ROOT / M["session"], [steps[s] for s, _ in dm] + [steps["DW_A_long"]])
    def walk_med(g, d):
        t, seq, amp, _ = ts.sel(d, g["t_start"], g["t_stop"]); sub = sw.subwindows(amp, seq); return float(np.median(sub[sub > bs.WALK_CUT]))
    m24 = walk_med(s24[steps["DW_A_long"]], d24[steps["DW_A_long"]][TX])
    s27w, d27w, _ = ts.load(TODAY, [seg["SW_A"]["id"]]); m27 = walk_med(s27w[seg["SW_A"]["id"]], d27w[seg["SW_A"]["id"]][TX])
    V24 = [(mk, ts.fast_level(d24[steps[s]][TX], s24[steps[s]]["t_start"] + 10, s24[steps[s]]["t_start"] + 55) / m24) for s, mk in dm]
    V27 = [(L[n]["mark"], X27[n - 1]["F1"] / m27) for n in range(1, 29) if L[n]["kind"] == "walk"]
    print(f"  walk moving medians: 24 Dec {m24:.3f}, today {m27:.3f}")
    for nm, V in (("24 Dec", V24), ("today", V27)):
        print(f"  {nm}: " + "; ".join(f"A{k} " + ", ".join(f"{v:.2f}" for m, v in V if m == k) for k in (1, 2, 3)))
    for a, b, Va, Vb in (("24 Dec", "today", V24, V27), ("today", "24 Dec", V27, V24)):
        med = {k: np.median([v for m, v in Va if m == k]) for k in (1, 2, 3)}
        order = sorted((1, 2, 3), key=lambda k: -med[k])
        k3 = sum(min((1, 2, 3), key=lambda k: abs(v - med[k])) == m for m, v in Vb); c23 = (med[2] + med[3]) / 2
        kf = sum((v < c23) == (m == 3) for m, v in Vb)
        print(f"  fitted on {a}, tested on {b}: three classes (nearest training median) {k3}/12; far against near {kf}/12")


if __name__ == "__main__":
    main()
