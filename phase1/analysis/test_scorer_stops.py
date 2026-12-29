"""Proof that the frozen scorers stop where they must (2026-12-22, before any recording). For each scorer, a synthetic
session that follows its plan exactly (a sidecar written to a temporary folder; the step-map checks read only the
sidecar and the corrections file) must pass the checks in the REAL mode (not the dry run); then every stop condition is
provoked by breaking that step map (or sidecar) in one place, and the scorer must stop with the right message. A stop
that silently does not fire would be worse than no stop.

Scorers: score_next_session.py (the main session) and score_helper_and_second_place.py (blocks E and F).
With --full, the three real dry runs on 2026-12-21 also run end to end (exit 0, "DRY RUN" banner), timed.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/test_scorer_stops.py [--full]
"""
import contextlib, copy, importlib.util, io, json, subprocess, sys, tempfile, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m); return m
hs = load("hs", HERE / "score_helper_and_second_place.py"); sns = hs.sns
FULL = "--full" in sys.argv          # read before the confirm helper is called with its own arguments
TMP = Path(tempfile.mkdtemp()); FAIL = []; N = [0]; V = [0]      # N: maps written, V: sidecar variants written (each its own file)

def links(loss=1.0, loss_tx1=None):
    return {str(tx): {"packets": 6000, "rate": 99.0, "loss": (loss_tx1 if (tx == 1 and loss_tx1 is not None) else loss)} for tx in (1, 2, 3)}

NOTES = {"H1": "H1 out", "H2": "H2 walking upstairs, over Room A", "H3": "H3 sitting upstairs, above Room A", "E0": "E0 helper out", "E1": "helper out",
         "E3": "one in B", "E4": "both out", "E6": "one in B", "E7": "both out", "E8": "one per room: A, B, C", "F2": "calibration walk"}   # the notes the sheets ask for


def build(plan_items, extra_segments=()):
    """sidecar segments in plan order, each the registered length + 1 s, 10 s apart; returns (segments, {step: id})"""
    segs, ids, t, nid = [], {}, 1_000_000.0, 1
    for s, p in plan_items:
        for pre in [x for x in extra_segments if x["before"] == s]:
            g = dict(pre["seg"]); g.update(id=nid, t_start=t, t_stop=t + g.pop("length") + 1, deleted=False); segs.append(g); pre["id"] = nid; nid += 1; t = g["t_stop"] + 10
        g = dict(id=nid, kind=p["kind"], place=p.get("place"), activity=p.get("act") if p["kind"] == "teach" else ("empty" if p["kind"] != "teach" else None),
                 people=p.get("people", "1" if p["kind"] == "teach" else "0"), mark=p.get("mark"), truth=p.get("truth"),
                 note=NOTES.get(s, ""), t_start=t, t_stop=t + p["length"] + 1, links=links(), deleted=False)
        segs.append(g); ids[s] = nid; nid += 1; t = g["t_stop"] + 10
    return segs, ids

def write(name, side, corr=None):
    sp = TMP / f"{name}_session.json"; sp.write_text(json.dumps(side))
    if corr is not None: sp.with_name(f"{name}_session.corrections.json").write_text(json.dumps(corr))
    return sp

def run(kind, mp, block=None):
    """('ok', notes) or ('stop', message)"""
    path = TMP / f"map_{N[0]}.json"; N[0] += 1; path.write_text(json.dumps(mp)); out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try:
            R = sns.Session(path, False) if kind == "main" else hs.Run(block, path, False)
        except SystemExit as e:
            return ("stop", out.getvalue().strip().replace("\n", " ")) if e.code == 2 else ("exit", str(e.code))
    return ("ok", R.notes)

def expect_ok(name, kind, mp, block=None, note_has=None):
    r = run(kind, mp, block); ok = r[0] == "ok" and (note_has is None or any(note_has in n for n in r[1]))
    print(f"  {'ok  ' if ok else 'FAIL'} {name:72s} {'passes the checks' if r[0] == 'ok' else r[1][:150]}" + (f"; note: {[n for n in r[1] if note_has in n][:1]}" if note_has and r[0] == 'ok' else ""))
    (None if ok else FAIL.append(name))

def expect_stop(name, kind, mp, must, block=None):
    r = run(kind, mp, block); ok = r[0] == "stop" and must in r[1]
    print(f"  {'ok  ' if ok else 'FAIL'} {name:72s} {('STOP: ' + r[1].split('STOP: ')[-1][:140]) if r[0] == 'stop' else 'DID NOT STOP'}"); (None if ok else FAIL.append(name))

# ------------------------------------------------------------------------------------------------ the main scorer
print("1. score_next_session.py (the main session), real mode")
PLAN = sns.PLAN
lossy = {"before": "12", "seg": dict(kind="teach", place="Room C", activity="walking", people="1", truth=None, mark=None, note="", links=links(1.0, 15.0), length=120)}
repl = {"before": "13", "seg": dict(kind="teach", place="Room A", activity="standing", people="1", truth=None, mark=None, note="", links=links(), length=120)}
stray = {"before": "16", "seg": dict(kind="teach", place="Entrance", activity="standing", people="1", truth=None, mark=None, note="", links=links(), length=60)}
segs, ids = build(PLAN.items(), [lossy, repl, stray])
side = {"raw_file": "main_session.csi.txt", "segments": segs}
corr = {"replaced": [{"segment": repl["id"], "by": ids["13"], "plan_step": 13, "why": "test"}]}
sp = write("main", side, corr)
base = {"session": str(sp), "steps": dict(ids), "lost": {}, "extra": {str(lossy["id"]): "loss_redo 12", str(stray["id"]): "a stray test segment"}}
expect_ok("the synthetic session as planned (every block, a loss redo, a replaced step)", "main", base)
def m(**kw):
    x = copy.deepcopy(base); [f(x) for f in kw.values()]; return x
def side_with(change):
    s2 = copy.deepcopy(side); change({g["id"]: g for g in s2["segments"]}); V[0] += 1; p = write(f"main_v{V[0]}", s2, corr); return p
cases = [
    ("a step that is not in the plan", m(a=lambda x: x["steps"].update({"99": ids["3"]})), "is not a step of the registered plan"),
    ("a registered step neither mapped nor declared lost", m(a=lambda x: x["steps"].pop("3")), "is neither mapped nor declared lost"),
    ("an optional block mapped in part (G without G5)", m(a=lambda x: x["steps"].pop("G5")), "is partly mapped"),
    ("H1 declared as step 9 while step 9 is lost", m(a=lambda x: x["steps"].update({"H1": "9"}), b=lambda x: x["steps"].pop("9"), c=lambda x: x["lost"].update({"9": "test"})),
     "H1 is declared as step 9, but step 9 is not mapped"),
    ("a segment id that is not a number", m(a=lambda x: x["steps"].update({"3": str(ids["3"])})), "segment id must be a number"),
    ("a segment that does not exist", m(a=lambda x: x["steps"].update({"3": 9999})), "does not exist"),
    ("a segment that was replaced by a redo", m(a=lambda x: x["steps"].update({"13": repl["id"]})), "does not exist (or was replaced"),
    ("a segment mapped twice", m(a=lambda x: x["steps"].update({"7": ids["4"]})), "is mapped twice"),
    ("a step mapped to a recording of another kind", m(a=lambda x: x["steps"].update({"3": ids["4"], "4": ids["3"]})), "expects a teach"),
    ("a step mapped to another place", m(a=lambda x: x["steps"].update({"5": ids["6"], "6": ids["5"]})), "expects Room B sitting"),
    ("a step mapped to another activity", m(a=lambda x: x["steps"].update({"10": ids["13"], "13": ids["10"]})), "expects Room A walking"),
    ("a loss redo naming no mapped step", m(a=lambda x: x["extra"].update({str(lossy["id"]): "loss_redo 99"})), "a loss redo must name the plan step"),
    ("a loss redo with no step at all", m(a=lambda x: x["extra"].update({str(lossy["id"]): "loss_redo"})), "a loss redo must name the plan step"),
    ("a loss redo of another step's recording", m(a=lambda x: x["extra"].update({str(lossy["id"]): "loss_redo 14"})), "is not a recording of step 14"),
    ("a loss-redo original that does not exist", m(a=lambda x: x.__setitem__("extra", {"9999": "loss_redo 12", **x["extra"]})), "does not exist"),
    ("two originals declared for one redo", m(a=lambda x: x["extra"].update({str(stray["id"]): "loss_redo 12"})), "more than one original"),
    ("a step not recorded at its plan's truth (test without truth)", {**base, "session": str(side_with(lambda G: G[ids["4"]].update(truth=None)))}, "expects a blind test with truth Empty"),
    ("a circle on the wrong floor mark", {**base, "session": str(side_with(lambda G: G[ids["G1"]].update(mark="C3")))}, "expects floor mark B1"),
    ("a loss-redo original that was not lossy", {**base, "session": str(side_with(lambda G: G[lossy["id"]].update(links=links(1.0))))}, "no link lost more than 10 %"),
    ("a loss-redo original recorded after its redo", {**base, "session": str(side_with(lambda G: G[lossy["id"]].update(t_start=G[ids["12"]]["t_start"] + 5)))}, "was recorded before its original"),
    ("a segment that is neither a step nor extra", m(a=lambda x: x["extra"].pop(str(stray["id"]))), "is neither a plan step nor declared extra"),
    ("block G out of its registered order", {**base, "session": str(side_with(lambda G: (lambda a, b: (a.update(t_start=b["t_start"] + 1), None))(G[ids["G1"]], G[ids["G2"]])))},
     "block G: the circles were not recorded in the registered order")]
for name, mp, must in cases: expect_stop(name, "main", mp, must)
expect_ok("a step cut short is noted, not stopped (as registered)", "main", {**base, "session": str(side_with(lambda G: G[ids["3"]].update(t_stop=G[ids["3"]]["t_start"] + 500)))},
          note_has="cut short")

# ------------------------------------------------------------------------------------------------ blocks E and F
for block, PL in (("E", hs.E_PLAN), ("F", hs.F_PLAN)):
    print(f"\n{2 if block == 'E' else 3}. score_helper_and_second_place.py, block {block}, real mode")
    order = ["E0", "E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8"] if block == "E" else [f"F{i}" for i in range(1, 23)]
    items = [(s, PL[s]) for s in order]
    rs = "E2" if block == "E" else "F5"; ps = PL[rs]
    lossy2 = {"before": rs, "seg": dict(kind=ps["kind"], place=ps.get("place"), activity=ps.get("act"), people=ps.get("people", "1"), truth=None, mark=None, note="", links=links(1.0, 15.0), length=ps["length"])}
    stray2 = {"before": order[3], "seg": dict(kind="teach", place="Entrance", activity="standing", people="1", truth=None, mark=None, note="", links=links(), length=60)}
    segs2, ids2 = build(items, [lossy2, stray2]); side2 = {"raw_file": f"{block}_session.csi.txt", "segments": segs2}; sp2 = write(f"blk{block}", side2)
    base2 = {"session": str(sp2), "steps": dict(ids2), "lost": {}, "extra": {str(lossy2["id"]): f"loss_redo {rs}", str(stray2["id"]): "a stray test segment"}}
    expect_ok(f"the synthetic block {block} as planned (options included, a loss redo)", "EF", base2, block)
    def m2(*fs):
        x = copy.deepcopy(base2); [f(x) for f in fs]; return x
    def side2_with(change):
        s3 = copy.deepcopy(side2); change({g["id"]: g for g in s3["segments"]}); V[0] += 1; return str(write(f"blk{block}_v{V[0]}", s3))
    a, b = ("E1", "E5") if block == "E" else ("F3", "F5")          # E1 Room A walking vs E5 Room A sitting; F3 Room A walk vs F5 Room C walk
    t1, t2 = ("E4", "E7") if block == "E" else ("F11", "F22")
    cases2 = [
        ("a step that is not in the plan", m2(lambda x: x["steps"].update({f"{block}99": ids2[a]})), f"is not a step of block {block}"),
        ("a required step neither mapped nor declared lost", m2(lambda x: x["steps"].pop(t1)), "is neither mapped nor declared lost"),
        ("a list of segments for one step (dry runs only)", m2(lambda x: x["steps"].update({a: [ids2[a]]})), "one segment per step"),
        ("a segment id that is not a number", m2(lambda x: x["steps"].update({a: str(ids2[a])})), "segment id must be a number"),
        ("a segment that does not exist", m2(lambda x: x["steps"].update({a: 9999})), "does not exist"),
        ("a segment mapped twice", m2(lambda x: x["steps"].update({t2: ids2[t1]})), "is mapped twice"),
        ("a step mapped to a recording of another kind", m2(lambda x: x["steps"].update({a: ids2[t1], t1: ids2[a]})), "expects a teach"),
        ("a step mapped to another place or activity", m2(lambda x: x["steps"].update({a: ids2[b], b: ids2[a]})), f"step {a} expects Room A walking"),
        ("a blind test without its truth", {**base2, "session": side2_with(lambda G: G[ids2[t1]].update(truth=None))}, "expects a blind test with truth Empty"),
        ("a loss redo naming no mapped step", m2(lambda x: x["extra"].update({str(lossy2["id"]): f"loss_redo {block}99"})), "a loss redo must name a mapped step"),
        ("a loss redo of another step's recording", m2(lambda x: x["extra"].update({str(lossy2["id"]): f"loss_redo {t1}"})), f"is not a recording of step {t1}"),
        ("two originals declared for one redo", m2(lambda x: x["extra"].update({str(stray2["id"]): f"loss_redo {rs}"})), "at most one redo per step"),
        ("a loss-redo original that was not lossy", {**base2, "session": side2_with(lambda G: G[lossy2["id"]].update(links=links(1.0)))}, "no link lost more than 10 %"),
        ("a loss-redo original recorded after its redo", {**base2, "session": side2_with(lambda G: G[lossy2["id"]].update(t_start=G[ids2[rs]]["t_start"] + 5))}, "was recorded before its original"),
        ("a segment that is neither a step nor extra", m2(lambda x: x["extra"].pop(str(stray2["id"]))), f"is neither a step of block {block} nor declared extra")]
    if block == "E":
        cases2.append(("a scene recorded with another number of people", {**base2, "session": side2_with(lambda G: G[ids2["E2"]].update(people="1"))}, "expects People 2"))
    for name, mp, must in cases2: expect_stop(name, "EF", mp, must, block)
    expect_ok("a step cut short is noted, not stopped (as registered)", "EF", {**base2, "session": side2_with(lambda G: G[ids2[a]].update(t_stop=G[ids2[a]]["t_start"] + 30))}, block, note_has="cut short")
    if block == "F":
        expect_ok("walks out of the registered order are noted", "EF", {**base2, "session": side2_with(lambda G: G[ids2["F3"]].update(t_start=G[ids2["F4"]]["t_start"] + 1, t_stop=G[ids2["F4"]]["t_start"] + 62))},
                  block, note_has="registered order")

# ------------------------------------------------------------------------------------------------ draft and confirm
print("\n4. the draft and confirm helpers (draft_step_map.py, confirm_step_map.py) on synthetic sessions recorded as the sheets say")
dsm = load("dsm", HERE / "draft_step_map.py"); csm = load("csm", HERE / "confirm_step_map.py")
expect_stop("the main scorer refuses an unconfirmed draft (a '_draft' key)", "main", {**base, "_draft": "x"}, "unconfirmed draft")
expect_stop("the E/F scorer refuses an unconfirmed draft (a '_to_confirm' key)", "EF", {**base2, "_to_confirm": []}, "unconfirmed draft", block)
def chain(name, which, items, extra_segments, expect_todo, settle=None, block=None):
    segs3, ids3 = build(items, extra_segments); V[0] += 1; sp3 = write(f"chain{V[0]}", {"raw_file": "c.csi.txt", "segments": segs3})
    d = dsm.draft(which, sp3); todo = d["_to_confirm"]
    got = [t for t in todo]; ok_steps = all(d["steps"].get(s_) == ids3[s_] for s_ in ids3)
    ok = ok_steps and len(got) == len(expect_todo) and all(any(e in t for t in got) for e in expect_todo)
    print(f"  {'ok  ' if ok else 'FAIL'} draft, {name:66s} {len(d['steps'])} steps as recorded: {ok_steps}; to confirm {len(got)}: {[t[:90] for t in got][:3]}"); (None if ok else FAIL.append(f"draft {name}"))
    dp = TMP / f"draft{V[0]}.json"; dp.write_text(json.dumps(d)); cp = TMP / f"confirmed{V[0]}.json"
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        saved = sys.argv
        try: sys.argv = ["x", str(dp), str(cp), "test"]; csm.main(); refused = False
        except SystemExit as e: refused = e.code == 2
        finally: sys.argv = saved
    should_refuse = bool(expect_todo)
    ok = refused == should_refuse; print(f"  {'ok  ' if ok else 'FAIL'} confirm {'refuses while items are open' if should_refuse else 'accepts a draft with nothing open':58s} {'refused' if refused else 'written'}"); (None if ok else FAIL.append(f"confirm {name}"))
    if settle:
        settle(d, ids3); d["_to_confirm"] = []; dp.write_text(json.dumps(d))
        with contextlib.redirect_stdout(io.StringIO()):
            saved = sys.argv; sys.argv = ["x", str(dp), str(cp), "test"]; csm.main(); sys.argv = saved
    if cp.exists():
        r = run("main" if which == "main" else "EF", json.loads(cp.read_text()), block)
        ok = r[0] == "ok"; print(f"  {'ok  ' if ok else 'FAIL'} the confirmed map passes the scorer's checks{'':31s} {r[0]} {'' if ok else r[1][:120]}"); (None if ok else FAIL.append(f"confirmed {name}"))
core = [s_ for s_ in dsm.MAIN_ORDER if s_ in PLAN and PLAN[s_].get("group") in (None, "9a", "H", "HW")]
chain("main session, blocks 0-C with 9a, H, 15a and 22a", "main", [(s_, PLAN[s_]) for s_ in core], [], [])
lossy3 = {"before": "12", "seg": dict(kind="teach", place="Room C", activity="walking", people="1", truth=None, mark=None, note="", links=links(1.0, 15.0), length=120)}
def settle_redo(d, ids3):
    for k, v in list(d["extra"].items()):
        if v == "loss_redo 12 (to confirm)": d["extra"][k] = "loss_redo 12"
chain("main session with a lossy step 12 recorded again", "main", [(s_, PLAN[s_]) for s_ in core], [lossy3], ["proposed as its loss redo"], settle=settle_redo)
chain("main session with every optional block (D and D2 share labels)", "main", [(s_, PLAN[s_]) for s_ in dsm.MAIN_ORDER],
      [], ["step G_empty", "step D_lie", "step D_empty"], settle=lambda d, i: None)
chain("block E with E0 and E8", "E", [(s_, hs.E_PLAN[s_]) for s_ in ["E0", "E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8"]], [], [], block="E")
chain("block F", "F", [(s_, hs.F_PLAN[s_]) for s_ in [f"F{i}" for i in range(1, 23)]], [], [], block="F")

# ------------------------------------------------------------------------------------------------ option P
print("\n5. option P, the helper alone (its own script; the draft helper tells the helper's steps by the Person field)")
ps = load("ps", HERE / "2026-12-22_p_helper_alone.py")
pitems = [(k, dict(kind="teach", place=v[0], act=v[1], length=v[2], people="1")) for k, v in ps.PLAN.items()]
segsP, idsP = build([(s_, hs.E_PLAN[s_]) for s_ in ("E1", "E4")] + pitems)
for g in segsP:
    if g["id"] in [idsP[k] for k in ps.PLAN]: g["person"] = "P2"
    else: g["person"] = "P1"
V[0] += 1; spP = write(f"optP{V[0]}", {"raw_file": "p.csi.txt", "segments": segsP})
def p_validate(steps):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try: ps.validate(spP, steps, False); return ("ok", "")
        except SystemExit: return ("stop", out.getvalue())
okP = {k: idsP[k] for k in ps.PLAN}
r = p_validate(okP); ok = r[0] == "ok"; print(f"  {'ok  ' if ok else 'FAIL'} {'the helper alone as planned passes the checks':72s} {r[0]}"); (None if ok else FAIL.append("P as planned"))
r = p_validate({**okP, "P2": idsP["E1"]}); ok = r[0] == "stop" and "expects Teach Room B standing" in r[1]; print(f"  {'ok  ' if ok else 'FAIL'} {'a P step mapped to the walk of the user stops':72s} {'STOP' if r[0] == 'stop' else 'DID NOT STOP'}"); (None if ok else FAIL.append("P wrong step"))
segsQ = json.loads(spP.read_text()); [g.update(person="P1") for g in segsQ["segments"] if g["id"] == idsP["P1"]]; V[0] += 1; spQ = write(f"optQ{V[0]}", segsQ)
out = io.StringIO()
with contextlib.redirect_stdout(out):
    try: ps.validate(spQ, okP, False); rq = "ok"
    except SystemExit: rq = "stop"
ok = rq == "stop" and "Person P2" in out.getvalue(); print(f"  {'ok  ' if ok else 'FAIL'} {'a P step recorded with Person P1 stops':72s} {'STOP' if rq == 'stop' else 'DID NOT STOP'}"); (None if ok else FAIL.append("P person"))
dE = dsm.draft("E", spP); dP = dsm.draft("P", spP)
ok = all(dE["extra"].get(str(idsP[k]), "").startswith("option P") for k in ps.PLAN) and dE["steps"].get("E1") == idsP["E1"]
print(f"  {'ok  ' if ok else 'FAIL'} {'draft E: the steps of the helper go to extra as option P; E1 stays':72s} {'yes' if ok else dE['extra']}"); (None if ok else FAIL.append("draft E with P"))
ok = all(dP["steps"].get(k) == idsP[k] for k in ps.PLAN) and not dP["_to_confirm"]
print(f"  {'ok  ' if ok else 'FAIL'} {'draft P: P1-P6 found by the Person field, nothing to confirm':72s} {'yes' if ok else dP['_to_confirm'][:2]}"); (None if ok else FAIL.append("draft P"))

# ------------------------------------------------------------------------------------------------ the rate seatbelt
print("\n6. the rate seatbelt (both scorers call score_next_session.rates_or_stop after loading)")
import numpy as np  # noqa: E402
def fake(rate, secs=120.0):
    t = 1_000_000.0 + np.arange(0, secs, 1.0 / rate); return (t, np.arange(len(t)), None)
for nm, data, must in (("three links at 100 a second pass", {"3": {1: fake(100), 2: fake(100), 3: fake(100)}}, None),
                       ("white at 200 a second stops, with the remedy named", {"3": {1: fake(100), 2: fake(200), 3: fake(100)}}, "above 150"),
                       ("a link at 125 a second (all-board option) passes", {"3": {1: fake(125), 2: fake(125), 3: fake(125)}}, None)):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try: rt = sns.rates_or_stop(data); res = ("ok", rt)
        except SystemExit as e: res = ("stop", out.getvalue())
    ok = (res[0] == "ok") if must is None else (res[0] == "stop" and must in res[1] and "thin that link" in res[1])
    print(f"  {'ok  ' if ok else 'FAIL'} {nm:72s} {res[0]}" + (f" ({', '.join(f'TX{k} {v:.0f}/s' for k, v in res[1]['3'].items())})" if res[0] == "ok" else "")); (None if ok else FAIL.append(nm))

# ------------------------------------------------------------------------------------------------ the real dry runs
if FULL:
    print("\n7. the unbroken real maps still run end to end (dry runs on 2026-12-21)")
    py = sys.executable
    for name, cmd in (("main session", [py, str(HERE / "score_next_session.py"), str(HERE / "frozen/dry_run_map_2026-12-21.json"), "--dry-run-old-data"]),
                      ("block E", [py, str(HERE / "score_helper_and_second_place.py"), "E", str(HERE / "frozen/dry_run_E_map_2026-12-21.json"), "--dry-run-old-data"]),
                      ("block F", [py, str(HERE / "score_helper_and_second_place.py"), "F", str(HERE / "frozen/dry_run_F_map_2026-12-21.json"), "--dry-run-old-data"])):
        t0 = time.time(); r = subprocess.run(cmd, capture_output=True, text=True); dt = time.time() - t0
        ok = r.returncode == 0 and "DRY RUN ON OLD DATA. NOT A RESULT." in r.stdout and "STOP:" not in r.stdout
        print(f"  {'ok  ' if ok else 'FAIL'} {name:72s} exit {r.returncode}, {dt / 60:.1f} min"); (None if ok else FAIL.append(f"dry run {name}"))
print(f"\n{'ALL CHECKS PASSED' if not FAIL else 'FAILED: ' + '; '.join(FAIL)}")
sys.exit(1 if FAIL else 0)
