"""Plan T's PROPOSED descriptive reading of 2026-12-24 (f45bff3), written before any recording and used only if the user
says yes with the rest of plan T: distance classes from DW's long walk as an unlabelled set-up walk.

Set-up: DW_A_long (Room A, yellow) and DW_C_long (Room C, orange); the short walks are not used. Only the walk's moving
parts count: the fast statistic's 200-packet sub-windows (step 50 packets, as the fast statistic itself), kept where
their lag-1 value is above the walking cut 0.05, so that the standing pauses do not shift the percentiles. Cuts from a
steady walk between 0.5 m and 3.70 m: "very close" above the walk's 84.4th percentile, "far" below its 37.5th, "close"
between. Scored: DM's side steps of rounds 1-3 in Rooms A and C (marks 1 / 2 / 3 = very close / close / far), each
step's fast level over 10-55 s as in DM's reading; a second look: round 4's moving minute (10-55 s). Descriptive, no
pass mark.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-24_t_setup_walk.py T_MAP.json
    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-24_t_setup_walk.py --dry-run-old-data   (21 December stand-ins; exercises the code only)
"""
import importlib.util, json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import corrections  # noqa: E402
_t = importlib.util.spec_from_file_location("ts", HERE / "2026-12-23_t_tonight.py"); ts = importlib.util.module_from_spec(_t); sys.modules["ts"] = ts; _t.loader.exec_module(ts)
sns = ts.sns
HI_Q, LO_Q = 1 - 0.5 / 3.2, 1.2 / 3.2          # 0.844 and 0.375: the walk's shares beyond 1 m and beyond 2.5 m, between 0.5 and 3.70 m
WALK_CUT = 0.05
SETUP = {"Room A": ("DW_A_long", 3), "Room C": ("DW_C_long", 1)}
MARKCL = {"1": "very close", "2": "close", "3": "far"}; CL = ["very close", "close", "far"]


def subwindows(amp, seq, L=sns.FAST_PKTS, step=sns.FAST_STEP):
    """the fast statistic's own per-sub-window lag-1 values (the code of sns.fast_stat, without its median)"""
    n = len(seq)
    if n < L: return np.array([])
    st = np.arange(0, n - L + 1, step); idx = st[:, None] + np.arange(L)[None, :]
    X = amp[idx]; q = seq[idx].astype(np.float64)
    X = X - X.mean(1, keepdims=True); tt = q - q.mean(1, keepdims=True); den = np.maximum((tt ** 2).sum(1), 1e-9)
    X = X - tt[:, :, None] * (np.einsum("sl,slk->sk", tt, X) / den[:, None])[:, None, :]
    var = (X ** 2).mean(1); pair = (np.diff(seq[idx], axis=1) == 1).astype(np.float64); npair = pair.sum(1)
    prod = np.einsum("sl,slk->sk", pair, X[:, :-1] * X[:, 1:]) / np.maximum(npair, 1)[:, None]
    r = (prod / np.maximum(var, 1e-12)).mean(1); r[npair < sns.FAST_MIN_PAIRS] = np.nan
    return r[np.isfinite(r)]


def classify(v, setup):
    hi, lo = np.quantile(setup, HI_Q), np.quantile(setup, LO_Q)
    return "very close" if v >= hi else ("far" if v < lo else "close")


def bal(pred, truth):
    cs = sorted(set(truth)); return float(np.mean([np.mean([p == t for p, t in zip(pred, truth) if t == c]) for c in cs])) if truth else np.nan


def main():
    dry = "--dry-run-old-data" in sys.argv
    if dry:
        side = json.loads(ts.OLD.read_text()); corr = corrections.load(ts.OLD); rep = corrections.replaced(corr)
        rel = {r["segment"]: r for r in corr.get("relabel", [])}
        segs0 = [g for g in side["segments"] if not g.get("deleted") and g["id"] not in rep and g.get("t_start")]
        act = lambda g: rel[g["id"]]["corrected"] if g["id"] in rel and rel[g["id"]]["field"] == "activity" else g.get("activity")
        mark = lambda g: g.get("mark") or (rel[g["id"]].get("mark", "") if g["id"] in rel else "")
        steps = {}
        for room in ("Room A", "Room C"):
            walks = [g for g in segs0 if g["kind"] == "teach" and act(g) == "walking" and g.get("place") == room and not mark(g)]
            if walks: steps[SETUP[room][0]] = walks[0]["id"]
            for g in segs0:
                if g["kind"] == "teach" and act(g) == "walking" and g.get("place") == room and mark(g): steps[f"DM1_{mark(g)}"] = g["id"]
        M = {"session": str(ts.OLD.relative_to(ROOT)), "steps": steps}
        print("DRY RUN on 21 December's recordings (stand-ins: a room walk as DW's long walk, the circles as round 1). Not a result.\n")
    else:
        if len(sys.argv) < 2: print(__doc__); sys.exit(1)
        M = json.loads(Path(sys.argv[1]).read_text())
        if "_draft" in M or M.get("_to_confirm"): print("STOP: the T map is still a draft; confirm it first"); sys.exit(2)
    steps = M["steps"]; side_p = ROOT / M["session"]
    need = [i for s, i in steps.items() if s in ("DW_A_long", "DW_C_long") or s.startswith("DM")]
    segs, data, raw = ts.load(side_p, sorted(set(need)))
    print(f"PLAN T, PROPOSED READING (f45bff3): distance classes from DW's long walk. Cuts: very close above the walk's {100 * HI_Q:.1f}th percentile, "
          f"far below its {100 * LO_Q:.1f}th (moving sub-windows above {WALK_CUT}). Descriptive.")
    allp, allt, r4p, r4t = [], [], [], []
    for room, (walk, tx) in SETUP.items():
        if walk not in steps: print(f"  {room}: {walk} not recorded"); continue
        g = segs[steps[walk]]; d = data[steps[walk]].get(tx)
        if d is None: print(f"  {room}: no data on the own board"); continue
        t, seq, amp, _ = ts.sel(d, g["t_start"], g["t_stop"]); r = subwindows(amp, seq); mv = r[r > WALK_CUT]
        if len(mv) < 10: print(f"  {room}: only {len(mv)} moving sub-windows in {walk}; not read"); continue
        line = []
        for s, i in sorted(steps.items()):
            if not s.startswith("DM") or not s.endswith("_" + room[-1] + s[-1]) or s.startswith("DM_"): continue
            rnd = int(s[2]); m = s[-1]; gg = segs[i]; dd = data[i].get(tx)
            if dd is None: continue
            lvl = ts.fast_level(dd, gg["t_start"] + ts.MOVE[0], gg["t_start"] + ts.MOVE[1])
            if not np.isfinite(lvl): continue
            p = classify(lvl, mv); truth = MARKCL[m]
            (r4p if rnd == 4 else allp).append(p); (r4t if rnd == 4 else allt).append(truth)
            line.append(f"{s} {lvl:.3f} -> {p}{'' if p == truth else ' (' + truth + ')'}")
        print(f"  {room} ({walk}: {len(mv)} moving sub-windows of {len(r)}; cuts {np.quantile(mv, HI_Q):.3f} / {np.quantile(mv, LO_Q):.3f}): " + "; ".join(line))
    if allt: print(f"\n  rounds 1-3: balanced {bal(allp, allt):.2f} ({sum(p == t for p, t in zip(allp, allt))} of {len(allt)} right)")
    if r4t: print(f"  round 4, its moving minute: balanced {bal(r4p, r4t):.2f} ({sum(p == t for p, t in zip(r4p, r4t))} of {len(r4t)} right)")
    if dry: print("\nDRY RUN: stand-ins, not a result.")


if __name__ == "__main__":
    main()
