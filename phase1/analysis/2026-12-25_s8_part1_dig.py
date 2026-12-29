"""S8, the dig on Part 1 of 24 December (exploratory; plan docs/results/2026-12-25_s8_part1_dig_plan.md, 1bf7236, committed
before any of its numbers). Parts: a (the whole output flow, with c), b (distance across nights and rooms), d (natural
movements), e (Empty tests with the lines of 20, 21 and 24 December), f (room naming), g (link stability).

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-25_s8_part1_dig.py a|b|d|e|f|g
"""
import importlib.util, json, math, sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
_t = importlib.util.spec_from_file_location("ts", HERE / "2026-12-23_t_tonight.py"); ts = importlib.util.module_from_spec(_t); sys.modules["ts"] = ts; _t.loader.exec_module(ts)
_w = importlib.util.spec_from_file_location("sw", HERE / "2026-12-24_t_setup_walk.py"); sw = importlib.util.module_from_spec(_w); sys.modules["sw"] = sw; _w.loader.exec_module(sw)
sns = ts.sns
TMAP = ROOT / "phase1/data/2026-12-24_205425_stepmap_T.json"
OLD_LINES = {"2026-12-20_222340": 1, "2026-12-21_223210": 1}      # S8e: the baselines of 20 and 21 December (segment 1)
SEED = 20261225
LS = (10.0, 30.0, 60.0)
OWN = ts.OWN; ROOM_OF = {v: k for k, v in OWN.items()}; MARKS = "123"
CLASS_OF = {"1": "very close", "2": "close", "3": "far"}; MARK_OF_CLASS = {v: k for k, v in CLASS_OF.items()}
NAME = {1: "orange", 2: "white", 3: "yellow"}


# ------------------------------------------------------------------ shared
def session():
    M = json.loads(TMAP.read_text())
    if "_draft" in M: print("STOP: the T map is a draft"); sys.exit(2)
    return M, ROOT / M["session"]


def link_vals(d, A, B):
    if d is None: return dict(fast=np.nan, slow=np.nan, proj=np.nan)
    s, p = ts.slow_proj(d, A, B); return dict(fast=ts.fast_level(d, A, B), slow=s, proj=p)


def best(v, key):
    x = [u[key] for u in v.values() if np.isfinite(u[key])]; return max(x) if x else np.nan


def dm_rows(segs, data, steps):
    rows = []
    for s in ts.ORDER:
        if not (s.startswith("DM") and s[2].isdigit()) or s not in steps: continue
        p = ts.PLAN[s]; i = steps[s]; g = segs[i]; d = data[i].get(OWN[p["place"]])
        rows.append(dict(step=s, room=p["place"], mark=p["mark"][1], round=p["round"], seg=i,
                         level=ts.fast_level(d, g["t_start"] + ts.MOVE[0], g["t_start"] + ts.MOVE[1]) if d is not None else np.nan))
    return rows


def levels_for(rows, room, excl=None):
    return {m: float(np.mean([r["level"] for r in rows if r["room"] == room and r["mark"] == m and r["round"] != excl and np.isfinite(r["level"])] or [np.nan])) for m in MARKS}


def v1_line(segs, data, bid, L, step):
    g = segs[bid]; F, S = [], []
    for a in np.arange(g["t_start"] + 60.0, g["t_stop"] - L + 1e-9, step):
        v = {tx: link_vals(d, a, a + L) for tx, d in data[bid].items()}; f, s = best(v, "fast"), best(v, "slow")
        if np.isfinite(f) and np.isfinite(s): F.append(f); S.append(s)
    return sns.v1_thresholds(F, S), len(F)


def tiles(g, a0, a1, L):
    out, a = [], a0
    while a + L <= a1 + 1e-6: out.append((g["t_start"] + a, g["t_start"] + a + L)); a += L
    return out


def setup_cuts(segs, data, steps):
    """1e92f67's cuts: the long walk's own-board fast sub-windows above 0.05; very close above the 84.4th percentile, far below the 37.5th"""
    out = {}
    for room, (walk, tx) in sw.SETUP.items():
        if walk not in steps: continue
        g = segs[steps[walk]]; d = data[steps[walk]].get(tx); t, seq, amp, _ = ts.sel(d, g["t_start"], g["t_stop"])
        r = sw.subwindows(amp, seq); mv = r[r > sw.WALK_CUT]
        if len(mv) >= 10: out[room] = mv
    return out


def rssi_medians(raw_path, windows):
    """median RSSI per link inside each window, {key: {tx: dBm}}: the raw C-line's fifth field, as ts.read_rssi, read once into arrays"""
    T, X, Rv = [], [], []
    with open(raw_path, "rb") as fh:
        for line in fh:
            sp = line.find(b" ")
            if sp < 0 or line[sp + 1:sp + 3] != b"C,": continue
            try: t = float(line[:sp]); p = line[sp + 1:].split(b",", 6); tx, rv = int(p[1]), int(p[4])
            except Exception: continue
            T.append(t); X.append(tx); Rv.append(rv)
    T, X, Rv = np.array(T), np.array(X), np.array(Rv, float); o = np.argsort(T, kind="stable"); T, X, Rv = T[o], X[o], Rv[o]; out = {}
    for key, a, b in windows:
        i, j = np.searchsorted(T, [a, b]); out[key] = {int(tx): float(np.median(Rv[i:j][X[i:j] == tx])) for tx in (1, 2, 3) if np.any(X[i:j] == tx)}
    return out


def kofn(k, n): return f"{k}/{n}" + (f" ({k / n:.2f})" if n else "")


# ------------------------------------------------------------------ S8a (with S8c): the whole output flow
def part_a():
    M, side_p = session(); steps = M["steps"]; bid = M["baseline"]
    segs, data, _ = ts.load(side_p, sorted(set(steps.values()) | {bid}))
    rows = dm_rows(segs, data, steps); cuts = setup_cuts(segs, data, steps); rng = np.random.default_rng(SEED)
    print("S8a. THE WHOLE OUTPUT FLOW (exploratory; plan 1bf7236): V1 at L from main step 2 -> moving if best fast > 0.05 -> strongest board's room "
          "-> distance class from the named room's own board (DM windows: levels of the other rounds) -> still windows carry room and class")
    recs = []                                         # (recording key, group, spans [(a0, a1, scored, truth)], round)
    for s in ts.ORDER:
        if s not in steps: continue
        p = ts.PLAN[s]; i = steps[s]
        if s.startswith("DM") and s[2].isdigit():
            room, m, rd = p["place"], p["mark"][1], p["round"]
            if rd < 4: recs.append((s, i, [(0.0, 60.0, "DM r1-3", (room, "moving", m))], rd))
            else: recs.append((s, i, [(0.0, 60.0, "DM r4 moving", (room, "moving", m)), (60.0, 120.0, "DM r4 still", (room, "still", m))], rd))
        elif s.startswith("DW"): recs.append((s, i, [(0.0, 120.0, "DW", (p["place"], None, None))], None))
        elif s in ("PM_sit", "PM_lie"): recs.append((s, i, [(0.0, 60.0, None, None), (60.0, 420.0, s, ("Room B", None, None))], None))
        elif s in ("DM_E1", "DM_E2", "PM_E"):
            g = segs[i]; recs.append((s, i, [(60.0, g["t_stop"] - g["t_start"], "Empty", None)], None))
    for L in LS:
        (vf, vs), nb = v1_line(segs, data, bid, L, L / 10.0)
        print(f"\n=== L = {L:.0f} s: V1 line from main step 2 ({nb} windows of {L:.0f} s every {L / 10:.0f} s): best fast > {vf:.4f} or best slow > {vs:.4f}")
        W = []                                        # one dict per scored window
        for s, i, spans, rd in recs:
            g = segs[i]; last = (None, None, None)
            for a0, a1, grp, truth in spans:
                for A, B in tiles(g, a0, a1, L):
                    v = {tx: link_vals(d, A, B) for tx, d in data[i].items()}; bf, bs = best(v, "fast"), best(v, "slow")
                    pres = (np.isfinite(bf) and bf > vf) or (np.isfinite(bs) and bs > vs)
                    act = ("moving" if bf > 0.05 else "still") if pres else "empty"
                    room = cls = cls_sw = None
                    if act == "moving":
                        tx_hi = max((tx for tx in v if np.isfinite(v[tx]["fast"])), key=lambda tx: v[tx]["fast"]); room = ROOM_OF[tx_hi]
                        own = v[OWN[room]]["fast"]; cls = ts.nearest_class(levels_for(rows, room, rd if grp and grp.startswith("DM") else None), own)
                        cls_sw = (MARK_OF_CLASS[sw.classify(own, cuts[room])] if room in cuts else cls) if np.isfinite(own) else None
                        last = (room, cls, cls_sw)
                    elif act == "still": room, cls, cls_sw = last
                    if grp is None: continue
                    w = dict(step=s, grp=grp, truth=truth, pres=pres, act=act, room=room, cls=cls, cls_sw=cls_sw, A=A, B=B, seg=i, rel=(A - g["t_start"], B - g["t_start"]))
                    if grp in ("DM r4 still", "Empty"):
                        z = []
                        for tx, d in data[i].items():
                            t, seq, amp, _ = ts.sel(d, A, B)
                            if len(t) < sns.FAST_PKTS: continue
                            zf, zs = sns.zlink_arrays(t, seq, amp, A, B, rng); zp = sns.zlink_arrays(t, seq, amp, A, B, rng, use_proj=True)[1]; z += [zf, zs, zp]
                        w["j1"] = any(np.isfinite(x) and x > sns.J1_Z for x in z)
                    W.append(w)
        report_a(W, L)


def full_right(w, use_sw=False):
    c = w["cls_sw"] if use_sw else w["cls"]
    if w["grp"] == "Empty": return not w["pres"]
    if w["grp"] in ("PM_sit", "PM_lie"): return w["pres"] and w["room"] == "Room B"
    if w["grp"] == "DW": return w["act"] == "moving" and w["room"] == w["truth"][0]
    room, act, m = w["truth"]; return w["pres"] and w["act"] == act and w["room"] == room and c == m


def user_answer(w):
    """the user's own output format: "Room A · moving · close"; still windows carry room and class"""
    if not w["pres"]: return "empty"
    if w["act"] == "moving": return f"{w['room']} · moving · {CLASS_OF.get(w['cls'], '?')}"
    return f"{w['room']} · still · {CLASS_OF.get(w['cls'], '?')} (carried)" if w["room"] else "someone · still · room unknown"


def failed_stage(w):
    """the first stage of the flow that failed for a wrong answer: presence, activity, room, distance (None if right)"""
    if full_right(w): return None
    if w["grp"] == "Empty": return "presence (someone called present)"
    if not w["pres"]: return "presence (called empty)"
    if w["grp"] in ("PM_sit", "PM_lie"): return "room (none carried)" if w["room"] is None else f"room ({w['room']})"
    if w["grp"] == "DW": return "activity (called still)" if w["act"] != "moving" else "room"
    room, act, m = w["truth"]
    if w["act"] != act: return f"activity (called {w['act']})"
    if w["room"] != room: return "room" if w["room"] else "room (none carried)"
    return "distance"


def answer(w):
    if not w["pres"]: return "empty"
    if w["act"] == "moving": return f"{(w['room'] or '?')[-1]}{w['cls'] or '?'} moving"
    return f"{(w['room'] or '?')[-1]}{w['cls'] or '?'} still" if w["room"] else "still, room unknown"


def report_a(W, L):
    groups = ["DM r1-3", "DM r4 moving", "DM r4 still", "DW", "PM_sit", "PM_lie", "Empty"]
    print("  group          windows  present  moving  still  room right (moving)  class right (room right)  FULL ANSWER right")
    for gname in groups:
        G = [w for w in W if w["grp"] == gname]
        if not G: continue
        n = len(G); pres = sum(w["pres"] for w in G); mov = sum(w["act"] == "moving" for w in G); sti = sum(w["act"] == "still" for w in G)
        mv = [w for w in G if w["act"] == "moving" and w["truth"]]
        rr = [w for w in mv if w["room"] == w["truth"][0]]; cr = [w for w in rr if w["truth"][2] and w["cls"] == w["truth"][2]]
        room_txt = kofn(len(rr), len(mv)) if gname not in ("Empty",) and mv else "-"
        cls_txt = kofn(len(cr), len(rr)) if gname.startswith("DM") and rr else "-"
        print(f"  {gname:14s} {n:7d}  {kofn(pres, n):>13s}  {mov:6d}  {sti:5d}  {room_txt:>19s}  {cls_txt:>24s}  {kofn(sum(full_right(w) for w in G), n):>12s}")
    st = [w for w in W if w["grp"] == "DM r4 still"]
    if st:
        car = [w for w in st if w["pres"] and w["room"] == w["truth"][0] and w["cls"] == w["truth"][2]]
        print(f"  S8c, round 4's still windows: present by V1 {kofn(sum(w['pres'] for w in st), len(st))}, by J1b-z {kofn(sum(w.get('j1', False) for w in st), len(st))}; "
              f"carried room and class right {kofn(len(car), len(st))}; full answer right {kofn(sum(full_right(w) for w in st), len(st))}")
        if L == 10.0:
            per = defaultdict(list)
            for w in st: per[w["step"]].append(w["pres"])
            print("    per step, still 10 s windows called present: " + "; ".join(f"{s} {sum(v)}/{len(v)}" for s, v in per.items()))
    em = [w for w in W if w["grp"] == "Empty"]
    if em: print(f"  Empty windows called present: V1 {kofn(sum(w['pres'] for w in em), len(em))}, J1b-z {kofn(sum(w.get('j1', False) for w in em), len(em))}")
    dm = [w for w in W if w["grp"].startswith("DM") and w["truth"][0] in ("Room A", "Room C")]
    if dm: print(f"  secondary, set-up-walk cuts for Rooms A and C (DM windows of Rooms A and C): full answer right {kofn(sum(full_right(w, True) for w in dm), len(dm))} "
                 f"(leave-one-round-out levels on the same windows: {kofn(sum(full_right(w) for w in dm), len(dm))})")
    # per step: the most frequent full answer
    steps = defaultdict(list)
    for w in W:
        key = (w["step"], "still" if w["grp"] == "DM r4 still" else ("moving" if w["grp"] == "DM r4 moving" else ""))
        steps[key].append(w)
    ok = defaultdict(lambda: [0, 0]); lines = []
    for (s, half), G in steps.items():
        top = Counter(answer(w) for w in G).most_common(1)[0][0]; w0 = G[0]
        if w0["grp"] == "Empty": right = top == "empty"; truth = "empty"
        elif w0["grp"] in ("PM_sit", "PM_lie"): right = top.startswith("B"); truth = "Room B, present"
        elif w0["grp"] == "DW": right = top.startswith(w0["truth"][0][-1]) and top.endswith("moving"); truth = f"{w0['truth'][0][-1]} moving"
        else: room, act, m = w0["truth"]; truth = f"{room[-1]}{m} {act}"; right = top == truth
        ok[w0["grp"]][0] += right; ok[w0["grp"]][1] += 1; lines.append(f"{s}{'/' + half if half else ''}: {top} ({'right' if right else 'wrong; truth ' + truth})")
    print("  per step, most frequent full answer: " + "; ".join(f"{g} {k}/{n}" for g, (k, n) in ok.items()))
    if L in (10.0, 60.0): print("    " + "\n    ".join(lines))
    fails = defaultdict(Counter)
    for w in W:
        f = failed_stage(w)
        if f: fails[w["grp"]][f] += 1
    print("  wrong answers by the first stage that failed: " + "; ".join(f"{g}: " + ", ".join(f"{k} {n}" for k, n in c.most_common()) for g, c in fails.items()))
    out = HERE / f"2026-12-25_s8a_windows_L{int(L)}.tsv"
    with open(out, "w") as fh:
        fh.write("step\tgroup\twindow_start_s\twindow_end_s\ttruth\tanswer\tright\tfirst_stage_failed\n")
        for w in W:
            t0 = None
            truth = ("empty" if w["grp"] == "Empty" else ("Room B · present" if w["grp"] in ("PM_sit", "PM_lie") else
                     (f"{w['truth'][0]} · moving" if w["grp"] == "DW" else f"{w['truth'][0]} · {w['truth'][1]} · {CLASS_OF[w['truth'][2]]}")))
            fh.write(f"{w['step']}\t{w['grp']}\t{w['rel'][0]:.0f}\t{w['rel'][1]:.0f}\t{truth}\t{user_answer(w)}\t{int(full_right(w))}\t{failed_stage(w) or ''}\n")
    print(f"  every window's answer in the user's format: {out.relative_to(ROOT)}")
    if L == 60.0:
        print("  the 60 s windows, in the user's format (truth -> answer):")
        for w in W:
            if w["grp"] in ("DM r1-3", "DM r4 moving", "DM r4 still"):
                print(f"    {w['step']:9s} {w['rel'][0]:3.0f}-{w['rel'][1]:3.0f} s  {w['truth'][0]} · {w['truth'][1]} · {CLASS_OF[w['truth'][2]]:10s} -> {user_answer(w)}" + ("" if full_right(w) else f"   [wrong: {failed_stage(w)}]"))
    conf = Counter((f"{w['truth'][0][-1]}{w['truth'][2]}", answer(w)) for w in W if w["grp"] in ("DM r1-3", "DM r4 moving"))
    print("  confusion, DM moving windows (true room+mark -> answer): " + ", ".join(f"{a}->{b}: {n}" for (a, b), n in sorted(conf.items())))


# ------------------------------------------------------------------ S8b: distance across nights and rooms
def part_b():
    M, side_p = session(); steps = M["steps"]
    need = [i for s, i in steps.items() if (s.startswith("DM") and s[2].isdigit()) or s in ("DW_A_long", "DW_C_long")]
    segs, data, _ = ts.load(side_p, sorted(set(need)))
    rows = dm_rows(segs, data, steps); before = json.loads(ts.BEFORE.read_text())["circles"]; cuts = setup_cuts(segs, data, steps)
    print("S8b. DISTANCE ACROSS NIGHTS AND ROOMS (exploratory; plan 1bf7236). Own board's fast level, 10-55 s; 21 December's circles from the frozen --before file")
    print("\n1. Per room and mark: tonight's side steps, mean (SD) over rounds [values]; 21 December's circle")
    for room in ("Room A", "Room B", "Room C"):
        for m in MARKS:
            v = [r["level"] for r in rows if r["room"] == room and r["mark"] == m]
            c = before.get(room[-1], {}).get(m, {}).get("fast", np.nan)
            print(f"  {room[-1]}{m} ({ts.MARK_D[m]:.2f} m): {np.mean(v):.3f} ({np.std(v, ddof=1) if len(v) > 1 else np.nan:.3f}) [{', '.join(f'{x:.3f}' for x in v)}]; circle {c:.3f}")
    def score(pairs, title):
        k = sum(t == g for t, g in pairs); n = len(pairs); conf = Counter(pairs)
        print(f"  {title}: {kofn(k, n)}; confusion (true -> named): " + ", ".join(f"{t}->{g}: {c}" for (t, g), c in sorted(conf.items(), key=lambda x: (x[0][0], str(x[0][1])))))
        return k, n
    print("\n2. Across nights")
    pairs = []
    for r in rows:
        cal = {m: before.get(r["room"][-1], {}).get(m, {}).get("fast", np.nan) for m in MARKS}; g = ts.nearest_class(cal, r["level"])
        pairs.append((r["mark"], g))
    score(pairs, "21 December's circles -> tonight's 30 steps (DM (c))")
    pairs = []
    for room in ("Room A", "Room B", "Room C"):
        cal = levels_for(rows, room)
        for m in MARKS:
            c = before.get(room[-1], {}).get(m, {}).get("fast", np.nan)
            if np.isfinite(c): pairs.append((m, ts.nearest_class(cal, c)))
    score(pairs, "tonight's per-mark means -> 21 December's 9 circles")
    print("\n3. Across rooms (tonight): each room's steps with the other two rooms' per-mark means")
    allp = []
    for room in ("Room A", "Room B", "Room C"):
        oth = [r for r in rows if r["room"] != room]; cal = {m: float(np.mean([r["level"] for r in oth if r["mark"] == m])) for m in MARKS}
        pairs = [(r["mark"], ts.nearest_class(cal, r["level"])) for r in rows if r["room"] == room]; allp += pairs
        score(pairs, f"{room} (levels {', '.join(f'{m}: {cal[m]:.3f}' for m in MARKS)})")
    score(allp, "all rooms")
    print("\n4. One house-wide set of levels, leave one round out, against the per-room levels (DM (b))")
    ph, pr = [], []
    for rd in sorted({r["round"] for r in rows}):
        oth = [r for r in rows if r["round"] != rd]; house = {m: float(np.mean([r["level"] for r in oth if r["mark"] == m])) for m in MARKS}
        for r in [x for x in rows if x["round"] == rd]:
            ph.append((r["mark"], ts.nearest_class(house, r["level"]))); pr.append((r["mark"], ts.nearest_class(levels_for(rows, r["room"], rd), r["level"])))
    score(ph, "house-wide"); score(pr, "per room (DM (b))")
    print("\n5. The set-up walk across rooms (cuts at the walk's 84.4th and 37.5th percentiles)")
    for src, dst in (("Room A", "Room C"), ("Room C", "Room A"), ("Room A", "Room A"), ("Room C", "Room C")):
        if src not in cuts: continue
        pairs = [(r["mark"], MARK_OF_CLASS[sw.classify(r["level"], cuts[src])]) for r in rows if r["room"] == dst]
        score(pairs, f"{src}'s walk -> {dst}'s steps (rounds 1-4){'  [same room, as 1e92f67]' if src == dst else ''}")
    print("\n6. Separation per room: gap between neighbouring marks' means / pooled within-mark SD")
    for room in ("Room A", "Room B", "Room C"):
        mu = {m: np.mean([r["level"] for r in rows if r["room"] == room and r["mark"] == m]) for m in MARKS}
        sd = math.sqrt(np.mean([np.var([r["level"] for r in rows if r["room"] == room and r["mark"] == m], ddof=1) for m in MARKS]))
        print(f"  {room}: mark 1-2 gap {mu['1'] - mu['2']:+.3f} ({(mu['1'] - mu['2']) / sd:+.1f} SD), mark 2-3 gap {mu['2'] - mu['3']:+.3f} ({(mu['2'] - mu['3']) / sd:+.1f} SD); pooled SD {sd:.3f}")


# ------------------------------------------------------------------ S8d: natural movements
def mdb(r):
    if not np.isfinite(r): return np.nan
    r = min(max(float(r), 1e-4), 1 - 1e-4); return 10 * np.log10(r / (1 - r))


def part_d():
    M, side_p = session(); steps = M["steps"]; bid = M["baseline"]
    ids = [steps[s] for s in ("PM_sit", "PM_lie", "PM_E") if s in steps] + [bid]
    segs, data, _ = ts.load(side_p, sorted(set(ids)))
    print("S8d. NATURAL MOVEMENTS ON CUE (exploratory; plan 1bf7236). Line: plan T's, the 99th percentile of 8 s windows tiled over PM_E and main step 2 from 60 s")
    E = {tx: [] for tx in (1, 2, 3)}
    for i in (steps["PM_E"], bid):
        g = segs[i]
        for a in np.arange(g["t_start"] + 60.0, g["t_stop"] - 8.0, 8.0):
            for tx in (1, 2, 3): E[tx].append(link_vals(data[i].get(tx), a, a + 8.0))
    line = {tx: {k: float(np.percentile([v[k] for v in E[tx] if np.isfinite(v[k])], 99)) for k in ("fast", "slow", "proj")} for tx in (1, 2, 3)}
    print("  lines (fast / slow / projection; the projection's line is the same 99th percentile, added here): " + "; ".join(f"{NAME[tx]} {line[tx]['fast']:.4f} / {line[tx]['slow']:.4f} / {line[tx]['proj']:.4f}" for tx in (1, 2, 3)))
    print(f"  empty 8 s windows: {len(E[1])}")
    for s, posture in (("PM_sit", "sitting"), ("PM_lie", "lying")):
        if s not in steps: continue
        i = steps[s]; g = segs[i]; types = ts.PM_TYPES[posture] * 3
        cue = defaultdict(lambda: defaultdict(list)); ctl = defaultdict(list); cw = defaultdict(list)
        for c, typ in zip(ts.PM_CUES, types):
            A = g["t_start"] + c
            if A + 18.0 > g["t_stop"]: continue
            for tx in (1, 2, 3):
                v = link_vals(data[i].get(tx), A - 2.0, A + 6.0); u = link_vals(data[i].get(tx), A + 10.0, A + 18.0)
                cue[typ][tx].append(v); cw[tx].append(v); ctl[tx].append(u)
        print(f"\n  {posture.upper()} ({g.get('place')}): 1. size above the line, dB of m, median over the 3 repetitions (fast | slow), per link orange / white / yellow")
        for typ in ts.PM_TYPES[posture]:
            cells = []
            for tx in (1, 2, 3):
                f = np.median([mdb(v["fast"]) - mdb(line[tx]["fast"]) for v in cue[typ][tx]]); sl = np.median([mdb(v["slow"]) - mdb(line[tx]["slow"]) for v in cue[typ][tx]])
                cells.append(f"{f:+5.1f} | {sl:+5.1f}")
            print(f"    {typ:20s} " + "   ".join(cells))
        print(f"  {posture.upper()}: 2-3. AUC against the empty 8 s windows, and share above the line (control windows +10..+18 s; cue windows -2..+6 s)")
        for tx in (1, 2, 3):
            parts = []
            for k in ("fast", "slow", "proj"):
                e = [v[k] for v in E[tx]]; a_ctl = ts.auc([v[k] for v in ctl[tx]], e); a_cue = ts.auc([v[k] for v in cw[tx]], e)
                sh = np.mean([v[k] > line[tx][k] for v in ctl[tx] if np.isfinite(v[k])])
                parts.append(f"{k}: control AUC {a_ctl:.2f}, above {sh:.2f}; cue AUC {a_cue:.2f}")
            print(f"    {NAME[tx]:6s} " + " | ".join(parts))


# ------------------------------------------------------------------ S8e: Empty tests with the lines of 20, 21 and 24 December
def part_e():
    M, side_p = session(); steps = M["steps"]; bid = M["baseline"]
    segs, data, _ = ts.load(side_p, sorted(set(steps.values()) | {bid}))
    print("S8e. EMPTY TESTS WITH TONIGHT'S LINE AND THE LINES OF 20 AND 21 DECEMBER (exploratory; plan 1bf7236): V1, 50 s windows every 5 s from 60 s, best of 3, median + 5 robust spreads")
    lines = {}
    for stamp, sid in OLD_LINES.items():
        p = ROOT / f"phase1/data/{stamp}_session.json"; sg, dt, _ = ts.load(p, [sid]); (f, s), n = v1_line(sg, dt, sid, 50.0, 5.0)
        lines[stamp] = (f, s, sg[sid]["t_start"]); print(f"  line of {stamp} (segment {sid}, {n} windows): fast > {f:.4f}, slow > {s:.5f}")
    (f, s), n = v1_line(segs, data, bid, 50.0, 5.0); lines["2026-12-24_205425 (tonight)"] = (f, s, segs[bid]["t_start"])
    print(f"  line of tonight (main step 2, {n} windows): fast > {f:.4f}, slow > {s:.5f}")
    G = defaultdict(list)                             # group -> [(t, best fast, best slow)]
    def add(grp, i, a0, a1):
        g = segs[i]
        for A, B in tiles(g, a0, a1, 50.0):
            v = {tx: link_vals(d, A, B) for tx, d in data[i].items()}; G[grp].append((A, best(v, "fast"), best(v, "slow")))
    for s in ("DM_E1", "DM_E2", "PM_E"):
        g = segs[steps[s]]; add("nobody home (Empty tests)", steps[s], 60.0, g["t_stop"] - g["t_start"])
    g = segs[bid]; add("nobody home (tonight's baseline)", bid, 60.0, g["t_stop"] - g["t_start"])
    for s in ts.ORDER:
        if s not in steps: continue
        i = steps[s]; g = segs[i]
        if s.startswith("DM") and s[2].isdigit():
            add("DM moving", i, 5.0, 55.0)
            if ts.PLAN[s]["round"] == 4: add("DM r4 still", i, 65.0, 115.0)
        elif s.startswith("DW"): add("DW", i, 5.0, 55.0); add("DW", i, 65.0, 115.0)
        elif s in ("PM_sit", "PM_lie"): add(s, i, 60.0, g["t_stop"] - g["t_start"])
    order = ["nobody home (Empty tests)", "nobody home (tonight's baseline)", "DM moving", "DM r4 still", "DW", "PM_sit", "PM_lie"]
    for name, (f, s, t0) in lines.items():
        cells = []
        for grp in order:
            if "tonight" in name and grp == "nobody home (tonight's baseline)": cells.append(f"{grp}: (its own baseline)"); continue
            W = G[grp]; k = sum((bf > f) or (bs > s) for _, bf, bs in W); h = [(t - t0) / 3600 for t, _, _ in W]
            cells.append(f"{grp}: {kofn(k, len(W))}" + (f" [{min(h):.0f}-{max(h):.0f} h after the line]" if grp.startswith("nobody") else ""))
        print(f"\n  line of {name}:\n    " + "\n    ".join(cells))


# ------------------------------------------------------------------ S8f: room naming
def part_f():
    M, side_p = session(); steps = M["steps"]
    need = {s: i for s, i in steps.items() if (s.startswith("DM") and s[2].isdigit()) or s.startswith("DW")}
    segs, data, _ = ts.load(side_p, sorted(set(need.values())))
    print("S8f. ROOM NAMING ON TONIGHT'S WALKING WINDOWS (exploratory; plan 1bf7236): strongest board, and rule H's ranks (no labels)")
    for L in LS:
        W = []
        for s, i in need.items():
            g = segs[i]; room = ts.PLAN[s]["place"]
            spans = [(0.0, 60.0)] if s.startswith("DM") else ([(0.0, 120.0)] if L == 10.0 else [])
            for a0, a1 in spans:
                for A, B in tiles(g, a0, a1, L):
                    v = {tx: ts.fast_level(data[i].get(tx), A, B) if data[i].get(tx) is not None else np.nan for tx in (1, 2, 3)}
                    if not all(np.isfinite(x) for x in v.values()) or max(v.values()) <= 0.05: continue
                    W.append(dict(step=s, room=room, v=v, kind="DM" if s.startswith("DM") else "DW"))
        if not W: continue
        pool = {tx: np.sort([w["v"][tx] for w in W]) for tx in (1, 2, 3)}
        rank = lambda tx, x: np.searchsorted(pool[tx], x, side="right") / len(pool[tx])
        for w in W:
            w["sb"] = ROOM_OF[max(w["v"], key=lambda tx: w["v"][tx])]; w["rh"] = ROOM_OF[max(w["v"], key=lambda tx: rank(tx, w["v"][tx]))]
        print(f"\n  L = {L:.0f} s: {len(W)} walking windows" + (" (DM and DW)" if L == 10.0 else " (DM only)"))
        for kind in (["DM", "DW"] if L == 10.0 else ["DM"]):
            K = [w for w in W if w["kind"] == kind]
            for rule, key in (("strongest board", "sb"), ("rule H's ranks", "rh")):
                per = {room: kofn(sum(w[key] == room for w in K if w["room"] == room), sum(w["room"] == room for w in K)) for room in ("Room A", "Room B", "Room C") if any(w["room"] == room for w in K)}
                tot = kofn(sum(w[key] == w["room"] for w in K), len(K))
                conf = Counter((w["room"][-1], w[key][-1]) for w in K)
                print(f"    {kind} {rule}: {tot}; per room " + ", ".join(f"{r[-1]} {x}" for r, x in per.items()) + "; true->named " + ", ".join(f"{a}->{b}: {n}" for (a, b), n in sorted(conf.items())))


# ------------------------------------------------------------------ S8g: stability
def part_g():
    M, side_p = session(); steps = M["steps"]; bid = M["baseline"]; side = json.loads(side_p.read_text())
    segs = {g["id"]: g for g in side["segments"]}
    print("S8g. STABILITY OF THE LINKS (exploratory; plan 1bf7236)")
    print("\n1. Median RSSI (dBm) over each session's baseline from 60 s (orange / white / yellow)")
    for stamp, sid in list(OLD_LINES.items()) + [("2026-12-24_205425", bid)]:
        p = ROOT / f"phase1/data/{stamp}_session.json"; sd = json.loads(p.read_text()); g = [x for x in sd["segments"] if x["id"] == sid][0]
        r = rssi_medians(p.with_name(sd["raw_file"]), [("b", g["t_start"] + 60.0, g["t_stop"])]).get("b", {})
        print(f"  {stamp}: " + " / ".join(f"{r.get(tx, np.nan):.0f}" for tx in (1, 2, 3)))
    raw = side_p.with_name(side["raw_file"]); t0 = segs[bid]["t_start"]; t1 = max(g["t_stop"] for g in side["segments"] if g.get("t_stop"))
    mins = [(f"m{k}", t0 + 60 * k, t0 + 60 * (k + 1)) for k in range(int((t1 - t0) // 60) + 1)]
    stepw = [(f"s{g['id']}", g["t_start"], g["t_stop"]) for g in side["segments"] if g.get("t_stop")]
    R = rssi_medians(raw, mins + stepw)
    print("\n   per step (orange / white / yellow): " + "; ".join(f"#{g['id']} {g['plan_step']} " + "/".join(f"{R.get(f's{g['id']}', {}).get(tx, np.nan):.0f}" for tx in (1, 2, 3)) for g in side["segments"] if g.get("t_stop")))
    def step_at(t):
        for g in side["segments"]:
            if g.get("t_stop") and g["t_start"] <= t < g["t_stop"]: return g["plan_step"]
        return "between steps"
    print("\n2. Orange: changes of more than 3 dB between consecutive minutes (minute from the baseline's start, clock time, step)")
    ser = {tx: [(k, R.get(f"m{k}", {}).get(tx, np.nan)) for k in range(len(mins))] for tx in (1, 2, 3)}
    for (k0, a), (k1, b) in zip(ser[1][:-1], ser[1][1:]):
        if np.isfinite(a) and np.isfinite(b) and abs(b - a) > 3:
            tm = t0 + 60 * k1; print(f"  minute {k1} ({datetime.fromtimestamp(tm):%H:%M}): {a:.0f} -> {b:.0f} dB ({b - a:+.0f}); at {step_at(tm)}, minute before {step_at(tm - 60)}")
    print("\n3. White and yellow: the largest change between consecutive minutes")
    for tx in (2, 3):
        d = [(abs(b - a), k1, a, b) for (k0, a), (k1, b) in zip(ser[tx][:-1], ser[tx][1:]) if np.isfinite(a) and np.isfinite(b)]
        mx = max(d); print(f"  {NAME[tx]}: {mx[0]:.0f} dB at minute {mx[1]} ({datetime.fromtimestamp(t0 + 60 * mx[1]):%H:%M}, {step_at(t0 + 60 * mx[1])}): {mx[2]:.0f} -> {mx[3]:.0f}")
    print("\n4. Room C's distance against orange's level")
    ids = [i for s, i in steps.items() if (s.startswith("DM") and s[2].isdigit())] + [steps[s] for s in ("DM_E1", "DM_E2", "PM_E")] + [bid]
    sg, data, _ = ts.load(side_p, sorted(set(ids))); rows = [r for r in dm_rows(sg, data, steps) if r["room"] == "Room C"]
    mu = {m: np.mean([r["level"] for r in rows if r["mark"] == m]) for m in MARKS}
    dev = [r["level"] - mu[r["mark"]] for r in rows]; rs = [R.get(f"s{r['seg']}", {}).get(1, np.nan) for r in rows]
    for r, dv, x in zip(rows, dev, rs): print(f"  {r['step']}: level {r['level']:.3f}, deviation from its mark's mean {dv:+.3f}, orange RSSI {x:.0f}")
    print(f"  Spearman (deviation, orange RSSI) over Room C's {len(rows)} steps: {ts.spearman(dev, rs):+.2f}")
    print("  orange's fast level in the nobody-home recordings (10 s windows from 60 s, median) beside its RSSI:")
    for name, i in [("main step 2", bid)] + [(s, steps[s]) for s in ("DM_E1", "DM_E2", "PM_E")]:
        g = sg[i]; v = [ts.fast_level(data[i].get(1), A, B) for A, B in tiles(g, 60.0, g["t_stop"] - g["t_start"], 10.0)]
        print(f"    {name}: fast median {np.nanmedian(v):.4f} (90th percentile {np.nanpercentile(v, 90):.4f}), RSSI {R.get(f's{i}', {}).get(1, np.nan):.0f}")


if __name__ == "__main__":
    part = sys.argv[1] if len(sys.argv) > 1 else ""
    {"a": part_a, "b": part_b, "d": part_d, "e": part_e, "f": part_f, "g": part_g}.get(part, lambda: print(__doc__))()
