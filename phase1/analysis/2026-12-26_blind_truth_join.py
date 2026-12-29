"""TRUTH JOIN, the blind test of 26 December 2026 (pre-registration docs/results/2026-12-26_blind_test_preregistration.md,
c39b3b2, sections 6 and 9). Run only AFTER the blind scorer's answers are committed. It reads:
  - the committed answers (phase1/analysis/2026-12-26_blind_answers.json),
  - the export's key (phase1/export/blind_2026-12-26_key/key.json; copied into phase1/analysis/2026-12-26_blind_key.json)
    and the export's manifest beside it (the trials not counted under the redo rule),
  - the tester's list exactly as the coordinator keeps it, saved unchanged as phase1/analysis/2026-12-26_blind_list.json:
        {"seed": <int>, "trials": [{"trial": 1, "half": 1, "kind": "stand", "room": "A", "mark": 2}, ...]}   (36 entries)
    kind: empty / walk / stand / sit / lie; room: A / B / C, null for empty; mark: 1 / 2 / 3 for walk and stand (stand
    is mark 2), null otherwise; trial N is the page's card BT_N; distance class from the mark (1 very close, 2 close,
    3 far; near = 1 and 2),
  - optionally the tester's deviations, saved as phase1/analysis/2026-12-26_blind_deviations.json:
        {"deviations": [{"trial": 7, "done": {"kind": "sit", "room": "B", "mark": null}, "note": "..."},
                        {"trial": 12, "repeated": true, "note": "..."}]}
    "done" replaces the list's line for that trial (what was really done); "repeated" says the trial was recorded again
    (the export already used the last take); every change is printed,
  - the night's sidecar(s), named in the key, for the page's own answers (descriptive only).
It changes no answer. Endpoints: counts with exact two-sided 95 % Clopper-Pearson intervals; every trial listed; a trial
not counted under the redo rule is listed and left out of the denominators; a counted trial the scorer could not answer
is listed as NO ANSWER and counted wrong.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-26_blind_truth_join.py
    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-26_blind_truth_join.py --answers A --key K --list L [--deviations D]   (tests)
"""
import json, re, shutil, sys
from collections import Counter
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import importlib.util, contextlib, io  # noqa: E402
_h = importlib.util.spec_from_file_location("hs", HERE / "score_helper_and_second_place.py"); hs = importlib.util.module_from_spec(_h); sys.modules["hs"] = hs
with contextlib.redirect_stdout(io.StringIO()): _h.loader.exec_module(hs)

ANSWERS = HERE / "2026-12-26_blind_answers.json"; KEY = ROOT / "phase1/export/blind_2026-12-26_key/key.json"
LIST = HERE / "2026-12-26_blind_list.json"; DEVS = HERE / "2026-12-26_blind_deviations.json"; KEY_COPY = HERE / "2026-12-26_blind_key.json"
NOBODY = {2, 11, 12, 21, 26, 31}                      # the six positions the Mac knew (pre-registration section 1)
CLASSES = ["Empty", "walking", "standing", "sitting", "lying"]; ANS = ["empty", "walking", "standing", "sitting", "lying"]
CLASS3 = {"1": "very close", "2": "close", "3": "far"}


def ci(k, n):
    if not n: return "-"
    lo, hi = hs.clopper_pearson(k, n); return f"{k}/{n} ({k / n:.2f}; 95 % {lo:.2f}-{hi:.2f})"


KIND = {"empty": "Empty", "walk": "walking", "stand": "standing", "sit": "sitting", "lie": "lying"}


def line_of(n, kind, room, mark):
    """one line of the list (the coordinator's shape) -> the join's truth record; refuses anything outside the shape"""
    assert kind in KIND, f"trial {n}: kind {kind!r} is not one of {list(KIND)}"
    cls = KIND[kind]
    if cls == "Empty": assert room is None and mark is None, f"trial {n}: an empty trial has no room or mark"
    else: assert room in ("A", "B", "C"), f"trial {n}: room {room!r}"
    if cls in ("walking", "standing"): assert mark in (1, 2, 3), f"trial {n}: a {kind} trial needs mark 1, 2 or 3"
    else: assert mark is None, f"trial {n}: a {kind} trial has no mark"
    if cls == "standing": assert mark == 2, f"trial {n}: standing is always mark 2"
    m = f"{room}{mark}" if mark else None
    return dict(n=n, cls=cls, room=f"Room {room}" if room else None, mark=m,
                far_near=("far" if mark == 3 else "near") if cls == "walking" else None,
                class3=CLASS3[str(mark)] if cls == "walking" else None)


def read_list(p, devs_p=None):
    L = json.loads(Path(p).read_text()); tr = L["trials"]
    rows = {}
    for e in tr:
        n = int(e["trial"]); assert n not in rows, f"trial {n} twice"
        assert e.get("half") == (1 if n <= 18 else 2), f"trial {n}: half {e.get('half')!r}"
        rows[n] = line_of(n, e["kind"], e.get("room"), e.get("mark"))
    assert sorted(rows) == list(range(1, 37)), f"the list must hold trials 1..36, has {sorted(rows)}"
    bad = sorted(n for n, r in rows.items() if (r["cls"] == "Empty") != (n in NOBODY))
    assert not bad, f"the nobody-home positions on the list differ from the six the Mac knew: {bad}"
    print(f"the tester's list: 36 trials (seed {L.get('seed')}); " + ", ".join(f"{c} {sum(r['cls'] == c for r in rows.values())}" for c in CLASSES))
    repeated = []
    if devs_p and Path(devs_p).exists():
        for d in json.loads(Path(devs_p).read_text()).get("deviations", []):
            n = int(d["trial"]); note = d.get("note", "")
            if d.get("repeated"): repeated.append(n); print(f"  DEVIATION trial {n}: repeated (the export used the last take) {note}")
            if "done" in d:
                new = line_of(n, d["done"]["kind"], d["done"].get("room"), d["done"].get("mark")); old = rows[n]
                same = all(new[k] == old[k] for k in ("cls", "room", "mark"))
                print(f"  DEVIATION trial {n}: list {old['cls']} {old['room'] or ''} {old['mark'] or ''} -> done {new['cls']} {new['room'] or ''} {new['mark'] or ''}"
                      f"{' (no change)' if same else ''} {note}")
                rows[n] = new
    return rows, repeated


def label(a):
    if a is None: return "not counted"
    if a.get("problem"): return f"NO ANSWER ({a['problem']})"
    if a["presence"] != "present": return a["presence"] or "?"
    s = f"{a['room']} · {a['activity']}"
    if a["activity"] == "walking": s += f" · {a['far_near']} / {a['class3'] or 'no class'} (secondary {a['far_near_secondary']})"
    return s


def act_of(a):
    if a is None or a.get("problem") or a["presence"] is None: return None
    return "empty" if a["presence"] == "empty" else a["activity"]


def judge(t, a):
    """per trial: found, room right, posture right, far/near (primary, secondary), three classes, whole answer (two forms)"""
    act = act_of(a); present = act not in (None, "empty")
    r = dict(found=present if t["cls"] != "Empty" else None, empty_right=(act == "empty") if t["cls"] == "Empty" else None,
             room=None, posture=(act == {"Empty": "empty"}.get(t["cls"], t["cls"])), fn=None, fn2=None, c3=None)
    if t["cls"] != "Empty": r["room"] = bool(present and a["room"] == t["room"])
    if t["cls"] == "walking":
        w = act == "walking"
        r["fn"] = bool(w and a["far_near"] == t["far_near"]); r["fn2"] = bool(w and a["far_near_secondary"] == t["far_near"])
        r["c3"] = bool(w and a["class3"] == t["class3"])
    if t["cls"] == "Empty": r["whole"] = r["whole3"] = r["empty_right"]
    elif t["cls"] == "walking": r["whole"] = bool(r["posture"] and r["room"] and r["fn"]); r["whole3"] = bool(r["posture"] and r["room"] and r["c3"])
    elif t["cls"] in ("standing", "sitting"): r["whole"] = r["whole3"] = bool(r["posture"] and r["room"])
    else: r["whole"] = r["whole3"] = False                     # lying: the scorer never says lying
    return r


def main():
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("--answers"); ap.add_argument("--key"); ap.add_argument("--list"); ap.add_argument("--deviations")
    o = ap.parse_args(); real = not (o.answers or o.key or o.list)
    ans_p, key_p, list_p = Path(o.answers or ANSWERS), Path(o.key or KEY), Path(o.list or LIST)
    devs_p = Path(o.deviations) if o.deviations else (DEVS if real else None)
    A = json.loads(ans_p.read_text()); K = json.loads(key_p.read_text()); T, repeated = read_list(list_p, devs_p)
    sides = {}
    for e in list(K["trials"].values()):
        sp = ROOT / e["session"] if not Path(e["session"]).is_absolute() else Path(e["session"])
        if e["session"] not in sides: sides[e["session"]] = {g["id"]: g for g in json.loads(sp.read_text())["segments"]}
    man_p = key_p.parent.with_name(key_p.parent.name.removesuffix("_key")) / "manifest.json"
    man = json.loads(man_p.read_text()) if man_p.exists() else {}
    if real: shutil.copyfile(key_p, KEY_COPY)
    by_n = {}
    for row in A["answers"]:
        k = K["trials"][str(row["serial"])]; n = int(re.match(r"BT_(\d\d)$", k["plan_step"]).group(1)); by_n[n] = dict(row, segment=k["segment"], session=k["session"], takes=k["takes"])
    print("TRUTH JOIN, the blind test of 26 December 2026 (pre-registration c39b3b2). Answers: "
          f"{ans_p.name} (scorer sha256 {A['scorer_sha256'][:12]}); constants: line {A['constants']['line_db']:+.2f} dB, "
          f"standing cut {A['constants']['stand_cut']:.4f}, house cut {A['constants']['house_cut']:.4f}")
    for x in man.get("not_counted", []): print(f"  NOT COUNTED (redo rule): {x['plan_step']}: {x['why']}")
    J = {}
    print("\nEVERY TRIAL (n · truth · serial · the scorer's answer · right?)")
    for n in range(1, 37):
        t = T[n]; row = by_n.get(n); a = row["answer"] if row else None
        J[n] = judge(t, a) if row else None
        tt = t["cls"] + (f" {t['room']}" if t["room"] else "") + (f" {t['mark']} ({t['far_near']}, {t['class3']})" if t["cls"] == "walking" else "")
        ok = "not scored" if J[n] is None else ("RIGHT" if J[n]["whole"] else "wrong") + (f" (three classes {'right' if J[n]['whole3'] else 'wrong'})" if t["cls"] == "walking" else "")
        print(f"  {n:2d} {tt:42s} serial {row['serial'] if row else '-':>3} -> {label(a):60s} {ok}")
    sc = [n for n in J if J[n] is not None]
    def cnt(key, cls=None, ns=None):
        ns = [n for n in sc if (cls is None or T[n]["cls"] == cls)] if ns is None else ns
        ns = [n for n in ns if J[n][key] is not None]; return sum(bool(J[n][key]) for n in ns), len(ns)
    print("\nENDPOINTS (exact 95 % intervals; trials not counted are left out of the denominators and listed above)")
    print(f"  Empty called empty: {ci(*cnt('empty_right', 'Empty'))}")
    for c in ("walking", "standing", "sitting", "lying"): print(f"  person found, {c}: {ci(*cnt('found', c))}")
    for c in ("walking", "standing", "sitting"): print(f"  room right, {c}: {ci(*cnt('room', c))}")
    print(f"  room right, lying (descriptive): {ci(*cnt('room', 'lying'))}")
    print(f"  far against near right, primary: {ci(*cnt('fn', 'walking'))}; secondary (house cut): {ci(*cnt('fn2', 'walking'))}")
    print(f"  three classes right, primary: {ci(*cnt('c3', 'walking'))}")
    print("  whole answer right (with far / near): " + "; ".join(f"{c} {cnt('whole', c)[0]}/{cnt('whole', c)[1]}" for c in CLASSES) + f"; in all {ci(*cnt('whole'))}")
    print("  whole answer right (with the three classes): " + "; ".join(f"{c} {cnt('whole3', c)[0]}/{cnt('whole3', c)[1]}" for c in CLASSES) + f"; in all {ci(*cnt('whole3'))}")
    print("\nPOSTURE LABEL: truth (rows) against the answer (columns)")
    print("  " + " " * 10 + "".join(f"{x:>10s}" for x in ANS + ["none"]))
    for c in CLASSES:
        cc = Counter(act_of(by_n[n]["answer"]) or "none" for n in sc if T[n]["cls"] == c)
        print(f"  {c:10s}" + "".join(f"{cc.get(x, 0):10d}" for x in ANS + ["none"]))
    print(f"  diagonal: {ci(*cnt('posture'))}")
    wk = [n for n in sc if T[n]["cls"] == "walking"]
    c3 = Counter((T[n]["class3"], by_n[n]["answer"]["class3"] if act_of(by_n[n]["answer"]) == "walking" else "not walking") for n in wk)
    print("\nTHREE CLASSES (walking trials): truth -> answer: " + "; ".join(f"{a} -> {b}: {k}" for (a, b), k in sorted(c3.items(), key=lambda x: str(x))))
    fb = [n for n in wk if by_n[n]["answer"].get("fallback")]
    if fb: print(f"  the primary fell back to the house cut on trials {fb}")
    # descriptive (section 9)
    print("\nDESCRIPTIVE (section 9; no claim)")
    for key in ("0-30 s", "0-60 s"):
        w = {n: judge(T[n], by_n[n]["short"][key]) for n in sc}
        print(f"  answers from the first {key[2:]}: Empty called empty {sum(bool(w[n]['empty_right']) for n in sc if T[n]['cls'] == 'Empty')}/{sum(T[n]['cls'] == 'Empty' for n in sc)}; "
              + "; ".join(f"{c} found {sum(bool(w[n]['found']) for n in sc if T[n]['cls'] == c)}/{sum(T[n]['cls'] == c for n in sc)}" for c in ("walking", "standing", "sitting", "lying"))
              + f"; whole answer {sum(bool(w[n]['whole']) for n in sc)}/{len(sc)}")
    print("  the Empty trials per 30 s window (present = a false alarm): " + "; ".join(f"#{n} " + " ".join(f"{k}:{v}" for k, v in by_n[n]["quarters"].items()) for n in sc if T[n]["cls"] == "Empty"))
    cons = A["constants"]; hc = cons["house_cut"]; walks = cons.get("setup_walks", {})
    print("  the distance stage alone (the TRUE room's board, the same rules; from the stored values): ")
    k1 = k3 = k2 = 0
    for n in wk:
        t = T[n]; lv = by_n[n]["values"]["fast"][str({"Room A": 3, "Room B": 2, "Room C": 1}[t["room"]])]
        sw_ = walks.get(t["room"], {})
        if lv is None: continue
        if "lo" in sw_:
            fnp = "far" if lv < sw_["lo"] else "near"; cl3 = "very close" if lv > sw_["hi"] else "far" if lv < sw_["lo"] else "close"
        else: fnp, cl3 = ("far" if lv < hc else "near"), None
        k1 += fnp == t["far_near"]; k3 += cl3 == t["class3"]; k2 += ("far" if lv < hc else "near") == t["far_near"]
        print(f"    #{n} {t['room']} {t['mark']}: level {lv:+.3f} -> {fnp} / {cl3 or 'no class'} (house cut {'far' if lv < hc else 'near'})")
    print(f"    far against near {k1}/{len(wk)}, three classes {k3}/{len(wk)}, house cut {k2}/{len(wk)}")
    for n in repeated:
        if n in by_n and by_n[n]["takes"] < 2: print(f"  NOTE: trial {n} is marked repeated on the tester's list, but the night holds only one take of it")
    pa = [(n, sides[by_n[n]["session"]].get(by_n[n]["segment"], {}).get("predicted"), None) for n in sc]
    print("  the page's own answers (the model installed on 22 December; every blind test step): " + "; ".join(f"#{n} {T[n]['cls']}{(' ' + T[n]['room'][-1]) if T[n]['room'] else ''} -> {p or 'none'}" for n, p, _ in pa))
    print(f"  (the page's model answers rooms only; Empty named a room on {sum(1 for n, p, _ in pa if T[n]['cls'] == 'Empty' and p)} of {sum(T[n]['cls'] == 'Empty' for n in sc)} Empty trials)")


if __name__ == "__main__":
    main()
