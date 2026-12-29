"""S16b (exploratory; decides nothing): could the structure in the 2026-12-20 01:39 baseline be a
person near pink and the Mac rather than upstairs? 1. the per-link pattern of the smooth projection against references
(21 December's Entrance marks E1 and E2, between-step windows at the Mac called still, the sitters in Rooms A, B and C,
22:23's first 50 s of Empty tests #9 and #16); 2. each link's RSSI level across the early morning of 20 December; 3. the
first and last 30 s of the 01:39 and 02:07 baselines (fast statistic and level per link).

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_s16b_near_pink.py PF_TRACE_DIR AMPCACHE_DIR S10_WINDOWS_JSON
"""
import importlib.util, json, os, sys
from datetime import datetime
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import ampcache, corrections
spec = importlib.util.spec_from_file_location("mm", ROOT / "phase1/analysis/2026-12-22_m_noise_anatomy.py"); mm = importlib.util.module_from_spec(spec); spec.loader.exec_module(mm)
nt = mm.nt; assert os.environ.get("CSI_PERFIELD") == "1"
T, CACHE = Path(sys.argv[1]), Path(sys.argv[2]); B3 = mm.cosine_basis(3); C = {}
def cache(st): C.setdefault(st, ampcache.load(CACHE, st)); return C[st]
def proj3(st, a, b):
    out = []
    for k in (1, 2, 3):
        t, _, _, amp = ampcache.window(cache(st), k, a, b); out.append(mm.lag1_mean(mm.highpass(mm.blocks(t, amp, a, b) @ B3)) if len(t) > 300 else np.nan)
    return np.array(out)
def rssi3(st, a, b):
    out = []
    for k in (1, 2, 3):
        t, _, r, _ = ampcache.window(cache(st), k, a, b); out.append(float(np.median(r)) if len(r) else np.nan)
    return np.array(out)
def segs_of(st):
    s = json.loads((ROOT / f"phase1/data/{st}_session.json").read_text()); return sorted([g for g in s["segments"] if not g.get("deleted") and g.get("t_start")], key=lambda g: g["t_start"])
fmt = lambda v: " / ".join(f"{x:+.3f}" for x in v)
def pattern(v):
    v = np.asarray(v, float); pos = np.clip(v, 0, None); top = ("orange", "white", "yellow")[int(np.nanargmax(v))]
    return f"{fmt(v)}  (highest {top}; shares of the positive part " + "/".join(f"{x:.2f}" for x in (pos / pos.sum() if pos.sum() > 0 else pos)) + ")"

print("1. LINK PATTERN of the smooth projection (orange / white / yellow)")
e = next(g for g in segs_of("2026-12-20_013941") if g["id"] == 1)
print(f"  20 Dec 01:39 baseline, 01:41:41-01:46:11: {pattern(proj3('2026-12-20_013941', e['t_start'] + 30, e['t_stop']))}")
s22 = {g["id"]: g for g in segs_of("2026-12-20_222340")}
for i in (9, 16): print(f"  20 Dec 22:23 Empty test #{i}, 10-50 s: {pattern(proj3('2026-12-20_222340', s22[i]['t_start'] + 10, s22[i]['t_start'] + 50))}")
st21 = "2026-12-21_223210"; g21 = segs_of(st21); corr = corrections.load(ROOT / f"phase1/data/{st21}_session.json"); rep = corrections.replaced(corr)
for g in [g for g in g21 if g.get("mark") in ("E1", "E2")]:
    print(f"  21 Dec {g['mark']} #{g['id']} (standing, {list(g['mark_dist'].values())[0] if g.get('mark_dist') else '?'} m from pink), 10-60 s: {pattern(proj3(st21, g['t_start'] + 10, g['t_start'] + 60))}")
for g in [g for g in g21 if g["kind"] == "teach" and g["id"] not in rep and g.get("activity") == "sitting" and not g.get("mark")]:
    print(f"  21 Dec sitting #{g['id']} {g['place']}, 30-100 s: {pattern(proj3(st21, g['t_start'] + 30, g['t_start'] + 100))}")
# between-step windows of 21 Dec called still by the cold-start rule
res = json.loads(Path(sys.argv[3]).read_text()); t0, t1 = g21[0]["t_start"], g21[-1]["t_stop"]; starts = np.arange(t0, t1 - 50, 25.0)
still = []
for a, L in zip(starts, res):
    if any(g["t_start"] < a + 50 and a < g["t_stop"] for g in g21): continue
    zf = [(x["f"] - x["fm"]) / max(x["fs"], 1e-9) if x["f"] == x["f"] else -9 for x in L]; zs = [(x["s"] - x["sm"]) / max(x["ss"], 1e-9) if x["s"] == x["s"] else -9 for x in L]
    if (max(zf) > 5 or max(zs) > 5) and max(x["f"] for x in L if x["f"] == x["f"]) <= 0.05: still.append(a)
P = np.array([proj3(st21, a, a + 50) for a in still])
print(f"  21 Dec between steps, windows called still ({len(still)}; at the Mac or in the Entrance), median: {pattern(np.nanmedian(P, 0)) if len(P) else '-'}; highest link per window: "
      + ", ".join(f"{n} {np.sum(np.nanargmax(P, 1) == k)}" for k, n in enumerate(('orange', 'white', 'yellow'))) if len(P) else "")
print("  (the boards' spots on 20 December early morning are not recorded; yellow sat at -43 to -60 dBm that night against -50 on 21 December, so the 20 Dec patterns compare only roughly)")

print("\n2. LEVEL: median RSSI per link (orange / white / yellow), early morning of 20 December")
for st in ("2026-12-20_013941", "2026-12-20_020702"):
    for g in segs_of(st):
        print(f"  {st[11:16]} #{g['id']} {g['kind']} {g.get('place') or ''} {datetime.fromtimestamp(g['t_start']).strftime('%H:%M')}-{datetime.fromtimestamp(g['t_stop']).strftime('%H:%M')}: " + " / ".join(f"{x:.0f}" for x in rssi3(st, g['t_start'], g['t_stop'])) + " dBm" + (f" (note: {g.get('note')})" if g.get('note') else ""))
for st, sid in (("2026-12-20_013941", 1), ("2026-12-20_020702", 2)):
    g = next(x for x in segs_of(st) if x["id"] == sid)
    mins = [(a, rssi3(st, a, a + 60)) for a in np.arange(g["t_start"] - 120, g["t_stop"] + 120, 60.0)]
    print(f"  {st[11:16]} baseline #{sid}, per minute from 2 min before to 2 min after: " + "; ".join(f"{datetime.fromtimestamp(a).strftime('%H:%M')} " + "/".join(f"{x:.0f}" for x in v) for a, v in mins))

print("\n3. EDGES: first and last 30 s against the middle of each baseline (fast statistic median, and RSSI), orange / white / yellow")
for st, sid in (("2026-12-20_013941", 1), ("2026-12-20_020702", 2)):
    d = nt.load(T / f"rawtrace_{st}.npz"); g = next(x for x in segs_of(st) if x["id"] == sid)
    for name, a, b in (("first 30 s", g["t_start"], g["t_start"] + 30), ("middle", g["t_start"] + 60, g["t_stop"] - 60), ("last 30 s", g["t_stop"] - 30, g["t_stop"]), ("30 s after the end", g["t_stop"], g["t_stop"] + 30)):
        f = nt.fast_med(d, a, b); r = rssi3(st, a, b); pj = proj3(st, a, b) if b - a >= 30 else np.full(3, np.nan)
        print(f"  {st[11:16]} #{sid} {name:18s}: fast {fmt(f)}; RSSI " + "/".join(f"{x:.0f}" for x in r) + f"; projection {fmt(pj)}")
