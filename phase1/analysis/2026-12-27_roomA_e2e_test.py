"""END-TO-END TEST of the Room A chain on 24 December stand-ins (27 December 2026; written after the session and before
any of its recordings was opened). Old recordings only; everything it writes goes to the scratch folder.

  1. The Room A export (2026-12-27_roomA_export.py, unchanged) on copies of 24 and 21 December's sidecars whose steps
     are renamed as stand-ins: 24 December's Room A distance steps (60 s: not counted by the 119 s rule), Empty tests
     and a sitting step, and 21 December's two-minute Room A walking, standing and lying steps as blind trials; 24
     December's baseline as main 2 and its long Room A walk as SW_A.
  2. Its copy changes no number: the one-board values (yellow's fast level and projection r; windows 30-100, 0-30 and
     10-55 s) on the exported copy equal the original's; only yellow's packet lines are written; no label word leaks.
  3. The Room A scorer (2026-12-27_roomA_scorer.py, unchanged) scores that export into the scratch folder: every serial
     gets an answer and no NO ANSWER.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-27_roomA_e2e_test.py
"""
import contextlib, importlib.util, io, json, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
SCRATCH = Path("/private/tmp/claude-501/s/441199467075/scratchpad/roomA_e2e")


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m
    with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(m)
    return m


rs = _load("rs", HERE / "2026-12-27_roomA_scorer.py")
rx = _load("rx", HERE / "2026-12-27_roomA_export.py")
S24 = ROOT / "phase1/data/2026-12-24_205425_session.json"
M = json.loads((ROOT / "phase1/data/2026-12-24_205425_stepmap_T.json").read_text())
PICK = {"DM1_A1": "BT_01", "DM1_A3": "BT_02", "DM_E1": "BT_03", "DM2_A2": "BT_04", "PM_sit": "BT_05", "DM3_A1": "BT_06", "DM_E2": "BT_14"}
S21 = ROOT / "phase1/data/2026-12-21_223210_session.json"
PICK21 = {6: "BT_07", 23: "BT_08", 9: "BT_09", 12: "BT_10"}            # 21 December, Room A: walking, walking, standing, lying


def main():
    seg_of = {code: M["steps"][s] for s, code in PICK.items()}
    side = json.loads(S24.read_text()); fake = dict(side); segs = []
    for g in side["segments"]:
        g = dict(g); ps = g.get("plan_step") or ""
        for code, sid in seg_of.items():
            if g["id"] == sid: ps = code
        if g["id"] == M["steps"]["DW_A_long"]: ps = "SW_A"
        if g["id"] == M["baseline"]: ps = "main 2"
        g["plan_step"] = ps if (ps.startswith("BT_") or ps in rx.GIVEN) else ("x-" + ps if ps else ps)
        segs.append(g)
    fake["segments"] = segs; fake["raw_file"] = str(S24.with_name(side["raw_file"]))
    SCRATCH.mkdir(parents=True, exist_ok=True)
    for p in sorted(SCRATCH.glob("**/*"), reverse=True):
        if p.is_file(): p.unlink()
    fp = SCRATCH / "2026-12-24_205425_session.json"; fp.write_text(json.dumps(fake))
    side21 = json.loads(S21.read_text()); fake21 = dict(side21); segs21 = []
    for g in side21["segments"]:
        g = dict(g); g["plan_step"] = PICK21.get(g["id"], "x-" + str(g.get("plan_step") or "")); segs21.append(g)
    fake21["segments"] = segs21; fake21["raw_file"] = str(S21.with_name(side21["raw_file"]))
    fp21 = SCRATCH / "2026-12-21_223210_session.json"; fp21.write_text(json.dumps(fake21))
    out_dir, key_dir = rx.export([fp, fp21], SCRATCH / "export")
    key = json.loads((key_dir / "key.json").read_text()); man = json.loads((out_dir / "manifest.json").read_text())
    print(f"  manifest: counted {man['counted']}, not counted {len(man['not_counted'])} (17 trial numbers without a stand-in and 4 stand-ins shorter than 119 s), given {man['given']}")
    tj = json.loads((out_dir / "trials.json").read_text()); serials = [g["id"] for g in tj["segments"]]
    es, ed, _ = rs.ts.load(out_dir / "trials.json", serials)
    orig = {"2026-12-24_205425_session.json": rs.ts.load(S24, sorted(seg_of.values()))[:2],
            "2026-12-21_223210_session.json": rs.ts.load(S21, sorted(PICK21))[:2]}
    worst, n = 0.0, 0
    for s in serials:
        sid = key["trials"][str(s)]["segment"]; os_, od = orig[Path(key["trials"][str(s)]["session"]).name]
        assert set(ed[s]) == {3}, f"serial {s}: boards {sorted(ed[s])} in the export (yellow only expected)"
        for a, b in ((30.0, 100.0), (0.0, 30.0), (10.0, 55.0)):
            v1, v2 = rs.values1(ed[s], es[s], a, b), rs.values1(od[sid], os_[sid], a, b)
            for x, y in ((v1["fast"][3], v2["fast"][3]), ((v1["r"] or {}).get(3, np.nan), (v2["r"] or {}).get(3, np.nan))):
                if np.isfinite(x) or np.isfinite(y): worst = max(worst, abs(x - y)); n += 1
    txs = set()
    with open(out_dir / "trials.csi.txt", "rb") as fh:
        for line in fh:
            if line.startswith(b"#"): continue
            txs.add(line.split(b" ", 1)[1].split(b",", 2)[1])
    leak = [w for w in ("plan_step", "note", "place", "activity", "mark", "truth", "DM", "PM", "Room") if w in (out_dir / "trials.json").read_text()]
    ok2 = worst < 1e-9 and txs == {b"3"} and not leak
    print(f"  the copy changes no number: largest difference {worst:.2e} over {n} values; boards in the exported lines {sorted(t.decode() for t in txs)}; "
          f"label words in trials.json: {leak or 'none'} -> {'REPRODUCED' if ok2 else 'DIFFERS'}")
    ans_p = SCRATCH / "answers.json"
    with contextlib.redirect_stdout(io.StringIO()) as buf: rs.score(out_dir, ans_p)
    A = json.loads(ans_p.read_text())
    probs = [r["serial"] for r in A["answers"] if r["answer"]["problem"]]
    names = {c: k for k, c in PICK.items()}; names.update({c: f"21Dec#{i}" for i, c in PICK21.items()})
    stand_in = {str(s): names[key["trials"][str(s)]["plan_step"]] for s in serials}
    for r in sorted(A["answers"], key=lambda r: stand_in[str(r["serial"])]):
        a = r["answer"]; txt = a["presence"] if a["presence"] != "present" else a["activity"] + (f" · {a['far_near']} / {a['class3']}" if a["activity"] == "walking" else "")
        print(f"    serial {r['serial']}: stand-in {stand_in[str(r['serial'])]:7s} -> {txt}")
    c = A["constants"]
    print(f"  the scorer on the copy: {len(A['answers'])} answers, NO ANSWER on {probs or 'none'}; line {c['line_db']:+.2f} dB from {c['line_windows']} windows, "
          f"SW_A cuts {c['setup_walks'].get('Room A')}, STAND_CUT {c['stand_cut']:.4f}, HOUSE_CUT {c['house_cut']:.4f}")
    ok3 = len(A["answers"]) == len(serials) and not probs
    print(f"\nEND-TO-END: export {'REPRODUCED' if ok2 else 'DIFFERS'}; scorer {'answers every serial' if ok3 else 'FAILS'}")
    return 0 if ok2 and ok3 else 1


if __name__ == "__main__":
    sys.exit(main())
