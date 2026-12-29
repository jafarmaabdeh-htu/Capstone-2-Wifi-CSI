"""S10a table (exploratory, per field): every recorded step of 2026-12-21 in time order, with what the registered
cold-start rule says for it. Teach steps: the 50 s window from 10 s after the start; nobody-home recordings: their six
50 s windows (count of windows called present). Rule: present if any link's fast or slow statistic is above 5 robust
spreads of the window's own shuffles (J1b-z); walking if the best fast statistic is above 0.05; room = the strongest
board (fast for walking, slow for still). Also the best-of-3 fast and slow values.

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_s10_step_table.py AMPCACHE_DIR
"""
import importlib.util, json, os, sys
from datetime import datetime
from multiprocessing import Pool
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
assert os.environ.get("CSI_PERFIELD") == "1"
spec = importlib.util.spec_from_file_location("j1", ROOT / "phase1/analysis/2026-12-22_j1_cold_start.py"); j1 = importlib.util.module_from_spec(spec); sys.modules["j1"] = j1; spec.loader.exec_module(j1)
import corrections
STAMP = "2026-12-21_223210"; CACHE = Path(sys.argv[1]); OWN_ROOM = {0: "Room C", 1: "Room B", 2: "Room A"}
side_p = ROOT / f"phase1/data/{STAMP}_session.json"; side = json.loads(side_p.read_text())
corr = corrections.load(side_p); rep = corrections.replaced(corr); relab = {r["segment"]: r["corrected"] for r in corr.get("relabel", []) if r.get("field") == "activity"}
segs = sorted([g for g in side["segments"] if not g.get("deleted") and g.get("t_start")], key=lambda g: g["t_start"])


def jobs():
    out = []
    for g in segs:
        if g["kind"] in ("baseline", "test"):
            n = int((g["t_stop"] - g["t_start"]) // 50); out += [(g["id"], i, g["t_start"] + 50 * i, g["t_start"] + 50 * (i + 1)) for i in range(n)]
        else:
            out.append((g["id"], 0, g["t_start"] + 10, min(g["t_start"] + 60, g["t_stop"])))
    return out


def call(L):
    zf = [(x["f"] - x["fm"]) / max(x["fs"], 1e-9) if np.isfinite(x["f"]) else -np.inf for x in L]
    zs = [(x["s"] - x["sm"]) / max(x["ss"], 1e-9) if np.isfinite(x["s"]) else -np.inf for x in L]
    f = [x["f"] if np.isfinite(x["f"]) else -np.inf for x in L]; s = [x["s"] if np.isfinite(x["s"]) else -np.inf for x in L]
    if not (max(zf) > 5 or max(zs) > 5): return "not present", None, max(f), max(s)
    if max(f) > 0.05: return "walking", OWN_ROOM[int(np.argmax(f))], max(f), max(s)
    return "still", OWN_ROOM[int(np.argmax(s))], max(f), max(s)


if __name__ == "__main__":
    J = jobs()
    with Pool(8) as pool:
        res = pool.map(j1.one_window, [(CACHE, STAMP, a, b, 500 + i) for i, (_, _, a, b) in enumerate(J)])
    by = {}
    for (sid, i, a, b), L in zip(J, res): by.setdefault(sid, []).append(call(L))
    print("start | s | truth | rule (10-60 s window; nobody home: windows called present of six) | best fast | best slow")
    for g in segs:
        hm = datetime.fromtimestamp(g["t_start"]).strftime("%H:%M"); dur = g["t_stop"] - g["t_start"]
        if g["kind"] in ("baseline", "test"):
            calls = by[g["id"]]; npres = sum(c[0] != "not present" for c in calls)
            print(f"{hm} | {dur:.0f} | #{g['id']} nobody home ({g['kind']}) | {npres} of {len(calls)} windows present | max {max(c[2] for c in calls):+.3f} | max {max(c[3] for c in calls):+.3f}")
            continue
        act = relab.get(g["id"], g.get("activity")); where = g.get("place") + (f" mark {g['mark']}" if g.get("mark") else "")
        tag = f" (replaced by #{rep[g['id']]})" if g["id"] in rep else ""
        c = by[g["id"]][0]; rule = c[0] if c[1] is None else f"{c[0]}, {c[1]}"
        print(f"{hm} | {dur:.0f} | #{g['id']} {act}, {where}{tag} | {rule} | {c[2]:+.3f} | {c[3]:+.3f}")
