"""S10a (exploratory, per field): the whole night of 2026-12-21 as one picture. Above: the truth, each recorded step as a
bar in its place's lane, coloured by activity (and the gaps between steps, when the person walked to and from the Mac).
Below: the registered cold-start rule run on 50 s windows every 25 s through the whole night, with no baseline: present
if any link's fast or slow statistic is above 5 robust spreads of the window's own shuffles (J1b-z), walking if the best
fast statistic is above 0.05, room = the strongest board (fast for walking, slow for still).

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_s10_timeline.py AMPCACHE_DIR [RESULTS_JSON]
"""
import importlib.util, json, os, sys
from collections import Counter
from datetime import datetime
from multiprocessing import Pool
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import svgplot
assert os.environ.get("CSI_PERFIELD") == "1"
spec = importlib.util.spec_from_file_location("j1", ROOT / "phase1/analysis/2026-12-22_j1_cold_start.py"); j1 = importlib.util.module_from_spec(spec); sys.modules["j1"] = j1; spec.loader.exec_module(j1)
import corrections
STAMP = "2026-12-21_223210"; CACHE = Path(sys.argv[1]); OWN_ROOM = {0: "Room C", 1: "Room B", 2: "Room A"}
side_p = ROOT / f"phase1/data/{STAMP}_session.json"; side = json.loads(side_p.read_text())
corr = corrections.load(side_p); rep = corrections.replaced(corr); relab = {r["segment"]: r["corrected"] for r in corr.get("relabel", []) if r.get("field") == "activity"}
segs = sorted([g for g in side["segments"] if not g.get("deleted") and g.get("t_start")], key=lambda g: g["t_start"])
day0 = datetime.fromtimestamp(segs[0]["t_start"]).replace(hour=22, minute=0, second=0, microsecond=0).timestamp()
H = lambda ts: (ts - day0) / 3600.0
t0, t1 = segs[0]["t_start"], segs[-1]["t_stop"]
starts = np.arange(t0, t1 - 50, 25.0)
if __name__ == "__main__":
    keep = Path(sys.argv[2]) if len(sys.argv) > 2 else None          # optional: a file to keep the window results in
    if keep is not None and keep.exists():
        res = json.loads(keep.read_text())
    else:
        with Pool(8) as pool:
            res = pool.map(j1.one_window, [(CACHE, STAMP, a, a + 50, 1000 + i) for i, a in enumerate(starts)])
        if keep is not None: keep.write_text(json.dumps(res))
    out = []
    for a, L in zip(starts, res):
        zf = [(x["f"] - x["fm"]) / max(x["fs"], 1e-9) if np.isfinite(x["f"]) else -np.inf for x in L]
        zs = [(x["s"] - x["sm"]) / max(x["ss"], 1e-9) if np.isfinite(x["s"]) else -np.inf for x in L]
        present = max(zf) > 5 or max(zs) > 5; fast = max([x["f"] for x in L if np.isfinite(x["f"])], default=np.nan)
        if not present: out.append((a, "nothing", None)); continue
        if fast > 0.05: out.append((a, "walking", OWN_ROOM[int(np.nanargmax([x["f"] for x in L]))]))
        else: out.append((a, "still", OWN_ROOM[int(np.nanargmax([x["s"] for x in L]))]))
    # truth of each window: the step it lies in (fully), else "between steps"
    def truth(a, b):
        for g in segs:
            if g["t_start"] <= a and b <= g["t_stop"]:
                if g["kind"] in ("baseline", "test"): return ("nobody home", None, g)
                act = relab.get(g["id"], g.get("activity")); return (("replaced " if g["id"] in rep else "") + act, g.get("place"), g)
            if g["t_start"] < b and a < g["t_stop"]: return ("partly a step", None, g)
        return ("between steps", None, None)
    tab = Counter()
    for a, call, room in out:
        tr, place, g = truth(a, a + 50)
        if tr in ("partly a step",): continue
        if tr == "nobody home": tab[(tr, "right" if call == "nothing" else "false alarm")] += 1
        elif tr == "between steps": tab[(tr, call)] += 1
        elif tr.startswith("replaced"): tab[("replaced", call)] += 1
        else:
            act = "walking" if tr == "walking" else "still"
            if call == "nothing": tab[(tr, "missed")] += 1
            elif call != act: tab[(tr, "activity wrong")] += 1
            elif place in ("Room A", "Room B", "Room C") and room != place: tab[(tr, "room wrong")] += 1
            else: tab[(tr, "all right")] += 1
    print(f"{len(out)} windows of 50 s every 25 s, {datetime.fromtimestamp(t0):%H:%M} to {datetime.fromtimestamp(t1):%H:%M}")
    for k in sorted({k[0] for k in tab}):
        print(f"  {k:14s}: " + ", ".join(f"{o} {n}" for (kk, o), n in sorted(tab.items()) if kk == k))
    # ---- figure
    LANE_T = {"Room A": 10.5, "Room B": 9.5, "Room C": 8.5, "Hallway": 7.5, "Entrance": 7.5, None: 6.5}
    LANE_R = {"Room A": 4.5, "Room B": 3.5, "Room C": 2.5, None: 1.5}
    COL = {"walking": "#E69F00", "standing": "#0072B2", "sitting": "#009E73", "lying": "#CC79A7", "nobody home": "#999999", "still": "#56B4E9", "nothing": "#DDDDDD", "replaced": "#F0E442"}
    fig = svgplot.Fig(w=1100, h=520, title="21 December, the whole night: what happened (top) and what the cold-start rule said (bottom), no baseline",
                      xlabel="hours after 22:00 on 21 December (1 = 23:00, 2 = midnight, 3 = 01:00, 4 = 02:00)", ylabel="", xlim=(H(t0) - 0.05, H(t1) + 0.05), ylim=(0.6, 11.6))
    fig.yticks = False; fig.m["l"] = 95
    used = set()
    for g in segs:
        if g["kind"] in ("baseline", "test"): key, lane = "nobody home", None
        else:
            act = relab.get(g["id"], g.get("activity")); key = "replaced" if g["id"] in rep else act; lane = g.get("place")
        y = LANE_T.get(lane, 6.5)
        fig.band(H(g["t_start"]), H(g["t_stop"]), y - 0.4, y + 0.4, COL.get(key, "#333333"), label=None if key in used else ("truth: " + key)); used.add(key)
    for a, call, room in out:
        y = LANE_R[room] if call != "nothing" else LANE_R[None]; key = call
        fig.band(H(a + 12.5), H(a + 37.5), y - 0.4, y + 0.4, COL[key], label=None if ("r" + key) in used else ("rule: " + key)); used.add("r" + key)
    for name, y in (("Room A", 10.5), ("Room B", 9.5), ("Room C", 8.5), ("Hallway, Entrance", 7.5), ("nobody home", 6.5)):
        fig.text(H(t0) - 0.03, y - 0.15, name, size=10, anchor="end")
    for name, y in (("Room A", 4.5), ("Room B", 3.5), ("Room C", 2.5), ("nothing seen", 1.5)):
        fig.text(H(t0) - 0.03, y - 0.15, name, size=10, anchor="end")
    fig.text(H(t0), 11.2, "TRUTH (steps; gaps = walking to and from the Mac)", size=11)
    fig.text(H(t0), 5.2, "COLD-START RULE (J1b-z; walking if fast > 0.05; room = strongest board)", size=11)
    p = ROOT / "docs/results/img/2026-12-21_night_timeline.svg"; fig.save(p); print(svgplot.to_png(p))
