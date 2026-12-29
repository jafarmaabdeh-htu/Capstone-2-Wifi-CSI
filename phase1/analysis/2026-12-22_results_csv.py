"""One row per segment of the 2026-12-21 session for docs/results/2026-12-21_posture_distance.csv: labels (as recorded
and corrected), the page's motion share and packet loss, and per link the fast and slow lag-1 over 50 s from 10 s after
the start (raw-stream trace), with the training-free rule's answer."""
import csv, importlib.util, json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("nt", ROOT / "phase1/analysis/2026-12-22_night_tracker_rule.py"); nt = importlib.util.module_from_spec(spec); spec.loader.exec_module(nt)
sys.path.insert(0, str(Path(__file__).parent)); import corrections
sp = ROOT / "phase1/data/2026-12-21_223210_session.json"; side = json.loads(sp.read_text())
corr = corrections.load(sp); rep = corrections.replaced(corr); relab = {r["segment"]: r["corrected"] for r in corr["relabel"]}
d = nt.load(Path(sys.argv[1]) / "rawtrace_2026-12-21_223210.npz")
F50, S50 = 0.016, 0.084
rows = []
for g in side["segments"]:
    if not g.get("duration") or g["deleted"]:
        continue
    a, b = g["t_start"] + 10, g["t_start"] + 60
    f, s = nt.fast_med(d, a, b), nt.slow_lag1(d, a, b)
    rule = "walking" if np.nanmax(f) > F50 else ("standing" if np.nanmax(s) > S50 else "resting or empty")
    loss = {k: v.get("loss") for k, v in (g.get("links") or {}).items()}
    rows.append({"segment": g["id"], "start": g.get("start_wall"), "kind": g["kind"], "place": g.get("place") or "", "activity_recorded": g.get("activity") or "",
                 "activity": relab.get(g["id"], g.get("activity") or ""), "mark": g.get("mark") or "", "distance_m": min((g.get("mark_dist") or {}).values()) if g.get("mark_dist") else "",
                 "replaced_by": rep.get(g["id"], ""), "test_truth": g.get("truth") or "", "test_answer": g.get("predicted") or "", "duration_s": g.get("duration"),
                 "page_motion_share": g.get("moving_share", ""), "loss_tx1": loss.get("1", ""), "loss_tx2": loss.get("2", ""), "loss_tx3": loss.get("3", ""),
                 "fast_tx1": round(float(f[0]), 3), "fast_tx2": round(float(f[1]), 3), "fast_tx3": round(float(f[2]), 3),
                 "slow_tx1": round(float(s[0]), 3), "slow_tx2": round(float(s[1]), 3), "slow_tx3": round(float(s[2]), 3), "rule_answer": rule})
out = ROOT / "docs/results/2026-12-21_posture_distance.csv"
with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(f"{len(rows)} rows -> {out.relative_to(ROOT)}")
