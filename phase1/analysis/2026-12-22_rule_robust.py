"""Exploratory (variants counted: 3): robust thresholds for the training-free rule, from each session's own baseline.
 V0 the frozen procedure: 99th percentile of the baseline's 50 s window values;
 V1 median + 5 robust spreads (1.4826 x MAD) of the baseline's 50 s window values;
 V2 persistence: per link, the share of 0.5 s ticks in the window above that link's per-tick 99th percentile of the
    baseline; walking (or standing, for the slow statistic over 20 s sub-windows) if a link has at least half its ticks above.
Scored on B1's 22 walking windows (2026-12-20 sessions), every held-out nobody-home recording (22:23's 3 Empty tests; tonight's
2 Empty tests in 50 s chunks) and, for reference, tonight's walking and standing windows."""
import importlib.util, sys
from collections import Counter
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("nt", ROOT / "phase1/analysis/2026-12-22_night_tracker_rule.py"); nt = importlib.util.module_from_spec(spec); spec.loader.exec_module(nt)
tdir = Path(sys.argv[1]); R4 = ("Room A", "Room B", "Room C", "Hallway")
def windows(d, name):
    out = []
    for g in d["meta"]["segments"]:
        if g.get("deleted"): continue
        if name == "2026-12-21_223210" and g["kind"] == "teach" and g["id"] in (9, 13, 17, 18): continue
        if g["kind"] == "teach" and g.get("activity") == "walking" and not g.get("mark") and g.get("place") in R4: out.append(("walking", g["t_start"] + 10, g["t_start"] + 60))
        elif g["kind"] == "test" and g.get("truth") in R4: out.append(("walking", g["t_start"] + 10, g["t_start"] + 60))
        elif g["kind"] == "test" and g.get("truth") == "Empty":
            if g["t_stop"] - g["t_start"] > 100: out += [("nobody home", g["t_start"] + 50 * i, g["t_start"] + 50 * (i + 1)) for i in range(6)]
            else: out.append(("nobody home", g["t_start"] + 10, g["t_start"] + 60))
        elif name == "2026-12-21_223210" and g["kind"] == "teach" and g.get("activity") == "standing": out.append(("standing", g["t_start"] + 10, g["t_start"] + 60))
    return out
res = {v: Counter() for v in ("V0", "V1", "V2")}
for name in ("2026-12-20_013941", "2026-12-20_020702", "2026-12-20_222340", "2026-12-21_223210"):
    d = nt.load(tdir / f"rawtrace_{name}.npz")
    base = next(g for g in sorted(d["meta"]["segments"], key=lambda g: g["t_start"]) if g["kind"] == "baseline")
    bw = [(a, a + 50) for a in np.arange(base["t_start"], base["t_stop"] - 50 + 1e-9, 5.0)]
    F = np.array([np.nanmax(nt.fast_med(d, a, b)) for a, b in bw]); Sl = np.array([np.nanmax(nt.slow_lag1(d, a, b)) for a, b in bw])
    rob = lambda x: np.nanmedian(x) + 5 * 1.4826 * np.nanmedian(np.abs(x - np.nanmedian(x)))
    th = {"V0": (np.nanpercentile(F, 99), np.nanpercentile(Sl, 99)), "V1": (rob(F), rob(Sl))}
    bsel = (d["t"] >= base["t_start"]) & (d["t"] <= base["t_stop"]) & (d["loss"] < 0.10).all(1)
    tick_thr = np.nanpercentile(d["fast"][bsel], 99, axis=0)
    sub = [(a, a + 20) for a in np.arange(base["t_start"], base["t_stop"] - 20 + 1e-9, 2.0)]
    slow_tick_thr = np.nanpercentile([nt.slow_lag1(d, a, b) for a, b in sub], 99, axis=0)
    def classify(v, a, b):
        if v in ("V0", "V1"):
            f, s = np.nanmax(nt.fast_med(d, a, b)), np.nanmax(nt.slow_lag1(d, a, b)); tf, ts = th[v]
            return "walking" if f > tf else ("standing" if s > ts else "resting or empty")
        sel = (d["t"] >= a) & (d["t"] < b) & (d["loss"] < 0.10).all(1)
        frac = np.nanmean(d["fast"][sel] > tick_thr, axis=0) if sel.any() else np.zeros(3)
        if np.nanmax(frac) >= 0.5: return "walking"
        sl = np.array([nt.slow_lag1(d, x, x + 20) for x in np.arange(a, b - 20 + 1e-9, 5.0)])
        return "standing" if np.nanmax(np.nanmean(sl > slow_tick_thr, axis=0)) >= 0.5 else "resting or empty"
    ws = windows(d, name)
    print(f"{name}: V0 {th['V0'][0]:+.3f}/{th['V0'][1]:.3f}, V1 {th['V1'][0]:+.3f}/{th['V1'][1]:.3f}, V2 per-tick fast {np.round(tick_thr, 3)}")
    for v in ("V0", "V1", "V2"):
        c = Counter((lab, classify(v, a, b)) for lab, a, b in ws)
        res[v].update({(("tonight " if name.startswith("2026-12-21") else "other nights ") + k[0], k[1]): n for k, n in c.items()})
for v, c in res.items():
    def frac(lab, pred):
        n = sum(x for (l, p), x in c.items() if l == lab); k = c.get((lab, pred), 0)
        return f"{k}/{n}"
    print(f"{v}: other nights walking->walking {frac('other nights walking', 'walking')}, nobody home->resting {frac('other nights nobody home', 'resting or empty')} "
          f"(false walking {c.get(('other nights nobody home', 'walking'), 0)}, false standing {c.get(('other nights nobody home', 'standing'), 0)}); "
          f"tonight walking {frac('tonight walking', 'walking')}, standing {frac('tonight standing', 'standing')} (+{c.get(('tonight standing', 'walking'), 0)} as walking), "
          f"nobody home->resting {frac('tonight nobody home', 'resting or empty')}")
