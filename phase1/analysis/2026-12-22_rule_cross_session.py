"""Exploratory robustness check of the training-free activity rule: thresholds (99th percentile of 50 s nobody-home
windows) taken from ANOTHER session's nobody-home recordings, applied to tonight's 75 windows."""
import importlib.util, sys
from collections import Counter
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("nt", ROOT / "phase1/analysis/2026-12-22_night_tracker_rule.py"); nt = importlib.util.module_from_spec(spec); spec.loader.exec_module(nt)
tdir = Path(sys.argv[1])
ds = {s: nt.load(tdir / f"rawtrace_{s}.npz") for s in ("2026-12-21_223210", "2026-12-20_020702", "2026-12-20_222340")}
def thresholds(d, L=50):
    ws = []
    for g in d["meta"]["segments"]:
        if not g.get("deleted") and (g["kind"] == "baseline" or (g["kind"] == "test" and g.get("truth") == "Empty")):
            ws += [(a, a + L) for a in np.arange(g["t_start"], g["t_stop"] - L + 1e-9, 5.0)]
    return (np.nanpercentile([np.nanmax(nt.fast_med(d, a, b)) for a, b in ws], 99),
            np.nanpercentile([np.nanmax(nt.slow_lag1(d, a, b)) for a, b in ws], 99), len(ws))
tonight = ds["2026-12-21_223210"]
truth, kind, sid, segs, rep = nt.truth_of(tonight, ROOT / "phase1/data/2026-12-21_223210_session.json")
wins = []
for g in segs:
    if g["kind"] == "teach" and g["id"] in rep: continue
    lab = "empty" if g["kind"] in ("baseline", "test") else g["act"]
    parts = [(g["t_start"] + i * 50, g["t_start"] + (i + 1) * 50) for i in range(6)] if g["kind"] in ("baseline", "test") else [(g["t_start"] + 10, g["t_start"] + 60)]
    for a, b in parts:
        wins.append((lab, np.nanmax(nt.fast_med(tonight, a, b)), np.nanmax(nt.slow_lag1(tonight, a, b))))
for src in ("2026-12-21_223210", "2026-12-20_020702", "2026-12-20_222340"):
    tf, ts, n = thresholds(ds[src])
    conf = {t: Counter() for t in ("walking", "standing", "sitting", "lying", "empty")}
    for lab, f, s in wins:
        conf[lab]["walking" if f > tf else ("standing" if s > ts else "resting or empty")] += 1
    print(f"thresholds from {src} ({n} nobody-home windows): fast {tf:.3f}, slow {ts:.3f}")
    for t, c in conf.items():
        print(f"   {t:8s} walking {c['walking']:2d}  standing {c['standing']:2d}  resting/empty {c['resting or empty']:2d}")

# thresholds from tonight's baseline alone (the page records one at the start of every session)
d = tonight; base = next(g for g in d["meta"]["segments"] if g["kind"] == "baseline")
ws = [(a, a + 50) for a in np.arange(base["t_start"], base["t_stop"] - 50 + 1e-9, 5.0)]
tf = np.nanpercentile([np.nanmax(nt.fast_med(d, a, b)) for a, b in ws], 99); ts = np.nanpercentile([np.nanmax(nt.slow_lag1(d, a, b)) for a, b in ws], 99)
conf = {t: Counter() for t in ("walking", "standing", "sitting", "lying", "empty")}
for lab, f, s in wins:
    conf[lab]["walking" if f > tf else ("standing" if s > ts else "resting or empty")] += 1
print(f"thresholds from tonight's baseline only ({len(ws)} windows): fast {tf:.3f}, slow {ts:.3f}")
for t, c in conf.items():
    print(f"   {t:8s} walking {c['walking']:2d}  standing {c['standing']:2d}  resting/empty {c['resting or empty']:2d}")
