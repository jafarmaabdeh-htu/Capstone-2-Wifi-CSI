"""Exploratory: a tracker built on the frozen door-event rule (amendment 5), scored with amendment 3's five numbers.
No step times are used: motion episodes (motion ticks with gaps under 2 s) are found in the stream. While moving, the place
is the door that the last 5 s of the episode's motion point to (frozen rule, r = 1.5); when the motion stops, the place is
the door at the episode's end and is held through the stillness; "no door" means no room is claimed ("Entrance")."""
import importlib.util, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
def mod(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
nt = mod("nt", "phase1/analysis/2026-12-22_night_tracker_rule.py"); de = mod("de", "phase1/analysis/2026-12-22_door_events.py")
d = de.prepare(nt.load(Path(sys.argv[1]) / "rawtrace_2026-12-21_223210.npz"))
t, mv = d["t"], d["motion"]
out = np.full(len(t), None, dtype=object); place = "Entrance"; ep = []
for i in range(len(t)):
    if mv[i]:
        if ep and t[i] - t[ep[-1]] > 2.0:
            ep = []
        ep.append(i)
        k = ep[-10:]                                              # last 5 s of motion ticks in this episode
        sc = np.nan_to_num(np.nanmean(d["m"][k], 0), nan=-1e9); o = np.argsort(sc)[::-1]
        place = de.LINK_ROOM[int(o[0])] if sc[o[0]] > 0 and sc[o[0]] / max(sc[o[1]], 1e-3) >= 1.5 else "Entrance"
    out[i] = place
truth, kind, sid, segs, rep = nt.truth_of(d, ROOT / "phase1/data/2026-12-21_223210_session.json")
r = nt.score("door-event tracker", out, truth, kind, sid, segs, rep)
