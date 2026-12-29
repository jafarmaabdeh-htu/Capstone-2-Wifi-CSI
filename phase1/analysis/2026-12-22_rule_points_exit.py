"""(1) The 75 windows behind the training-free activity rule: label, room, fast and slow (best link), as compared
with the 50 s thresholds. (2) Exit-rule lookup (exploratory): with the per-session z-scored room model (trained on the
2026-12-20 sessions), the place recognised in the last 10 s of movement before each nobody-home period and each still
step of tonight."""
import importlib.util, sys
from collections import Counter
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("nt", ROOT / "phase1/analysis/2026-12-22_night_tracker_rule.py"); nt = importlib.util.module_from_spec(spec); spec.loader.exec_module(nt)
tdir = Path(sys.argv[1])
ds = {s: nt.load(tdir / f"rawtrace_{s}.npz") for s in ("2026-12-21_223210", "2026-12-20_020702", "2026-12-20_222340")}
tonight = ds["2026-12-21_223210"]
truth, kind, sid, segs, rep = nt.truth_of(tonight, ROOT / "phase1/data/2026-12-21_223210_session.json")
print("label,room,fast,slow")
for g in segs:
    if g["kind"] == "teach" and g["id"] in rep:
        continue
    lab = "empty" if g["kind"] in ("baseline", "test") else g["act"]
    parts = [(g["t_start"] + i * 50, g["t_start"] + (i + 1) * 50) for i in range(6)] if g["kind"] in ("baseline", "test") else [(g["t_start"] + 10, g["t_start"] + 60)]
    for a, b in parts:
        f, s = nt.fast_med(tonight, a, b), nt.slow_lag1(tonight, a, b)
        print(f"{lab},{g.get('place') if g['kind'] == 'teach' else 'none'},{np.nanmax(f):.3f},{np.nanmax(s):.3f}")
for d in ds.values():
    m = d["ok"]; mu, sd = d["X"][m].mean(0), d["X"][m].std(0) + 1e-9; d["X"] = (d["X"] - mu) / sd
m5, _ = nt.fit([ds["2026-12-20_020702"], ds["2026-12-20_222340"]], nt.ROOMS + ("Hallway", "Entrance"))
cls = np.array(m5.classes, dtype=object); pred = np.full(len(tonight["t"]), None, dtype=object)
pred[tonight["ok"]] = cls[m5.proba(tonight["X"][tonight["ok"]])[0].argmax(1)]
t = tonight["t"]
def last_place(t0):
    mv = np.where(tonight["motion"] & (t < t0))[0]
    if not len(mv): return None, None
    end = t[mv[-1]]; sel = (t >= end - 10) & (t <= end) & np.array([p is not None for p in pred])
    c = Counter(pred[sel]); return (c.most_common(1)[0][0] if c else None), round(t0 - end, 1)
print("\nexit-rule lookup: place recognised in the last 10 s of movement before ...")
for g in segs:
    if g["kind"] in ("baseline", "test"):
        p, gap = last_place(g["t_start"]); print(f"  nobody home #{g['id']} ({g.get('start_wall')}): {p} (movement ended {gap} s before)")
still = [g for g in segs if g["kind"] == "teach" and g["id"] not in rep and g["act"] in ("standing", "sitting", "lying") and g["place"] in nt.ROOMS]
right = 0; rows = []
for g in still:
    p, gap = last_place(g["t_start"] + 5)
    right += p == g["place"]; rows.append(f"#{g['id']} {g['place'][-1]}->{(p or '-').replace('Room ', '')}")
print(f"  still steps in rooms: right room {right}/{len(still)}; " + "; ".join(rows))
print(f"  of the wrong ones: " + str(Counter(r.split('->')[1] for r in rows if r.split('->')[0][-1] != r.split('->')[1][-1:])))
