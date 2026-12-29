"""S9, the dig's second round on Part 1 of 24 December (exploratory; plan docs/results/2026-12-25_s9_part1_dig2_plan.md,
558549a, with its clarifications 4050bbb, committed before any of its numbers). Parts: 0 (the per-mark forecast), 1 (orange
and Room C), 2 (why orange sees lying in Room B), 3 (a resting person found from natural movements), 5 (distance deeper),
6 (chart tables), and from the addendum (e9e0e64) 8 (the echo itself, F1 and F2; POST HOC), 9 (ringing), 10 (a room for a resting person).

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-25_s9_part1_dig2.py 0|1|2|3|5|6|8|9|10
"""
import contextlib, importlib.util, io, json, math, sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m); return m
S8 = _load("s8", HERE / "2026-12-25_s8_part1_dig.py"); ts, sns, sw = S8.ts, S8.sns, S8.sw
with contextlib.redirect_stdout(io.StringIO()): DX = _load("dxm", HERE / "2026-12-24_dx_crossing_link.py")
import rawwin  # noqa: E402
hs = ts.hs
SEED = 20261225; P0 = -69.0
OWN = ts.OWN; ROOM_OF = S8.ROOM_OF; MARKS = "123"; NAME = S8.NAME; CLASS_OF = S8.CLASS_OF
mdb, kofn, link_vals, best, tiles = S8.mdb, S8.kofn, S8.link_vals, S8.best, S8.tiles


def session():
    M, side_p = S8.session(); return M, side_p, json.loads(side_p.read_text())


def step_rssi(side, side_p):
    segs = [g for g in side["segments"] if g.get("t_stop")]
    return S8.rssi_medians(side_p.with_name(side["raw_file"]), [(g["id"], g["t_start"], g["t_stop"]) for g in segs])


def pen(P): return 10 * np.log10(1 + 10 ** ((P0 - P) / 10))


def nearest(cal, v):
    ok = {m: x for m, x in cal.items() if np.isfinite(x)}; return min(ok, key=lambda m: abs(ok[m] - v)) if ok and np.isfinite(v) else None


def loro(rows, key):
    k = n = 0; conf = Counter()
    for room in ("Room A", "Room B", "Room C"):
        R = [r for r in rows if r["room"] == room and np.isfinite(r[key])]
        for rd in sorted({r["round"] for r in R}):
            cal = {m: float(np.mean([r[key] for r in R if r["round"] != rd and r["mark"] == m] or [np.nan])) for m in MARKS}
            if sum(np.isfinite(x) for x in cal.values()) < 3: continue
            for r in [x for x in R if x["round"] == rd]:
                g = nearest(cal, r[key]); k += g == r["mark"]; n += 1; conf[(room[-1] + r["mark"], g)] += 1
    return k, n, conf


# ------------------------------------------------------------------ S9.0 the per-mark forecast
FORECAST = {"Room A": (14.6, 10.2), "Room B": (10.2, 9.3), "Room C": (11.8, 8.1)}       # ff4ebce, dB of m
CIRCLES21 = {"Room A": (0.8, 11.9), "Room B": (-1.7, 4.3), "Room C": (4.5, 2.7)}


def part_0():
    M, side_p, side = session(); steps = M["steps"]
    segs, data, _ = ts.load(side_p, sorted({i for s, i in steps.items() if s.startswith("DM") and s[2].isdigit()}))
    rows = S8.dm_rows(segs, data, steps)
    print("S9.0. THE PER-MARK FORECAST (ff4ebce) AGAINST TONIGHT (exploratory; plan 558549a). Drops in dB of m of the own board's fast level (10-55 s); the model's error about 3.7 dB per difference")
    for room in ("Room A", "Room B", "Room C"):
        mu = {m: np.mean([r["level"] for r in rows if r["room"] == room and r["mark"] == m]) for m in MARKS}
        d12, d23 = mdb(mu["1"]) - mdb(mu["2"]), mdb(mu["2"]) - mdb(mu["3"]); f12, f23 = FORECAST[room]
        per = []
        for rd in sorted({r["round"] for r in rows if r["room"] == room}):
            lv = {r["mark"]: r["level"] for r in rows if r["room"] == room and r["round"] == rd}
            per.append(f"round {rd}: {mdb(lv['1']) - mdb(lv['2']):+.1f} / {mdb(lv['2']) - mdb(lv['3']):+.1f}")
        print(f"  {room}: tonight (mark means) {d12:+.1f} / {d23:+.1f} dB; forecast {f12:+.1f} / {f23:+.1f} (tonight minus forecast {d12 - f12:+.1f} / {d23 - f23:+.1f}); "
              f"21 December's circles {CIRCLES21[room][0]:+.1f} / {CIRCLES21[room][1]:+.1f}")
        print(f"     per round (mark 1 to 2 / mark 2 to 3): " + "; ".join(per))
        print(f"     falls from mark 1 to mark 3: {mdb(mu['1']) > mdb(mu['3'])}; drop 1->2 smaller than the model's: {d12 < f12}; drop 2->3 within 3-12 dB: {3 <= d23 <= 12}; "
              f"order 1 > 2 > 3 in the means: {mu['1'] > mu['2'] > mu['3']}; rounds with the order broken: {sum(1 for x in per if x.split(': ')[1].startswith('-') or ' / -' in x)}")


# ------------------------------------------------------------------ S9.1 orange and Room C
def part_1():
    M, side_p, side = session(); steps = M["steps"]; segs_all = {g["id"]: g for g in side["segments"]}
    segs, data, _ = ts.load(side_p, sorted({i for s, i in steps.items() if s.startswith("DM") and s[2].isdigit()}))
    rows = S8.dm_rows(segs, data, steps); R = step_rssi(side, side_p); rng = np.random.default_rng(SEED)
    for r in rows:
        r["P"] = R.get(r["seg"], {}).get(OWN[r["room"]], np.nan); r["db"] = mdb(r["level"]); r["A"] = r["db"] + pen(r["P"]); r["B"] = r["db"] + r["P"] + pen(r["P"])
    print("S9.1. ORANGE AND ROOM C (exploratory; plan 558549a)")
    print("\n(a) Does the own board's level follow its RSSI within each mark (across the rounds)?")
    for room in ("Room A", "Room B", "Room C"):
        Rr = [r for r in rows if r["room"] == room]; mu = {m: np.mean([r["level"] for r in Rr if r["mark"] == m]) for m in MARKS}
        per = []
        for m in MARKS:
            x = [r for r in Rr if r["mark"] == m]
            per.append(f"mark {m}: levels {', '.join(f'{r['level']:.3f}' for r in x)} at RSSI {', '.join(f'{r['P']:.0f}' for r in x)} (Spearman {ts.spearman([r['P'] for r in x], [r['level'] for r in x]):+.2f})")
        dev = [r["level"] - mu[r["mark"]] for r in Rr]
        print(f"  {room} ({NAME[OWN[room]]}): pooled within marks, Spearman(deviation, RSSI) {ts.spearman(dev, [r['P'] for r in Rr]):+.2f} over {len(Rr)} steps; RSSI range {min(r['P'] for r in Rr):.0f} to {max(r['P'] for r in Rr):.0f} dBm")
        for x in per: print(f"     {x}")
    print("\n(b) Corrections with no number fitted on tonight (P0 = -69 dBm from 21 December). Form A (planned): dB(r) + 10 log10(1 + 10^((P0 - P)/10)). "
          "Form B (POST HOC, chosen after S8g's sign): dB(r) + P + 10 log10(1 + 10^((P0 - P)/10))")
    for key, name in (("db", "uncorrected, dB of m"), ("A", "form A (noise floor)"), ("B", "form B (direct path only; POST HOC)")):
        line = []
        for room in ("Room A", "Room B", "Room C"):
            Rr = [r for r in rows if r["room"] == room and np.isfinite(r[key])]
            rho, p = ts.perm_p([ts.MARK_D[r["mark"]] for r in Rr], [r[key] for r in Rr], rng)
            line.append(f"{room[-1]} rho {rho:+.2f} (p {p:.4f})")
        k, n, conf = loro(rows, key)
        cc = Counter(); [cc.update({(a[0], a[1] == b): c}) for (a, b), c in conf.items()]
        print(f"  {name}: DM (a) " + "; ".join(line) + f" | DM (b) leave one round out {kofn(k, n)}: " + ", ".join(f"{rm} {cc[(rm, True)]}/{cc[(rm, True)] + cc[(rm, False)]}" for rm in "ABC"))
    print("\n(c) Door uses: one visit = a run of consecutive recorded steps in one room. Shift = own board's RSSI over the first later step elsewhere minus over the last earlier step elsewhere")
    order = [g for g in side["segments"] if g.get("t_stop")]
    room_of = {g["id"]: (g.get("place") if g["kind"] == "teach" else None) for g in order}
    runs = []
    for g in order:
        if runs and room_of[g["id"]] and runs[-1]["room"] == room_of[g["id"]]: runs[-1]["ids"].append(g["id"])
        else: runs.append(dict(room=room_of[g["id"]], ids=[g["id"]]))
    t0 = order[0]["t_start"]; t1 = order[-1]["t_stop"]; nmin = int((t1 - t0) // 60)
    mins = S8.rssi_medians(side_p.with_name(side["raw_file"]), [(k, t0 + 60 * k, t0 + 60 * (k + 1)) for k in range(nmin)])
    for room, tx in (("Room C", 1), ("Room B", 2), ("Room A", 3)):
        sh = []
        for j, run in enumerate(runs):
            if run["room"] != room: continue
            prev = next((runs[q] for q in range(j - 1, -1, -1) if runs[q]["room"] != room), None); nxt = next((runs[q] for q in range(j + 1, len(runs)) if runs[q]["room"] != room), None)
            if prev is None or nxt is None: continue
            a = R.get(prev["ids"][-1], {}).get(tx, np.nan); b = R.get(nxt["ids"][0], {}).get(tx, np.nan); sh.append((b - a, [segs_all[i]["plan_step"] for i in run["ids"]]))
        busy = []
        for run in runs:
            if run["room"] == room:
                g0, g1 = segs_all[run["ids"][0]], segs_all[run["ids"][-1]]; busy.append((g0["t_start"] - (g0.get("delay") or 0) - 60.0, g1["t_stop"] + 60.0))
        free = [k for k in range(nmin) if not any(a < t0 + 60 * (k + 1) and t0 + 60 * k < b for a, b in busy) and np.isfinite(mins.get(k, {}).get(tx, np.nan))]
        stretches, cur = [], []
        for k in free:
            if cur and k == cur[-1] + 1: cur.append(k)
            else:
                if len(cur) >= 3: stretches.append(cur)
                cur = [k]
        if len(cur) >= 3: stretches.append(cur)
        ss = [np.var([mins[k][tx] for k in st], ddof=1) for st in stretches]; wts = [len(st) - 1 for st in stretches]
        sd = math.sqrt(sum(v * w for v, w in zip(ss, wts)) / max(sum(wts), 1)) if ss else np.nan
        absd = [abs(x) for x, _ in sh]
        print(f"  {NAME[tx]} ({room}): {len(sh)} visits; |shift| median {np.median(absd):.1f} dB, largest {max(absd):.1f} dB; visits with |shift| > 3 dB: {sum(x > 3 for x in absd)}/{len(absd)}; "
              f"SD of its per-minute RSSI in {len(stretches)} visit-free stretches of 3+ minutes ({sum(len(s) for s in stretches)} minutes): {sd:.2f} dB")
        print("     shifts: " + "; ".join(f"{'+'.join(st)} {x:+.0f}" for x, st in sh))


# ------------------------------------------------------------------ S9.2 why orange sees lying in Room B
def part_2():
    M, side_p, side = session(); steps = M["steps"]; bid = M["baseline"]
    ids = [steps[s] for s in ("PM_sit", "PM_lie", "PM_E")] + [bid]
    segs, data, _ = ts.load(side_p, sorted(set(ids))); R = step_rssi(side, side_p)
    print("S9.2. WHY ORANGE SEES A PERSON LYING IN ROOM B (exploratory; plan 558549a)")
    O, Wt = DX.DOOR["orange"], DX.DOOR["white"]
    drawn = [(round(3.5 - 0.2 - w, 2), w) for w in (1.6, 2.0)]
    print("\n(a) The two-leg model (D-x script's frame: walls, DOOR, PINK0 unchanged; 3D distances), orange minus white, median over spots then bed variants")
    model = {}
    for label, beds in (("the D-x script's four bed variants", DX.BEDS), ("the bed drawn in the north part (north edge 0.2 m from the Room B/C wall)", drawn)):
        for posture, spots in (("lying", DX.lie_spots), ("sitting", DX.sit_spots)):
            o = DX.med([DX.med([DX.v(p, O, DX.PINK0) for p in spots(b)]) for b in beds]); w = DX.med([DX.med([DX.v(p, Wt, DX.PINK0) for p in spots(b)]) for b in beds])
            model[(label, posture)] = o - w
            print(f"  {label}, {posture}: orange {o:+.1f} dB, white {w:+.1f} dB, difference {o - w:+.1f} dB")
    print("  distances to the chest spots (drawing bed): " + ", ".join(f"y {p[1]:.1f}: orange {DX.d3(p, O):.2f} m, white {DX.d3(p, Wt):.2f} m" for p in DX.lie_spots(DX.DRAWING_BED)[::3]))
    print("  walls on the leg to the chest (drawing bed, y 2.2): orange " + f"{DX.walls((-0.55, 2.2, 0.85), O):.0f} dB, white {DX.walls((-0.55, 2.2, 0.85), Wt):.0f} dB")
    E = {tx: [] for tx in (1, 2, 3)}
    for i in (steps["PM_E"], bid):
        g = segs[i]
        for a in np.arange(g["t_start"] + 60.0, g["t_stop"] - 8.0, 8.0):
            for tx in (1, 2, 3): E[tx].append(link_vals(data[i].get(tx), a, a + 8.0))
    zst = {tx: {k: ts.rob([v[k] for v in E[tx]]) for k in ("fast", "slow")} for tx in (1, 2, 3)}
    for s, posture in (("PM_sit", "sitting"), ("PM_lie", "lying")):
        i = steps[s]; g = segs[i]; Po, Pw = R[i].get(1, np.nan), R[i].get(2, np.nan); dpen = pen(Po) - pen(Pw)
        cue, ctl = [], []
        for c in ts.PM_CUES:
            A = g["t_start"] + c
            if A + 18.0 > g["t_stop"]: continue
            cue.append({tx: link_vals(data[i].get(tx), A - 2.0, A + 6.0) for tx in (1, 2, 3)}); ctl.append({tx: link_vals(data[i].get(tx), A + 10.0, A + 18.0) for tx in (1, 2, 3)})
        emp = [{tx: E[tx][j] for tx in (1, 2, 3)} for j in range(len(E[1]))]
        def dd(W, k): return float(np.median([mdb(w[1][k]) - mdb(w[2][k]) for w in W]))
        for label in ("the D-x script's four bed variants", "the bed drawn in the north part (north edge 0.2 m from the Room B/C wall)"):
            fc = model[(label, posture)] - dpen
            print(f"  {posture}, {label}: forecast orange minus white = model {model[(label, posture)]:+.1f} - noise penalty difference {dpen:+.1f} (RSSI orange {Po:.0f}, white {Pw:.0f}) = {fc:+.1f} dB")
        mf, ms = dd(cue, "fast"), dd(cue, "slow")
        fc = model[("the D-x script's four bed variants", posture)] - dpen
        print(f"    measured (median over {len(cue)} cue windows): fast {mf:+.1f} dB [planned]; slow {ms:+.1f} dB [POST HOC]; control windows fast {dd(ctl, 'fast'):+.1f}, slow {dd(ctl, 'slow'):+.1f}; empty windows fast {dd(emp, 'fast'):+.1f}, slow {dd(emp, 'slow'):+.1f}")
        print(f"    forecast met (|measured - forecast| <= 3.7 dB, D-x script's beds): fast {'yes' if abs(mf - fc) <= 3.7 else 'NO'} ({mf - fc:+.1f}); slow [post hoc] {'yes' if abs(ms - fc) <= 3.7 else 'NO'} ({ms - fc:+.1f})")
        # (b) naming in the cue and control windows
        for lab, W in (("cue", cue), ("control", ctl)):
            sb = Counter(ROOM_OF[max((tx for tx in (1, 2, 3) if np.isfinite(w[tx]["fast"])), key=lambda tx: w[tx]["fast"])] for w in W)
            def z(w, tx): return max((w[tx][k] - zst[tx][k][0]) / max(zst[tx][k][1], 1e-9) for k in ("fast", "slow") if np.isfinite(w[tx][k]))
            zr = Counter(ROOM_OF[max((1, 2, 3), key=lambda tx: z(w, tx))] for w in W)
            print(f"    (b) {posture} {lab} windows: strongest board names " + ", ".join(f"{k} {v}" for k, v in sb.most_common()) + "; the zone rule (largest z over its own empty windows) names "
                  + ", ".join(f"{NAME[OWN[k]]}'s zone {v}" for k, v in zr.most_common()))
    print("\n  If a forecast was not met: D-x's comparison with the drawn bed (lying, sitting; median over spots and the two drawn widths)")
    cases = {"(a) normal: white on its door, pink at the hallway door": (Wt, DX.PINK0), "orange as it is (its door, pink at the hallway door)": (O, DX.PINK0),
             "(b) block D, pink across from the bed": (Wt, (-1.0, -0.05, 0.75)), "(b) block D, S30's spot": (Wt, (-2.2, -0.3, 0.75)),
             "D-x as forecast: white (0.05, 2.1, 0.9), pink (-2.0, -0.05)": ((0.05, 2.1, 0.9), (-2.0, -0.05, 0.75))}
    for name, (tx, rx) in cases.items():
        lie = DX.med([DX.med([DX.v(p, tx, rx) for p in DX.lie_spots(b)]) for b in drawn]); sit = DX.med([DX.med([DX.v(p, tx, rx) for p in DX.sit_spots(b)]) for b in drawn])
        print(f"    {name}: lying {lie:+.1f} dB, sitting {sit:+.1f} dB")
    print("\n(c) 21 December's still lying and sitting in Room B (no cues; from 60 s), against that night's own PM-style line (99th percentile of its empty 8 s windows)")
    p21 = ROOT / "phase1/data/2026-12-21_223210_session.json"; s21 = json.loads(p21.read_text())
    sg, dt, _ = ts.load(p21, [1, 2, 33, 5, 16, 7, 19])
    E21 = {tx: [] for tx in (1, 2, 3)}
    for i in (1, 2, 33):
        g = sg[i]
        for a in np.arange(g["t_start"] + 60.0, g["t_stop"] - 8.0, 8.0):
            for tx in (1, 2, 3): E21[tx].append(link_vals(dt[i].get(tx), a, a + 8.0))
    L21 = {tx: {k: float(np.percentile([v[k] for v in E21[tx] if np.isfinite(v[k])], 99)) for k in ("fast", "slow")} for tx in (1, 2, 3)}
    R21 = S8.rssi_medians(p21.with_name(s21["raw_file"]), [(i, sg[i]["t_start"], sg[i]["t_stop"]) for i in (1, 5, 16, 7, 19)])
    for lab, ids2 in (("lying (segments 5, 16)", (5, 16)), ("sitting (segments 7, 19)", (7, 19))):
        W = []
        for i in ids2:
            g = sg[i]
            for a in np.arange(g["t_start"] + 60.0, g["t_stop"] - 8.0 + 1e-9, 8.0): W.append({tx: link_vals(dt[i].get(tx), a, a + 8.0) for tx in (1, 2, 3)})
        sh = {tx: np.mean([(w[tx]["fast"] > L21[tx]["fast"]) or (w[tx]["slow"] > L21[tx]["slow"]) for w in W]) for tx in (1, 2, 3)}
        anyl = np.mean([any((w[tx]["fast"] > L21[tx]["fast"]) or (w[tx]["slow"] > L21[tx]["slow"]) for tx in (1, 2, 3)) for w in W])
        print(f"  {lab}: {len(W)} windows above the line: orange {sh[1]:.2f}, white {sh[2]:.2f}, yellow {sh[3]:.2f}, any {anyl:.2f}; RSSI in those steps: "
              + "; ".join(f"#{i} " + "/".join(f"{R21.get(i, {}).get(tx, np.nan):.0f}" for tx in (1, 2, 3)) for i in ids2))
    ee = np.mean([any((E21[tx][j]["fast"] > L21[tx]["fast"]) or (E21[tx][j]["slow"] > L21[tx]["slow"]) for tx in (1, 2, 3)) for j in range(len(E21[1]))])
    print(f"  21 December's own empty windows above the line on any link (in-sample): {ee:.2f} of {len(E21[1])}; baseline RSSI " + "/".join(f"{R21.get(1, {}).get(tx, np.nan):.0f}" for tx in (1, 2, 3)))


# ------------------------------------------------------------------ S9.3 a resting person found from natural movements
NIGHTS = {"2026-12-20_013941": ([1], [1]), "2026-12-20_020702": ([2], [2]), "2026-12-20_222340": ([1], [1]), "2026-12-21_223210": ([1], [1, 2, 33])}   # (baseline for z, line-setting recordings)
RATES = (10.0, 3.0, 1.0, 0.3)
STATS = ("white", "orange", "any")


def zwin(data, segs, i, a, b, ref):
    """per board s = max(z_fast, z_slow) on the night's own baseline scale; returns {1,2,3,'any'}"""
    out = {}
    for tx in (1, 2, 3):
        v = link_vals(data[i].get(tx), a, b); zz = [(v[k] - ref[tx][k][0]) / max(ref[tx][k][1], 1e-9) for k in ("fast", "slow") if np.isfinite(v[k])]
        out[tx] = max(zz) if zz else np.nan
    fin = [out[tx] for tx in (1, 2, 3) if np.isfinite(out[tx])]; out["any"] = max(fin) if fin else np.nan; out["white"] = out[2]; out["orange"] = out[1]
    return out


def ref_scale(data, segs, ids):
    vals = {tx: {"fast": [], "slow": []} for tx in (1, 2, 3)}
    for i in ids:
        g = segs[i]
        for a in np.arange(g["t_start"] + 60.0, g["t_stop"] - 8.0 + 1e-9, 4.0):
            for tx in (1, 2, 3):
                v = link_vals(data[i].get(tx), a, a + 8.0)
                for k in ("fast", "slow"):
                    if np.isfinite(v[k]): vals[tx][k].append(v[k])
    return {tx: {k: ts.rob(vals[tx][k]) for k in ("fast", "slow")} for tx in (1, 2, 3)}


def windows_of(data, segs, i, ref, step, a0=60.0):
    g = segs[i]; return [zwin(data, segs, i, a, a + 8.0, ref) for a in np.arange(g["t_start"] + a0, g["t_stop"] - 8.0 + 1e-9, step)]


def line_at(vals, R):
    x = np.sort(np.asarray([v for v in vals if np.isfinite(v)])); q = 1 - R / 450.0; n = len(x)
    if R / 450.0 >= 2.0 / n: return float(np.quantile(x, q)), False
    u = np.quantile(x, 0.9); exc = x[x > u] - u; beta = float(np.mean(exc)) if len(exc) else 0.0
    return float(u + beta * math.log(0.1 / (1 - q))), True


def cp(k, n):
    lo = hs.clopper_pearson(k, n) if hasattr(hs, "clopper_pearson") else (np.nan, np.nan); return lo


def part_3():
    M, side_p, side = session(); steps = M["steps"]; bid = M["baseline"]
    print("S9.3. HOW FAST A RESTING PERSON IS FOUND FROM NATURAL SMALL MOVEMENTS (exploratory; plan 558549a with clarification 4050bbb)")
    print("  score per 8 s window and board: s = max(z_fast, z_slow) on the night's own baseline scale; statistics: white alone, orange alone, any board. "
          "CM2 is not used on 8 s windows (32 blocks are too few for its regression on 12 other series).")
    setw = []; per_night = {}
    for stamp, (zids, lids) in NIGHTS.items():
        p = ROOT / f"phase1/data/{stamp}_session.json"; sg, dt, _ = ts.load(p, sorted(set(zids) | set(lids)))
        ref = ref_scale(dt, sg, zids); W = [w for i in lids for w in windows_of(dt, sg, i, ref, 4.0)]; setw += W; per_night[stamp] = len(W)
    segs, data, _ = ts.load(side_p, sorted(set(steps.values()) | {bid}))
    ref = ref_scale(data, segs, [bid]); Wb = windows_of(data, segs, bid, ref, 4.0); setw += Wb; per_night["2026-12-24_205425 (main step 2)"] = len(Wb)
    print(f"  line-setting windows (8 s every 4 s, from 60 s): {len(setw)} (" + ", ".join(f"{k} {v}" for k, v in per_night.items()) + ")")
    lines = {(st, R): line_at([w[st] for w in setw], R) for st in STATS for R in RATES}
    (HERE / "2026-12-25_s9_3_lines.json").write_text(json.dumps({f"{st}|{R}": lines[(st, R)] for st in STATS for R in RATES}, indent=1))
    print("  lines (z units; * = extrapolated by the exponential tail): " + "; ".join(f"{st}: " + ", ".join(f"R {R:g}/h {lines[(st, R)][0]:.1f}{'*' if lines[(st, R)][1] else ''}" for R in RATES) for st in STATS))
    held = [w for s in ("DM_E1", "DM_E2", "PM_E") for w in windows_of(data, segs, steps[s], ref, 8.0)]
    print(f"\n  HELD-OUT EMPTY (tonight's DM_E1, DM_E2, PM_E; 8 s windows every 8 s from 60 s): {len(held)} windows")
    pe = {}
    for st in STATS:
        cells = []
        for R in RATES:
            k = sum(w[st] > lines[(st, R)][0] for w in held); n = len(held); lo, hi = hs.clopper_pearson(k, n); pe[(st, R)] = k / n
            cells.append(f"R {R:g}/h: {k}/{n} (95 % {lo:.3f}-{hi:.3f})")
        print(f"    {st}: " + "; ".join(cells))
    # detection: cue and control windows
    seq = {}
    for s, posture in (("PM_sit", "sitting"), ("PM_lie", "lying")):
        i = steps[s]; g = segs[i]; types = ts.PM_TYPES[posture] * 3; S = []
        for c, typ in zip(ts.PM_CUES, types):
            A = g["t_start"] + c
            if A + 18.0 > g["t_stop"]: continue
            S.append(("cue", typ, zwin(data, segs, i, A - 2.0, A + 6.0, ref))); S.append(("ctl", typ, zwin(data, segs, i, A + 10.0, A + 18.0, ref)))
        seq[posture] = S
    print("\n  DETECTION: share of windows above each line (cue windows -2..+6 s; control windows +10..+18 s)")
    pm = {}
    for posture, S in seq.items():
        for st in STATS:
            cue = [w for k, t, w in S if k == "cue"]; ctl = [w for k, t, w in S if k == "ctl"]
            cells = []
            for R in RATES:
                L = lines[(st, R)][0]; a = np.mean([w[st] > L for w in cue]); b = np.mean([w[st] > L for w in ctl]); pm[(posture, st, R)] = (a, b)
                cells.append(f"R {R:g}/h: cue {a:.2f}, control {b:.2f}")
            print(f"    {posture}, {st}: " + "; ".join(cells))
        for R in (1.0, 0.3):
            per = []
            for typ in ts.PM_TYPES[posture]:
                ws = [w for k, t, w in S if k == "cue" and t == typ]
                per.append(f"{typ} " + "/".join(f"{sum(w[st] > lines[(st, R)][0] for w in ws)}" for st in STATS))
            print(f"      by kind at R {R:g}/h (white/orange/any, of 3): " + "; ".join(per))
    # large movements with known times
    print("\n  LARGE MOVEMENTS WITH KNOWN TIMES (largest any-board s in 8 s windows stepping 1 s)")
    gs, gl = segs[steps["PM_sit"]], segs[steps["PM_lie"]]
    spans = {"before PM_sit (walking in, sitting down; 60 s)": (gs["t_start"] - 60.0, gs["t_start"]), "between PM_sit and PM_lie (lying down)": (gs["t_stop"], gl["t_start"]),
             "after PM_lie (getting up, walking out; 60 s)": (gl["t_stop"], gl["t_stop"] + 60.0)}
    D = rawwin.load(side_p.with_name(side["raw_file"]), [(k, a, b) for k, (a, b) in spans.items()])
    lineA = {R: lines[("any", R)][0] for R in RATES}
    for k, (a, b) in spans.items():
        dd = {tx: hs.prep(*v, keep_complex=True) for tx, v in D.get(k, {}).items()}; tmp_data = {0: dd}; tmp_segs = {0: dict(t_start=a, t_stop=b)}
        ss = [zwin(tmp_data, tmp_segs, 0, x, x + 8.0, ref)["any"] for x in np.arange(a, b - 8.0 + 1e-9, 1.0)]
        mx = np.nanmax(ss) if ss else np.nan
        print(f"    {k}: largest s {mx:.1f}; above the lines R 10/3/1/0.3: " + "/".join("yes" if mx > lineA[R] else "no" for R in RATES) + f" (lines {', '.join(f'{lineA[R]:.1f}' for R in RATES)})")
    cue_mx = {posture: [w["any"] for k, t, w in S if k == "cue"] for posture, S in seq.items()}
    print("    for comparison, the cued movements' any-board s: " + "; ".join(f"{p} median {np.median(v):.1f}, largest {np.max(v):.1f}" for p, v in cue_mx.items()))
    # response length
    print("\n  RESPONSE LENGTH: consecutive 1 s window starts (8 s windows) with any-board s above the 10/h line, from the first above-line start within c-8..c+6 s")
    for s, posture in (("PM_sit", "sitting"), ("PM_lie", "lying")):
        i = steps[s]; g = segs[i]; L10 = lines[("any", 10.0)][0]; runs = []
        for c in ts.PM_CUES:
            A = g["t_start"] + c
            if A + 18.0 > g["t_stop"]: continue
            starts = np.arange(A - 8.0, A + 14.0 + 1e-9, 1.0); up = [zwin(data, segs, i, x, x + 8.0, ref)["any"] > L10 for x in starts]
            first = next((j for j, u in enumerate(up) if u and starts[j] <= A + 6.0), None)
            if first is None: runs.append(0); continue
            j = first
            while j < len(up) and up[j]: j += 1
            runs.append(j - first)
        print(f"    {posture}: median run {np.median(runs):.0f} s (IQR {np.percentile(runs, 25):.0f}-{np.percentile(runs, 75):.0f}); an instantaneous event gives about 8 s with 8 s windows; "
              f"a large movement in sleep lasts about 12 s (Ibrahim et al. 2023)")
    # operating curve
    Ms = (20, 60, 120, 300, 600, 1200); Ts = (5, 10, 20, 30); rng = np.random.default_rng(SEED)
    print("\n  OPERATING CURVE (k = 1, one decision window every 10 s; P(found within T) for one movement every M)")
    for posture, S in seq.items():
        cue = [w for k, t, w in S if k == "cue"]; ctl = [w for k, t, w in S if k == "ctl"]; base_seq = [(k, w) for k, t, w in S]
        for st in ("white", "orange", "any"):
            for R in RATES:
                L = lines[(st, R)][0]; pmv = np.mean([w[st] > L for w in cue]); pq_hi = np.mean([w[st] > L for w in ctl]); pq_lo = pe[(st, R)]
                fa_night = 2880 * pe[(st, R)]
                rows_i, rows_ii = [], []
                for M_ in Ms:
                    ci = []; cii = []
                    for T_ in Ts:
                        nwin = T_ * 6; mov = T_ * 60.0 / M_; nm = int(mov); f = mov - nm
                        def P(pq): return 1 - ((1 - f) + f * (1 - pmv)) * (1 - pmv) ** nm * (1 - pq) ** max(nwin - mov, 0)
                        ci.append(f"{P(pq_lo):.2f}-{P(pq_hi):.2f}")
                        # (ii) resampling: the real sequence (cue, control alternate; one slot = 20 s = 2 windows), keeping every (M/20)-th cue
                        keep = max(int(round(M_ / 20)), 1); hits = 0
                        for _ in range(400):
                            st0 = rng.integers(0, len(base_seq) // 2); found = False
                            for j in range(nwin):
                                slot = (st0 + j // 2); kind = "cue" if j % 2 == 0 else "ctl"
                                if kind == "cue" and (slot - st0) % keep == 0: w = base_seq[(2 * slot) % len(base_seq)][1]
                                else: w = ctl[rng.integers(0, len(ctl))]
                                if w[st] > L: found = True; break
                            hits += found
                        cii.append(f"{hits / 400:.2f}")
                    rows_i.append(f"M {M_:>4d} s: " + " ".join(ci)); rows_ii.append(f"M {M_:>4d} s: " + " ".join(cii))
                print(f"    {posture}, {st}, line R {R:g}/h ({'extrapolated' if lines[(st, R)][1] else 'empirical'}): cue share {pmv:.2f}, control share {pq_hi:.2f}, held-out empty share {pq_lo:.3f} "
                      f"-> false alarms per night (2,880 windows) {fa_night:.1f} (by the label: {0.8 * R * 8:.1f})")
                print(f"      (i) T = {', '.join(str(t) for t in Ts)} min, lower-upper: " + " | ".join(rows_i))
                print(f"      (ii) resampled: " + " | ".join(rows_ii))
    # the natural rate on 21 December
    print("\n  THE NATURAL RATE: 21 December's natural sitting and lying (no cues; from 60 s; that night's own z scale), share of 8 s windows above each line")
    p21 = ROOT / "phase1/data/2026-12-21_223210_session.json"; s21 = json.loads(p21.read_text())
    rest = [g for g in s21["segments"] if g.get("t_stop") and g.get("activity") in ("sitting", "lying") and not g.get("deleted")]
    sg, dt, _ = ts.load(p21, sorted({g["id"] for g in rest} | {1}))
    ref21 = ref_scale(dt, sg, [1])
    for act in ("sitting", "lying"):
        for room in ("Room A", "Room B", "Room C"):
            W = [w for g in rest if g["activity"] == act and g.get("place") == room for w in windows_of(dt, sg, g["id"], ref21, 8.0)]
            if not W: continue
            own = {"Room A": 3, "Room B": 2, "Room C": 1}[room]; stk = "white" if own == 2 else ("orange" if own == 1 else "any")
            print(f"    {act} in {room} ({len(W)} windows): own board ({NAME[own]}) " + ", ".join(f"R {R:g}: {np.mean([w[own] > lines[(stk, R)][0] for w in W]):.2f}" for R in RATES)
                  + " | any board " + ", ".join(f"R {R:g}: {np.mean([w['any'] > lines[('any', R)][0] for w in W]):.2f}" for R in RATES))
    print("    (own-board shares use the white line for white, the orange line for orange, and the any-board line for yellow, which has no line of its own here)")


# ------------------------------------------------------------------ S9.5 distance deeper
def pav_decreasing(x, y):
    o = np.argsort(x, kind="stable"); xs, ys = np.asarray(x, float)[o], -np.asarray(y, float)[o]
    blocks = [[v, 1.0] for v in ys]; i = 0
    while i < len(blocks) - 1:
        if blocks[i][0] > blocks[i + 1][0]:
            v = (blocks[i][0] * blocks[i][1] + blocks[i + 1][0] * blocks[i + 1][1]) / (blocks[i][1] + blocks[i + 1][1]); blocks[i] = [v, blocks[i][1] + blocks[i + 1][1]]; del blocks[i + 1]; i = max(i - 1, 0)
        else: i += 1
    fit = np.concatenate([[b[0]] * int(b[1]) for b in blocks]); return xs, -fit


def part_5():
    M, side_p, side = session(); steps = M["steps"]
    segs, data, _ = ts.load(side_p, sorted({i for s, i in steps.items() if s.startswith("DM") and s[2].isdigit()}))
    rows = S8.dm_rows(segs, data, steps)
    for r in rows:
        g = segs[r["seg"]]; r["three"] = [ts.fast_level(data[r["seg"]].get(tx), g["t_start"] + 10.0, g["t_start"] + 55.0) for tx in (1, 2, 3)]
    print("S9.5. DISTANCE, DEEPER (exploratory; plan 558549a)")
    print("\n(a) Continuous estimate: monotone (decreasing) fit of distance on level, leaving one round out; error in metres")
    allerr = []
    for room in ("Room A", "Room B", "Room C"):
        R = [r for r in rows if r["room"] == room]; err = []
        for rd in sorted({r["round"] for r in R}):
            tr = [r for r in R if r["round"] != rd]; xs, fit = pav_decreasing([r["level"] for r in tr], [ts.MARK_D[r["mark"]] for r in tr])
            for r in [x for x in R if x["round"] == rd]:
                pred = float(np.interp(np.clip(r["level"], xs[0], xs[-1]), xs, fit)); err.append(abs(pred - ts.MARK_D[r["mark"]]))
        allerr += err; print(f"  {room}: median error {np.median(err):.2f} m, mean {np.mean(err):.2f} m ({len(err)} steps)")
    print(f"  all rooms: median error {np.median(allerr):.2f} m, mean {np.mean(allerr):.2f} m; for scale, always answering 1.75 m gives a mean error of {np.mean([abs(ts.MARK_D[r['mark']] - 1.75) for r in rows]):.2f} m")
    print("\n(b) The three boards together (nearest centroid, each board scaled by the robust spread of its training values), leaving one round out")
    k3 = n3 = 0; conf = Counter()
    for room in ("Room A", "Room B", "Room C"):
        R = [r for r in rows if r["room"] == room]; kr = 0
        for rd in sorted({r["round"] for r in R}):
            tr = [r for r in R if r["round"] != rd]; X = np.array([r["three"] for r in tr]); sc = np.array([max(1.4826 * np.median(np.abs(X[:, j] - np.median(X[:, j]))), 1e-6) for j in range(3)])
            cen = {m: np.mean([np.array(r["three"]) / sc for r in tr if r["mark"] == m], axis=0) for m in MARKS}
            for r in [x for x in R if x["round"] == rd]:
                g = min(cen, key=lambda m: np.linalg.norm(np.array(r["three"]) / sc - cen[m])); kr += g == r["mark"]; k3 += g == r["mark"]; n3 += 1; conf[(room[-1] + r["mark"], g)] += 1
        print(f"  {room}: {kofn(kr, len(R))}")
    k1, n1, _ = loro(rows, "level")
    print(f"  all: three boards {kofn(k3, n3)}; own board alone (DM (b)) {kofn(k1, n1)}; confusion (three boards) " + ", ".join(f"{a}->{b}: {c}" for (a, b), c in sorted(conf.items())))
    print("\n(c) Window length: windows tiled from 10 s inside 10-55 s, each given the nearest per-mark level of the other rounds (step levels, 10-55 s)")
    for L in (5.0, 10.0, 20.0, 45.0):
        per = Counter(); tot = Counter()
        for r in rows:
            g = segs[r["seg"]]; d = data[r["seg"]].get(OWN[r["room"]]); cal = S8.levels_for(rows, r["room"], r["round"])
            for A, B in tiles(g, 10.0, 55.0, L):
                v = ts.fast_level(d, A, B); c = nearest(cal, v); per[r["room"]] += c == r["mark"]; tot[r["room"]] += 1
        print(f"  {L:.0f} s windows: all {kofn(sum(per.values()), sum(tot.values()))}; " + ", ".join(f"{rm[-1]} {kofn(per[rm], tot[rm])}" for rm in ("Room A", "Room B", "Room C")))
    print("\n(d) Each night's own percentile normalisation (label-free within the night)")
    kd = nd = 0
    for room in ("Room A", "Room B", "Room C"):
        R = [r for r in rows if r["room"] == room]; lv = np.array([r["level"] for r in R]); rk = ts.ranks(lv) / (len(lv) - 1)
        cls = ["1" if x > 2 / 3 else ("3" if x < 1 / 3 else "2") for x in rk]; k = sum(c == r["mark"] for c, r in zip(cls, R)); kd += k; nd += len(R)
        print(f"  tonight, {room} (tertiles of its {len(R)} steps): {kofn(k, len(R))}; confusion " + ", ".join(f"{a}->{b}: {c}" for (a, b), c in sorted(Counter((r['mark'], c) for c, r in zip(cls, R)).items())))
    print(f"  tonight, all: {kofn(kd, nd)}")
    before = json.loads(ts.BEFORE.read_text())["circles"]; k21 = 0
    for room in "ABC":
        c = {m: before[room][m]["fast"] for m in MARKS}; order = sorted(MARKS, key=lambda m: -c[m]); named = {m: str(j + 1) for j, m in enumerate(order)}
        k21 += sum(named[m] == m for m in MARKS); print(f"  21 December, Room {room}, by the circles' order: " + ", ".join(f"{m}->{named[m]}" for m in MARKS))
    print(f"  21 December, all: {k21}/9")
    print("\n(e) Room B: its six step levels and the marks DM (b) misses")
    B = [r for r in rows if r["room"] == "Room B"]
    for r in B: print(f"  {r['step']}: {r['level']:.3f}")
    kB, nB, cB = loro([r for r in rows if r["room"] == "Room B"], "level")
    print(f"  DM (b) in Room B: {kofn(kB, nB)}; true -> named " + ", ".join(f"{a}->{b}: {c}" for (a, b), c in sorted(cB.items())))
    print("  per-mark forecast (ff4ebce), Room B: from B2 and B3 the person-to-pink leg crosses only Room B's south wall (10 dB); from B1 it goes through the hallway (13-20 dB); "
          "'B's far drop shrinks to between -1 and +9 dB, and the order can break'")


# ------------------------------------------------------------------ S9.6 chart tables
def part_6():
    M, side_p, side = session(); steps = M["steps"]
    need = sorted({i for s, i in steps.items() if (s.startswith("DM") and s[2].isdigit()) or s in ("PM_sit", "PM_lie")})
    segs, data, _ = ts.load(side_p, need); rows = S8.dm_rows(segs, data, steps)
    print("S9.6. CHART DATA (exploratory; plan 558549a)")
    print("\n(1) Own board's fast level per room, mark and round (10-55 s); round 4 also its still minute (70-115 s)")
    print("  room mark  round1  round2  round3  round4  round4-still")
    for room in ("Room A", "Room B", "Room C"):
        for m in MARKS:
            cells = []
            for rd in (1, 2, 3, 4):
                r = next((x for x in rows if x["room"] == room and x["mark"] == m and x["round"] == rd), None); cells.append(f"{r['level']:.3f}" if r else "   -  ")
            r4 = next((x for x in rows if x["room"] == room and x["mark"] == m and x["round"] == 4), None)
            still = ts.fast_level(data[r4["seg"]].get(OWN[room]), segs[r4["seg"]]["t_start"] + 70.0, segs[r4["seg"]]["t_start"] + 115.0) if r4 else np.nan
            print(f"  {room[-1]}    {m}     " + "   ".join(cells) + f"   {still:.3f}" if r4 else f"  {room[-1]}    {m}     " + "   ".join(cells) + "      -")
    print("\n(2) Average response around a cue (mean over the 18 cues), dB of m minus the recording's median dB of m; fast: 2 s windows; slow [POST HOC]: 6 s windows; centred at 1 s steps")
    for s, posture in (("PM_sit", "sitting"), ("PM_lie", "lying")):
        i = steps[s]; g = segs[i]
        for stat, half in (("fast", 1.0), ("slow", 3.0)):
            med = {}
            for tx in (1, 2, 3):
                d = data[i].get(tx); allv = []
                for c0 in np.arange(g["t_start"] + half, g["t_stop"] - half, 1.0):
                    allv.append(mdb(ts.fast_level(d, c0 - half, c0 + half) if stat == "fast" else ts.slow_proj(d, c0 - half, c0 + half)[0]))
                med[tx] = np.nanmedian(allv)
            print(f"  {posture}, {stat} (t from the cue: " + " ".join(f"{k:+d}" for k in range(-4, 11)) + ")")
            for tx in (1, 2, 3):
                d = data[i].get(tx); curve = []
                for k in range(-4, 11):
                    vals = []
                    for c in ts.PM_CUES:
                        c0 = g["t_start"] + c + k
                        if c0 + half > g["t_stop"]: continue
                        vals.append(mdb(ts.fast_level(d, c0 - half, c0 + half) if stat == "fast" else ts.slow_proj(d, c0 - half, c0 + half)[0]) - med[tx])
                    curve.append(np.nanmean(vals))
                print(f"    {NAME[tx]:6s} " + " ".join(f"{x:+5.1f}" for x in curve))
    print("\n(3) Each link's median RSSI per step with the room visited: see S8g (phase1/analysis/2026-12-25_s8g_output.txt) and S9.1 (c)")
    print("(4) The operating curve: see S9.3 (phase1/analysis/2026-12-25_s9_3_output.txt)")
    print("(5) The three-class confusion tables: plan T's DM (b) (phase1/data/2026-12-24_205425_result_T.txt) and S8b (phase1/analysis/2026-12-25_s8b_output.txt)")


# ------------------------------------------------------------------ S9.8 the echo itself (POST HOC)
def subwin_cov_var(amp, seq, L=sns.FAST_PKTS, step=sns.FAST_STEP):
    """per 200-packet sub-window: the lag-1 autocovariance and the variance, each averaged over subcarriers (the code of the fast statistic, sw.subwindows, without its division)"""
    n = len(seq)
    if n < L: return np.array([]), np.array([])
    st = np.arange(0, n - L + 1, step); idx = st[:, None] + np.arange(L)[None, :]
    X = amp[idx]; q = seq[idx].astype(np.float64)
    X = X - X.mean(1, keepdims=True); tt = q - q.mean(1, keepdims=True); den = np.maximum((tt ** 2).sum(1), 1e-9)
    X = X - tt[:, :, None] * (np.einsum("sl,slk->sk", tt, X) / den[:, None])[:, None, :]
    var = (X ** 2).mean(1); pair = (np.diff(seq[idx], axis=1) == 1).astype(np.float64); npair = pair.sum(1)
    prod = np.einsum("sl,slk->sk", pair, X[:, :-1] * X[:, 1:]) / np.maximum(npair, 1)[:, None]
    ok = npair >= sns.FAST_MIN_PAIRS
    return prod.mean(1)[ok], var.mean(1)[ok]


def echo(d, A, B):
    t, seq, amp, _ = ts.sel(d, A, B); c, v = subwin_cov_var(amp, seq)
    return (float(np.median(c)), float(np.median(v - c))) if len(c) else (np.nan, np.nan)


def f2_of(F1, P): return 10 * np.log10(max(F1, 1e-9)) + P


def part_8():
    M, side_p, side = session(); steps = M["steps"]; bid = M["baseline"]
    ids = sorted({i for s, i in steps.items() if s.startswith("DM") and s[2].isdigit()} | {steps[s] for s in ("DM_E1", "DM_E2", "PM_E")} | {bid})
    segs, data, _ = ts.load(side_p, ids); rows = S8.dm_rows(segs, data, steps); R = step_rssi(side, side_p); rng = np.random.default_rng(SEED)
    for r in rows:
        g = segs[r["seg"]]; tx = OWN[r["room"]]; r["P"] = R.get(r["seg"], {}).get(tx, np.nan)
        r["F1"], _ = echo(data[r["seg"]].get(tx), g["t_start"] + 10.0, g["t_start"] + 55.0); r["F2"] = f2_of(r["F1"], r["P"]); r["odds"] = mdb(r["level"]) + r["P"]
    print("S9.8. THE ECHO ITSELF (POST HOC, suggested after S8g's sign; plan addendum e9e0e64). F1 = lag-1 autocovariance of the per-field-scaled amplitude (white noise drops out); "
          "F2 = 10 log10(F1) + the own board's RSSI (primary); the odds form dB(m) + RSSI beside it")
    print("\n  per step (level, F1, RSSI, F2):")
    for r in rows: print(f"    {r['step']:8s} level {r['level']:.3f}  F1 {r['F1']:.2e}  RSSI {r['P']:.0f}  F2 {r['F2']:+.1f}  odds {r['odds']:+.1f}")
    print("\n(i) Spearman of the deviation from the mark's mean against the own board's RSSI")
    for room in ("Room A", "Room B", "Room C"):
        Rr = [r for r in rows if r["room"] == room]; out = []
        for key in ("level", "F2", "odds"):
            mu = {m: np.mean([r[key] for r in Rr if r["mark"] == m]) for m in MARKS}; out.append(f"{key} {ts.spearman([r[key] - mu[r['mark']] for r in Rr], [r['P'] for r in Rr]):+.2f}")
        print(f"  {room}: " + ", ".join(out))
    print("\n(ii) DM (a) and DM (b) on each measure (Room C's reading with F2 is POST HOC)")
    for key in ("level", "F2", "odds"):
        line = []
        for room in ("Room A", "Room B", "Room C"):
            Rr = [r for r in rows if r["room"] == room and np.isfinite(r[key])]; rho, p = ts.perm_p([ts.MARK_D[r["mark"]] for r in Rr], [r[key] for r in Rr], rng)
            line.append(f"{room[-1]} rho {rho:+.2f} (p {p:.4f})")
        k, n, conf = loro(rows, key); cc = Counter(); [cc.update({(a[0], a[1] == b): c}) for (a, b), c in conf.items()]
        print(f"  {key}: DM (a) " + "; ".join(line) + f" | DM (b) {kofn(k, n)}: " + ", ".join(f"{rm} {cc[(rm, True)]}/{cc[(rm, True)] + cc[(rm, False)]}" for rm in "ABC"))
    print("\n(iii) The fair tests: 21 December's circles (own board, 10-55 s; the circles as plan T's --before code selects them)")
    import corrections
    old = ts.OLD; s21 = json.loads(old.read_text()); rep = corrections.replaced(corrections.load(old))
    cand = [g for g in s21["segments"] if not g.get("deleted") and g.get("mark") and g["id"] not in rep and g.get("place") in OWN]
    sg, dt, _ = ts.load(old, [g["id"] for g in cand]); R21 = S8.rssi_medians(old.with_name(s21["raw_file"]), [(g["id"], sg[g["id"]]["t_start"] + 10.0, sg[g["id"]]["t_start"] + 55.0) for g in cand])
    c21 = defaultdict(dict)
    for g0 in sorted(cand, key=lambda x: x["t_start"]):
        g = sg[g0["id"]]
        if g.get("activity") != "walking": continue
        room = g["place"]; m = g["mark"][1]; tx = OWN[room]; d = dt[g["id"]].get(tx)
        if d is None: continue
        lvl = ts.fast_level(d, g["t_start"] + 10.0, g["t_start"] + 55.0); F1, _ = echo(d, g["t_start"] + 10.0, g["t_start"] + 55.0); P = R21.get(g["id"], {}).get(tx, np.nan)
        c21[room][m] = dict(level=lvl, F2=f2_of(F1, P), odds=mdb(lvl) + P, P=P)
    for room in ("Room A", "Room B", "Room C"):
        c = c21[room]
        print(f"  {room}: RSSI " + " / ".join(f"{c[m]['P']:.0f}" for m in MARKS) + " | " + " | ".join(
            f"{key} " + " / ".join(f"{c[m][key]:+.3f}" if key == "level" else f"{c[m][key]:+.1f}" for m in MARKS) + f" (in order: {c['1'][key] > c['2'][key] > c['3'][key]})" for key in ("level", "F2", "odds")))
    print("  tonight's Room A keeps its 12 of 12? see (ii)")
    print("\n(iv) Portability, each measure in place of the fast level")
    for key in ("level", "F2", "odds"):
        allp = []
        for room in ("Room A", "Room B", "Room C"):
            oth = [r for r in rows if r["room"] != room]; cal = {m: float(np.mean([r[key] for r in oth if r["mark"] == m])) for m in MARKS}
            allp += [(r["mark"], nearest(cal, r[key])) for r in rows if r["room"] == room]
        xr = sum(a == b for a, b in allp)
        kn = sum(nearest({m: c21[r["room"]][m][key] for m in MARKS}, r[key]) == r["mark"] for r in rows)
        kb = 0
        for room in ("Room A", "Room B", "Room C"):
            cal = {m: float(np.mean([r[key] for r in rows if r["room"] == room and r["mark"] == m])) for m in MARKS}
            kb += sum(nearest(cal, c21[room][m][key]) == m for m in MARKS)
        kh = 0; nh = 0
        for rd in sorted({r["round"] for r in rows}):
            oth = [r for r in rows if r["round"] != rd]; house = {m: float(np.mean([r[key] for r in oth if r["mark"] == m])) for m in MARKS}
            for r in [x for x in rows if x["round"] == rd]: kh += nearest(house, r[key]) == r["mark"]; nh += 1
        print(f"  {key}: across rooms {xr}/30; 21 Dec -> tonight {kn}/30; tonight -> 21 Dec {kb}/9; one house-wide set (leave one round out) {kh}/{nh}")
    print("  CSI-Bench: its files hold CSI_amps only (232 x 500 x 1 per sample, no RSSI or level), so F2 cannot be formed there; not done")
    print("\n(v) The assumption: white packet noise relative to the signal (variance minus lag-1 autocovariance, mean over subcarriers, median over 2 s sub-windows) in tonight's nobody-home recordings")
    nob = [("main step 2", bid)] + [(s, steps[s]) for s in ("DM_E1", "DM_E2", "PM_E")]
    for tx in (1, 2, 3):
        pts = []
        for name, i in nob:
            g = segs[i]; _, wn = echo(data[i].get(tx), g["t_start"] + 60.0, g["t_stop"]); pts.append((R.get(i, {}).get(tx, np.nan), 10 * np.log10(wn) if wn > 0 else np.nan, name))
        ok = [(a, b) for a, b, _ in pts if np.isfinite(a) and np.isfinite(b)]
        sl = np.polyfit([a for a, _ in ok], [b for _, b in ok], 1)[0] if len(ok) >= 2 and np.ptp([a for a, _ in ok]) > 1 else np.nan
        print(f"  {NAME[tx]}: " + "; ".join(f"{n} RSSI {a:.0f}, noise {b:+.1f} dB" for a, b, n in pts) + f" -> slope {sl:+.2f} dB per dB (fixed share 0; receiver noise -1)")


# ------------------------------------------------------------------ S9.9 ringing
def part_9():
    M, side_p, side = session(); steps = M["steps"]; bid = M["baseline"]
    segs, data, _ = ts.load(side_p, sorted({bid, steps["PM_sit"], steps["PM_lie"]}))
    ref = ref_scale(data, segs, [bid]); g = segs[bid]; pv = {tx: [] for tx in (1, 2, 3)}
    for a in np.arange(g["t_start"] + 60.0, g["t_stop"] - 8.0 + 1e-9, 4.0):
        for tx in (1, 2, 3):
            v = link_vals(data[bid].get(tx), a, a + 8.0)
            if np.isfinite(v["proj"]): pv[tx].append(v["proj"])
    pref = {tx: ts.rob(pv[tx]) for tx in (1, 2, 3)}
    lf = HERE / "2026-12-25_s9_3_lines.json"; lines = json.loads(lf.read_text()) if lf.exists() else None
    L10 = lines["any|10.0"][0] if lines else np.nan
    print("S9.9. DOES THE SLOW STATISTIC RING AFTER A MOVEMENT? (exploratory; plan addendum e9e0e64)")
    print("  1. The code: each window's slow statistic and projection use only that window's own packets (ts.sel(d, A, B), 4 Hz blocks, high-pass by FFT inside the window), "
          "so a movement can only change windows that contain it; no state carries from one window to the next.")
    print(f"  2. Walking out before each Empty test (raw stream from the START press to 60 s after the start; 8 s windows stepping 1 s; 10 per hour line on any-board s = {L10:.1f})")
    for s in ("DM_E1", "DM_E2", "PM_E"):
        gg = [x for x in side["segments"] if x["id"] == steps[s]][0]; a0 = gg["t_start"] - (gg.get("delay") or 90.0); b0 = gg["t_start"] + 60.0
        D = rawwin.load(side_p.with_name(side["raw_file"]), [("w", a0, b0)]); dd = {tx: hs.prep(*v, keep_complex=True) for tx, v in D.get("w", {}).items()}
        tdat, tseg = {0: dd}, {0: dict(t_start=a0, t_stop=b0)}; S_, Pz = [], []
        for x in np.arange(a0, b0 - 8.0 + 1e-9, 1.0):
            S_.append((x - gg["t_start"], zwin(tdat, tseg, 0, x, x + 8.0, ref)["any"]))
            pz = [(link_vals(dd.get(tx), x, x + 8.0)["proj"] - pref[tx][0]) / max(pref[tx][1], 1e-9) for tx in (1, 2, 3)]; pz = [z for z in pz if np.isfinite(z)]; Pz.append(max(pz) if pz else np.nan)
        above = [t for t, v in S_ if v > L10]; last = max(above) if above else None
        after = [v for (t, v) in S_ if last is not None and t > last]
        ps = [(t, z) for (t, _), z in zip(S_, Pz)]; pmax_after = max([z for t, z in ps if last is not None and t > last + 8.0] or [np.nan])
        print(f"    {s}: last window above the line starts at {last:+.0f} s from the start (window ends {last + 8:+.0f} s)" if last is not None else f"    {s}: no window above the line")
        if last is not None:
            print(f"      after it: {sum(v > L10 for v in after)}/{len(after)} windows above; largest projection z more than one window after it: {pmax_after:.1f}; "
                  f"projection z per 5 s around it: " + " ".join(f"{t:+.0f}:{z:.0f}" for t, z in ps if abs(t - last) <= 20 and int(t) % 5 == 0))
    print("  3. The cue response curve (slow statistic, 6 s windows at 1 s steps, mean over the cues, dB of m minus the recording's median)")
    for s, posture in (("PM_sit", "sitting"), ("PM_lie", "lying")):
        i = steps[s]; g = segs[i]
        for tx in (1, 2, 3):
            d = data[i].get(tx); med = np.nanmedian([mdb(ts.slow_proj(d, c0 - 3.0, c0 + 3.0)[0]) for c0 in np.arange(g["t_start"] + 3.0, g["t_stop"] - 3.0, 1.0)])
            curve = []
            for k in range(-4, 19):
                vals = [mdb(ts.slow_proj(d, g["t_start"] + c + k - 3.0, g["t_start"] + c + k + 3.0)[0]) - med for c in ts.PM_CUES if g["t_start"] + c + k + 3.0 <= g["t_stop"]]
                curve.append(np.nanmean(vals))
            pk = int(np.nanargmax(curve)) - 4; back = next((k - 4 for k in range(pk + 4, len(curve)) if curve[k] <= 1.0), None)
            print(f"    {posture}, {NAME[tx]}: peak {np.nanmax(curve):+.1f} dB at {pk:+d} s; back within 1 dB at {back if back is not None else 'not within +18'} s; "
                  f"values from -4 to +18 s: " + " ".join(f"{x:+.0f}" for x in curve))
    print("  RULE (fixed in the addendum): the control windows (+10..+18 s) count as 'between movements' only if 2 shows the empty level within one window length of the last motion and 3 is back by +10 s.")


# ------------------------------------------------------------------ S9.10 a room for a resting person
def part_10():
    import corrections
    M, side_p, side = session(); steps = M["steps"]; bid = M["baseline"]
    print("S9.10. A ROOM FOR A RESTING PERSON, NO WALK FIRST (exploratory; plan addendum e9e0e64). 85 s windows; plain slow statistic per board, and its z over the night's baseline 85 s windows")
    def zref85(dt, sg, i):
        g = sg[i]; V = {tx: [] for tx in (1, 2, 3)}
        for a in np.arange(g["t_start"] + 60.0, g["t_stop"] - 85.0 + 1e-9, 5.0):
            for tx in (1, 2, 3):
                v = ts.slow_proj(dt[i].get(tx), a, a + 85.0)[0] if dt[i].get(tx) is not None else np.nan
                if np.isfinite(v): V[tx].append(v)
        return {tx: ts.rob(V[tx]) for tx in (1, 2, 3)}
    def name(dt, i, A, B, zr):
        v = {tx: ts.slow_proj(dt[i].get(tx), A, B)[0] if dt[i].get(tx) is not None else np.nan for tx in (1, 2, 3)}
        sb = ROOM_OF[max((tx for tx in v if np.isfinite(v[tx])), key=lambda tx: v[tx])]
        z = {tx: (v[tx] - zr[tx][0]) / max(zr[tx][1], 1e-9) for tx in v if np.isfinite(v[tx])}; zb = ROOM_OF[max(z, key=lambda tx: z[tx])]
        return sb, zb
    old = ts.OLD; s21 = json.loads(old.read_text()); rep = corrections.replaced(corrections.load(old))
    cand = [g for g in s21["segments"] if not g.get("deleted") and g["id"] not in rep and g["kind"] == "teach" and g.get("t_stop") and g["t_stop"] - g["t_start"] >= 115.0]
    sg, dt, _ = ts.load(old, sorted({g["id"] for g in cand} | {1})); zr21 = zref85(dt, sg, 1)
    res = defaultdict(lambda: [0, 0, 0, Counter(), Counter()])
    for g0 in cand:
        g = sg[g0["id"]]; act = g.get("activity"); room = g.get("place")
        if act not in ("standing", "sitting", "lying") or room not in OWN: continue
        sb, zb = name(dt, g["id"], g["t_start"] + 30.0, g["t_start"] + 115.0, zr21); r = res[(act, room)]
        r[0] += sb == room; r[1] += zb == room; r[2] += 1; r[3][sb] += 1; r[4][zb] += 1
    print("\n  21 December (one 85 s window per step, 30-115 s): strongest board on the slow statistic | largest z (zone)")
    for act in ("standing", "sitting", "lying"):
        tot = [0, 0, 0]
        for room in ("Room A", "Room B", "Room C"):
            r = res.get((act, room))
            if not r: continue
            tot = [tot[0] + r[0], tot[1] + r[1], tot[2] + r[2]]
            print(f"    {act} in {room}: strongest board {r[0]}/{r[2]} (named " + ", ".join(f"{k[-1]} {v}" for k, v in r[3].items()) + f") | zone {r[1]}/{r[2]} (named " + ", ".join(f"{k[-1]} {v}" for k, v in r[4].items()) + ")")
        print(f"    {act}, all rooms: strongest board {tot[0]}/{tot[2]}, zone {tot[1]}/{tot[2]}")
    segs, data, _ = ts.load(side_p, sorted({bid, steps["PM_sit"], steps["PM_lie"]})); zr = zref85(data, segs, bid); ref = ref_scale(data, segs, [bid])
    print("\n  tonight's PM (truth Room B; 85 s windows at 60-145, 145-230, 230-315, 315-400 s)")
    for s, posture in (("PM_sit", "sitting"), ("PM_lie", "lying")):
        i = steps[s]; g = segs[i]; out = [name(data, i, g["t_start"] + a, g["t_start"] + a + 85.0, zr) for a in (60.0, 145.0, 230.0, 315.0)]
        cue = defaultdict(list)
        for c in ts.PM_CUES:
            A = g["t_start"] + c
            if A + 6.0 > g["t_stop"]: continue
            w = zwin(data, segs, i, A - 2.0, A + 6.0, ref)
            for tx in (1, 2, 3): cue[tx].append(w[tx])
        cb = ROOM_OF[max((1, 2, 3), key=lambda tx: np.median(cue[tx]))]
        print(f"    {posture}: strongest board names " + ", ".join(f"{k[-1]} {v}" for k, v in Counter(o[0] for o in out).items()) + "; zone names " + ", ".join(f"{k[-1]} {v}" for k, v in Counter(o[1] for o in out).items())
              + f"; strongest cue response: {cb} (median cue s orange {np.median(cue[1]):.1f}, white {np.median(cue[2]):.1f}, yellow {np.median(cue[3]):.1f})")


if __name__ == "__main__":
    part = sys.argv[1] if len(sys.argv) > 1 else ""
    {"0": part_0, "1": part_1, "2": part_2, "3": part_3, "5": part_5, "6": part_6, "8": part_8, "9": part_9, "10": part_10}.get(part, lambda: print(__doc__))()
