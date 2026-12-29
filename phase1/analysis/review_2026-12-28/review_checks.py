"""Review checks for the paper, AFTER THE FACT (28 December 2026). Plan: docs/results/2026-12-28_review_checks.md,
committed as 931c432 before this script was written or run. One script, one run. It imports the frozen code
unchanged and never edits it. TX3 only.

  C1  false alarms of the FIXED rule on empty-house signal that did not set its own line
  C5  the level beside a ratio of movement to noise (42 registered trials); raw r of the empty recordings of Sessions 3-6
  C6  the registered breathing criterion of Session 6 on Session 5's not-walking trials and on the empty recordings
  C7  standing at different places, Session 3, Room A (descriptive)
  C8  the strongest-board rule on Session 2's 12 blind walking tests

    caffeinate -i .venv-ml/bin/python -I phase1/analysis/review_2026-12-28/review_checks.py \
        > phase1/analysis/review_2026-12-28/review_checks_output.txt
"""
import contextlib, hashlib, importlib.util, io, json, platform, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; AN = HERE.parent; ROOT = AN.parents[1]; sys.path.insert(0, str(AN))
OUT = HERE / "review_checks.json"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m
    with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(m)
    return m


rc = _load("rc_score", AN / "2026-12-27_rc_score.py")          # loads the frozen chain: rb3b, ra, rs, bs, ts, sns, rb2, lr
ra, rs, bs, ts, sns, lr = rc.ra, rc.rs, rc.bs, rc.ts, rc.sns, rc.lr
S6m = bs.S6
TX = 3
FROZEN = ["2026-12-27_rc_score.py", "2026-12-27_roomA_scorer.py", "2026-12-26_blind_scorer.py", "2026-12-27_ra.py",
          "2026-12-27_rb1.py", "2026-12-25_l_resting.py", "2026-12-24_s6c_common_mode.py", "2026-12-23_t_tonight.py",
          "score_next_session.py", "score_helper_and_second_place.py", "2026-12-24_t_setup_walk.py", "rawwin.py"]
STAGE1 = json.loads((AN / "2026-12-28_rc_stage1.json").read_text())
SCUT = STAGE1["constants"]["stand_cut"]; HCUT = STAGE1["constants"]["house_cut"]      # the registered constants, as stored
KIND = {"empty": "empty", "walk": "walking", "stand": "standing", "sit": "sitting", "lie": "lying"}


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def side(stamp): return ROOT / f"phase1/data/{stamp}_session.json"
def rnd(x, k=6): return None if x is None or not np.isfinite(x) else round(float(x), k)


def load(stamp, ids):
    segs, data, _ = ts.load(side(stamp), sorted(set(ids))); return segs, data


def look_vals(d, g, a, b):
    """F1, raw r, level and the fixed answer pieces of one look [t_start + a, t_start + b) on TX3"""
    v = rs.values1(d, g, a, b); r = v["r"][TX] if v["r"] else None
    return v, dict(a=a, b=round(b, 2), F1=rnd(v["fast"][TX]), r=rnd(r), level_db=rnd(bs.mdb(r)) if r is not None else None)


def fixed(v, line):
    a = bs.answer(v, line, SCUT, {}, HCUT)
    if a["problem"] or a["presence"] is None: return "NO ANSWER"
    return "empty" if a["presence"] == "empty" else a["activity"]


def looks70(g):
    out, a, L = [], 30.0, g["t_stop"] - g["t_start"]
    while a + 70.0 <= L + 1e-6: out.append((a, a + 70.0)); a += 70.0
    return out


def power(d, g, a, b):
    """mean of P squared, P = the high-passed projected TX3 4 Hz series that r is computed from (None below 40 blocks)"""
    A, B = g["t_start"] + a, g["t_start"] + b
    t, seq, amp, _ = ts.sel(d, A, B); idx, X = S6m.blocks_idx(t, amp, A, B)
    if len(idx) < 40: return None
    P = sns.highpass(X @ sns.B3); return float(np.mean(P ** 2))


def r_of(d, g, A, B):
    r = rs.proj_r1({TX: d}, A, B); return None if r is None else r[TX]


res = dict(description="Review checks for the paper, after the fact (28 Dec 2026). Plan: docs/results/2026-12-28_review_checks.md "
                       "(931c432, committed before this script). TX3 only. Not blind.",
           plan_commit="931c432", script_sha256=sha(__file__), frozen_sha256={f: sha(AN / f) for f in FROZEN},
           environment=dict(python=platform.python_version(), numpy=np.__version__,
                            scipy=__import__("scipy").__version__, sklearn=__import__("sklearn").__version__),
           constants=dict(walk_cut=bs.WALK_CUT, stand_cut=SCUT, source="2026-12-28_rc_stage1.json constants (the registered values)"))
checks = {}

# ------------------------------------------------------------------ loading (each raw file once)
print("loading ...", file=sys.stderr)
S1a = load("2026-12-20_013941", [1]); S1b = load("2026-12-20_020702", [2])
S2 = load("2026-12-20_222340", list(range(1, 17)))
C7IDS = [9, 17, 29, 31, 34, 40, 44, 57, 60, 63]
S3 = load("2026-12-21_223210", [1, 2, 33] + C7IDS)
S4 = load("2026-12-24_205425", [1, 20, 33, 40])
K5 = json.loads((AN / "2026-12-27_roomA_key.json").read_text()); L5 = {e["trial"]: e for e in json.loads((AN / "2026-12-27_roomA_list.json").read_text())["trials"]}
K6 = json.loads((AN / "2026-12-28_rc_key.json").read_text()); L6 = {e["trial"]: e for e in json.loads((AN / "2026-12-27_rc_list.json").read_text())["trials"]}
T5 = {int(v["plan_step"][3:]): v["segment"] for v in K5["trials"].values()}; T6 = {int(v["plan_step"][3:]): v["segment"] for v in K6["trials"].values()}
S5 = load("2026-12-27_084520", [3] + list(T5.values())); S6s = load("2026-12-28_053714", [1] + list(T6.values()))
MAIN = {5: (S5, 3), 6: (S6s, 1)}
print("loaded", file=sys.stderr)


def piece(S, i): return S[0][i], S[1][i][TX]


# ------------------------------------------------------------------ C1
def score_piece(S, i, line, lineB=None, whole=False):
    g, d = S[0][i], S[1][i]
    looks = [(0.0, g["t_stop"] - g["t_start"])] if whole else looks70(g)
    rows = []
    for a, b in looks:
        v, row = look_vals(d, g, a, b); row["answer"] = fixed(v, line)
        if lineB is not None: row["answer_registered_line"] = fixed(v, lineB)
        rows.append(row)
    mins = sum(b - a for a, b in looks) / 60.0
    return dict(segment=i, plan_step=g.get("plan_step"), length_s=round(g["t_stop"] - g["t_start"], 1), minutes_scored=round(mins, 2),
                looks=rows, tx3_loss_pct=(g.get("links") or {}).get("3", {}).get("loss"))


def line_of(recs, L=70.0):
    ln, n = rs.line_from1(recs, L); return dict(db=rnd(ln), windows=n), ln


C1 = []
la, la_v = line_of([(S1a[0][1], S1a[1][1])]); lb, lb_v = line_of([(S1b[0][2], S1b[1][2])])
C1.append(dict(session=1, note="two 5-minute empty recordings of two page sessions; each scored against the other's line",
               runs=[dict(reference="2026-12-20_013941 #1", line=la, scored=[dict(file="2026-12-20_020702", **score_piece(S1b, 2, la_v))]),
                     dict(reference="2026-12-20_020702 #2", line=lb, scored=[dict(file="2026-12-20_013941", **score_piece(S1a, 1, lb_v))])]))
l2, l2_v = line_of([(S2[0][1], S2[1][1])], 60.0)
C1.append(dict(session=2, note="60 s tests: one look over the whole test, line from 60 s windows of #1 (nearest reading)",
               runs=[dict(reference="2026-12-20_222340 #1", line=l2, scored=[dict(file="2026-12-20_222340", **score_piece(S2, i, l2_v, whole=True)) for i in (9, 10, 16)])]))
l3, l3_v = line_of([(S3[0][1], S3[1][1])])
C1.append(dict(session=3, runs=[dict(reference="2026-12-21_223210 #1", line=l3, scored=[dict(file="2026-12-21_223210", **score_piece(S3, i, l3_v)) for i in (2, 33)])]))
l4, l4_v = line_of([(S4[0][1], S4[1][1])])
C1.append(dict(session=4, runs=[dict(reference="2026-12-24_205425 #1 (main 2)", line=l4, scored=[dict(file="2026-12-24_205425", **score_piece(S4, i, l4_v)) for i in (20, 33, 40)])]))
null24 = [(S4[0][i], S4[1][i]) for i in (1, 20, 33, 40)]
for sn, S, mid, bts, stamp, stored in ((5, S5, 3, (3, 14, 19, 22), "2026-12-27_084520", -12.156443373463565), (6, S6s, 1, (2, 12), "2026-12-28_053714", STAGE1["constants"]["line_db"])):
    lA, lA_v = line_of([(S[0][mid], S[1][mid])]); lB, lB_v = line_of(null24 + [(S[0][mid], S[1][mid])])
    checks[f"session{sn}_registered_line_recomputed_minus_stored_db"] = rnd(lB_v - stored, 9)
    T = T5 if sn == 5 else T6
    C1.append(dict(session=sn, runs=[dict(reference=f"{stamp} #{mid} (main 2)", line=lA, registered_line=lB,
                                          scored=[dict(file=stamp, trial=n, **score_piece(S, T[n], lA_v, lineB=lB_v)) for n in bts])]))
for s in C1:
    for run in s["runs"]:
        L = [lk for p in run["scored"] for lk in p["looks"]]; ne = [lk["answer"] for lk in L if lk["answer"] != "empty"]
        run["totals"] = dict(looks=len(L), minutes=round(sum(p["minutes_scored"] for p in run["scored"]), 2), not_empty=len(ne), answered=ne)
        if "registered_line" in run:
            nb = [lk["answer_registered_line"] for lk in L if lk["answer_registered_line"] != "empty"]
            run["totals"]["not_empty_registered_line"] = len(nb); run["totals"]["answered_registered_line"] = nb
res["C1"] = dict(sessions=C1, thresholds_set_by=[
    "Session 4's four empty recordings (#1, #20, #33, #40) set 24 Dec's part of the registered line of Sessions 5 and 6",
    "Session 5's and Session 6's main 2 entered their own registered lines; Session 6's main 2 also set its breathing threshold",
    "Session 2's #1 was the page's own live baseline in Session 2",
    "Session 3's empty recordings set no threshold of the fixed rules (checks D1/A1 only); the walking cut and STAND_CUT come from Session 3's person recordings"])

# ------------------------------------------------------------------ C5
C5t = []
for sn, (S, mid) in MAIN.items():
    gm, dm = piece(S, mid)
    pe = [power(dm, gm, a, b) for a, b in looks70(gm)]; pe = [p for p in pe if p is not None]; Pe = float(np.mean(pe))
    T, Lst = (T5, L5) if sn == 5 else (T6, L6)
    for n in sorted(T):
        g, d = piece(S, T[n]); A, B = g["t_start"] + 30.0, g["t_start"] + 100.0
        f1 = ts.fast_level(d, A, B); r = r_of(d, g, A, B); P = power(d, g, 30.0, 100.0); e = Lst[n]
        C5t.append(dict(session=sn, trial=n, round=e["round"], truth=KIND[e["kind"]], mark=(f"A{e['mark']}" if e.get("mark") and e["kind"] in ("walk", "stand") else None),
                        F1=rnd(f1), r=rnd(r), level_db=rnd(bs.mdb(r)), P_trial=rnd(P, 9), P_empty=rnd(Pe, 9), P_empty_looks=len(pe),
                        ratio_db=rnd(10 * np.log10(P / Pe), 3)))
T27 = json.loads((AN / "2026-12-27_rc_train27.json").read_text()); ref5 = {n: dict(zip(T27["features"], x)) for n, x in zip(T27["trial"], T27["X"])}
K6s = {int(v["plan_step"][3:]): int(s) for s, v in K6["trials"].items()}; ref6 = {a["serial"]: a["features"] for a in STAGE1["answers"]}
dif = []
for row in C5t:
    ref = ref5[row["trial"]] if row["session"] == 5 else ref6[K6s[row["trial"]]]
    dif += [abs(row["F1"] - ref["F1"]), abs(row["level_db"] - ref["F2"])]
checks["C5_recomputed_F1_and_level_vs_stored_max_abs_diff"] = rnd(max(dif), 9)
Er = []
for sn, (S, i) in ((3, (S3, 1)), (4, (S4, 1)), (5, (S5, 3)), (6, (S6s, 1))):
    g, d = piece(S, i); rr = [r_of(d, g, A, B) for A, B in bs.tiles(g, 70.0, 30.0, 10.0)]; rr = np.array([x for x in rr if x is not None])
    Er.append(dict(session=sn, segment=i, windows=int(len(rr)), mean_r=rnd(rr.mean()), sd_r=rnd(rr.std(ddof=1)), max_r=rnd(rr.max()),
                   max_level_db=rnd(bs.mdb(rr.max())), values=[rnd(x) for x in rr]))
res["C5"] = dict(trials=C5t, empty_recordings_r=Er)

# ------------------------------------------------------------------ C6
thr = {}
for sn, (S, mid) in MAIN.items():
    gm, dm = piece(S, mid); thr[sn] = float(max(s for s, _ in rc.empty_windows(gm, dm)))
checks["session6_breath_threshold_recomputed_minus_stored"] = rnd(thr[6] - STAGE1["constants"]["breath_empty_max_S1"], 9)
C6t = []
for n in sorted(T5):
    e = L5[n]
    if e["kind"] == "walk": continue
    g, d = piece(S5, T5[n]); f1 = ts.fast_level(d, g["t_start"] + 30.0, g["t_start"] + 100.0); bw = rc.breath_windows(d, g)
    yes = (f1 <= bs.WALK_CUT) and any(w is not None and rc.RATE[0] <= w[1] <= rc.RATE[1] and w[0] > thr[5] for w in bw)
    C6t.append(dict(trial=n, round=e["round"], truth=KIND[e["kind"]], F1=rnd(f1),
                    windows=[None if w is None else dict(S1=rnd(w[0], 3), rate_per_min=rnd(w[1], 2)) for w in bw], breathing=bool(yes)))
C6e = []
for sn, (S, mid) in MAIN.items():
    gm, dm = piece(S, mid); other = thr[6 if sn == 5 else 5]; a = gm["t_start"] + 60.0; rows = []
    while a + 60.0 <= gm["t_stop"] + 1e-6:
        X = lr.blocks5(dm[0], dm[2], a, a + 60.0)
        if X is None: rows.append(dict(start_s=round(a - gm["t_start"], 1), S1=None))
        else:
            s1, rate, _ = rc._rate(X @ sns.B3); inr = bool(rc.RATE[0] <= rate <= rc.RATE[1])
            rows.append(dict(start_s=round(a - gm["t_start"], 1), S1=rnd(s1, 3), rate_per_min=rnd(rate, 2), rate_in_12_22=inr,
                             above_own_threshold=bool(s1 > thr[sn]), above_other_day_threshold=bool(s1 > other),
                             yes_other_day=bool(inr and s1 > other)))
        a += 60.0
    C6e.append(dict(session=sn, own_threshold=rnd(thr[sn], 3), other_day_threshold=rnd(other, 3), looks=rows,
                    yes_against_other_day=sum(r.get("yes_other_day", False) for r in rows), rate_only_yes=sum(r.get("rate_in_12_22", False) for r in rows)))
res["C6"] = dict(note="after the fact: the criterion was fixed after Session 5, partly from Session 5's lying trials (RB-1)",
                 thresholds=dict(session5=rnd(thr[5], 3), session6=rnd(thr[6], 3)), session5_trials=C6t, empty_recordings=C6e)

# ------------------------------------------------------------------ C7
C7 = []
for i in C7IDS:
    g, d = piece(S3, i); L = g["t_stop"] - g["t_start"]; a, b = ((30.0, 100.0) if L >= 100.0 else (10.0, L))
    x = ra.feats(d, g, a, b)
    C7.append(dict(segment=i, mark=g.get("mark") or None, length_s=round(L, 1), look=[a, round(b, 2)], F1=rnd(x["F1"]), r=rnd(x["r"]),
                   level_db=rnd(x["F2"]), F3=rnd(x["F3"]), band_log10_shares=[rnd(v) for v in x["bands"]],
                   band_shares=[rnd(10 ** v) for v in x["bands"]], tx3_loss_pct=(g.get("links") or {}).get("3", {}).get("loss")))
res["C7"] = dict(note="descriptive; Session 3 (21 Dec), Room A, TX3; RB-2 used #29 and #31 in place of #9 and #17", bands_hz=ra.BANDS, rows=C7)

# ------------------------------------------------------------------ C8
C8 = []; ROOM = {1: "Room C", 2: "Room B", 3: "Room A"}
for i in [2, 3, 4, 5, 6, 7, 8, 11, 12, 13, 14, 15]:
    g = S2[0][i]; d = S2[1][i]
    f = {tx: (ts.fast_level(d[tx], g["t_start"], g["t_stop"]) if tx in d else np.nan) for tx in (1, 2, 3)}
    ok = {k: v for k, v in f.items() if np.isfinite(v)}; top = max(ok, key=ok.get)
    C8.append(dict(segment=i, start=g.get("start_wall"), truth=g.get("truth"), page_live_answer=g.get("predicted"),
                   fast={f"TX{k}": rnd(v) for k, v in f.items()}, highest_above_0_05=bool(ok[top] > bs.WALK_CUT), answer=ROOM[top],
                   right=ROOM[top] == g.get("truth"), loss_pct={f"TX{k}": v.get("loss") for k, v in (g.get("links") or {}).items()}))
res["C8"] = dict(rows=C8, right=sum(r["right"] for r in C8), of=len(C8), page_right=sum(r["page_live_answer"] == r["truth"] for r in C8),
                 note="no Hallway answer exists in this rule; the three hallway tests are wrong by construction")
res["consistency_checks"] = checks
OUT.write_text(json.dumps(res, indent=1) + "\n")

# ------------------------------------------------------------------ printed summary
print("REVIEW CHECKS (after the fact, 28 Dec 2026); plan 931c432; TX3 only\n")
print("C1 false alarms of FIXED on empty-house signal that did not set its own line")
for s in C1:
    for run in s["runs"]:
        t = run["totals"]
        print(f"  Session {s['session']}: reference {run['reference']}, line {run['line']['db']} dB ({run['line']['windows']} windows)"
              + (f", registered line {run['registered_line']['db']} dB ({run['registered_line']['windows']})" if "registered_line" in run else "")
              + f": {t['looks']} looks, {t['minutes']} min, not empty {t['not_empty']} {t['answered'] or ''}"
              + (f"; with the registered line {t['not_empty_registered_line']} {t['answered_registered_line'] or ''}" if "registered_line" in run else ""))
        for p in run["scored"]:
            print("      " + f"{p.get('file')} #{p['segment']}" + (f" trial {p['trial']}" if "trial" in p else "") + ": "
                  + "; ".join(f"{lk['a']:.0f}-{lk['b']:.0f} s {lk['answer']} (F1 {lk['F1']}, r {lk['r']}, {lk['level_db']} dB)" for lk in p["looks"]))
print("\nC5 the 42 trials: truth, raw r, level dB, movement-to-noise ratio dB (P_trial / P_empty)")
for r in C5t:
    print(f"  S{r['session']} t{r['trial']:2d} r{r['round']} {r['truth']:8s} {r['mark'] or '':2s} F1 {r['F1']:+.3f} r {r['r']:+.4f} level {r['level_db']:+7.2f} dB  ratio {r['ratio_db']:+7.2f} dB")
for e in Er:
    print(f"  empty recording Session {e['session']} #{e['segment']}: {e['windows']} windows, r mean {e['mean_r']}, sd {e['sd_r']}, max {e['max_r']} ({e['max_level_db']} dB)")
print("\nC6 breathing criterion; thresholds: Session 5 %.3f, Session 6 %.3f" % (thr[5], thr[6]))
for r in C6t:
    print(f"  S5 t{r['trial']:2d} {r['truth']:8s} F1 {r['F1']:+.3f} " + " | ".join("-" if w is None else f"S1 {w['S1']} rate {w['rate_per_min']}" for w in r["windows"]) + f" -> {'YES' if r['breathing'] else 'no'}")
for e in C6e:
    print(f"  Session {e['session']} main 2, {len(e['looks'])} looks of 60 s: rate 12-22 in {e['rate_only_yes']}; YES against the other day's threshold "
          f"({e['other_day_threshold']}) in {e['yes_against_other_day']}; S1 " + ", ".join(str(r["S1"]) for r in e["looks"]))
print("\nC7 Session 3 Room A standing (descriptive)")
for r in C7:
    print(f"  #{r['segment']} mark {r['mark'] or '-'} look {r['look']}: r {r['r']}, level {r['level_db']} dB, F3 {r['F3']}, shares " + ", ".join(f"{v:.3f}" for v in r["band_shares"]))
print(f"\nC8 strongest board, Session 2's 12 walking tests: {res['C8']['right']}/{res['C8']['of']} (page live {res['C8']['page_right']}/{res['C8']['of']})")
for r in C8:
    print(f"  #{r['segment']} {r['truth']:8s} -> {r['answer']} {'right' if r['right'] else 'WRONG'} (page {r['page_live_answer']}); fast " + ", ".join(f"{k} {v}" for k, v in r["fast"].items()))
print("\nconsistency:", json.dumps(checks))
print(f"\nwrote {OUT} (sha256 {sha(OUT)})")
