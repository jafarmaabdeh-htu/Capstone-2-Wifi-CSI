"""F (exploratory with a frozen held-out half): which door did the person pass? Read-only.

Per 0.5 s tick and link (raw-stream trace): the fast lag-1 (2 s) and its unsaturated form m = lag1 / (1 - lag1) (lag-1 clipped
to [-0.99, 0.99]; ticks on a link losing 10 %+ of packets left out). Motion: a clean link above its nobody-home 99th
percentile. Entry event of a step: motion ticks from 25 s before its start to the start; exit: from its end to 20 s after.
Rule family: score per link = mean m over the LAST S seconds of motion ticks (entries; the FIRST S seconds for exits), or
the peak m in the window; the door = the room at the top link if its score beats the second by a ratio r, else "no door"
(Hallway, Entrance, outside). Truth: the step's room; Hallway steps, Entrance marks and nobody-home steps are "no door".
Development part: steps that started before 01:00; held-out part: from 01:00 on (run once, with the rule frozen).

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_door_events.py TRACE_DIR dev            # all variants, development part
    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_door_events.py TRACE_DIR heldout MODE S R  # the frozen rule, once
"""
import importlib.util
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("nt", ROOT / "phase1/analysis/2026-12-22_night_tracker_rule.py")
nt = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(nt)
LINK_ROOM = {0: "Room C", 1: "Room B", 2: "Room A"}
ROOMS = ("Room A", "Room B", "Room C")


def prepare(d):
    phi = np.clip(d["fast"], -0.99, 0.99); m = phi / (1 - phi)
    m[d["loss"] >= 0.10] = np.nan
    d["m"] = m
    return d


def event(d, a, b, mode, S, r, first):
    sel = np.where((d["t"] >= a) & (d["t"] <= b) & d["motion"])[0]
    if not len(sel):
        return "no door", None
    k = int(round(2 * S))
    pick = sel[:k] if first else sel[-k:]
    sc = np.nanmax(d["m"][sel], 0) if mode == "peak" else np.nanmean(d["m"][pick], 0)
    if not np.isfinite(sc).any():
        return "no door", None
    sc = np.nan_to_num(sc, nan=-1e9)
    o = np.argsort(sc)[::-1]; top, sec = sc[o[0]], max(sc[o[1]], 1e-3)
    return (LINK_ROOM[int(o[0])] if top > 0 and top / sec >= r else "no door"), sc


def truth_door(g):
    if g["kind"] in ("baseline", "test"):
        return "no door"
    return g["place"] if g.get("place") in ROOMS else "no door"


def evaluate(d, segs, mode, S, r, verbose=False):
    rows = []
    for g in segs:
        tr = truth_door(g)
        e, _ = event(d, g["t_start"] - 25, g["t_start"], mode, S, r, first=False)
        x, _ = event(d, g["t_stop"], g["t_stop"] + 20, mode, S, r, first=True)
        rows.append((g, tr, e, x))
    ent = sum(e == tr for _, tr, e, _ in rows); ex = sum(x == tr for _, tr, _, x in rows)
    both = sum(e == tr and x == tr for _, tr, e, x in rows)
    rr = [(tr, e, x) for _, tr, e, x in rows if tr in ROOMS]
    return rows, ent, ex, both, len(rows), sum(e == t for t, e, _ in rr), sum(x == t for t, _, x in rr), len(rr)


def confusion(rows, which):
    labs = ROOMS + ("no door",)
    print(f"    {which}: truth (rows) vs answer (columns)")
    print("      " + " " * 9 + "".join(f"{l:>9s}" for l in labs))
    for t in labs:
        c = Counter((e if which == "entries" else x) for _, tr, e, x in rows if tr == t)
        if sum(c.values()):
            print(f"      {t:9s}" + "".join(f"{c.get(l, 0):9d}" for l in labs))


def at_the_mac(d, r):
    """The 8 s before each Start press (person at the Mac): share of moving ticks with no dominant link (top / second < r)."""
    n = dom = 0
    for p in d["meta"]["press"].values():
        sel = np.where((d["t"] >= p - 8) & (d["t"] <= p - 1) & d["motion"])[0]
        for i in sel:
            sc = np.nan_to_num(d["m"][i], nan=-1e9); o = np.argsort(sc)[::-1]
            n += 1; dom += sc[o[0]] > 0 and sc[o[0]] / max(sc[o[1]], 1e-3) >= r
    return n, n - dom


def main():
    tdir, phase = Path(sys.argv[1]), sys.argv[2]
    d = prepare(nt.load(tdir / "rawtrace_2026-12-21_223210.npz"))
    cut = datetime(2026, 12, 22, 1, 0).timestamp()
    segs = sorted([g for g in d["meta"]["segments"] if not g.get("deleted")], key=lambda g: g["t_start"])
    dev = [g for g in segs if g["t_start"] < cut]; held = [g for g in segs if g["t_start"] >= cut]
    if phase == "dev":
        print(f"development part: {len(dev)} steps ({Counter(truth_door(g) for g in dev)})")
        variants = [("last", S, r) for S in (2, 3, 5) for r in (1.5, 2.0, 3.0)] + [("peak", 0, r) for r in (1.5, 2.0, 3.0)]
        best = None
        for mode, S, r in variants:
            rows, ent, ex, both, n, er, xr, nr = evaluate(d, dev, mode, S, r)
            print(f"  {mode:4s} S={S} r={r}: entries {ent}/{n}, exits {ex}/{n}, both {both}/{n}; room steps: entries {er}/{nr}, exits {xr}/{nr}")
            key = (ent + ex, er + xr)
            if best is None or key > best[0]:
                best = (key, mode, S, r)
        print(f"  {len(variants)} variants tried; best on the development part: {best[1]} S={best[2]} r={best[3]}")
        rows, *_ = evaluate(d, dev, best[1], best[2], best[3])
        confusion(rows, "entries"); confusion(rows, "exits")
        n, ent_like = at_the_mac(d, best[3])
        print(f"  at the Mac (8 s before each press): {ent_like}/{n} moving ticks with no dominant link (all links together)")
    elif phase == "other":                     # second held-out set: the 2026-12-20 sessions, each with its own thresholds
        mode, S, r = sys.argv[3], float(sys.argv[4]), float(sys.argv[5])
        tot = Counter()
        for name in ("2026-12-20_013941", "2026-12-20_020702", "2026-12-20_222340"):
            od = prepare(nt.load(tdir / f"rawtrace_{name}.npz"))
            osegs = []
            for g in sorted([g for g in od["meta"]["segments"] if not g.get("deleted")], key=lambda g: g["t_start"]):
                if g["kind"] == "test" and g.get("truth") in ROOMS + ("Hallway",):
                    g = dict(g, place=g.get("truth"), kind="teach")      # a room blind test: the person walked there
                if g["kind"] == "teach" and g.get("place") is None:
                    continue
                osegs.append(g)
            rows, ent, ex, both, n, er, xr, nr = evaluate(od, osegs, mode, S, r)
            print(f"{name}: {n} steps; entries {ent}/{n}, exits {ex}/{n}; room steps: entries {er}/{nr}, exits {xr}/{nr}")
            for room in ROOMS:
                rr = [(tr, e, x) for _, tr, e, x in rows if tr == room]
                if rr:
                    print(f"    {room}: entries {sum(e == room for _, e, _ in rr)}/{len(rr)}, exits {sum(x == room for _, _, x in rr)}/{len(rr)}")
            tot.update({"ent": er, "ex": xr, "n": nr})
            confusion(rows, "entries")
        print(f"2026-12-20 sessions together, room steps: entries {tot['ent']}/{tot['n']}, exits {tot['ex']}/{tot['n']}")
    else:
        mode, S, r = sys.argv[3], float(sys.argv[4]), float(sys.argv[5])
        rows, ent, ex, both, n, er, xr, nr = evaluate(d, held, mode, S, r)
        print(f"HELD-OUT part (from 01:00), frozen rule {mode} S={S} r={r}: {len(held)} steps")
        print(f"  entries {ent}/{n}, exits {ex}/{n}, both {both}/{n}; room steps: entries {er}/{nr}, exits {xr}/{nr} (chance 1 in 3)")
        for room in ROOMS:
            rr = [(tr, e, x) for _, tr, e, x in rows if tr == room]
            print(f"    {room}: entries {sum(e == room for _, e, _ in rr)}/{len(rr)}, exits {sum(x == room for _, _, x in rr)}/{len(rr)}")
        confusion(rows, "entries"); confusion(rows, "exits")


if __name__ == "__main__":
    main()
