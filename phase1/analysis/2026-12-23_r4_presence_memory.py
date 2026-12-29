"""R4, SIDE STUDY (exploratory; plan docs/results/2026-12-23_r4_presence_memory_plan.md, committed before running): presence
memory on 21 December. 20 s windows every 10 s over the whole night; moving = best link's fast statistic above 0.05; a
moving window is the hallway side if orange is above 0.30, else the strongest board's room; the state holds the last room
until a hallway-side window. Scored on still steps, nobody-home recordings and walking steps.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-23_r4_presence_memory.py PF_TRACE_DIR
"""
import importlib.util, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("nt", ROOT / "phase1/analysis/2026-12-22_night_tracker_rule.py"); nt = importlib.util.module_from_spec(spec); spec.loader.exec_module(nt)
STAMP = "2026-12-21_223210"; ROOMS = {0: "Room C", 1: "Room B", 2: "Room A"}; WALK, HALL = 0.05, 0.30


def main():
    d = nt.load(Path(sys.argv[1]) / f"rawtrace_{STAMP}.npz"); _, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{STAMP}_session.json")
    t0, t1 = float(d["t"][0]), float(d["t"][-1]); starts = np.arange(t0, t1 - 20.0, 10.0)
    state, S, F = "nobody", [], []
    for a in starts:
        f = nt.fast_med(d, a, a + 20.0)
        if np.isfinite(f).all() and np.nanmax(f) > WALK:
            state = "nobody" if f[0] > HALL else ROOMS[int(np.nanargmax(f))]
        S.append(state); F.append(f)
    S = np.array(S, dtype=object); mid = starts + 10.0
    def windows_in(a, b): return np.where((starts >= a) & (starts + 20.0 <= b))[0]
    print("=" * 100); print("R4, SIDE STUDY: PRESENCE MEMORY ON 21 DECEMBER (hold the last room; exit on the hallway side)"); print("=" * 100)
    held = tot = 0; miss = []
    for g in sorted(segs, key=lambda g: g["t_start"]):
        if g["id"] in rep or g["kind"] != "teach" or g.get("act") not in ("sitting", "lying", "standing") or g.get("place") not in ROOMS.values(): continue
        w = windows_in(g["t_start"] + 10.0, g["t_stop"])
        if not len(w): continue
        share = float(np.mean(S[w] == g["place"])); tot += 1; ok = share >= 0.8; held += ok
        if not ok:
            vals, cnt = np.unique(S[w], return_counts=True); miss.append(f"#{g['id']} {g['place']} {g['act']}{' ' + g['mark'] if g.get('mark') else ''}: {share:.2f} (state mostly {vals[np.argmax(cnt)]})")
    print(f"  still steps held (at least 80 % of windows in the step's room): {held} of {tot}  [Study 1b / amendment 3: 11-16 of 36]")
    for m in miss: print(f"    not held: {m}")
    nob = [g for g in segs if g["id"] not in rep and (g["kind"] == "baseline" or (g["kind"] == "test" and g.get("truth") == "Empty"))]
    w = np.concatenate([windows_in(g["t_start"] + 60.0, g["t_stop"]) for g in nob]) if nob else np.array([], int)
    print(f"  nobody-home recordings: a room claimed in {np.mean(S[w] != 'nobody'):.2f} of {len(w)} windows  [every holding tracker on 22 December: 1.00]")
    for g in sorted(nob, key=lambda g: g["t_start"]):
        ww = windows_in(g["t_start"] + 60.0, g["t_stop"])
        if len(ww): print(f"    #{g['id']} ({g['kind']}): claimed {np.mean(S[ww] != 'nobody'):.2f} of {len(ww)} (state at the start: {S[ww[0]]})")
    wk = [g for g in segs if g["id"] not in rep and g["kind"] == "teach" and g.get("act") == "walking" and g.get("place") in ROOMS.values()]
    ww = [(g, windows_in(g["t_start"] + 10.0, g["t_stop"])) for g in wk]
    print(f"  walking steps (check): state = the step's room in {np.mean(np.concatenate([S[w_] == g['place'] for g, w_ in ww if len(w_)])):.2f} of windows")


if __name__ == "__main__":
    main()
