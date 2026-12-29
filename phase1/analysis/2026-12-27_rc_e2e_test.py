"""RC end-to-end test (27 December, before the registration's commit): the new pieces on stand-ins from 27 December's
session, in the scratch folder. phase1/data is not changed: a copy of the session file points at the original raw file,
which is only read. Run after the dry run (it compares with the dry run's answers).

  1. The stop rule: in the copy, BT_24..BT_28 are taken away (as if the tester stopped two trials into round 4). The blind
     export must list them as not recorded; the join must find rounds 1-3 complete and round 4 not, and leave BT_22 and
     BT_23 outside the endpoints. Every answer must equal the dry run's answer for the same trial.
  2. The commit guards: stage 2, the join and the end block refuse output files that are not committed.
  3. The end block: EB_1 = BT_25's window (standing on A2), EB_3 = BT_27's window (lying), main 3 = main 2's window; EB_2
     and EB_4 not recorded. EB_1's and EB_3's answers must equal the dry run's for trials 25 and 27; main 3 must give no
     false alarm (it is main 2 itself).
  4. The typed breath counts: synthetic notes, given to a trial by time and by name.
  5. Amendment 1 (added before the coordinator's list was stored): round 1's lying trial (BT_04) cut to 100 s, so it is
     not counted and round 1 lacks lying. ONE-ROUND and M27+R1 must be marked descriptive only, the other methods not.

    .venv-ml/bin/python -I phase1/analysis/2026-12-27_rc_e2e_test.py
"""
import contextlib, importlib.util, io, json, shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m
    with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(m)
    return m


rc = _load("rc", HERE / "2026-12-27_rc_score.py"); rx = _load("rx", HERE / "2026-12-27_rc_export.py")
SCR = Path("/private/tmp/claude-501/s/441199467075/scratchpad"); S = SCR / "rc_e2e"; DRY = SCR / "rc_dryrun"
if S.exists(): shutil.rmtree(S)
S.mkdir(parents=True)
SESSION = ROOT / "phase1/data/2026-12-27_084520_session.json"
K27 = ROOT / "phase1/export/blind_2026-12-27_roomA_key/key.json"; LIST = HERE / "2026-12-27_roomA_list.json"
OK = []


def check(name, cond): OK.append(bool(cond)); print(f"  {'PASS' if cond else 'FAIL'}: {name}")


def by_trial(stage_path, key_path):
    K = json.loads(Path(key_path).read_text()); n_of = {int(s): int(v["plan_step"][3:]) for s, v in K["trials"].items()}
    return {n_of[r["serial"]]: {k: v for k, v in r.items() if k != "serial"} for r in json.loads(Path(stage_path).read_text())["answers"]}


def close(a, b):
    if isinstance(a, dict) and isinstance(b, dict): return a.keys() == b.keys() and all(close(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)): return len(a) == len(b) and all(close(x, y) for x, y in zip(a, b))
    if isinstance(a, float) and isinstance(b, float): return abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))
    return a == b


side = json.loads(SESSION.read_text()); side["raw_file"] = str(SESSION.with_name(side["raw_file"]).resolve())
segs = side["segments"]; src = {g.get("plan_step"): dict(g) for g in segs}
for g in segs:
    if g.get("plan_step") in [f"BT_{n:02d}" for n in range(24, 29)]: g["plan_step"] = "x-" + g["plan_step"]
nid = max(g["id"] for g in segs) + 1
for code, frm in (("EB_1", "BT_25"), ("EB_3", "BT_27"), ("main 3", "main 2")):
    segs.append(dict(src[frm], id=nid, plan_step=code)); nid += 1
cp = S / SESSION.name; cp.write_text(json.dumps(side, indent=1) + "\n")
d1, d2 = by_trial(DRY / "stage1.json", K27), by_trial(DRY / "stage2.json", K27)

print("1. The stop rule (BT_24..BT_28 not recorded)")
with contextlib.redirect_stdout(io.StringIO()): EXP, KD = rx.blind([cp], out_dir=S / "export")
key = KD / "key.json"; man = json.loads((EXP / "manifest.json").read_text())
check("the export lists BT_24..BT_28 as not recorded and exports 23 trials",
      sorted(x["plan_step"] for x in man["not_counted"] if x["why"] == "not recorded") == [f"BT_{n:02d}" for n in range(24, 29)] and man["counted"] == 23)
rc.stage1(EXP, S / "stage1.json")
rc.stage2(EXP, key, LIST, S / "stage1.json", S / "stage2.json", require_committed=False)
buf = io.StringIO()
with contextlib.redirect_stdout(buf): rc.join(EXP, S / "stage1.json", S / "stage2.json", key, LIST, require_committed=False)
J = buf.getvalue(); print(J)
lines = J.splitlines(); out_lines = [l for l in lines if "outside the endpoints" in l]
check("the join: rounds 1-3 complete, round 4 not", "complete rounds [1, 2, 3] of [1, 2, 3, 4]" in J)
check("the join: exactly trials 22 and 23 outside the endpoints", sorted(int(l.split()[0]) for l in out_lines) == [22, 23])
fx = next(l for l in lines if l.strip().startswith("fixed:")); o1 = next(l for l in lines if l.strip().startswith("one_round:"))
check("the join: fixed rules over 21 trials, one-round over 14", "/21 " in fx and "/14 " in o1)
e1, e2 = by_trial(S / "stage1.json", key), by_trial(S / "stage2.json", key)
check("every stage-1 answer equals the dry run's for the same trial (23 trials)", len(e1) == 23 and all(close(e1[n], d1[n]) for n in e1))
check("every stage-2 answer equals the dry run's for the same trial (16 trials)", len(e2) == 16 and all(e2[n] == d2[n] for n in e2))

print("2. The commit guards")
EBD = S / "endblock"
with contextlib.redirect_stdout(io.StringIO()): rx.endblock([cp], out_dir=EBD)
for name, f in (("stage 2", lambda: rc.stage2(EXP, key, LIST, S / "stage1.json", S / "x.json")),
                ("the join", lambda: rc.join(EXP, S / "stage1.json", S / "stage2.json", key, LIST)),
                ("the end block", lambda: rc.endblock(EXP, key, LIST, S / "stage2.json", EBD, S / "y.json"))):
    try: f(); check(f"{name} refuses an output that is not committed", False)
    except SystemExit as e: check(f"{name} refuses an output that is not committed", "not committed" in str(e))
check("a committed, unchanged file passes the guard (2026-12-27_rc_M27.json)", rc.committed(HERE / "2026-12-27_rc_M27.json"))

print("3. The end block (stand-ins: EB_1 = trial 25's window, EB_3 = trial 27's, main 3 = main 2's)")
em = json.loads((EBD / "manifest.json").read_text())
check("EB_1 and EB_3 exported, EB_2 and EB_4 not recorded, main 3 given",
      em["counted_codes"] == ["EB_1", "EB_3"] and [x["plan_step"] for x in em["not_counted"]] == ["EB_2", "EB_4"] and em["given"] == ["main 3"])
check("no breath count found (none was typed on 27 December)", em["breath_counts"] == {})
out = rc.endblock(EXP, key, LIST, S / "stage2.json", EBD, S / "endblock.json", require_committed=False)
T = {r["code"]: r for r in out["trials"]}
for code, n in (("EB_1", 25), ("EB_3", 27)):
    r = T[code]
    check(f"{code}'s answers equal the dry run's for trial {n} (fixed, M27, M27-z, edge, breath; one-round, M27+R1)",
          (r["fixed_act"], r["M27"], r["M27z"], r["edge_class"]) == (d1[n]["fixed_act"], d1[n]["M27"], d1[n]["M27z"], d1[n]["edge_class"])
          and close(r["breath"], d1[n]["breath"]) and (r["one_round"], r["m27_plus_r1"]) == (d2[n]["one_round"], d2[n]["m27_plus_r1"]))
r3 = T["EB_3"]
check("EB_3: a detector rate, no count, so the criterion is not decided",
      isinstance(r3["detector_rate"], float) and r3["count"] is None and r3["met"] is None)
x = out["empty2"]
check("main 3 (main 2 itself): no false alarm, the same largest S1", x["false_alarms"] == 0 and close(x["largest_S1"], x["main2_largest_S1"]))

print("4. The typed breath counts")
stops = {"EB_3": 1000.0, "EB_4": 1300.0}
nts = [(900.0, "breaths 10"), (1010.0, "breaths 35"), (1020.0, "Set-up measurements: 3 m"), (1290.0, "EB_4 breaths 99"),
       (1310.0, "EB_3 breaths 36"), (1320.0, "breath count 33"), (1330.0, "breaths EB_3 37"), (1400.0, "34")]
got = {k: v["count"] for k, v in rx.breath_counts(stops, nts).items()}
print(f"  notes {[(t, s) for t, s in nts]} -> {got}")
check("before EB_3's stop ignored; by time; by name; a number alone; the last note counts: EB_3 37, EB_4 34", got == {"EB_3": 37, "EB_4": 34})
check("only EB_3 recorded: a note after its stop goes to EB_3", {k: v["count"] for k, v in rx.breath_counts({"EB_3": 1000.0}, [(1500.0, "breaths 30")]).items()} == {"EB_3": 30})

print("5. Amendment 1 (round 1's lying trial, BT_04, cut to 100 s: not counted, so round 1 lacks lying)")
side5 = json.loads(SESSION.read_text()); side5["raw_file"] = side["raw_file"]
for g in side5["segments"]:
    if g.get("plan_step") == "BT_04": g["t_stop"] = g["t_start"] + 100.0
A1 = S / "a1"; A1.mkdir(); cp5 = A1 / SESSION.name; cp5.write_text(json.dumps(side5, indent=1) + "\n")
with contextlib.redirect_stdout(io.StringIO()):
    EXP5, KD5 = rx.blind([cp5], out_dir=A1 / "export")
    rc.stage1(EXP5, A1 / "stage1.json")
    rc.stage2(EXP5, KD5 / "key.json", LIST, A1 / "stage1.json", A1 / "stage2.json", require_committed=False)
buf = io.StringIO()
with contextlib.redirect_stdout(buf): rc.join(EXP5, A1 / "stage1.json", A1 / "stage2.json", KD5 / "key.json", LIST, require_committed=False)
J5 = buf.getvalue(); L5 = J5.splitlines()
print("\n".join(l for l in L5 if not l[:4].strip().isdigit()))
check("trial 4 recorded but not counted; all four rounds still complete", "4 (100.0 s long" in J5 and "complete rounds [1, 2, 3, 4] of [1, 2, 3, 4]" in J5)
ep = [l for l in L5 if l.strip().startswith(("fixed:", "M27:", "M27z:", "one_round:", "m27_plus_r1:"))]
check("round 1 lacks lying: one-round and M27+R1 marked descriptive only, the other methods not",
      "round 1's counted trials hold no lying" in J5 and len(ep) == 5
      and all(("DESCRIPTIVE ONLY" in l) == l.strip().startswith(("one_round:", "m27_plus_r1:")) for l in ep))
check("part 1 (all five classes in round 1): nothing marked", "round 1's counted trials hold all five classes" in J and "DESCRIPTIVE ONLY" not in J)

print(f"\nRC E2E: {sum(OK)}/{len(OK)} checks passed")
sys.exit(0 if all(OK) else 1)
