"""ROOM A BLIND SCORER, one board (27 December 2026; written before any recording of the Room A test).

Orange's and white's antennas were found cut on 27 December at 07:55, before any recording: only yellow (TX3, on Room
A's door) still reaches pink. The registered test (pre-registration docs/results/2026-12-26_blind_test_preregistration.md)
needs all three boards, so it becomes a Room A test on yellow alone. This scorer is the frozen scorer of 26 December
(2026-12-26_blind_scorer.py, imported unchanged and never edited) with yellow alone:
  - the still statistic: the frozen proj_r's value for yellow, on yellow's own 4 Hz blocks (at least 40) instead of the
    blocks all three boards share (the frozen code takes each board's value on its own; only the block times were shared);
  - the fast level: yellow's only;
  - the line: the frozen line's form (the highest window of 70 s, every 10 s from 30 s) over yellow's values in
    24 December's four truly empty recordings and the session's own empty-house recording (main 2);
  - STAND_CUT and HOUSE_CUT: the frozen scorer's own constants, computed by its unchanged code (0.5157, 0.2178);
  - the answer: the frozen answer() unchanged. With one board every "present" answer names Room A: the room is not tested;
  - distance: Room A's set-up walk (SW_A), the frozen rule 5.5.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-27_roomA_scorer.py --dry-run           the acceptance test
    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-27_roomA_scorer.py EXPORT_DIR           the session's answers
    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-27_roomA_scorer.py EXPORT_DIR --out F   (tests only)
"""
import contextlib, hashlib, importlib.util, io, json, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
FROZEN = HERE / "2026-12-26_blind_scorer.py"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m
    with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(m)
    return m


bs = _load("bs", FROZEN); ts, sns, S6 = bs.ts, bs.sns, bs.S6
TX = 3                                     # yellow, on Room A's door
ROOM = "Room A"
ANSWERS = HERE / "2026-12-27_roomA_answers.json"


# ------------------------------------------------------------------ the one-board statistics
def proj_r1(data_i, A, B):
    """yellow's projection lag-1 r (the frozen proj_r's formula) on yellow's own 4 Hz blocks; None below 40 blocks"""
    d = data_i.get(TX)
    if d is None: return None
    t, seq, amp, _ = ts.sel(d, A, B); idx, X = S6.blocks_idx(t, amp, A, B)
    if len(idx) < 40: return None
    return {TX: float(sns.lag1_mean(sns.highpass(X @ sns.B3)))}


def fast1(data_i, A, B):
    return {TX: (ts.fast_level(data_i[TX], A, B) if TX in data_i else np.nan)}


def values1(data_i, g, a, b):
    A, B = g["t_start"] + a, g["t_start"] + b
    return dict(fast=fast1(data_i, A, B), r=proj_r1(data_i, A, B))


def line_from1(recs, L):
    """the frozen line_from with yellow alone: the highest projection value (dB) over windows of L s, every 10 s from 30 s"""
    vals = []
    for g, d in recs:
        for A, B in bs.tiles(g, L, bs.LINE_FROM, bs.LINE_STEP):
            r = proj_r1(d, A, B)
            if r is None: continue
            vals.append(bs.mdb(r[TX]))
    vals = [v for v in vals if np.isfinite(v)]
    return (max(vals) if vals else np.nan), len(vals)


def fmt1(v):
    p = f"{bs.mdb(v['r'][TX]):+.1f}" if v["r"] else "n/a"
    return f"yellow: fast {v['fast'][TX]:+.3f}, proj dB {p}"


# ------------------------------------------------------------------ the session
def score(export_dir, out_path=None):
    E = Path(export_dir).resolve()
    if "_key" in E.name or not (E / "trials.json").exists() or not (E / "given.json").exists():
        print("STOP: give the blind export folder (trials.json, given.json); never the key folder"); sys.exit(2)
    tj, gj = json.loads((E / "trials.json").read_text()), json.loads((E / "given.json").read_text())
    serials = [g["id"] for g in tj["segments"]]; named = {g["name"]: g["id"] for g in gj["segments"]}
    tsegs, tdata, _ = ts.load(E / "trials.json", serials)
    gsegs, gdata, _ = ts.load(E / "given.json", sorted(named.values()))
    if "main 2" not in named: print("STOP: the export has no baseline (main 2)"); sys.exit(2)
    print("ROOM A BLIND SCORER, one board (yellow), 27 December 2026. The window: 30-100 s.")
    nulls = bs.null24() + [(gsegs[named["main 2"]], gdata[named["main 2"]])]
    line, nw = line_from1(nulls, bs.LINE_LEN)
    scut, _, _ = bs.stand_cut(verbose=True); hcut, _ = bs.house_cut(verbose=True)
    walks = {}
    if "SW_A" in named:
        i = named["SW_A"]; walks[ROOM] = bs.walk_subwindows(gsegs[i], gdata[i].get(TX))
    print(f"  LINE {line:+.2f} dB from {nw} windows of 70 s (yellow: 24 December's four truly empty recordings and the session's baseline)")
    mv = walks.get(ROOM)
    if mv is None: print("  Room A: no set-up walk (the house cut is used)")
    else:
        txt = f"cuts {np.quantile(mv, bs.HI_Q):.3f} / {np.quantile(mv, bs.LO_Q):.3f}" if len(mv) >= bs.MIN_SUB else "FEWER THAN 10: the house cut is used"
        print(f"  Room A set-up walk SW_A: {len(mv)} moving sub-windows; {txt}")
    short_lines = {L: line_from1(nulls, L)[0] for L in (30.0, 60.0)}
    print(f"  descriptive lines: 30 s {short_lines[30.0]:+.2f} dB, 60 s {short_lines[60.0]:+.2f} dB")
    rows = []
    for k in serials:
        g, d = tsegs[k], tdata[k]
        v = values1(d, g, *bs.WIN); a = bs.answer(v, line, scut, walks, hcut)
        short = {f"{int(x)}-{int(y)} s": bs.answer(values1(d, g, x, y), short_lines[y - x], scut, walks, hcut) for x, y in bs.SHORT}
        quart = {f"{int(x)}-{int(y)} s": bs.answer(values1(d, g, x, y), short_lines[30.0], scut, walks, hcut)["presence"] for x, y in bs.QUARTERS}
        rows.append(dict(serial=k, answer=a, values=bs.jv(v), short=short, quarters=quart))
        txt = ("NO ANSWER" if a["presence"] is None else a["presence"]) if a["presence"] != "present" else a["activity"] + (
            f" · {a['far_near']} / {a['class3'] or 'no class'} (secondary {a['far_near_secondary']})" if a["activity"] == "walking" else "")
        print(f"  serial {k:3d}: {txt}{'  PROBLEM: ' + a['problem'] if a['problem'] else ''}  | {fmt1(v)}")
    out = dict(description="Answers of the Room A blind scorer, one board (one per serial); written before the truth is joined.",
               scorer="phase1/analysis/2026-12-27_roomA_scorer.py",
               scorer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               frozen_scorer_sha256=hashlib.sha256(FROZEN.read_bytes()).hexdigest(),
               export_trials_sha256=hashlib.sha256((E / "trials.csi.txt").read_bytes()).hexdigest(),
               export_given_sha256=hashlib.sha256((E / "given.csi.txt").read_bytes()).hexdigest(),
               constants=dict(board=TX, window=bs.WIN, walk_cut=bs.WALK_CUT, line_db=line, line_windows=nw, stand_cut=scut, house_cut=hcut,
                              setup_walks={room: (dict(n=int(len(mv)), hi=float(np.quantile(mv, bs.HI_Q)), lo=float(np.quantile(mv, bs.LO_Q)))
                                                  if len(mv) >= bs.MIN_SUB else dict(n=int(len(mv)))) for room, mv in walks.items()},
                              short_lines={str(int(k)): v for k, v in short_lines.items()}),
               answers=rows)
    p = Path(out_path) if out_path else ANSWERS; p.write_text(json.dumps(out, indent=1) + "\n")
    print(f"\nwrote {p}: {len(rows)} answers. Commit it before the truth is joined.")


# ------------------------------------------------------------------ the acceptance test (on old recordings only)
def dry_run():
    print("ROOM A BLIND SCORER, ACCEPTANCE TEST: the one-board functions on old recordings (yellow alone)\n")
    ok = {}
    nulls = bs.null24(); line, nw = line_from1(nulls, bs.LINE_LEN)
    SIT, LIE, NUL = [3, 26], [12, 21], [1, 2, 33]             # 21 December, Room A, two-minute steps; the nobody-home recordings
    STAND, WALK = [9, 17, 29, 31], [6, 23]
    segs, data, _ = ts.load(bs.side(bs.S21), sorted(SIT + LIE + NUL + STAND + WALK))
    for i in SIT + LIE + STAND + WALK: assert segs[i]["place"] == ROOM, f"21 Dec #{i} is not in Room A"

    def above(ids):
        k = 0
        for i in ids:
            g = segs[i]; r = proj_r1(data[i], g["t_start"] + bs.WIN[0], g["t_start"] + bs.WIN[1]); k += bool(r) and bs.mdb(r[TX]) > line
        return k
    ks, kl, kn = above(SIT), above(LIE), above(NUL)
    ok["A1"] = abs(line - (-12.16)) < 0.01 and nw == 78 and (ks, kl, kn) == (1, 0, 0)
    print(f"A1 line {line:+.2f} dB from {nw} windows (record -12.16 from 78, the registered line's value); 21 Dec Room A sitting {ks}/2 (1), "
          f"lying {kl}/2 (0), nulls {kn}/3 (0): {'REPRODUCED' if ok['A1'] else 'DIFFERS'}")
    scut, _, _ = bs.stand_cut(verbose=True)

    def acts(ids):
        return [(i, bs.answer(values1(data[i], segs[i], *bs.WIN), line, scut, {}, 0.0)) for i in ids]
    W, S_, I_, L_ = acts(WALK), acts(STAND), acts(SIT), acts(LIE)
    kw = sum(a["activity"] == "walking" for _, a in W); kst = sum(a["activity"] == "standing" for _, a in S_)
    ksi = sum(a["activity"] == "sitting" for _, a in I_); kle = sum(a["presence"] == "empty" for _, a in L_)
    ok["A2"] = (kw, kst, ksi, kle) == (2, 3, 1, 2)
    print(f"A2 21 Dec Room A on 30-100 s: walking {kw}/2 (2), standing {kst}/4 (3), sitting {ksi}/2 (1), lying called empty {kle}/2 (2): "
          f"{'REPRODUCED' if ok['A2'] else 'DIFFERS'}")
    for lab, A in (("walking", W), ("standing", S_), ("sitting", I_), ("lying", L_)):
        print(f"   {lab}: " + "; ".join(f"#{i} {a['presence']}{(' ' + a['activity']) if a['activity'] else ''}" for i, a in A))
    hcut, rows = bs.house_cut(verbose=True)
    ok["A4"] = round(hcut, 3) == 0.218
    print(f"A4 HOUSE_CUT {hcut:.4f} (record 0.218, the frozen constant): {'REPRODUCED' if ok['A4'] else 'DIFFERS'}")
    M = json.loads(bs.T24_MAP.read_text()); steps = M["steps"]
    s24, d24, _ = ts.load(bs.ROOT / M["session"], [steps["DW_A_long"]])
    mv = bs.walk_subwindows(s24[steps["DW_A_long"]], d24[steps["DW_A_long"]].get(TX))
    cut = (round(float(np.quantile(mv, bs.HI_Q)), 3), round(float(np.quantile(mv, bs.LO_Q)), 3), len(mv))
    ra = [r for r in rows if r["room"] == ROOM]
    k13 = n13 = k4 = n4 = fnk = 0
    for r in ra:
        c3, lo, _ = bs.class3_of(r["level"], mv); right = c3 == {"1": "very close", "2": "close", "3": "far"}[r["mark"]]
        if r["round"] < 4: k13 += right; n13 += 1
        else: k4 += right; n4 += 1
        fnk += (r["level"] < lo) == (r["mark"] == "3")
    ok["A3"] = cut[:2] == (0.324, 0.154) and cut[2] == 99 and fnk == 12 and len(ra) == 12
    print(f"A3 Room A set-up walk cuts {cut[0]} / {cut[1]} ({cut[2]} moving sub-windows; record 0.324 / 0.154, 99); Room A DM steps "
          f"far against near {fnk}/{len(ra)} (12/12); three classes rounds 1-3 {k13}/{n13}, round 4 {k4}/{n4} (on record from this run): "
          f"{'REPRODUCED' if ok['A3'] else 'DIFFERS'}")
    # A5, descriptive: the walking rule on yellow alone over 24 December's DM steps (10-55 s), by room and mark
    ids = sorted({i for s, i in steps.items() if s.startswith("DM") and s[2].isdigit()})
    s2, d2, _ = ts.load(bs.ROOT / M["session"], ids)
    seen = {}
    for s, i in steps.items():
        if not (s.startswith("DM") and s[2].isdigit()): continue
        room, mark = s.split("_")[1][0], s.split("_")[1][1]; g = s2[i]
        f = ts.fast_level(d2[i][TX], g["t_start"] + bs.DM_WIN[0], g["t_start"] + bs.DM_WIN[1])
        seen.setdefault((room, mark), []).append(f > bs.WALK_CUT)
    print("A5 (descriptive) walking seen by yellow alone, 24 Dec DM steps, 10-55 s: "
          + "; ".join(f"{r}{m} {sum(v)}/{len(v)}" for (r, m), v in sorted(seen.items())))
    print(f"\nACCEPTANCE: {', '.join(f'{k} {chr(10003) if v else chr(10007)}' for k, v in sorted(ok.items()))} -> "
          f"{'ALL REPRODUCED' if all(ok.values()) else 'NOT ALL REPRODUCED: fix the scorer (never the rule) before the session is opened'}")
    print(f"Constants from old recordings: STAND_CUT {scut:.4f}; HOUSE_CUT {hcut:.4f}; 24 December's part of the line {line:+.2f} dB "
          f"(the session's baseline is pooled in at scoring time).")


if __name__ == "__main__":
    if "--dry-run" in sys.argv: dry_run()
    elif len(sys.argv) == 2: score(sys.argv[1])
    elif len(sys.argv) == 4 and sys.argv[2] == "--out": score(sys.argv[1], sys.argv[3])
    else: print(__doc__); sys.exit(2)
