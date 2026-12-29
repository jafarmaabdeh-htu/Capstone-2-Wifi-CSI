"""RB-4 (plan docs/results/2026-12-27_rb_plan.md, 0b95e6c; exploratory, after the test): how fast an answer comes.
Windows of L = 10-70 s from second 30, yellow alone. Prints only.

    .venv-ml/bin/python -I phase1/analysis/2026-12-27_rb4.py > phase1/analysis/2026-12-27_rb4_output.txt
"""
import contextlib, importlib.util, io, json, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m
    with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(m)
    return m


ra2 = _load("ra2", HERE / "2026-12-27_ra2.py"); ra = ra2.ra; rs, bs, ts = ra.rs, ra.bs, ra.ts
TODAY = ROOT / "phase1/data/2026-12-27_084520_session.json"


def act(a):
    if a.get("problem") or a["presence"] is None: return None
    return "empty" if a["presence"] == "empty" else a["activity"]


def main():
    print("RB-4, after the test (plan 0b95e6c). Windows from second 30, yellow alone.\n")
    side = json.loads(TODAY.read_text()); L = {e["trial"]: e for e in json.loads(ra.LIST.read_text())["trials"]}
    seg = {g["plan_step"]: g for g in side["segments"] if not g.get("deleted")}
    ids = [seg[f"BT_{n:02d}"]["id"] for n in range(1, 29)]
    segs, data, _ = ts.load(TODAY, ids + [seg["main 2"]["id"]])
    y = [ra.KIND[L[n]["kind"]] for n in range(1, 29)]; rnd = [L[n]["round"] for n in range(1, 29)]
    nulls = bs.null24() + [(segs[seg["main 2"]["id"]], data[seg["main 2"]["id"]])]
    scut = 0.5157
    print("   L   line dB (windows) | registered rules: empty or not / walking / five classes / NO ANSWER | improved model (LORO): empty or not / walking / five classes")
    for Lw in (10.0, 20.0, 30.0, 50.0, 70.0):
        line, nw = rs.line_from1(nulls, Lw)
        P = []
        for i in ids:
            v = rs.values1(data[i], segs[i], 30.0, 30.0 + Lw); a = rs.bs.answer(v, line, scut, {}, 0.0); P.append(act(a))
        Y = np.array(y); Pa = np.array([p if p is not None else "none" for p in P])
        ans = Pa != "none"; e_r = int(np.sum(ans & ((Pa == "empty") == (Y == "empty")))); w_r = int(np.sum(ans & ((Pa == "walking") == (Y == "walking"))))
        f_r = int(np.sum(Pa == Y)); na = int(np.sum(Pa == "none"))
        R = [ra.feats(data[i][3], segs[i], 30.0, 30.0 + Lw) for i in ids]
        ok = all(np.isfinite([x["F1"], x["F2"], x["F3"], x["F4"]]).all() for x in R)
        if ok:
            p, names = ra2.loro_improved(R, y, rnd); p = np.array(p)
            em = int(np.sum((p == "empty") == (Y == "empty"))); wm = int(np.sum((p == "walking") == (Y == "walking"))); fm = int(np.sum(p == Y))
            mtxt = f"{em}/28 / {wm}/28 / {fm}/28 (inner choices {names})"
        else:
            mtxt = "features not computable on this window"
        print(f"  {int(Lw):3d} s  {line:+6.2f} ({nw:3d})     | {e_r}/28 / {w_r}/28 / {f_r}/28 / {na}            | {mtxt}")


if __name__ == "__main__":
    main()
