"""END-TO-END TEST of the blind chain (26 December 2026, before any recording of the night): export -> scorer -> answers
-> join, on a stand-in night built from 24 December's recordings, with a stand-in list in the coordinator's format, a
deviations file, a repeated trial and one exported trial with a board removed (the scorer must name it, never drop it).
Everything is written to the scratch folder; nothing goes to phase1/data, phase1/export or the answers file.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-26_blind_e2e_test.py
"""
import json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import importlib.util, contextlib, io  # noqa: E402
spec = importlib.util.spec_from_file_location("bx", HERE / "2026-12-26_blind_export.py"); bx = importlib.util.module_from_spec(spec)
with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(bx)
PY = sys.executable
SCR = Path("/private/tmp/claude-501/s/441199467075/scratchpad/blind_e2e")
S24 = ROOT / "phase1/data/2026-12-24_205425_session.json"; M = json.loads((ROOT / "phase1/data/2026-12-24_205425_stepmap_T.json").read_text())
# stand-ins (24 December step -> tonight's plan_step); BT_07 twice: the later take (DW_C_short) must count
PICK = [("DM4_A1", "BT_01"), ("DM_E1", "BT_02"), ("DM4_C3", "BT_03"), ("DM4_A3", "BT_04"), ("PM_sit", "BT_05"), ("PM_lie", "BT_06"),
        ("DM4_C2", "BT_07"), ("DW_C_short", "BT_07"), ("DM4_A2", "BT_08"), ("DM4_C1", "BT_09"), ("DW_A_short", "BT_10"),
        ("DM_E2", "BT_11"), ("PM_E", "BT_12"), ("DM1_B1", "BT_13")]          # DM1_B1 is 1 minute: not counted, listed
GIVEN = [("DW_A_long", "SW_A"), ("DW_C_long", "SW_C")]                     # no SW_B: Room B falls back to the house cut
LIST = {1: ("walk", "A", 1), 2: ("empty", None, None), 3: ("walk", "C", 3), 4: ("walk", "A", 3), 5: ("sit", "B", None), 6: ("lie", "B", None),
        7: ("walk", "C", 2), 8: ("walk", "A", 2), 9: ("walk", "C", 1), 10: ("walk", "A", 2), 11: ("empty", None, None), 12: ("empty", None, None),
        13: ("walk", "B", 1)}
FILL = [("stand", "A", 2), ("sit", "C", None), ("lie", "A", None), ("walk", "B", 3), ("stand", "C", 2), ("sit", "A", None)]
DEVS = {"deviations": [{"trial": 7, "repeated": True, "note": "loss redo"},
                       {"trial": 5, "done": {"kind": "sit", "room": "B", "mark": None}, "note": "a note only (no change)"},
                       {"trial": 10, "done": {"kind": "walk", "room": "A", "mark": 2}, "note": "no change"}]}


def run(args, out):
    r = subprocess.run([PY, "-I"] + [str(a) for a in args], capture_output=True, text=True)
    out.write(r.stdout + r.stderr); return r.returncode


def main():
    SCR.mkdir(parents=True, exist_ok=True)
    for p in sorted(SCR.glob("**/*"), reverse=True):
        if p.is_file(): p.unlink()
        elif p.is_dir(): p.rmdir()
    side = json.loads(S24.read_text()); seg_of = {s: M["steps"][s] for s, _ in PICK + GIVEN}
    code_of = {M["steps"][s]: c for s, c in PICK + GIVEN}; code_of[M["baseline"]] = "main 2"
    fake = dict(side, raw_file=str(S24.with_name(side["raw_file"])))
    fake["segments"] = [dict(g, plan_step=code_of.get(g["id"], "x-" + str(g.get("plan_step") or ""))) for g in side["segments"]]
    fp = SCR / "standin_session.json"; fp.write_text(json.dumps(fake))
    before = sorted(p.name for p in (ROOT / "phase1/data").iterdir()); ans_before = (HERE / "2026-12-26_blind_answers.json").exists()
    log = open(SCR / "e2e_output.txt", "w")
    with contextlib.redirect_stdout(log): out_dir, key_dir = bx.export([fp], SCR / "export")
    key = json.loads((key_dir / "key.json").read_text())
    # the missing-board case: PM_sit's serial with every TX2 line removed from the exported copy
    s_sit = next(s for s, e in key["trials"].items() if e["plan_step"] == "BT_05")
    raw = (out_dir / "trials.csi.txt").read_bytes().split(b"\n"); lo, hi = 1000 * int(s_sit), 1000 * int(s_sit) + 999
    keep = [ln for ln in raw if not (ln[:1].isdigit() and lo <= float(ln.split(b" ", 1)[0]) < hi and ln.split(b" ", 1)[1].startswith(b"C,2,"))]
    (out_dir / "trials.csi.txt").write_bytes(b"\n".join(keep))
    log.write(f"\n[test] serial {s_sit} (a still stand-in) has its TX2 lines removed from the exported copy: the scorer must report it\n\n")
    rc1 = run([HERE / "2026-12-26_blind_scorer.py", out_dir, "--out", SCR / "answers.json"], log)
    lst = {"seed": 0, "trials": []}
    for n in range(1, 37):
        k, r, m = LIST.get(n) or (("empty", None, None) if n in (21, 26, 31) else FILL[n % len(FILL)])
        lst["trials"].append(dict(trial=n, half=1 if n <= 18 else 2, kind=k, room=r, mark=m))
    (SCR / "list.json").write_text(json.dumps(lst)); (SCR / "deviations.json").write_text(json.dumps(DEVS))
    log.write("\n")
    rc2 = run([HERE / "2026-12-26_blind_truth_join.py", "--answers", SCR / "answers.json", "--key", key_dir / "key.json",
               "--list", SCR / "list.json", "--deviations", SCR / "deviations.json"], log)
    after = sorted(p.name for p in (ROOT / "phase1/data").iterdir()); ans_after = (HERE / "2026-12-26_blind_answers.json").exists()
    log.write(f"\n[test] scorer exit {rc1}, join exit {rc2}; phase1/data unchanged: {before == after}; "
              f"no answers file written in phase1/analysis: {ans_before == ans_after == False}\n")
    log.close(); print((SCR / "e2e_output.txt").read_text())


if __name__ == "__main__":
    main()
