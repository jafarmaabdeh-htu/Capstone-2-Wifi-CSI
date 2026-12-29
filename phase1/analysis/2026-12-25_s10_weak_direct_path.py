"""S10, "a weak direct path helps" (exploratory, POST HOC; plan docs/results/2026-12-25_s10_weak_direct_path_plan.md,
23691cf, committed before any of its numbers).

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-25_s10_weak_direct_path.py
"""
import contextlib, importlib.util, io, json, math, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m); return m
S9 = _load("s9", HERE / "2026-12-25_s9_part1_dig2.py"); S8, ts, sns, DX = S9.S8, S9.ts, S9.sns, S9.DX
mdb, pen, OWN, NAME = S9.mdb, S9.pen, S9.OWN, S9.NAME
import corrections  # noqa: E402


def slope(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); ok = np.isfinite(x) & np.isfinite(y)
    return float(np.polyfit(x[ok], y[ok], 1)[0]) if ok.sum() >= 2 and np.ptp(x[ok]) > 0 else np.nan


def dpen(P, h=0.5): return (pen(P + h) - pen(P - h)) / (2 * h)       # d(penalty)/dP; the pure reading's slope is -(1 + dpen) (dpen is negative)


def main():
    M, side_p, side = S9.session(); steps = M["steps"]; bid = M["baseline"]; R = S9.step_rssi(side, side_p)
    print("S10. A WEAK DIRECT PATH HELPS? (exploratory, POST HOC; plan 23691cf). P0 = -69 dBm; penalty(P) = 10 log10(1 + 10^((P0 - P)/10))")
    # ---- 0. the correction of S9.2 (a)
    print("\n0. S9.2 (a) DONE CONSISTENTLY: absolute echo = model value + the model's anchor level (orange -61, white -58 dBm); absolute noise = tonight's level + penalty")
    O, W = DX.DOOR["orange"], DX.DOOR["white"]; drawn = [(round(3.5 - 0.2 - w, 2), w) for w in (1.6, 2.0)]
    meas = {"lying": 5.4, "sitting": 1.9}; Pt = {"sitting": (R[steps["PM_sit"]][1], R[steps["PM_sit"]][2]), "lying": (R[steps["PM_lie"]][1], R[steps["PM_lie"]][2])}
    for label, beds in (("the D-x script's four beds", DX.BEDS), ("the drawn bed", drawn)):
        for posture, spots in (("lying", DX.lie_spots), ("sitting", DX.sit_spots)):
            vo = DX.med([DX.med([DX.v(p, O, DX.PINK0) for p in spots(b)]) for b in beds]); vw = DX.med([DX.med([DX.v(p, W, DX.PINK0) for p in spots(b)]) for b in beds])
            Eo, Ew = vo + DX.MEAS["orange"], vw + DX.MEAS["white"]; Po, Pw = Pt[posture]; No, Nw = Po + pen(Po), Pw + pen(Pw)
            f = (Eo - Ew) - (No - Nw); old = (vo - vw) - (pen(Po) - pen(Pw))
            print(f"  {label}, {posture}: absolute echoes orange - white {Eo - Ew:+.1f} dB; absolute noise orange - white {No - Nw:+.1f} dB (RSSI {Po:.0f} / {Pw:.0f}) "
                  f"-> forecast {f:+.1f} dB; measured {meas[posture]:+.1f} (slow, post hoc); off by {meas[posture] - f:+.1f} dB [S9.2's mixed-frame forecast was {old:+.1f}]")
    print("  earlier forecasts with a noise term: none (S30, S30b, S31, block D, D2, P3, D-x and the per-mark forecast compare relative values and keep a -69 dBm limit).")
    for name, before, after in (("D-x: white from the normal -58 to -67 dBm (D-x's own level)", -58.0, -67.0), ("D-x against block D: white -53 at block D's spot, -67 at D-x", -53.0, -67.0),
                                ("P3 (pink 3.3 m back): a link from -58 to -66 dBm (S30b's range)", -58.0, -66.0), ("P3: a link from -58 to -69 dBm (its acceptance limit)", -58.0, -69.0)):
        print(f"    {name}: the noise term grows by {pen(after) - pen(before):+.1f} dB, which a forecast in dB of m loses")
    # ---- (a) Room C
    ids = sorted({i for s, i in steps.items() if s.startswith("DM") and s[2].isdigit()} | {steps[s] for s in ("DM_E1", "DM_E2", "PM_E", "PM_sit", "PM_lie")} | {bid})
    segs, data, _ = ts.load(side_p, ids); rows = S8.dm_rows(segs, data, steps)
    for r in rows:
        g = segs[r["seg"]]; tx = OWN[r["room"]]; r["P"] = R.get(r["seg"], {}).get(tx, np.nan); F1, _ = S9.echo(data[r["seg"]].get(tx), g["t_start"] + 10.0, g["t_start"] + 55.0)
        r["db"] = mdb(r["level"]); r["F1"] = 10 * np.log10(max(F1, 1e-9)); r["F2"] = r["F1"] + r["P"]
    print("\n(a) ROOM C: slopes against orange's RSSI (dB per dB)")
    C = [r for r in rows if r["room"] == "Room C"]
    for m in "123":
        x = [r for r in C if r["mark"] == m]; Ps = [r["P"] for r in x]
        pure = np.mean([-(1 + dpen(P)) for P in Ps])
        print(f"  mark {m} (RSSI {min(Ps):.0f} to {max(Ps):.0f}): dB of m {slope(Ps, [r['db'] for r in x]):+.2f}; pure reading {pure:+.2f}; F1 {slope(Ps, [r["F1"] for r in x]):+.2f} (-1 if the echo held: the relative echo rises as the direct path falls); "
              f"F2 {slope(Ps, [r['F2'] for r in x]):+.2f} (0 if the echo held)")
    mu = {k: {m: np.mean([r[k] for r in C if r["mark"] == m]) for m in "123"} for k in ("db", "F1", "F2")}
    Ps = [r["P"] for r in C]
    print(f"  pooled within marks: dB of m {slope(Ps, [r['db'] - mu['db'][r['mark']] for r in C]):+.2f}; pure reading {np.mean([-(1 + dpen(P)) for P in Ps]):+.2f}; "
          f"F1 {slope(Ps, [r['F1'] - mu['F1'][r['mark']] for r in C]):+.2f}; F2 {slope(Ps, [r['F2'] - mu['F2'][r['mark']] for r in C]):+.2f}")
    print("  (all of Room C's steps lie at -68 to -78 dBm, at or below P0, where the pure reading expects a flat level if the echo held)")
    # ---- (b) 21 December's standing rounds
    print("\n(b) 21 DECEMBER'S TWO STANDING ROUNDS PER MARK: change in dB of m (own board's slow statistic, 10-55 s) against the change in its RSSI")
    old = ts.OLD; s21 = json.loads(old.read_text()); rep = corrections.replaced(corrections.load(old))
    cand = [g for g in s21["segments"] if not g.get("deleted") and g.get("mark") and g["id"] not in rep and g.get("place") in OWN]
    sg, dt, _ = ts.load(old, [g["id"] for g in cand]); R21 = S8.rssi_medians(old.with_name(s21["raw_file"]), [(g["id"], sg[g["id"]]["t_start"] + 10.0, sg[g["id"]]["t_start"] + 55.0) for g in cand])
    st = defaultdict(list)
    for g0 in sorted(cand, key=lambda x: x["t_start"]):
        g = sg[g0["id"]]
        if g.get("activity") != "standing": continue
        tx = OWN[g["place"]]; d = dt[g["id"]].get(tx)
        if d is None: continue
        st[(g["place"], g["mark"][1])].append((mdb(ts.slow_proj(d, g["t_start"] + 10.0, g["t_start"] + 55.0)[0]), R21.get(g["id"], {}).get(tx, np.nan), g["id"]))
    per = defaultdict(list)
    for (room, m), v in sorted(st.items()):
        if len(v) < 2: continue
        (a1, p1, i1), (a2, p2, i2) = v[0], v[1]; per[room].append((p2 - p1, a2 - a1))
        print(f"  {room} mark {m} ({NAME[OWN[room]]}): rounds {a1:+.1f} -> {a2:+.1f} dB of m at RSSI {p1:.0f} -> {p2:.0f} (change {a2 - a1:+.1f} dB for {p2 - p1:+.0f} dB)")
    for room, v in per.items():
        dp = [x for x, _ in v]; dm = [y for _, y in v]
        print(f"  {room}: RSSI changes {', '.join(f'{x:+.0f}' for x in dp)}; slope {slope(dp, dm) if np.ptp(dp) > 0 else float('nan'):+.2f} dB per dB")
    print("  yellow's two gain states: not identified from the per-step RSSI here (yellow's step medians differ by at most the values above)")
    # ---- (c) detectability in orange's states
    print("\n(c) DETECTABILITY: Room C steps against the empty recording with the nearest orange RSSI (45 s windows every 5 s from 60 s; distance in robust spreads)")
    emp = {}
    for name, i in (("main step 2", bid), ("PM_E", steps["PM_E"]), ("DM_E2", steps["DM_E2"]), ("DM_E1", steps["DM_E1"])):
        g = segs[i]; v = [ts.fast_level(data[i].get(1), a, a + 45.0) for a in np.arange(g["t_start"] + 60.0, g["t_stop"] - 45.0 + 1e-9, 5.0)]
        v = [x for x in v if np.isfinite(x)]; emp[name] = (R[i][1], *ts.rob(v), len(v))
    for name, (P, med, sp, n) in emp.items(): print(f"  {name}: orange {P:.0f} dBm, empty fast median {med:+.4f}, robust spread {sp:.4f} ({n} windows)")
    for r in C:
        ref = min(emp, key=lambda k: abs(emp[k][0] - r["P"])); P, med, sp, _ = emp[ref]
        print(f"  {r['step']:8s} (RSSI {r['P']:.0f}): level {r['level']:.3f}; against {ref} ({P:.0f}): {(r['level'] - med) / max(sp, 1e-9):+.0f} spreads")
    # ---- (d) the lying confound
    print("\n(d) THE LYING CONFOUND: slow statistic, 8 s windows, dB of m relative to each night's own line (99th percentile of its empty 8 s windows)")
    E = {tx: [] for tx in (1, 2, 3)}
    for i in (steps["PM_E"], bid):
        g = segs[i]
        for a in np.arange(g["t_start"] + 60.0, g["t_stop"] - 8.0, 8.0):
            for tx in (1, 2, 3): E[tx].append(ts.slow_proj(data[i].get(tx), a, a + 8.0)[0])
    Lt = {tx: float(np.percentile([x for x in E[tx] if np.isfinite(x)], 99)) for tx in (1, 2, 3)}
    gl = segs[steps["PM_lie"]]; cue = defaultdict(list); ctl = defaultdict(list)
    for c in ts.PM_CUES:
        A = gl["t_start"] + c
        if A + 18.0 > gl["t_stop"]: continue
        for tx in (1, 2):
            cue[tx].append(mdb(ts.slow_proj(data[steps["PM_lie"]].get(tx), A - 2.0, A + 6.0)[0]) - mdb(Lt[tx])); ctl[tx].append(mdb(ts.slow_proj(data[steps["PM_lie"]].get(tx), A + 10.0, A + 18.0)[0]) - mdb(Lt[tx]))
    sg2, dt2, _ = ts.load(old, [1, 2, 33, 5, 16]); E21 = {tx: [] for tx in (1, 2, 3)}
    for i in (1, 2, 33):
        g = sg2[i]
        for a in np.arange(g["t_start"] + 60.0, g["t_stop"] - 8.0, 8.0):
            for tx in (1, 2, 3): E21[tx].append(ts.slow_proj(dt2[i].get(tx), a, a + 8.0)[0])
    L21 = {tx: float(np.percentile([x for x in E21[tx] if np.isfinite(x)], 99)) for tx in (1, 2, 3)}
    R21b = S8.rssi_medians(old.with_name(s21["raw_file"]), [(i, sg2[i]["t_start"], sg2[i]["t_stop"]) for i in (5, 16)])
    still = defaultdict(list)
    for i in (5, 16):
        g = sg2[i]
        for a in np.arange(g["t_start"] + 60.0, g["t_stop"] - 8.0 + 1e-9, 8.0):
            for tx in (1, 2): still[tx].append(mdb(ts.slow_proj(dt2[i].get(tx), a, a + 8.0)[0]) - mdb(L21[tx]))
    for tx in (1, 2):
        P21 = np.mean([R21b[i][tx] for i in (5, 16)]); P24 = R[steps["PM_lie"]][tx]; shift = (P21 - P24) - (pen(P24) - pen(P21))
        within = np.mean([(-shift < x <= 0) for x in still[tx]]) if shift > 0 else 0.0
        print(f"  {NAME[tx]}: 21 Dec still lying (RSSI {P21:.0f}): median {np.median(still[tx]):+.1f} dB, above the line {np.mean([x > 0 for x in still[tx]]):.2f} of {len(still[tx])}; "
              f"tonight (RSSI {P24:.0f}) control windows median {np.median(ctl[tx]):+.1f} dB (above {np.mean([x > 0 for x in ctl[tx]]):.2f}), cue windows median {np.median(cue[tx]):+.1f} dB (above {np.mean([x > 0 for x in cue[tx]]):.2f}); "
              f"the pure reading's shift for the change of state {shift:+.1f} dB; 21 Dec windows within that shift below the line {within:.2f}")
    # ---- (e) practice
    print("\n(e) PRACTICE: packet loss against orange's RSSI per step tonight")
    pts = [(R.get(g["id"], {}).get(1, np.nan), g["links"]["1"]["loss"], g["plan_step"]) for g in side["segments"] if g.get("t_stop")]
    for lo, hi in ((-64, -60), (-70, -65), (-75, -71), (-82, -76)):
        sel = [l for p, l, _ in pts if lo <= p <= hi]
        if sel: print(f"  orange {lo} to {hi} dBm: {len(sel)} steps, loss median {np.median(sel):.1f} %, largest {max(sel):.1f} %")
    w = min(pts, key=lambda x: x[0]); print(f"  the weakest step: {w[2]} at {w[0]:.0f} dBm, orange's loss {w[1]:.1f} %")
    print("  the -69 dBm limit comes from the noise model (S21; S30b: 'below it the receiver's own noise is no longer a small share'), not from packet loss")


if __name__ == "__main__":
    main()
