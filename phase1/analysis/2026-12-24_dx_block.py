"""D-x READINGS (written 2026-12-24 before any recording, frozen with plan T's amendment of the same day; used only if
D-x is approved): a line across Room B's bed, white behind the bed's head on the hallway side and
pink at the bed's foot end on the Entrance side (forecast: docs/results/2026-12-24_dx_crossing_link_results.md).

Reads the confirmed T map (the DX steps), the confirmed main map (block D's steps and step 2) and every nobody-home
recording of the session (a baseline with the house empty, or a blind test whose truth is Empty; not deleted, not replaced;
at least one 2-minute chunk after its first 60 s).

PRIMARY, the pass mark: lying seen on white. Both 2-minute chunks of DX_lie (60-180 s, 180-300 s) are above every
nobody-home chunk of the session on white (smooth projection; first 60 s dropped, 2-minute chunks), the same form as block
D's registered pass for sitting.
DESCRIPTIVE (no verdicts):
  1. white's lying excess over its own block's Empty test, in dB of m = r / (1 - r) of the plain slow statistic over
     60-300 s: D-x against block D. Prediction (two-leg model, before any data): +7.5 to +10.8 dB (median +9.6). The
     model does not hold the effect of the chest inside the line's first Fresnel zone, which could add to it.
  2. the same for sitting. Prediction: about +3 dB over block D.
  3. white's standing probes, DX_probe1/2 against block D's D_probe3/4 (plain slow statistic over 10-60 s, as block D's
     probes; SD of such a gain about 4 dB).
  4. white's level (median RSSI) in DX_baseline, D_baseline and step 2. The model expects about -67 dBm in D-x.
"Did not help" (fixed now): the lying excess is not higher in D-x than in block D by at least 3 dB, and the pass fails.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-24_dx_block.py T_MAP.json MAIN_MAP.json
    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-24_dx_block.py --dry-run-old-data   (stand-ins from 21 December; exercises the code only)
"""
import importlib.util, json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
import corrections  # noqa: E402
_t = importlib.util.spec_from_file_location("ts", HERE / "2026-12-23_t_tonight.py"); ts = importlib.util.module_from_spec(_t); sys.modules["ts"] = ts; _t.loader.exec_module(ts)
sns = ts.sns
WHITE = 2
CHUNKS = ((60.0, 180.0), (180.0, 300.0)); EXCESS_WIN = (60.0, 300.0); PROBE_WIN = (10.0, 60.0)
PRED_LIE, PRED_SIT, HELP_DB = (7.5, 10.8), 3.0, 3.0
DX = ["DX_baseline", "DX_probe1", "DX_probe2", "DX_sit", "DX_lie", "DX_empty"]
D = ["D_baseline", "D_probe3", "D_probe4", "D_sit", "D_lie", "D_empty"]


def stop(msg): print(f"\nSTOP: {msg}\nNothing is read."); sys.exit(2)
def mdb(r): return 10 * np.log10(max(r, 1e-4) / max(1 - r, 1e-4)) if np.isfinite(r) else np.nan


def nobody_home(side_path):
    side = json.loads(Path(side_path).read_text()); rep = corrections.replaced(corrections.load(Path(side_path)))
    out = []
    for g in side["segments"]:
        if g.get("deleted") or g["id"] in rep or g.get("t_start") is None or g.get("t_stop") is None: continue
        empty = (g["kind"] == "baseline" and g.get("activity") == "empty") or (g["kind"] == "test" and g.get("truth") == "Empty")
        if empty and g["t_stop"] - g["t_start"] >= sns.DROP_S + sns.CHUNK_S: out.append(g["id"])
    return out


def chunks_of(g):
    dur = g["t_stop"] - g["t_start"]; a = sns.DROP_S; out = []
    while a + sns.CHUNK_S <= dur + 1e-6: out.append((a, a + sns.CHUNK_S)); a += sns.CHUNK_S
    return out


def main():
    dry = "--dry-run-old-data" in sys.argv
    if dry:
        side_p = ts.OLD; side = json.loads(side_p.read_text()); rep = corrections.replaced(corrections.load(side_p))
        segs0 = [g for g in side["segments"] if not g.get("deleted") and g["id"] not in rep and g.get("t_start")]
        by = lambda **kw: sorted([g for g in segs0 if all(g.get(k) == v for k, v in kw.items())], key=lambda g: g["t_start"])
        stand, sit, lie, tests = by(kind="teach", activity="standing", place="Room B"), by(kind="teach", activity="sitting", place="Room B"), \
            by(kind="teach", activity="lying", place="Room B"), [g for g in by(kind="test") if g.get("truth") == "Empty"]
        base = by(kind="baseline")[0]["id"]
        if len(stand) < 2 or not sit or not lie or not tests: stop("the 21 December session lacks the stand-ins")
        steps = {"DX_baseline": base, "DX_probe1": stand[0]["id"], "DX_probe2": stand[1]["id"], "DX_sit": sit[0]["id"], "DX_lie": lie[0]["id"], "DX_empty": tests[0]["id"],
                 "D_baseline": base, "D_probe3": stand[-2]["id"], "D_probe4": stand[-1]["id"], "D_sit": sit[-1]["id"], "D_lie": lie[-1]["id"], "D_empty": tests[-1]["id"], "2": base}
        print("DRY RUN on 21 December's recordings (stand-ins: Room B's standing, sitting and lying steps and the Empty tests, one layout only).")
        print("Not a result: it only exercises the code.\n")
    else:
        if len(sys.argv) < 3: stop("give the confirmed T map and the confirmed main map")
        T, M = (json.loads(Path(x).read_text()) for x in sys.argv[1:3])
        for m in (T, M):
            if "_draft" in m or m.get("_to_confirm"): stop("a map is still a draft: confirm it first (docs/after_the_session.md)")
        if T["session"] != M["session"]: stop("the two maps name different sessions")
        side_p = ROOT / T["session"]
        steps = {s: i for s, i in T["steps"].items() if s in DX}
        steps.update({s: i for s, i in M["steps"].items() if s in D or s == "2"})
        missing = [s for s in DX if s not in steps]
        if missing: stop(f"D-x is not complete in the T map: {missing} (D-x is read whole or not at all)")
    nob = nobody_home(side_p)
    ids = sorted(set(steps.values()) | set(nob))
    segs, data, raw = ts.load(side_p, ids)

    def slow(i, a, b, proj):
        g = segs[i]; d = data[i].get(WHITE)
        if d is None: return np.nan
        s_, p_ = ts.slow_proj(d, g["t_start"] + a, g["t_start"] + b); return p_ if proj else s_

    print("D-x READINGS (exploratory; plan T's amendment of 2026-12-24). White's link only.")
    pool = [(i, a, slow(i, a, b, True)) for i in nob for a, b in chunks_of(segs[i])]
    pool = [x for x in pool if np.isfinite(x[2])]
    if not pool: stop("no nobody-home chunk could be read on white")
    top = max(v for _, _, v in pool)
    lie_ch = [slow(steps["DX_lie"], a, b, True) for a, b in CHUNKS]
    ok = len(lie_ch) == 2 and all(np.isfinite(v) and v > top for v in lie_ch)
    print(f"\nPRIMARY: lying chunks on white (projection) {', '.join(f'{v:+.3f}' for v in lie_ch)}; the highest of {len(pool)} nobody-home chunks "
          f"{top:+.3f} (recording #{max(pool, key=lambda x: x[2])[0]}): {'PASS (lying seen on white)' if ok else 'FAIL'}")

    def excess(act):
        a, b = EXCESS_WIN; out = {}
        for blk, pre in (("D-x", "DX"), ("D", "D")):
            p_, e_ = f"{pre}_{act}", f"{pre}_empty"
            if p_ in steps and e_ in steps: out[blk] = mdb(slow(steps[p_], a, b, False)) - mdb(slow(steps[e_], a, b, False))
        return out
    lie, sit = excess("lie"), excess("sit")
    print("\nDESCRIPTIVE")
    for name, ex, pred in (("lying", lie, f"+{PRED_LIE[0]} to +{PRED_LIE[1]} dB"), ("sitting", sit, f"about +{PRED_SIT:.0f} dB")):
        line = f"  1-2. {name}: excess over its own Empty test, white, plain slow statistic 60-300 s: " + ", ".join(f"{k} {v:+.1f} dB" for k, v in ex.items())
        if len(ex) == 2: line += f"; D-x minus D {ex['D-x'] - ex['D']:+.1f} dB (predicted {pred})"
        print(line)
    pr = {k: [mdb(slow(steps[s], *PROBE_WIN, False)) for s in ss if s in steps] for k, ss in (("D-x", ["DX_probe1", "DX_probe2"]), ("D", ["D_probe3", "D_probe4"]))}
    print("  3. standing probes, white, m over 10-60 s: " + "; ".join(f"{k} {', '.join(f'{v:+.1f}' for v in vs)} dB" for k, vs in pr.items() if vs)
          + (f"; gain {np.mean(pr['D-x']) - np.mean(pr['D']):+.1f} dB (SD about 4 dB)" if pr.get("D-x") and pr.get("D") else ""))
    win = [(s, segs[steps[s]]["t_start"] + 60.0, segs[steps[s]]["t_stop"]) for s in ("DX_baseline", "D_baseline", "2") if s in steps]
    lv = ts.read_rssi(raw, win)
    print("  4. white's level (median RSSI after the first 60 s): " + ", ".join(f"{s} {lv.get(s, {}).get(WHITE, float('nan')):.0f} dBm" for s, _, _ in win)
          + " (the model expects about -67 dBm in D-x)")
    if len(lie) == 2:
        helped = (lie["D-x"] - lie["D"]) >= HELP_DB or ok
        print(f"\nDID IT HELP? {'yes or partly' if helped else 'NO: the crossing link did not help'} (fixed rule: not helped = lying excess not higher than "
              f"block D's by {HELP_DB:.0f} dB and the pass failed)")
    if dry: print("\nDRY RUN: the numbers above are stand-ins (one layout), not a result.")


if __name__ == "__main__":
    main()
