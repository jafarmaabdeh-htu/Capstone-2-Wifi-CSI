"""S11 (far against near) and S12 (large movements and a high line); exploratory, POST HOC; plan
docs/results/2026-12-25_s11_s12_plan.md (f340495), committed before any of their numbers.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-25_s11_s12.py 11|12
"""
import importlib.util, json, math, re, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m); return m
S9 = _load("s9", HERE / "2026-12-25_s9_part1_dig2.py"); S8, ts, sns, sw = S9.S8, S9.ts, S9.sns, S9.sw
import rawwin  # noqa: E402
hs = ts.hs; OWN = S9.OWN
CSIB = Path("/private/tmp/claude-501/s/441199467075/scratchpad/bfeat2/csib_activity.json")   # R1's walking samples (built in this work's scratchpad on 23 December)


def two(pairs):
    """pairs of (truth far?, named far?) -> text with k of n, far recall, near recall, balanced"""
    n = len(pairs); k = sum(a == b for a, b in pairs); fr = [b for a, b in pairs if a]; nr = [not b for a, b in pairs if not a]
    f, q = (np.mean(fr) if fr else np.nan), (np.mean(nr) if nr else np.nan)
    return f"{k}/{n} (far recall {sum(fr)}/{len(fr)}, near recall {sum(nr)}/{len(nr)}, balanced {np.nanmean([f, q]):.2f})"


def cut_of(levels_by_mark): return (levels_by_mark["2"] + levels_by_mark["3"]) / 2.0


def part_11():
    M, side_p, side = S9.session(); steps = M["steps"]
    need = sorted({i for s, i in steps.items() if (s.startswith("DM") and s[2].isdigit()) or s in ("DW_A_long", "DW_C_long")})
    segs, data, _ = ts.load(side_p, need); rows = S8.dm_rows(segs, data, steps); cuts = S8.setup_cuts(segs, data, steps)
    before = json.loads(ts.BEFORE.read_text())["circles"]
    print("S11. FAR AGAINST NEAR (exploratory, POST HOC; plan f340495). Far = mark 3 (3.70 m); near = marks 1-2; cut = midpoint of the training mark-2 and mark-3 mean levels; far if below")
    txt = (ROOT / "phase1/data/2026-12-24_205425_result_T.txt").read_text()
    line = re.search(r"readings on the fast level:.*?true mark -> named mark: (.*?)\n", txt, re.S).group(1)
    conf = {(a, b): int(n) for a, b, n in re.findall(r"([ABC]\d)->(\d): (\d+)", line)}
    ff = sum(n for (a, b), n in conf.items() if a[1] == "3" and b == "3"); fn = sum(n for (a, b), n in conf.items() if a[1] == "3" and b != "3")
    nf = sum(n for (a, b), n in conf.items() if a[1] != "3" and b == "3"); nn = sum(n for (a, b), n in conf.items() if a[1] != "3" and b != "3")
    print(f"\n(0) From plan T's DM (b) output (phase1/data/2026-12-24_205425_result_T.txt): far named far {ff}, far named near {fn}, near named far {nf}, near named near {nn} -> {ff + nn}/{ff + fn + nf + nn} at the 2.5 m border")
    print("\n(a) Across rooms: cut from the other two rooms, scored on the third")
    allp = []
    for room in ("Room A", "Room B", "Room C"):
        oth = [r for r in rows if r["room"] != room]; c = cut_of({m: np.mean([r["level"] for r in oth if r["mark"] == m]) for m in "23"})
        p = [(r["mark"] == "3", r["level"] < c) for r in rows if r["room"] == room]; allp += p; print(f"  {room} (cut {c:.3f}): {two(p)}")
    print(f"  all: {two(allp)}")
    print("\n(b) Across nights, both ways")
    p1, p2, p3, p4 = [], [], [], []
    hc21 = cut_of({m: np.mean([before[x][m]["fast"] for x in "ABC"]) for m in "23"}); hct = cut_of({m: np.mean([r["level"] for r in rows if r["mark"] == m]) for m in "23"})
    for room in ("Room A", "Room B", "Room C"):
        c21 = cut_of({m: before[room[-1]][m]["fast"] for m in "23"}); ct = cut_of({m: np.mean([r["level"] for r in rows if r["room"] == room and r["mark"] == m]) for m in "23"})
        p1 += [(r["mark"] == "3", r["level"] < c21) for r in rows if r["room"] == room]; p2 += [(m == "3", before[room[-1]][m]["fast"] < ct) for m in "123"]
        p3 += [(r["mark"] == "3", r["level"] < hc21) for r in rows if r["room"] == room]; p4 += [(m == "3", before[room[-1]][m]["fast"] < hct) for m in "123"]
    print(f"  per room: 21 Dec's circles -> tonight {two(p1)}; tonight -> 21 Dec's circles {two(p2)}")
    print(f"  one house-wide cut: 21 Dec ({hc21:.3f}) -> tonight {two(p3)}; tonight ({hct:.3f}) -> 21 Dec {two(p4)}")
    print("\n(c) One house-wide cut, leaving one round out")
    p = []
    for rd in sorted({r["round"] for r in rows}):
        oth = [r for r in rows if r["round"] != rd]; c = cut_of({m: np.mean([r["level"] for r in oth if r["mark"] == m]) for m in "23"})
        p += [(r["mark"] == "3", r["level"] < c) for r in rows if r["round"] == rd]
    pr = []
    for rd in sorted({r["round"] for r in rows}):
        for r in [x for x in rows if x["round"] == rd]:
            lv = S8.levels_for(rows, r["room"], rd); c = cut_of(lv) if np.isfinite(lv["2"]) and np.isfinite(lv["3"]) else np.nan
            if np.isfinite(c): pr.append((r["mark"] == "3", r["level"] < c))
    print(f"  house-wide: {two(p)}; per room, leaving one round out: {two(pr)}")
    print("\n(d) Without labels at the place")
    for src, dst in (("Room A", "Room A"), ("Room C", "Room C"), ("Room A", "Room C"), ("Room C", "Room A")):
        if src not in cuts: continue
        c = float(np.quantile(cuts[src], sw.LO_Q)); p = [(r["mark"] == "3", r["level"] < c) for r in rows if r["room"] == dst]
        print(f"  {src}'s set-up walk (37.5th percentile {c:.3f}) -> {dst}: {two(p)}")
    p = []
    for room in ("Room A", "Room B", "Room C"):
        R = [r for r in rows if r["room"] == room]; rk = ts.ranks(np.array([r["level"] for r in R])) / (len(R) - 1)
        p += [(r["mark"] == "3", x < 1 / 3) for r, x in zip(R, rk)]
    q = [(m == "3", m == min("123", key=lambda k: before[room][k]["fast"])) for room in "ABC" for m in "123"]
    print(f"  each night's own percentiles: tonight (lowest third of each room's steps) {two(p)}; 21 Dec (lowest circle per room) {two(q)}")
    print("\n(e) Window length (per-room cut from the other rounds' step levels)")
    for L in (5.0, 10.0, 20.0, 45.0):
        p = []
        for r in rows:
            lv = S8.levels_for(rows, r["room"], r["round"]); c = cut_of(lv)
            if not np.isfinite(c): continue
            g = segs[r["seg"]]; d = data[r["seg"]].get(OWN[r["room"]])
            for A, B in S8.tiles(g, 10.0, 55.0, L):
                v = ts.fast_level(d, A, B)
                if np.isfinite(v): p.append((r["mark"] == "3", v < c))
        print(f"  {L:.0f} s windows: {two(p)}")
    print("\n(f) CSI-Bench's distance homes (R1's walking samples; far = 3.5 m, near = 0.5-2.5 m)")
    if not CSIB.exists(): print("  the cached samples are not on disk: not done"); return
    Rb = [r for r in json.load(open(CSIB)) if r.get("task") == "Multitask" and r.get("label") == "walking" and r.get("fast") is not None and r.get("distance") in ("0.5", "1.5", "2.5", "3.5")]
    for r in Rb: r["home"] = r["building"].split()[-1]
    print(f"  {len(Rb)} samples, {len({r['home'] for r in Rb})} homes, {len({r['device'] for r in Rb})} devices")
    p = []; per = []
    for h in sorted({r["home"] for r in Rb}):
        oth = [r for r in Rb if r["home"] != h]; c = (np.mean([r["fast"] for r in oth if r["distance"] == "2.5"]) + np.mean([r["fast"] for r in oth if r["distance"] == "3.5"])) / 2
        ph = [(r["distance"] == "3.5", r["fast"] < c) for r in Rb if r["home"] == h]; p += ph; per.append(f"{h} {two(ph).split(' (')[0]}")
    print(f"  homes held out (cut from the other homes): {two(p)}; per home: " + "; ".join(per))
    p = []
    for key in sorted({(r["home"], r["device"]) for r in Rb}):
        G = [r for r in Rb if (r["home"], r["device"]) == key]
        if len(G) < 4: continue
        rk = ts.ranks(np.array([r["fast"] for r in G])) / (len(G) - 1); p += [(r["distance"] == "3.5", x < 0.25) for r, x in zip(G, rk)]
    print(f"  per home and device, no labels (lowest quarter far): {two(p)}")


def part_12():
    M, side_p, side = S9.session(); steps = M["steps"]; bid = M["baseline"]
    segs, data, _ = ts.load(side_p, sorted({bid, steps["PM_sit"], steps["PM_lie"], steps["DM_E1"], steps["DM_E2"], steps["PM_E"]})); ref = S9.ref_scale(data, segs, [bid])
    print("S12. LARGE MOVEMENTS AND A HIGH LINE (exploratory, POST HOC; plan f340495). s = max(z_fast, z_slow) per board on the night's own baseline scale (S9.3)")
    print("\n(a) Response by kind (cue windows -2..+6 s): median [range] of s over the 3 repetitions")
    allcue = {}
    for s, posture in (("PM_sit", "sitting"), ("PM_lie", "lying")):
        i = steps[s]; g = segs[i]; types = ts.PM_TYPES[posture] * 3; by = defaultdict(list)
        for c, typ in zip(ts.PM_CUES, types):
            A = g["t_start"] + c
            if A + 6.0 > g["t_stop"]: continue
            by[typ].append(S9.zwin(data, segs, i, A - 2.0, A + 6.0, ref))
        allcue[posture] = by
        for typ in ts.PM_TYPES[posture]:
            w = by[typ]; cells = [f"{k} {np.median([x[k] for x in w]):.1f} [{min(x[k] for x in w):.1f}-{max(x[k] for x in w):.1f}]" for k in ("any", "orange", "white")]
            print(f"  {posture:7s} {typ:20s} " + "; ".join(cells))
    print("\n(b) The high line from every nobody-home recording of the four nights (from 60 s; 8 s windows every 4 s; any-board s on each night's own scale)")
    allw, mins = [], 0.0
    for stamp, (zids, lids) in S9.NIGHTS.items():
        p = ROOT / f"phase1/data/{stamp}_session.json"; sg, dt, _ = ts.load(p, sorted(set(zids) | set(lids))); r0 = S9.ref_scale(dt, sg, zids)
        for i in lids:
            W = S9.windows_of(dt, sg, i, r0, 4.0); allw += [w["any"] for w in W]; mins += max(sg[i]["t_stop"] - sg[i]["t_start"] - 60.0, 0) / 60.0
    for i in (bid, steps["DM_E1"], steps["DM_E2"], steps["PM_E"]):
        W = S9.windows_of(data, segs, i, ref, 4.0); allw += [w["any"] for w in W]; mins += max(segs[i]["t_stop"] - segs[i]["t_start"] - 60.0, 0) / 60.0
    allw = [x for x in allw if np.isfinite(x)]; top = max(allw); HL = 2 * top
    print(f"  {len(allw)} windows over {mins:.1f} nobody-home minutes; the highest window s = {top:.1f}; THE HIGH LINE = {HL:.1f}")
    print(f"  measured: 0 false windows in {mins:.1f} minutes ({mins / 60:.2f} h); by the rule of three the rate of windows above it is below {3 / (mins / 60):.1f} per hour with 95 % confidence")
    print("  cued kinds above the high line (of 3):")
    for posture, by in allcue.items():
        print(f"    {posture}: " + "; ".join(f"{typ} {sum(w['any'] > HL for w in by[typ])}" for typ in ts.PM_TYPES[posture]))
    gs, gl = segs[steps["PM_sit"]], segs[steps["PM_lie"]]
    spans = {"walking in and sitting down (60 s before PM_sit)": (gs["t_start"] - 60.0, gs["t_start"]), "lying down (between PM_sit and PM_lie)": (gs["t_stop"], gl["t_start"]),
             "getting up and walking out (60 s after PM_lie)": (gl["t_stop"], gl["t_stop"] + 60.0)}
    for s in ("DM_E1", "DM_E2", "PM_E"):
        g0 = [x for x in side["segments"] if x["id"] == steps[s]][0]; spans[f"leaving the house before {s}"] = (g0["t_start"] - (g0.get("delay") or 90.0), g0["t_start"])
    D = rawwin.load(side_p.with_name(side["raw_file"]), [(k, a, b) for k, (a, b) in spans.items()]); big = {}
    for k, (a, b) in spans.items():
        dd = {tx: hs.prep(*v, keep_complex=True) for tx, v in D.get(k, {}).items()}; td, tg = {0: dd}, {0: dict(t_start=a, t_stop=b)}
        ss = [S9.zwin(td, tg, 0, x, x + 8.0, ref)["any"] for x in np.arange(a, b - 8.0 + 1e-9, 1.0)]; big[k] = np.nanmax(ss)
        print(f"  {k}: largest s {big[k]:.1f} -> {'ABOVE' if big[k] > HL else 'below'} the high line")
    pL = np.mean([v > HL for v in big.values()])
    print(f"\n  operating curve at the high line: share of the known large movements above it p_L = {pL:.2f} ({sum(v > HL for v in big.values())} of {len(big)})")
    for rate, label in ((6.8, "large movements in sleep, median (Ibrahim et al. 2023)"), (3.4, "the same in deep sleep"), (1.6, "changes of sleeping position (Skarpsno et al. 2017)")):
        print(f"    {rate}/h ({label}): P(found within 5/10/20/30/60 min) = " + " / ".join(f"{1 - math.exp(-rate * T / 60.0 * pL):.2f}" for T in (5, 10, 20, 30, 60)))
    print("\n(c) Hours of empty recording needed (rule of three, no window crossing): R = 1 per hour -> 3 h; R = 0.3 per hour -> 10 h; "
          "the high line's own rate below 1 per hour -> 3 h without a crossing")
    print("  block N's frozen analysis (2026-12-22_n_night_soak.py) reads non-overlapping 50 s windows with J1b-z and V1; it does not read 8 s windows against S9.3's lines or the high line, "
          "so it needs a dated addition (written before any night is recorded) to answer this")


if __name__ == "__main__":
    {"11": part_11, "12": part_12}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: print(__doc__))()
