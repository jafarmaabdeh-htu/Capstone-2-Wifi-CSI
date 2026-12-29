"""TRUTH JOIN, the Room A blind test on yellow alone (27 December 2026; written before the session's recordings were
opened). Pre-registration docs/results/2026-12-26_blind_test_preregistration.md, the amendment of 27 December 08:12 and
the note of 08:16. Run only AFTER the Room A scorer's answers are committed. It reads:
  - the committed answers (phase1/analysis/2026-12-27_roomA_answers.json),
  - the export's key (phase1/export/blind_2026-12-27_roomA_key/key.json; copied into phase1/analysis/2026-12-27_roomA_key.json)
    and the export's manifest beside it (the trials not counted under the counting rule),
  - the list exactly as the coordinator sent it, stored before the session as phase1/analysis/2026-12-27_roomA_list.json:
        {"seed": <int>, "design": "room_a_4x7", "trials": [{"trial": 1, "round": 1, "half": 1, "kind": "walk", "room": "A", "mark": 2}, ...]}
    (28 entries; kind empty / walk / stand / sit / lie; distance class from the mark: 1 very close, 2 close, 3 far;
    near = 1 and 2),
  - optionally the deviations, collected from the page's Notes after the answers are committed, saved as
    phase1/analysis/2026-12-27_roomA_deviations.json, in the frozen join's shape (every change is printed).
It changes no answer. It uses the frozen join's own functions (2026-12-26_blind_truth_join.py, imported unchanged) for
the list lines, the labels and the judging of each trial. With one board every present answer names Room A, so the
room is not reported as an endpoint. Endpoints: counts with exact two-sided 95 % Clopper-Pearson intervals; every trial
listed; a trial not counted under the counting rule is listed and left out of the denominators; a counted trial the
scorer could not answer is listed as NO ANSWER and counted wrong.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-27_roomA_truth_join.py
    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-27_roomA_truth_join.py --answers A --key K --list L [--deviations D]   (tests)
"""
import contextlib, importlib.util, io, json, re, shutil, sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m
    with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(m)
    return m


bj = _load("bj", HERE / "2026-12-26_blind_truth_join.py")
ANSWERS = HERE / "2026-12-27_roomA_answers.json"; KEY = ROOT / "phase1/export/blind_2026-12-27_roomA_key/key.json"
LIST = HERE / "2026-12-27_roomA_list.json"; DEVS = HERE / "2026-12-27_roomA_deviations.json"; KEY_COPY = HERE / "2026-12-27_roomA_key.json"
N = 28
NOBODY = {3, 14, 19, 22}                               # the four positions the Mac knew before the order (amendment of 08:12)
CLASSES, ANS = bj.CLASSES, bj.ANS


def read_list(p, devs_p=None):
    L = json.loads(Path(p).read_text()); rows = {}
    assert L.get("design") == "room_a_4x7", f"design {L.get('design')!r}"
    for e in L["trials"]:
        n = int(e["trial"]); assert n not in rows, f"trial {n} twice"
        assert e.get("round") == (n - 1) // 7 + 1 and e.get("half") == (1 if n <= 14 else 2), f"trial {n}: round/half"
        assert e.get("room") in ("A", None), f"trial {n}: room {e.get('room')!r}"
        rows[n] = bj.line_of(n, e["kind"], e.get("room"), e.get("mark")); rows[n]["round"] = e["round"]
    assert sorted(rows) == list(range(1, N + 1)), f"the list must hold trials 1..{N}"
    bad = sorted(n for n, r in rows.items() if (r["cls"] == "Empty") != (n in NOBODY))
    assert not bad, f"the nobody-home positions differ from the four the Mac knew: {bad}"
    print(f"the list: {N} trials (seed {L.get('seed')}); " + ", ".join(f"{c} {sum(r['cls'] == c for r in rows.values())}" for c in CLASSES))
    repeated = []
    if devs_p and Path(devs_p).exists():
        for d in json.loads(Path(devs_p).read_text()).get("deviations", []):
            n = int(d["trial"]); note = d.get("note", "")
            if d.get("repeated"): repeated.append(n); print(f"  DEVIATION trial {n}: repeated (the export used the last take) {note}")
            if "done" in d:
                new = bj.line_of(n, d["done"]["kind"], d["done"].get("room"), d["done"].get("mark")); new["round"] = rows[n]["round"]; old = rows[n]
                same = all(new[k] == old[k] for k in ("cls", "room", "mark"))
                print(f"  DEVIATION trial {n}: list {old['cls']} {old['mark'] or ''} -> done {new['cls']} {new['mark'] or ''}{' (no change)' if same else ''} {note}")
                rows[n] = new
    return rows, repeated


def label(a):
    return bj.label(a).replace("Room A · ", "")         # one board: every present answer names Room A


def main():
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("--answers"); ap.add_argument("--key"); ap.add_argument("--list"); ap.add_argument("--deviations")
    o = ap.parse_args(); real = not (o.answers or o.key or o.list)
    ans_p, key_p, list_p = Path(o.answers or ANSWERS), Path(o.key or KEY), Path(o.list or LIST)
    devs_p = Path(o.deviations) if o.deviations else (DEVS if real else None)
    A = json.loads(ans_p.read_text()); K = json.loads(key_p.read_text()); T, repeated = read_list(list_p, devs_p)
    man_p = key_p.parent.with_name(key_p.parent.name.removesuffix("_key")) / "manifest.json"
    man = json.loads(man_p.read_text()) if man_p.exists() else {}
    if real: shutil.copyfile(key_p, KEY_COPY)
    sides = {}
    for e in K["trials"].values():
        sp = ROOT / e["session"] if not Path(e["session"]).is_absolute() else Path(e["session"])
        if e["session"] not in sides and sp.exists(): sides[e["session"]] = {g["id"]: g for g in json.loads(sp.read_text())["segments"]}
    by_n = {}
    for row in A["answers"]:
        k = K["trials"][str(row["serial"])]; n = int(re.match(r"BT_(\d\d)$", k["plan_step"]).group(1))
        by_n[n] = dict(row, segment=k["segment"], session=k["session"], takes=k["takes"])
    c = A["constants"]
    print("TRUTH JOIN, the Room A blind test on yellow alone, 27 December 2026. Answers: "
          f"{ans_p.name} (scorer sha256 {A['scorer_sha256'][:12]}); constants: line {c['line_db']:+.2f} dB, "
          f"standing cut {c['stand_cut']:.4f}, house cut {c['house_cut']:.4f}")
    for x in man.get("not_counted", []): print(f"  NOT COUNTED (counting rule): {x['plan_step']}: {x['why']}")
    J = {}
    print("\nEVERY TRIAL (n · round · truth · serial · the scorer's answer · right?)")
    for n in range(1, N + 1):
        t = T[n]; row = by_n.get(n); a = row["answer"] if row else None
        J[n] = bj.judge(t, a) if row else None
        tt = t["cls"] + (f" {t['mark']} ({t['far_near']}, {t['class3']})" if t["cls"] == "walking" else "")
        ok = "not scored" if J[n] is None else ("RIGHT" if J[n]["whole"] else "wrong") + (f" (three classes {'right' if J[n]['whole3'] else 'wrong'})" if t["cls"] == "walking" else "")
        print(f"  {n:2d} r{t['round']} {tt:34s} serial {row['serial'] if row else '-':>3} -> {label(a):52s} {ok}")
    sc = [n for n in J if J[n] is not None]

    def cnt(key, cls=None, ns=None):
        ns = [n for n in sc if (cls is None or T[n]["cls"] == cls)] if ns is None else ns
        ns = [n for n in ns if J[n][key] is not None]; return sum(bool(J[n][key]) for n in ns), len(ns)
    print("\nENDPOINTS (exact 95 % intervals; trials not counted are left out of the denominators and listed above)")
    print(f"  Empty called empty: {bj.ci(*cnt('empty_right', 'Empty'))}")
    for cl in ("walking", "standing", "sitting", "lying"): print(f"  person found, {cl}: {bj.ci(*cnt('found', cl))}")
    print(f"  walking called walking: {bj.ci(*cnt('posture', 'walking'))}")
    print(f"  far against near right, primary: {bj.ci(*cnt('fn', 'walking'))}; secondary (house cut): {bj.ci(*cnt('fn2', 'walking'))}")
    print(f"  three classes right, primary: {bj.ci(*cnt('c3', 'walking'))}")
    print("  whole answer right (with far / near): " + "; ".join(f"{cl} {cnt('whole', cl)[0]}/{cnt('whole', cl)[1]}" for cl in CLASSES) + f"; in all {bj.ci(*cnt('whole'))}")
    print("  whole answer right (with the three classes): " + "; ".join(f"{cl} {cnt('whole3', cl)[0]}/{cnt('whole3', cl)[1]}" for cl in CLASSES) + f"; in all {bj.ci(*cnt('whole3'))}")
    print("  (the room is not an endpoint: with one board every present answer names Room A)")
    print("\nPOSTURE LABEL: truth (rows) against the answer (columns)")
    print("  " + " " * 10 + "".join(f"{x:>10s}" for x in ANS + ["none"]))
    for cl in CLASSES:
        cc = Counter(bj.act_of(by_n[n]["answer"]) or "none" for n in sc if T[n]["cls"] == cl)
        print(f"  {cl:10s}" + "".join(f"{cc.get(x, 0):10d}" for x in ANS + ["none"]))
    print(f"  diagonal: {bj.ci(*cnt('posture'))}")
    wk = [n for n in sc if T[n]["cls"] == "walking"]
    c3 = Counter((T[n]["class3"], by_n[n]["answer"]["class3"] if bj.act_of(by_n[n]["answer"]) == "walking" else "not walking") for n in wk)
    print("\nTHREE CLASSES (walking trials): truth -> answer: " + "; ".join(f"{a} -> {b}: {k}" for (a, b), k in sorted(c3.items(), key=lambda x: str(x))))
    fb = [n for n in wk if by_n[n]["answer"].get("fallback")]
    if fb: print(f"  the primary fell back to the house cut on trials {fb}")
    print("\nBY ROUND (descriptive; the stop rule allows stopping after any complete round)")
    for r in range(1, 5):
        ns = [n for n in sc if T[n]["round"] == r]
        if ns: print(f"  round {r}: whole answer {sum(bool(J[n]['whole']) for n in ns)}/{len(ns)}")
    print("\nDESCRIPTIVE (no claim)")
    for key in ("0-30 s", "0-60 s"):
        w = {n: bj.judge(T[n], by_n[n]["short"][key]) for n in sc}
        print(f"  answers from the first {key[2:]}: Empty called empty {sum(bool(w[n]['empty_right']) for n in sc if T[n]['cls'] == 'Empty')}/{sum(T[n]['cls'] == 'Empty' for n in sc)}; "
              + "; ".join(f"{cl} found {sum(bool(w[n]['found']) for n in sc if T[n]['cls'] == cl)}/{sum(T[n]['cls'] == cl for n in sc)}" for cl in ("walking", "standing", "sitting", "lying"))
              + f"; whole answer {sum(bool(w[n]['whole']) for n in sc)}/{len(sc)}")
    print("  the Empty trials per 30 s window (present = a false alarm): " + "; ".join(f"#{n} " + " ".join(f"{k}:{v}" for k, v in by_n[n]["quarters"].items()) for n in sc if T[n]["cls"] == "Empty"))
    hc = c["house_cut"]; sw_ = c.get("setup_walks", {}).get("Room A", {})
    print("  the distance stage alone (yellow's level of every walking trial, the same rules; from the stored values):")
    k1 = k3 = k2 = 0
    for n in wk:
        t = T[n]; lv = by_n[n]["values"]["fast"].get("3")
        if lv is None: continue
        if "lo" in sw_: fnp = "far" if lv < sw_["lo"] else "near"; cl3 = "very close" if lv > sw_["hi"] else "far" if lv < sw_["lo"] else "close"
        else: fnp, cl3 = ("far" if lv < hc else "near"), None
        k1 += fnp == t["far_near"]; k3 += cl3 == t["class3"]; k2 += ("far" if lv < hc else "near") == t["far_near"]
        print(f"    #{n} {t['mark']}: level {lv:+.3f} -> {fnp} / {cl3 or 'no class'} (house cut {'far' if lv < hc else 'near'})")
    print(f"    far against near {k1}/{len(wk)}, three classes {k3}/{len(wk)}, house cut {k2}/{len(wk)}")
    for n in repeated:
        if n in by_n and by_n[n]["takes"] < 2: print(f"  NOTE: trial {n} is marked repeated, but the session holds only one take of it")


if __name__ == "__main__":
    main()
