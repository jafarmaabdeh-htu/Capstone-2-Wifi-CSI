"""Plan T's PROPOSED descriptive reading of 2026-12-24 (19a4f2b), written before any recording and used only if the user
says yes with the rest of plan T: CM2 (each board's projection series after what the other two boards' projection series
explain, at the same instant, inside the window; raw lag-1 scale r) beside the plain projection, never instead of it.

Where: PM_sit and PM_lie (T map); block D's D_sit and D_lie (main map) and D-x's DX_sit and DX_lie (T map) if recorded;
Part 3's sittings (main 3, 5, 6, 9a) and lying (main 8) as a secondary line. Against every nobody-home recording of the
session (baselines with the house empty and Empty tests). Windows: 2-minute chunks from 60 s.
Per board: the empty spread (robust spread of the nobody-home chunks), the resting chunks above every nobody-home chunk
(own board and highest board), the AUC. "The lead held" if (1) CM2's empty spread is narrower than the plain projection's
on at least two boards, (2) CM2 finds at least as many sitting chunks above every nobody-home chunk (highest board), and
(3) with each nobody-home recording held out in turn and the cut at the other recordings' highest chunk, CM2 puts no more
of the held-out chunks above the cut. "It did not" if any fails. Lying is reported, not judged.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-24_t_cm2.py T_MAP.json [MAIN_MAP.json]
    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-24_t_cm2.py --dry-run-old-data   (21 December stand-ins; exercises the code only)
"""
import importlib.util, json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import corrections  # noqa: E402
_s = importlib.util.spec_from_file_location("s6c", HERE / "2026-12-24_s6c_common_mode.py"); S6 = importlib.util.module_from_spec(_s); sys.modules["s6c"] = S6; _s.loader.exec_module(S6)
S6.mdb = lambda r: float(r)                      # the raw lag-1 scale r, as fixed in the reading
ts, sns = S6.ts, S6.sns
OWN = S6.OWN; ROOM_OF = S6.ROOM_OF
GROUPS = {"PM": (["PM_sit"], ["PM_lie"]), "D": (["D_sit"], ["D_lie"]), "D-x": (["DX_sit"], ["DX_lie"]), "Part 3 (secondary)": (["3", "5", "6", "9a"], ["8"])}
CH_FROM, CH_LEN = 60.0, 120.0


def chunks(g):
    dur = g["t_stop"] - g["t_start"]; a = CH[0]; out = []
    while a + CH[1] <= dur + 1e-6: out.append((a, a + CH[1])); a += CH[1]
    return out


CH = [CH_FROM, CH_LEN]


def main():
    dry = "--dry-run-old-data" in sys.argv
    if dry:
        side_p = ts.OLD; side = json.loads(side_p.read_text()); rep = corrections.replaced(corrections.load(side_p))
        segs0 = [g for g in side["segments"] if not g.get("deleted") and g["id"] not in rep and g.get("t_start")]
        sit = [g for g in segs0 if g["kind"] == "teach" and g.get("activity") == "sitting"]; lie = [g for g in segs0 if g["kind"] == "teach" and g.get("activity") == "lying"]
        steps = {"PM_sit": sit[0]["id"], "PM_lie": lie[0]["id"], "3": sit[1]["id"], "5": sit[2]["id"], "6": sit[3]["id"], "8": lie[1]["id"]}
        CH[0], CH[1] = 30.0, 60.0                # dry run only: its 2-minute steps hold no 2-minute chunk from 60 s
        print("DRY RUN on 21 December's recordings (stand-ins: its 2-minute sittings and lying steps; 60 s chunks from 30 s, for the dry run only). Not a result.\n")
    else:
        if len(sys.argv) < 2: print(__doc__); sys.exit(1)
        maps = [json.loads(Path(x).read_text()) for x in sys.argv[1:3]]
        for m in maps:
            if "_draft" in m or m.get("_to_confirm"): print("STOP: a map is still a draft; confirm it first"); sys.exit(2)
        if len({m["session"] for m in maps}) > 1: print("STOP: the maps name different sessions"); sys.exit(2)
        side_p = ROOT / maps[0]["session"]; steps = {}
        for m in maps: steps.update({str(s): i for s, i in m["steps"].items()})
        side = json.loads(side_p.read_text())
    rep = corrections.replaced(corrections.load(side_p))
    nob_ids = [g["id"] for g in side["segments"] if not g.get("deleted") and g["id"] not in rep and g.get("t_start") is not None and g.get("t_stop") is not None
               and ((g["kind"] == "baseline" and g.get("activity") == "empty") or (g["kind"] == "test" and g.get("truth") == "Empty"))]
    want = {s: i for s, i in steps.items() if any(s in a + b for a, b in GROUPS.values())}
    segs, data, raw = ts.load(side_p, sorted(set(want.values()) | set(nob_ids)))
    vals = lambda i, a, b: S6.window_values(data[i], segs[i]["t_start"] + a, segs[i]["t_start"] + b)
    nob = [(i, vals(i, a, b)) for i in nob_ids for a, b in chunks(segs[i])]; nob = [(i, v) for i, v in nob if v]
    if not nob: print("STOP: no nobody-home chunk could be read"); sys.exit(2)
    rs = lambda v: 1.4826 * np.median(np.abs(np.asarray(v) - np.median(v)))
    print(f"PLAN T, PROPOSED READING (19a4f2b): CM2 beside the plain projection, raw lag-1 scale; {len(nob)} nobody-home chunks from {len(set(i for i, _ in nob))} recordings")
    spread = {k: [rs([v[tx][f"{k}_proj"] for _, v in nob]) for tx in (1, 2, 3)] for k in ("raw", "cm2")}
    print("  empty spread, orange / white / yellow: plain projection " + " / ".join(f"{x:.4f}" for x in spread["raw"]) + "; CM2 " + " / ".join(f"{x:.4f}" for x in spread["cm2"]))
    top = lambda v, k: max(v[tx][f"{k}_proj"] for tx in (1, 2, 3))
    fa = {}
    for k in ("raw", "cm2"):
        n = 0
        for i in set(j for j, _ in nob):
            held = [v for j, v in nob if j == i]; oth = [v for j, v in nob if j != i]
            if oth: c = max(top(v, k) for v in oth); n += sum(top(v, k) > c for v in held)
        fa[k] = n
    found = {"raw": 0, "cm2": 0}
    for grp, (sits, lies) in GROUPS.items():
        for kind, ss in (("sitting", sits), ("lying", lies)):
            for s in ss:
                if s not in steps: continue
                i = steps[s]; g = segs[i]; room = g.get("place"); ch = [vals(i, a, b) for a, b in chunks(g)]; ch = [v for v in ch if v]
                if not ch: continue
                line = []
                for k in ("raw", "cm2"):
                    hi_n = max(top(v, k) for _, v in nob); own_n = max(v[OWN[room]][f"{k}_proj"] for _, v in nob) if room in OWN else np.nan
                    above_top = sum(top(v, k) > hi_n for v in ch); above_own = sum(v[OWN[room]][f"{k}_proj"] > own_n for v in ch) if room in OWN else 0
                    if kind == "sitting": found[k] += above_top
                    a_own = S6.auc([v[OWN[room]][f"{k}_proj"] for v in ch], [v[OWN[room]][f"{k}_proj"] for _, v in nob]) if room in OWN else np.nan
                    line.append(f"{'plain' if k == 'raw' else 'CM2'}: above every nobody-home chunk {above_own}/{len(ch)} own, {above_top}/{len(ch)} highest; AUC own {a_own:.2f}")
                print(f"  {grp} {s} ({kind}, {room}): " + " | ".join(line))
    c1 = sum(spread["cm2"][k] < spread["raw"][k] for k in range(3)) >= 2; c2 = found["cm2"] >= found["raw"]; c3 = fa["cm2"] <= fa["raw"]
    print(f"\n  held-out false alarms (highest board): plain {fa['raw']}, CM2 {fa['cm2']}; sitting chunks above every nobody-home chunk (highest board): plain {found['raw']}, CM2 {found['cm2']}")
    print(f"  THE LEAD {'HELD' if c1 and c2 and c3 else 'DID NOT HOLD'}: (1) narrower on at least two boards {c1}; (2) no sitting chunk lost {c2}; (3) no more false alarms {c3}")
    if dry: print("\nDRY RUN: stand-ins, not a result.")


if __name__ == "__main__":
    main()
