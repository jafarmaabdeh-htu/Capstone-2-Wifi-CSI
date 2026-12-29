"""Exploratory follow-up to the floor-plan tracker (after it failed): the room features z-scored per session with
the session's own moving ticks (no labels used; the unsupervised calibration that fixed the cross-session shift in
exploration E), then the same room model, HMM and scoring as `2026-12-22_night_tracker_rule.py`."""
import importlib.util, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("nt", ROOT / "phase1/analysis/2026-12-22_night_tracker_rule.py"); nt = importlib.util.module_from_spec(spec); spec.loader.exec_module(nt)
tdir = Path(sys.argv[1])
ds = {s: nt.load(tdir / f"rawtrace_{s}.npz") for s in ("2026-12-21_223210", "2026-12-20_020702", "2026-12-20_222340")}
for d in ds.values():
    m = d["ok"]; mu, sd = d["X"][m].mean(0), d["X"][m].std(0) + 1e-9
    d["X"] = (d["X"] - mu) / sd
tonight = ds["2026-12-21_223210"]; others = [ds["2026-12-20_020702"], ds["2026-12-20_222340"]]
m5, _ = nt.fit(others, nt.ROOMS + ("Hallway", "Entrance")); m4, _ = nt.fit(others, nt.ROOMS + ("Hallway",))
X, y = [], []
lab = nt.labels_train(tonight); sel = tonight["ok"] & np.isin(lab, list(m5.classes)); pr = np.array(m5.classes)[m5.proba(tonight["X"][sel])[0].argmax(1)]; y = lab[sel]
print(f"5-class room model with per-session z-scores, 2026-12-20 -> tonight: {100 * np.mean(pr == y):.0f} % of moving ticks; recall "
      + ", ".join(f"{c} {100 * np.mean(pr[y == c] == c):.0f}%" for c in m5.classes if (y == c).any()))
truth, kind, sid, segs, rep = nt.truth_of(tonight, ROOT / "phase1/data/2026-12-21_223210_session.json")
for v, out in nt.simple_trackers(tonight, m4).items():
    nt.score(f"{v} (z-scored)", out, truth, kind, sid, segs, rep)
for layout in (True, False):
    nt.score("HMM floor plan (z-scored)" if layout else "HMM uniform (z-scored)", nt.hmm(tonight, m5, layout), truth, kind, sid, segs, rep)
