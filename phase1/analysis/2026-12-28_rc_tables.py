"""RC, 28 December session: descriptive tables after the join (written after the join; nothing here is an endpoint).

Reads only committed files: stage 1 (73cafd3), stage 2 (a8d75d1), the key (committed with the join) and the stored list.
Prints, for the 14 counted trials of the complete rounds 1 and 2:
  - truth-by-answer tables for FIXED, M27, M27-z (14 trials) and ONE-ROUND, M27+R1 (round 2's 7 trials);
  - the walking trials: mark, spectral edge (Hz and class, frozen cuts 5.96 / 22.70 Hz), the registered fast-level rule;
  - the not-walking trials: the breathing criterion's two windows (S1 and strongest rate per minute) and its answer.

    .venv-ml/bin/python -I phase1/analysis/2026-12-28_rc_tables.py
"""
import contextlib, importlib.util, io, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m
    with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(m)
    return m


rc = _load("rc", HERE / "2026-12-27_rc_score.py")
S1 = json.loads((HERE / "2026-12-28_rc_stage1.json").read_text())
S2 = json.loads((HERE / "2026-12-28_rc_stage2.json").read_text())
K = json.loads((HERE / "2026-12-28_rc_key.json").read_text())
L = json.loads((HERE / "2026-12-27_rc_list.json").read_text())["trials"]
truth = {e["trial"]: e for e in L}
n_of = {int(s): int(rc.TRIAL.match(v["plan_step"]).group(1)) for s, v in K["trials"].items()}
a2 = {r["serial"]: r for r in S2["answers"]}
rows = []
for r in S1["answers"]:
    n = n_of[r["serial"]]; t = truth[n]; q = a2.get(r["serial"], {})
    rows.append(dict(n=n, round=t["round"], truth=rc.KIND[t["kind"]], mark=t.get("mark"), fixed=r["fixed_act"], M27=r["M27"],
                     M27z=r["M27z"], one_round=q.get("one_round"), m27_plus_r1=q.get("m27_plus_r1"), edge_hz=r["edge_hz"],
                     edge=r["edge_class"], class3=r["fixed"].get("class3"), far_near=r["fixed"].get("far_near"), breath=r["breath"]))
rows.sort(key=lambda x: x["n"])
CLS = rc.CLS
print("RC, 28 December: descriptive tables after the join (rounds 1 and 2 complete; 14 counted trials)")
for m, name, sub in (("fixed", "FIXED", rows), ("M27", "M27", rows), ("M27z", "M27-z", rows),
                     ("one_round", "ONE-ROUND (round 2)", [x for x in rows if x["round"] >= 2]),
                     ("m27_plus_r1", "M27+R1 (round 2)", [x for x in rows if x["round"] >= 2])):
    right = sum(x["truth"] == x[m] for x in sub)
    print(f"\n{name}: {right}/{len(sub)} right. Rows: truth; columns: answer.")
    print("  " + " " * 9 + "".join(f"{c:>9s}" for c in CLS) + "    trials")
    for c in CLS:
        cnt = [sum(x["truth"] == c and x[m] == a for x in sub) for a in CLS]
        print(f"  {c:9s}" + "".join(f"{v:9d}" for v in cnt) + f"    {', '.join(str(x['n']) for x in sub if x['truth'] == c)}")
nm = {1: "very close", 2: "close", 3: "far"}
print("\nWalking trials: n, round, mark (truth), spectral edge Hz and class, the registered fast-level rule (three classes, far/near)")
for x in rows:
    if x["truth"] == "walking":
        print(f"  {x['n']:2d} r{x['round']} A{x['mark']} ({nm[x['mark']]:10s}): edge {x['edge_hz']:6.2f} Hz -> {x['edge']:10s} | "
              f"fast-level rule {x['class3']}, {x['far_near']}")
print(f"\nNot-walking trials: the breathing criterion (strongest rate {rc.RATE[0]:g}-{rc.RATE[1]:g} per minute and S1 above main 2's "
      f"largest, {S1['constants']['breath_empty_max_S1']:.3f}, in either window: 30-90 s, 60-120 s)")
for x in rows:
    if x["truth"] != "walking":
        w = x["breath"]["windows"]
        ws = "; ".join("none" if v is None else f"S1 {v['S1']:.2f}, rate {v['rate']:.2f}/min" for v in w)
        print(f"  {x['n']:2d} r{x['round']} {x['truth']:8s}: {'breathing' if x['breath']['yes'] else 'not breathing':13s} | {ws}")
