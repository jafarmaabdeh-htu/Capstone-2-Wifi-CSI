"""Option P, another person alone (pre-registration, block E's option P, written 2026-12-22 about 11:20 before any
recording; frozen with that text). The helper alone in the rooms while the user is out of the building: the registered
rules and cuts unchanged, J1b-z only (no baseline on the helper night), counts with no pass mark, each beside the user's
steps of the same kind; and per step one descriptive line placing the helper's sizes (best of 3 links) against the user's.
No change to the frozen scorers: their functions are imported as they are.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_p_helper_alone.py P_MAP.json [--dry-run-old-data]
P_MAP.json: {"session": helper night sidecar, "steps": {"P1": id, ..., "P6": id},
             "user": {"E1": id, "E0": id or null},                                   # the user's same-session steps
             "p0_one": {"session": main sidecar, "segment": id} (optional),          # step 3 of the main session, same night
             "user_same_night": {"session": main sidecar, "walking": [ids], "standing": [ids], "sitting": [ids]} (optional)}
--dry-run-old-data: stand-ins from an old recording (the Person and People checks are relaxed); labelled DRY RUN.
"""
import importlib.util, json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
import rawwin  # noqa: E402
_h = importlib.util.spec_from_file_location("hs", HERE / "score_helper_and_second_place.py"); hs = importlib.util.module_from_spec(_h); sys.modules["hs"] = hs; _h.loader.exec_module(hs)
sns = hs.sns
PLAN = {"P1": ("Room A", "walking", 120), "P2": ("Room B", "standing", 120), "P3": ("Room C", "walking", 120),
        "P4": ("Room A", "standing", 120), "P5": ("Room B", "walking", 120), "P6": ("Room B", "sitting", 600)}
WIN = {"walking": (10.0, 60.0), "standing": (10.0, 60.0), "sitting": (30.0, 100.0)}
RANGES_21 = HERE / "frozen/p_user_ranges_2026-12-21.json"          # the user's sizes on 2026-12-21 (best of 3), frozen with this script
USER_SIT_RATE = ("the user's own rate with the same rule on 2026-12-21 (cold start, 30-100 s): projection {proj} of 6 in the frozen run "
                 "(4 of 6 in S19's: near z 5 the shuffles decide), plain {plain} of 6")
CAVEAT_21 = "against 2026-12-21 the comparison mixes person and night (the boards were taped anew; levels differ)"
SIT_CAUTION = "sitting does not repeat well even for one person (about 8 dB between rounds)"


def stop(msg): print(f"\nSTOP: {msg}\nNothing is scored."); sys.exit(2)


def load(side_path, ids):
    side = json.loads(Path(side_path).read_text()); segs = {g["id"]: g for g in side["segments"]}
    D = rawwin.load(Path(side_path).with_name(side["raw_file"]), [(i, segs[i]["t_start"], segs[i]["t_stop"]) for i in ids])
    return segs, {i: {tx: hs.prep(*v) for tx, v in D.get(i, {}).items()} for i in ids}


def measure(seg, data, kind, rng):
    a0, b0 = WIN[kind]; A, B = seg["t_start"] + a0, seg["t_start"] + b0; per = {}
    for tx, (t, seq, amp) in data.items():
        i, j = np.searchsorted(t, [A, B]); tt, sq, am = t[i:j], seq[i:j], amp[i:j]
        if len(tt) < sns.FAST_PKTS: continue
        zf, zs = sns.zlink_arrays(tt, sq, am, A, B, rng); zp = sns.zlink_arrays(tt, sq, am, A, B, rng, use_proj=True)[1]
        X = sns.blocks(tt, am, A, B)
        per[tx] = dict(fast=sns.fast_stat(am, sq), slow=sns.lag1_mean(sns.highpass(X)) if len(X) >= 20 else np.nan,
                       proj=sns.lag1_mean(sns.highpass(X @ sns.B3)) if len(X) >= 20 else np.nan, zf=zf, zs=zs, zp=zp)
    if not per: return None
    best = lambda k: max((v[k] for v in per.values() if np.isfinite(v[k])), default=np.nan)
    present = any((v["zf"] > sns.J1_Z) or (v["zs"] > sns.J1_Z) for v in per.values())
    room = sns.BOARD_ROOM[max(per, key=lambda tx: per[tx]["fast"] if np.isfinite(per[tx]["fast"]) else -np.inf)]
    return dict(fast=best("fast"), slow=best("slow"), proj=best("proj"), present=present, walking=present and best("fast") > sns.WALK_FAST, room=room,
                sit_plain=any(v["zs"] > sns.J1_Z for v in per.values()), sit_proj=any(v["zp"] > sns.J1_Z for v in per.values()))


def validate(sp, steps, dry):
    """the map against the sidecar alone (before any data is read)"""
    segs = {g["id"]: g for g in json.loads(Path(sp).read_text())["segments"] if not g.get("deleted")}
    for s in steps:
        if s not in PLAN: stop(f"'{s}' is not a step of option P")
    for s, i in steps.items():
        place, act, length = PLAN[s]; g = segs.get(i)
        if not isinstance(i, int) or g is None: stop(f"{s}: segment #{i} does not exist")
        if g["kind"] != "teach" or g.get("place") != place or g.get("activity") != act: stop(f"{s} expects Teach {place} {act}, segment #{i} is {g['kind']} {g.get('place')} {g.get('activity')}")
        if not dry and (g.get("people") != "1" or (g.get("person") or "").strip().upper() != "P2"): stop(f"{s} expects People 1 and Person P2, segment #{i} has People {g.get('people')}, Person {g.get('person')}")
    return segs


def call_line(kind, m, room=None):
    if m is None: return "no data"
    if kind == "walking": return f"{'called walking' if m['walking'] else ('present, called still' if m['present'] else 'not found')}; strongest board names {m['room']}" + (f" ({'right' if m['room'] == room else 'wrong'})" if room else "")
    if kind == "standing": return f"{'present' if m['present'] else 'not found'}, called {'still' if m['present'] and not m['walking'] else ('walking' if m['walking'] else '-')}"
    return f"found by the plain statistic: {'yes' if m['sit_plain'] else 'no'}; by the projection: {'yes' if m['sit_proj'] else 'no'}"


def size_line(m, ref, kind):
    keys = ("fast", "slow") + (("proj",) if kind == "sitting" else ())
    out = []
    for k in keys:
        lo, hi = ref.get(k, (np.nan, np.nan)); v = m[k]; where = "inside" if lo - 1e-9 <= v <= hi + 1e-9 else ("above" if v > hi else "below")
        out.append(f"{k} {v:+.3f} ({where} {lo:+.3f} to {hi:+.3f})")
    return "; ".join(out)


def main():
    args = sys.argv[1:]; dry = "--dry-run-old-data" in args; M = json.loads(Path(args[0]).read_text()); sp = ROOT / M["session"]
    steps = {k: v for k, v in M["steps"].items()}; user = M.get("user", {})
    validate(sp, steps, dry)
    ids = list(steps.values()) + [v for v in user.values() if v]
    segs, data = load(sp, ids)
    print("=" * 100)
    if dry: print("DRY RUN ON OLD DATA. NOT A RESULT. Stand-ins of one person stand in for the helper.")
    print(f"Option P, the helper alone: {sp.name}"); print("=" * 100)
    rng = np.random.default_rng(13); res = {s: measure(segs[i], data[i], PLAN[s][1], rng) for s, i in steps.items()}
    ures = {k: (measure(segs[i], data[i], "walking" if k == "E1" else "sitting", rng) if i else None) for k, i in user.items()}
    print("THE COUNTS (registered rules and cuts, J1b-z; no pass mark):")
    for s in steps: print(f"  {s} helper {PLAN[s][0]} {PLAN[s][1]}: " + call_line(PLAN[s][1], res[s], PLAN[s][0]))
    walks = [s for s in steps if PLAN[s][1] == "walking"]; stands = [s for s in steps if PLAN[s][1] == "standing"]
    print(f"  walks called walking {sum(bool(res[s] and res[s]['walking']) for s in walks)} of {len(walks)}, rooms right {sum(bool(res[s] and res[s]['room'] == PLAN[s][0]) for s in walks)} of {len(walks)} "
          f"(predicted 3 of 3 and 3 of 3); stands present and called still {sum(bool(res[s] and res[s]['present'] and not res[s]['walking']) for s in stands)} of {len(stands)} (predicted 2 of 2)")
    rng21 = json.loads(RANGES_21.read_text())
    if "P6" in res and res["P6"]:
        print("  sitting (P6): " + call_line("sitting", res["P6"]) + "; to be read against " + USER_SIT_RATE.format(proj=rng21.get("sitting_proj_found", "?"), plain=rng21.get("sitting_plain_found", "?")))
    print("\nTHE SIZES (best of 3 links), headline first: the clean pairs, same night and same place")
    if user.get("E1") and ures.get("E1") and res.get("P1"):
        print(f"  P1 against E1 (both walking in Room A, same night): fast {res['P1']['fast']:+.3f} against {ures['E1']['fast']:+.3f}; slow {res['P1']['slow']:+.3f} against {ures['E1']['slow']:+.3f}")
    else: print("  P1 against E1: E1 not in the map")
    if user.get("E0") and ures.get("E0") and res.get("P6"):
        print(f"  P6 against E0 (both sitting, same night): slow {res['P6']['slow']:+.3f} against {ures['E0']['slow']:+.3f}; projection {res['P6']['proj']:+.3f} against {ures['E0']['proj']:+.3f} ({SIT_CAUTION})")
    else: print("  P6 against E0: E0 not recorded")
    same = None
    if M.get("user_same_night"):
        u = M["user_same_night"]; ids2 = [i for k in ("walking", "standing", "sitting") for i in u.get(k, [])]; segs2, data2 = load(ROOT / u["session"], ids2); same = {}
        for k in ("walking", "standing", "sitting"):
            ms = [measure(segs2[i], data2[i], k, rng) for i in u.get(k, [])]; ms = [m for m in ms if m]
            if ms: same[k] = {q: (min(m[q] for m in ms), max(m[q] for m in ms)) for q in ("fast", "slow", "proj")}
    print("\n  each step against the user's range of the same kind:")
    for s in steps:
        kind = PLAN[s][1]; m = res[s]
        if m is None: continue
        ref21 = {q: tuple(rng21[kind][q]) for q in ("fast", "slow", "proj") if q in rng21.get(kind, {})}
        print(f"  {s} ({kind}): against 2026-12-21: " + size_line(m, ref21, kind) + f" [{CAVEAT_21}]")
        if same and kind in same: print(f"  {s} ({kind}): against the same night's main session: " + size_line(m, same[kind], kind))
    if not same: print("  (no same-night main-session steps in the map: 2026-12-21 alone, with the caveat above)")
    if dry: print("\nDRY RUN ON OLD DATA. NOT A RESULT.")


if __name__ == "__main__":
    main()
