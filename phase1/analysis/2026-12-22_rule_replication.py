"""Amendment 4, B1 / B1b: the training-free activity rule on the 2026-12-20 sessions with the frozen procedure
(thresholds from each session's own first baseline), and with tonight's numbers applied literally."""
import importlib.util, sys
from collections import Counter
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("nt", ROOT / "phase1/analysis/2026-12-22_night_tracker_rule.py"); nt = importlib.util.module_from_spec(spec); spec.loader.exec_module(nt)
tdir = Path(sys.argv[1]); R4 = ("Room A", "Room B", "Room C", "Hallway")
def own_thresholds(d):
    base = next(g for g in sorted(d["meta"]["segments"], key=lambda g: g["t_start"]) if g["kind"] == "baseline" and not g.get("deleted"))
    ws = [(a, a + 50) for a in np.arange(base["t_start"], base["t_stop"] - 50 + 1e-9, 5.0)]
    return (np.nanpercentile([np.nanmax(nt.fast_med(d, a, b)) for a, b in ws], 99), np.nanpercentile([np.nanmax(nt.slow_lag1(d, a, b)) for a, b in ws], 99), len(ws))
def classify(f, s, tf, ts):
    return "walking" if np.nanmax(f) > tf else ("standing" if np.nanmax(s) > ts else "resting or empty")
tot = {"own": Counter(), "literal": Counter()}
for name in ("2026-12-20_013941", "2026-12-20_020702", "2026-12-20_222340", "2026-12-21_223210"):
    d = nt.load(tdir / f"rawtrace_{name}.npz"); tf, ts, n = own_thresholds(d)
    rows = []
    for g in d["meta"]["segments"]:
        if g.get("deleted"): continue
        if g["kind"] == "teach" and g.get("activity") == "walking" and not g.get("mark") and g.get("place") in R4: lab, room = "walking", g["place"]
        elif g["kind"] == "test" and g.get("truth") in R4: lab, room = "walking", g["truth"]
        elif g["kind"] == "test" and g.get("truth") == "Empty": lab, room = "nobody home (held out)", None
        else: continue
        if name == "2026-12-21_223210" and g["kind"] == "teach" and g["id"] == 18: continue      # replaced
        a, b = g["t_start"] + 10, g["t_start"] + 60
        f, s = nt.fast_med(d, a, b), nt.slow_lag1(d, a, b)
        rows.append((lab, room, classify(f, s, tf, ts), classify(f, s, 0.016, 0.084), nt.OWN_ROOM[int(np.nanargmax(f))] if np.isfinite(f).any() else None))
    if name == "2026-12-21_223210":                                    # tonight: held-out nobody-home = both Empty tests, 50 s chunks
        for g in d["meta"]["segments"]:
            if g["kind"] == "test" and g.get("truth") == "Empty":
                for i in range(6):
                    a, b = g["t_start"] + 50 * i, g["t_start"] + 50 * (i + 1)
                    f, s = nt.fast_med(d, a, b), nt.slow_lag1(d, a, b)
                    rows.append(("nobody home (held out)", None, classify(f, s, tf, ts), classify(f, s, 0.016, 0.084), None))
    print(f"{name}: own-baseline thresholds fast {tf:.3f}, slow {ts:.3f} ({n} windows)")
    for lab in ("walking", "nobody home (held out)"):
        rr = [r for r in rows if r[0] == lab]
        if not rr: continue
        own = Counter(r[2] for r in rr); lit = Counter(r[3] for r in rr)
        print(f"  {lab:24s} n={len(rr):2d} | own thresholds: {dict(own)} | literal 0.016/0.084: {dict(lit)}")
        if name != "2026-12-21_223210":
            tot["own"].update((lab, r[2]) for r in rr); tot["literal"].update((lab, r[3]) for r in rr)
    walks = [r for r in rows if r[0] == "walking" and r[1] in ("Room A", "Room B", "Room C")]
    if walks:
        print(f"  room from the strongest board (walking in rooms): {sum(r[4] == r[1] for r in walks)}/{len(walks)} "
              + ", ".join(f"{p}: {sum(1 for r in walks if r[1] == p and r[4] == p)}/{sum(1 for r in walks if r[1] == p)}" for p in ("Room A", "Room B", "Room C")))
for k in ("own", "literal"):
    c = tot[k]; nw = sum(v for (l, _), v in c.items() if l == "walking"); ne = sum(v for (l, _), v in c.items() if l != "walking")
    ww = c[("walking", "walking")]; ee = c[("nobody home (held out)", "resting or empty")]
    print(f"B1{'b (literal)' if k == 'literal' else ' (frozen procedure)'}: walking windows called walking {ww}/{nw} ({100 * ww / nw:.0f} %); "
          f"held-out nobody-home called resting or empty {ee}/{ne}; false standing {sum(v for (l, p), v in c.items() if p == 'standing')}; "
          f"false walking on nobody-home {c[('nobody home (held out)', 'walking')]} -> {'PASS' if ww >= 0.95 * nw and ee == ne else 'FAIL'}")
