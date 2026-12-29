"""BLIND SCORER, the blind test of 26 December 2026. Written from the pre-registration
docs/results/2026-12-26_blind_test_preregistration.md (c39b3b2, committed before any recording of the night), BEFORE
tonight's recordings are opened. Its acceptance test is --dry-run (the pre-registration's section 7, D1-D5; D6 is
2026-12-26_blind_export.py --test). It reads ONLY:
  - the blind export (EXPORT_DIR/trials.json + trials.csi.txt: serial numbers, packets, no labels, no times of day),
  - the given recordings (EXPORT_DIR/given.json + given.csi.txt: "main 2" = tonight's baseline, SW_A, SW_B, SW_C),
  - old recordings: 24 December's four truly empty recordings (the line), 24 December's DM steps (the house cut) and
    21 December's round-1 standing and sitting steps (the standing cut).
It never opens the export's key folder, the tester's list or tonight's session sidecar.

Rules (pre-registration section 5), one answer per trial from ONE window, 30-100 s after the trial's start:
  5.1 walking if the highest fast level of the three boards > 0.05
  5.2 else present if the any-board projection (dB of m) > LINE, else empty; LINE = the highest any-board projection over
      70 s windows every 10 s from 30 s in tonight's baseline and 24 December's segments 1, 20, 33, 40
  5.3 present and still: standing if the any-board projection r > STAND_CUT, else sitting (never lying); STAND_CUT =
      midway in r between the lowest round-1 standing and the highest round-1 sitting of 21 December (30-100 s)
  5.4 room: walking -> the highest fast board; still -> the highest projection board
  5.5 distance PRIMARY (walking answers): the named room's set-up walk, own-board fast sub-windows above 0.05 over its
      whole recording; >= 10 of them: very close above the 84.4th percentile, far below the 37.5th, close between;
      far against near = below the 37.5th; else the house cut for far against near and no three-class answer
  5.6 distance SECONDARY: far if the named room's own-board fast level < HOUSE_CUT (24 December's DM levels, S11's cut_of)
A counted trial always has all three boards; if a value still cannot be computed the trial gets no answer and is
reported (bug clause).

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-26_blind_scorer.py --dry-run          (acceptance test on 21 and 24 December)
    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-26_blind_scorer.py EXPORT_DIR         (tonight: writes the answers)
    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-26_blind_scorer.py EXPORT_DIR --out FILE   (tests: the answers elsewhere)
"""
import contextlib, hashlib, importlib.util, io, json, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m
    with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(m)
    return m


S6 = _load("s6c", HERE / "2026-12-24_s6c_common_mode.py"); ts, sns = S6.ts, S6.sns
sw = _load("sw", HERE / "2026-12-24_t_setup_walk.py")

WIN = (30.0, 100.0)                       # the one window (pre-registration section 4)
WALK_CUT = 0.05                           # 5.1
LINE_LEN, LINE_STEP, LINE_FROM = 70.0, 10.0, 30.0      # 5.2 (L4's form, c17ae3e)
OWN = dict(ts.OWN); ROOM_OF = {v: k for k, v in OWN.items()}        # Room A 3 (yellow), Room B 2 (white), Room C 1 (orange)
S24, S21 = "2026-12-24_205425", "2026-12-21_223210"
NULL24 = [1, 20, 33, 40]                  # 24 December's truly empty recordings: baseline, DM_E1, DM_E2, PM_E
R1 = {3, 4, 5, 6, 7, 8, 10, 11, 12, 14, 15, 29, 30}              # 21 December's round 1 (2026-12-23_c4.py, fig_activity_size)
HI_Q, LO_Q, MIN_SUB = sw.HI_Q, sw.LO_Q, 10                       # 5.5 (2026-12-24_t_setup_walk.py)
SW_OF = {"Room A": "SW_A", "Room B": "SW_B", "Room C": "SW_C"}
T24_MAP = ROOT / "phase1/data/2026-12-24_205425_stepmap_T.json"
DM_WIN = ts.MOVE                          # (10, 55): the DM steps' window on record (5.6, D3, D4)
SHORT = ((0.0, 30.0), (0.0, 60.0))        # descriptive (section 9): the first 30 s and the first 60 s
QUARTERS = ((0.0, 30.0), (30.0, 60.0), (60.0, 90.0), (90.0, 120.0))


def side(stamp): return ROOT / f"phase1/data/{stamp}_session.json"


def mdb(r):
    if r is None or not np.isfinite(r): return np.nan
    r = min(max(float(r), 1e-4), 1 - 1e-4); return 10 * np.log10(r / (1 - r))


# ------------------------------------------------------------------ the two statistics
def proj_r(data_i, A, B):
    """per board, the projection's lag-1 r on the 4 Hz blocks the three boards share: the code of S6.window_values
    (its raw_proj is mdb of this r); None if a board is missing or fewer than 40 shared blocks"""
    bl = {}
    for tx in (1, 2, 3):
        d = data_i.get(tx)
        if d is None: return None
        t, seq, amp, _ = ts.sel(d, A, B); bl[tx] = S6.blocks_idx(t, amp, A, B)
    common = np.intersect1d(np.intersect1d(bl[1][0], bl[2][0]), bl[3][0])
    if len(common) < 40: return None
    X = {tx: bl[tx][1][np.searchsorted(bl[tx][0], common)] for tx in (1, 2, 3)}
    return {tx: float(sns.lag1_mean(sns.highpass(X[tx] @ sns.B3))) for tx in (1, 2, 3)}


def fast_all(data_i, A, B):
    return {tx: (ts.fast_level(data_i[tx], A, B) if tx in data_i else np.nan) for tx in (1, 2, 3)}


def values(data_i, g, a, b):
    A, B = g["t_start"] + a, g["t_start"] + b
    return dict(fast=fast_all(data_i, A, B), r=proj_r(data_i, A, B))


def best(d):
    ok = {k: v for k, v in (d or {}).items() if v is not None and np.isfinite(v)}
    if not ok: return None, np.nan
    k = max(ok, key=ok.get); return k, ok[k]


def tiles(g, L, a0, step):
    out, a = [], g["t_start"] + a0
    while a + L <= g["t_stop"] + 1e-6: out.append((a, a + L)); a += step
    return out


def line_from(recs, L):
    """the highest any-board projection value (dB of m) over windows of L s, every 10 s from 30 s, in the recordings
    recs = [(segment, data)]; returns (line, number of windows)"""
    vals = []
    for g, d in recs:
        for A, B in tiles(g, L, LINE_FROM, LINE_STEP):
            r = proj_r(d, A, B)
            if r is None: continue
            vals.append(mdb(best(r)[1]))
    vals = [v for v in vals if np.isfinite(v)]
    return (max(vals) if vals else np.nan), len(vals)


# ------------------------------------------------------------------ the constants from old recordings
def null24():
    segs, data, _ = ts.load(side(S24), NULL24); return [(segs[i], data[i]) for i in NULL24]


def stand_cut(verbose=False):
    """5.3: midway in r between the lowest round-1 standing and the highest round-1 sitting of 21 December (30-100 s)"""
    from importlib import import_module  # noqa: F401
    segs, data, _ = ts.load(side(S21), sorted(R1))
    st, si = [], []
    for i in sorted(R1):
        g = segs[i]
        if g["kind"] != "teach" or g["activity"] not in ("standing", "sitting"): continue
        r = proj_r(data[i], g["t_start"] + WIN[0], g["t_start"] + WIN[1])
        if r is None: continue
        (st if g["activity"] == "standing" else si).append((i, best(r)[1]))
    cut = (min(v for _, v in st) + max(v for _, v in si)) / 2.0
    if verbose:
        print(f"  STAND_CUT from 21 December round 1: standing {', '.join(f'#{i} {v:.4f}' for i, v in st)}; "
              f"sitting {', '.join(f'#{i} {v:.4f}' for i, v in si)} -> cut {cut:.4f}")
    return cut, st, si


def dm_rows(segs, data, steps, win=DM_WIN):
    rows = []
    for s in ts.ORDER:
        if not (s.startswith("DM") and s[2].isdigit()) or s not in steps: continue
        p = ts.PLAN[s]; i = steps[s]; g = segs[i]; d = data[i].get(OWN[p["place"]])
        rows.append(dict(step=s, room=p["place"], mark=p["mark"][1], round=p["round"], seg=i,
                         level=ts.fast_level(d, g["t_start"] + win[0], g["t_start"] + win[1]) if d is not None else np.nan))
    return rows


def cut_of(rows):
    """S11's cut_of: midpoint of the mean mark-2 and the mean mark-3 levels"""
    m = {k: float(np.mean([r["level"] for r in rows if r["mark"] == k and np.isfinite(r["level"])])) for k in "23"}
    return (m["2"] + m["3"]) / 2.0


def house_cut(verbose=False):
    M = json.loads(T24_MAP.read_text()); steps = M["steps"]
    ids = sorted({i for s, i in steps.items() if s.startswith("DM") and s[2].isdigit()})
    segs, data, _ = ts.load(ROOT / M["session"], ids); rows = dm_rows(segs, data, steps); c = cut_of(rows)
    if verbose: print(f"  HOUSE_CUT from 24 December's {len(rows)} DM steps (own board, 10-55 s): {c:.4f}")
    return c, rows


def walk_subwindows(g, d):
    """5.5: the walk's own-board fast sub-windows over its whole recording, kept above 0.05"""
    if d is None: return np.array([])
    t, seq, amp, _ = ts.sel(d, g["t_start"], g["t_stop"]); r = sw.subwindows(amp, seq); return r[r > WALK_CUT]


def class3_of(level, mv):
    hi, lo = float(np.quantile(mv, HI_Q)), float(np.quantile(mv, LO_Q))
    return ("very close" if level > hi else "far" if level < lo else "close"), lo, hi


# ------------------------------------------------------------------ one answer
def answer(v, line_db, scut, walks, hcut):
    """v = values() of one window; walks = {room: kept sub-windows array}; returns the answer dict (pre-registration 5.1-5.7)"""
    out = dict(presence=None, activity=None, room=None, far_near=None, class3=None, far_near_secondary=None, fallback=None, problem=None)
    txf, bf = best(v["fast"])
    if txf is None: out["problem"] = "no fast level on any board"; return out
    if bf > WALK_CUT:
        room = ROOM_OF[txf]; own = v["fast"].get(OWN[room], np.nan)
        out.update(presence="present", activity="walking", room=room)
        if not np.isfinite(own): out["problem"] = "no own-board fast level"; return out
        out["far_near_secondary"] = "far" if own < hcut else "near"
        mv = walks.get(room)
        if mv is not None and len(mv) >= MIN_SUB:
            c3, lo, hi = class3_of(own, mv); out.update(class3=c3, far_near="far" if own < lo else "near")
        else:
            out.update(far_near=out["far_near_secondary"], class3=None, fallback="house cut (the walk had fewer than 10 moving sub-windows or is missing)")
        return out
    if v["r"] is None: out["problem"] = "no projection value (fewer than 40 shared blocks or a board missing)"; return out
    txr, br = best(v["r"])
    if not (mdb(br) > line_db): out.update(presence="empty"); return out
    out.update(presence="present", activity="standing" if br > scut else "sitting", room=ROOM_OF[txr])
    return out


def fmt_vals(v):
    f = ", ".join(f"{tx}:{v['fast'][tx]:+.3f}" for tx in (1, 2, 3))
    p = ", ".join(f"{tx}:{mdb(v['r'][tx]):+.1f}" for tx in (1, 2, 3)) if v["r"] else "n/a"
    return f"fast [{f}] proj dB [{p}]"


def jv(v):
    return dict(fast={str(k): (None if not np.isfinite(x) else round(float(x), 6)) for k, x in v["fast"].items()},
                proj_r=({str(k): round(float(x), 6) for k, x in v["r"].items()} if v["r"] else None),
                proj_db=({str(k): round(float(mdb(x)), 3) for k, x in v["r"].items()} if v["r"] else None))


# ------------------------------------------------------------------ tonight
def score(export_dir, out_path=None):
    E = Path(export_dir).resolve()
    if "_key" in E.name or not (E / "trials.json").exists() or not (E / "given.json").exists():
        print("STOP: give the blind export folder (trials.json, given.json); never the key folder"); sys.exit(2)
    tj, gj = json.loads((E / "trials.json").read_text()), json.loads((E / "given.json").read_text())
    serials = [g["id"] for g in tj["segments"]]; named = {g["name"]: g["id"] for g in gj["segments"]}
    tsegs, tdata, _ = ts.load(E / "trials.json", serials)
    gsegs, gdata, _ = ts.load(E / "given.json", sorted(named.values()))
    if "main 2" not in named: print("STOP: the export has no baseline (main 2)"); sys.exit(2)
    print("BLIND SCORER, 26 December 2026 (pre-registration c39b3b2). The window: 30-100 s.")
    nulls = null24() + [(gsegs[named["main 2"]], gdata[named["main 2"]])]
    line, nw = line_from(nulls, LINE_LEN)
    scut, _, _ = stand_cut(verbose=True); hcut, _ = house_cut(verbose=True)
    walks = {}
    for room, code in SW_OF.items():
        if code in named:
            i = named[code]; walks[room] = walk_subwindows(gsegs[i], gdata[i].get(OWN[room]))
    print(f"  LINE {line:+.2f} dB from {nw} windows of 70 s (24 December's four truly empty recordings and tonight's baseline)")
    for room in SW_OF:
        mv = walks.get(room)
        if mv is None: print(f"  {room}: no set-up walk"); continue
        txt = f"cuts {np.quantile(mv, HI_Q):.3f} / {np.quantile(mv, LO_Q):.3f}" if len(mv) >= MIN_SUB else "FEWER THAN 10: the house cut is used"
        print(f"  {room} set-up walk {SW_OF[room]}: {len(mv)} moving sub-windows; {txt}")
    short_lines = {L: line_from(nulls, L)[0] for L in (30.0, 60.0)}
    print(f"  descriptive lines: 30 s {short_lines[30.0]:+.2f} dB, 60 s {short_lines[60.0]:+.2f} dB")
    rows = []
    for k in serials:
        g, d = tsegs[k], tdata[k]
        v = values(d, g, *WIN); a = answer(v, line, scut, walks, hcut)
        short = {f"{int(x)}-{int(y)} s": answer(values(d, g, x, y), short_lines[y - x], scut, walks, hcut) for x, y in SHORT}
        quart = {f"{int(x)}-{int(y)} s": answer(values(d, g, x, y), short_lines[30.0], scut, walks, hcut)["presence"] for x, y in QUARTERS}
        rows.append(dict(serial=k, answer=a, values=jv(v), short=short, quarters=quart))
        txt = ("NO ANSWER" if a["presence"] is None else a["presence"]) if a["presence"] != "present" else f"{a['room']} · {a['activity']}" + (f" · {a['far_near']} / {a['class3'] or 'no class'} (secondary {a['far_near_secondary']})" if a["activity"] == "walking" else "")
        print(f"  serial {k:3d}: {txt}{'  PROBLEM: ' + a['problem'] if a['problem'] else ''}  | {fmt_vals(v)}")
    out = dict(description="Answers of the blind scorer (one per serial); written before the truth is joined. Pre-registration c39b3b2.",
               scorer="phase1/analysis/2026-12-26_blind_scorer.py",
               scorer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               export_trials_sha256=hashlib.sha256((E / "trials.csi.txt").read_bytes()).hexdigest(),
               export_given_sha256=hashlib.sha256((E / "given.csi.txt").read_bytes()).hexdigest(),
               constants=dict(window=WIN, walk_cut=WALK_CUT, line_db=line, line_windows=nw, stand_cut=scut, house_cut=hcut,
                              setup_walks={room: (dict(n=int(len(mv)), hi=float(np.quantile(mv, HI_Q)), lo=float(np.quantile(mv, LO_Q))) if len(mv) >= MIN_SUB else dict(n=int(len(mv))))
                                           for room, mv in walks.items()},
                              short_lines={str(int(k)): v for k, v in short_lines.items()}),
               answers=rows)
    p = Path(out_path) if out_path else HERE / "2026-12-26_blind_answers.json"; p.write_text(json.dumps(out, indent=1) + "\n")
    print(f"\nwrote {p}: {len(rows)} answers. Commit it before the truth is joined.")


# ------------------------------------------------------------------ the acceptance test (pre-registration section 7)
def dry_run():
    print("BLIND SCORER, ACCEPTANCE TEST (pre-registration c39b3b2, section 7): the scorer's own functions on old recordings\n")
    ok = {}
    # D1: the line from 24 December's truly empty windows; 21 December's sittings, lyings and nulls against it
    nulls = null24(); line, nw = line_from(nulls, LINE_LEN)
    SIT, LIE, NUL = [3, 7, 11, 19, 22, 26], [5, 8, 12, 16, 21, 25], [1, 2, 33]
    STAND, WALK = [4, 20, 24, 29, 30, 31], [6, 10, 14, 15, 23, 27, 28, 32]
    segs, data, _ = ts.load(side(S21), sorted(SIT + LIE + NUL + STAND + WALK))
    def above(ids):
        k = 0
        for i in ids:
            g = segs[i]; r = proj_r(data[i], g["t_start"] + WIN[0], g["t_start"] + WIN[1]); k += bool(r) and mdb(best(r)[1]) > line
        return k
    ks, kl, kn = above(SIT), above(LIE), above(NUL)
    ok["D1"] = abs(line - (-12.2)) < 0.05 and nw == 78 and (ks, kl, kn) == (6, 0, 0)
    print(f"D1 line {line:+.2f} dB from {nw} windows (record: -12.2 from 78); 21 Dec sitting {ks}/6 (6), lying {kl}/6 (0), nulls {kn}/3 (0): {'REPRODUCED' if ok['D1'] else 'DIFFERS'}")
    # D2: 21 December's two-minute steps on 30-100 s
    scut, st, si = stand_cut(verbose=True)
    def acts(ids):
        out = []
        for i in ids:
            g = segs[i]; v = values(data[i], g, *WIN); out.append((i, answer(v, line, scut, {}, 0.0)))
        return out
    W, S_, I_, L_ = acts(WALK), acts(STAND), acts(SIT), acts(LIE)
    kw = sum(a["activity"] == "walking" for _, a in W); kst = sum(a["activity"] == "standing" for _, a in S_); ksi = sum(a["activity"] == "sitting" for _, a in I_)
    kle = sum(a["presence"] == "empty" for _, a in L_)
    ok["D2"] = (kw, kst, ksi) == (8, 6, 6)
    print(f"D2 21 Dec on 30-100 s: walking {kw}/8 (8), standing {kst}/6 (6), sitting {ksi}/6 (6): {'REPRODUCED' if ok['D2'] else 'DIFFERS'}; "
          f"lying called empty {kle}/6 (the line of D1)")
    for lab, A in (("standing", S_), ("sitting", I_), ("lying", L_)):
        print(f"   {lab}: " + "; ".join(f"#{i} {a['presence']}{(' ' + a['activity']) if a['activity'] else ''}{(' ' + a['room']) if a['room'] else ''}" for i, a in A))
    # D5: the room by the strongest projection board (21 December's two-minute standing and sitting, 30-100 s)
    rs = sum(segs[i]["place"] == ROOM_OF[best(proj_r(data[i], segs[i]["t_start"] + 30, segs[i]["t_start"] + 100))[0]] for i in STAND)
    ri = sum(segs[i]["place"] == ROOM_OF[best(proj_r(data[i], segs[i]["t_start"] + 30, segs[i]["t_start"] + 100))[0]] for i in SIT)
    ok["D5"] = (rs, ri) == (5, 4)
    print(f"D5 room by the strongest projection board, 21 Dec: standing {rs}/6 (5), sitting {ri}/6 (4): {'REPRODUCED' if ok['D5'] else 'DIFFERS'}")
    # D3, D4: the set-up walk cuts and the DM classes (24 December, 10-55 s), the house cut
    hcut, rows = house_cut(verbose=True)
    ok["D4"] = round(hcut, 3) == 0.218
    print(f"D4 HOUSE_CUT {hcut:.4f} (record 0.218): {'REPRODUCED' if ok['D4'] else 'DIFFERS'}")
    M = json.loads(T24_MAP.read_text()); steps = M["steps"]
    s24, d24, _ = ts.load(ROOT / M["session"], [steps["DW_A_long"], steps["DW_C_long"]])
    walks = {"Room A": walk_subwindows(s24[steps["DW_A_long"]], d24[steps["DW_A_long"]].get(3)),
             "Room C": walk_subwindows(s24[steps["DW_C_long"]], d24[steps["DW_C_long"]].get(1))}
    cuts = {room: (round(float(np.quantile(mv, HI_Q)), 3), round(float(np.quantile(mv, LO_Q)), 3), len(mv)) for room, mv in walks.items()}
    k13 = n13 = k4 = n4 = 0; fn = {"Room A": [0, 0], "Room C": [0, 0]}
    for r in rows:
        if r["room"] not in walks: continue
        c3, lo, _ = class3_of(r["level"], walks[r["room"]]); right = c3 == {"1": "very close", "2": "close", "3": "far"}[r["mark"]]
        if r["round"] < 4: k13 += right; n13 += 1
        else: k4 += right; n4 += 1
        fn[r["room"]][0] += ((r["level"] < lo) == (r["mark"] == "3")); fn[r["room"]][1] += 1
    ok["D3"] = cuts["Room A"][:2] == (0.324, 0.154) and cuts["Room C"][:2] == (0.576, 0.266) and (k13, n13, k4, n4) == (14, 18, 5, 6) \
        and fn == {"Room A": [12, 12], "Room C": [11, 12]}
    print(f"D3 set-up walk cuts: Room A {cuts['Room A'][0]} / {cuts['Room A'][1]} ({cuts['Room A'][2]} moving sub-windows; record 0.324 / 0.154, 99), "
          f"Room C {cuts['Room C'][0]} / {cuts['Room C'][1]} ({cuts['Room C'][2]}; record 0.576 / 0.266, 120); DM three classes rounds 1-3 {k13}/{n13} (14/18), "
          f"round 4 {k4}/{n4} (5/6); far against near Room A {fn['Room A'][0]}/{fn['Room A'][1]} (12/12), Room C {fn['Room C'][0]}/{fn['Room C'][1]} (11/12): "
          f"{'REPRODUCED' if ok['D3'] else 'DIFFERS'}")
    # beside it (descriptive, not on record): the whole flow on 24 December's DM steps with tonight's rules on 10-55 s
    print(f"\nACCEPTANCE: {', '.join(f'{k} {chr(10003) if v else chr(10007)}' for k, v in sorted(ok.items()))} -> "
          f"{'ALL REPRODUCED' if all(ok.values()) else 'NOT ALL REPRODUCED: fix the scorer (never the rule) before tonight is opened'}")
    print(f"Constants for tonight from old recordings: STAND_CUT {scut:.4f}; HOUSE_CUT {hcut:.4f}; 24 December's part of the line {line:+.2f} dB "
          f"(tonight's baseline is pooled in at scoring time).")


if __name__ == "__main__":
    if "--dry-run" in sys.argv: dry_run()
    elif len(sys.argv) == 2: score(sys.argv[1])
    elif len(sys.argv) == 4 and sys.argv[2] == "--out": score(sys.argv[1], sys.argv[3])      # tests only: answers elsewhere
    else: print(__doc__); sys.exit(2)
