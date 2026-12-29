"""DRAFT STEP MAP (written 2026-12-22, before any recording): reads a finished session's sidecar (and its corrections
file) and writes a DRAFT step map for one scorer's plan: "main" (score_next_session.py), "E" or "F"
(score_helper_and_second_place.py). Each segment is matched to the plan's steps by kind, place, activity, people, floor
mark, the notes the sheets ask for (H1-H3, "one in B", "calibration walk"), the registered length and the recording
order. It DECIDES NOTHING: every segment it could not match, every plan step it could not find, every redo candidate and
every guess between steps of different blocks is listed at the top under "_to_confirm"; the map carries a "_draft" key,
which both scorers refuse. It never runs a scorer and touches no number. Then: read the draft, settle every item,
`confirm_step_map.py`, and only then the scorer (docs/after_the_session.md).

    ~/.venvs/csi-wifi/bin/python phase1/analysis/draft_step_map.py main|E|F|P|T phase1/data/<stamp>_session.json [DRAFT.json] [--claimed T_MAP.json]
(P: option P, the helper alone, told from the user's steps by the page's Person field, P2. T: the new blocks of 23 December,
2026-12-23_t_tonight.py; draft and confirm T first, then draft main with --claimed and the confirmed T map, so that T's
segments are left out of the main map. Added 2026-12-23, before that night's recording.)
"""
import importlib.util, json, re, sys
from datetime import datetime
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
import corrections  # noqa: E402
def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m); return m

REDO_LOSS = 10.0                    # the loss redo rule (pre-registration, amendment of about 09:20)
MAIN_ORDER = (["2", "3", "4", "5", "6", "7", "8", "9", "9a", "H1", "H2", "H3", "10", "11", "12", "13", "14", "15", "15a", "16", "17", "18", "19", "20",
               "21", "22", "22a", "23", "24", "D_probe1", "D_probe2"] + [f"G{i}" for i in range(1, 10)] + ["G_empty", "D_baseline", "D_probe3", "D_probe4", "D_sit",
               "D_lie", "D_empty", "D2_high_lie", "D2_high_empty", "D2_low_lie", "D2_low_empty"])       # the step sheet's recording order
ANY_TIME = {"H1", "H2", "H3"}       # block H may come any time after step 2 (the step sheet)


def plan_of(which):
    if which == "main":
        sns = _load("sns", HERE / "score_next_session.py"); P = {s: dict(p, block=p["block"]) for s, p in sns.PLAN.items()}
        assert set(P) == set(MAIN_ORDER), "the recording order does not cover the plan"
        return P, MAIN_ORDER
    if which == "T":                                  # the new blocks of 23 December, scored by 2026-12-23_t_tonight.py; every block optional
        ts = _load("ts", HERE / "2026-12-23_t_tonight.py"); P, order = ts.build_plan()
        return {s: dict(p, group=("DM_B" if p["block"] == "DM" and p.get("mark", "  ")[0] == "B" else p["block"])) for s, p in P.items()}, order
    if which == "P":                                  # option P, the helper alone (Person P2), scored by its own script
        ps = _load("ps", HERE / "2026-12-22_p_helper_alone.py"); order = list(ps.PLAN)
        return {s: dict(kind="teach", place=ps.PLAN[s][0], act=ps.PLAN[s][1], length=ps.PLAN[s][2], people="1", person="P2", block="P") for s in order}, order
    hs = _load("hs", HERE / "score_helper_and_second_place.py")
    if which == "E":
        order = ["E0", "E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8"]
        return {s: dict(hs.E_PLAN[s], block=hs.E_PLAN[s].get("group", "E")) for s in order}, order
    order = [f"F{i}" for i in range(1, 23)]
    return {s: dict(hs.F_PLAN[s], block="F") for s in order}, order


def labels_match(which, s, p, g):
    helper = (g.get("person") or "").strip().upper() == "P2"
    if (which == "P") != helper: return False         # the helper's steps (Person P2) belong to option P only
    if g["kind"] != p["kind"]: return False
    if p["kind"] == "teach" and (g.get("place") not in p.get("places", [p.get("place")]) or g.get("activity") != p["act"]): return False
    if p["kind"] == "test" and g.get("truth") != p["truth"]: return False
    if p.get("mark") and g.get("mark") != p["mark"]: return False
    if p.get("people") and g.get("people") != p["people"]: return False
    note = (g.get("note") or "").lower()
    tags = set(re.findall(r"\b(dm|dw|pm|p3|dx|check)\b", note))           # the note tags of 23 December's blocks (plan T; "dx" added 2026-12-24 with D-x) and its "check" recording
    if which == "T" and p.get("note") and p["note"].lower() not in tags: return False
    if which != "T" and tags: return False                                  # a recording tagged for plan T is never a step of another plan
    if which == "main":
        named = [h for h in ("h1", "h2", "h3") if h in note]
        if s in ANY_TIME: return s.lower() in named
        if p["kind"] == "test" and named: return False                     # a recording noted as H is never another step
    if which == "E" and s in ("E2", "E3", "E5", "E6"): return ("one in b" in note) == (s in ("E3", "E6"))
    if which == "F" and p["kind"] == "teach" and p["place"] == "Hallway":                    # the 2-minute calibration walk, by its note or, without one, its length
        cal = "calibration" in note or (g["t_stop"] - g["t_start"] > 90 and "walk" not in note.replace("calibration walk", ""))
        return cal == (s == "F2")
    return True


def fits(p, dur): return 0.5 * p["length"] <= dur <= p["length"] + 60


def draft(which, side_path, claimed=None):
    side_path = Path(side_path); side = json.loads(side_path.read_text()); P, order = plan_of(which); idx = {s: i for i, s in enumerate(order)}
    claimed_ids = set()
    if claimed:
        cm = json.loads(Path(claimed).read_text())
        if "_draft" in cm: print("STOP: the --claimed map is still a draft: confirm it first"); sys.exit(2)
        claimed_ids = set(cm.get("steps", {}).values()) | {int(k) for k, v in cm.get("extra", {}).items() if str(v).startswith("loss_redo")}
    corr = corrections.load(side_path); rep = corrections.replaced(corr); relab = {}
    for r in corr.get("relabel", []): relab.setdefault(r["segment"], {})[r["field"]] = r["corrected"]
    todo, notes, steps, extra, lost = [], [], {}, {}, {}
    segs = sorted([dict(g, **relab.get(g["id"], {})) for g in side["segments"] if not g.get("deleted") and g.get("t_start") is not None], key=lambda g: g["t_start"])
    if claimed_ids:
        notes.append(f"{sum(g['id'] in claimed_ids for g in segs)} segments are claimed by the confirmed map {Path(claimed).name}: left out of this map")
        segs = [g for g in segs if g["id"] not in claimed_ids]
    for g in side["segments"]:
        if g.get("deleted"): notes.append(f"segment #{g['id']} is deleted in the sidecar: left out (the scorers do the same)")
    def desc(g):
        lo = {tx: v.get("loss") for tx, v in (g.get("links") or {}).items()}
        return (f"#{g['id']} ({g['kind']}{', ' + str(g.get('place')) if g.get('place') else ''}{', ' + str(g.get('activity')) if g['kind'] == 'teach' else ''}"
                f"{', truth ' + str(g.get('truth')) if g['kind'] == 'test' else ''}{', People ' + str(g.get('people')) if g.get('people') and which == 'E' else ''}"
                f"{', mark ' + str(g.get('mark')) if g.get('mark') else ''}, {g['t_stop'] - g['t_start']:.0f} s{', note ' + repr(g.get('note')) if g.get('note') else ''}"
                f"{', loss ' + ', '.join(f'TX{tx} {v:.0f} %' for tx, v in sorted(lo.items()) if v is not None) if lo else ''})")
    def lossy(g): return any(v is not None and v > REDO_LOSS for v in ((x.get("loss") for x in (g.get("links") or {}).values())))
    last = None                                                           # (segment, step) of the last segment that took a step
    for g in segs:
        if g["id"] in rep:
            notes.append(f"segment {desc(g)} was replaced by #{rep[g['id']]} in the corrections file: left out (the scorers do the same)"); continue
        dur = g["t_stop"] - g["t_start"]
        if last is not None and labels_match(which, last[1], P[last[1]], g) and lossy(last[0]):
            st_ = last[1]; extra[str(last[0]["id"])] = f"loss_redo {st_} (to confirm)"; steps[st_] = g["id"]
            todo.append(f"step {st_}: {desc(last[0])} lost more than {REDO_LOSS:.0f} % on a link and {desc(g)} follows with the same labels: proposed as its loss redo "
                        f"(the later one is scored). To confirm: write the extra entry as \"loss_redo {st_}\" if this was the redo, else map #{g['id']} to its own step.")
            last = (g, st_); continue
        if which == "E" and (g.get("person") or "").strip().upper() == "P2":
            extra[str(g["id"])] = "option P, the helper alone (Person P2): scored by 2026-12-22_p_helper_alone.py"; continue
        if which == "P" and (g.get("person") or "").strip().upper() != "P2":
            extra[str(g["id"])] = "not option P (Person is not P2): block E's or the main session's"; continue
        cand = [s for s in order if s not in steps and labels_match(which, s, P[s], g)]
        tier = [s for s in cand if fits(P[s], dur)] or cand
        if not tier:
            extra[str(g["id"])] = "UNMATCHED (to confirm)"
            todo.append(f"segment {desc(g)} matches no step of the plan that is still open: declare it extra with a reason, or map it by hand")
            continue
        s = tier[0]; steps[s] = g["id"]
        if tier is cand and not fits(P[s], dur): notes.append(f"step {s} = {desc(g)}: the registered length is {P[s]['length']} s (cut short or longer: the scorer notes it)")
        others = [x for x in tier[1:] if P[x]["block"] != P[s]["block"]] if "group" in P[s] else []    # a required step goes by the order; a guess among options is flagged
        if others: todo.append(f"step {s} = {desc(g)} by the recording order; it could also be {', '.join(others)} (same labels, another block): to confirm")
        if last is not None and s not in ANY_TIME and last[1] not in ANY_TIME:
            skipped = [x for x in order[idx[last[1]] + 1:idx[s]] if x not in steps and "group" not in P[x] and x not in ANY_TIME]
            if idx[s] < idx[last[1]]: todo.append(f"step {s} = {desc(g)} was recorded after step {last[1]}, against the plan's order: to confirm")
            elif skipped: todo.append(f"step {s} = {desc(g)} follows step {last[1]}, but {', '.join(skipped)} came between them in the plan and have no recording yet: to confirm (skipped, or recorded out of order)")
        if lossy(g): notes.append(f"step {s} = {desc(g)} lost more than {REDO_LOSS:.0f} % on a link; if it was not recorded again, the primary reading keeps it as it is")
        last = (g, s)
    for s in order:
        if s in steps: continue
        if "group" not in P[s] and s not in ANY_TIME:
            lost[s] = "NOT FOUND (to confirm)"; todo.append(f"plan step {s} ({P[s]['kind']}{', ' + P[s].get('place', '') if P[s]['kind'] == 'teach' else ''}"
                                                            f"{', ' + P[s].get('act', '') if P[s]['kind'] == 'teach' else ''}) has no recording: declare it lost with the reason, or map it by hand")
    groups = {}
    for s, p in P.items():
        if "group" in p: groups.setdefault(p["group"], []).append(s)
    for grp, members in groups.items():
        have = [s for s in members if s in steps]
        if have and len(have) < len(members):
            if grp == "H" and set(have) == {"H2", "H3"}:
                todo.append("block H: H2 and H3 found, H1 not as its own recording; if H2 and H3 followed right after step 9, write \"H1\": \"9\" (step 9 counts as H1), else declare H1 lost")
            else:
                todo.append(f"optional block {grp} partly found ({', '.join(have)}; missing {', '.join(s for s in members if s not in steps)}): map the rest or declare it lost (a block is scored whole or not at all)")
                for s in members:
                    if s not in steps: lost[s] = "NOT FOUND (to confirm)"
        elif not have: notes.append(f"optional {grp}: not recorded")
    out = {"_draft": f"DRAFT written by draft_step_map.py ({which}) at {datetime.now():%Y-%m-%d %H:%M} from {side_path.name}. Read it; settle every item under "
                     f"_to_confirm (and delete each item once settled); then run confirm_step_map.py. The scorers refuse a map with this key.",
           "_to_confirm": todo, "_notes": notes,
           "session": str(side_path.resolve().relative_to(ROOT)) if side_path.resolve().is_relative_to(ROOT) else str(side_path.resolve()),
           "steps": {s: steps[s] for s in order if s in steps}, "lost": lost, "extra": extra}
    if which == "E" and "E0" not in steps:
        out["p0_one"] = {"session": "TO FILL IN (to confirm): the main session's sidecar", "segment": "TO FILL IN: step 3 of that session", "same_night": "TO FILL IN: true or false"}
        todo.append("P0(1) for the sitting scenes: E0 was not recorded, so fill in p0_one with the main session's step 3 (clarification E4)")
    return out


def main():
    args = list(sys.argv[1:]); claimed = None
    if "--claimed" in args: i = args.index("--claimed"); claimed = args[i + 1]; del args[i:i + 2]
    if len(args) < 2 or args[0] not in ("main", "E", "F", "P", "T"): print(__doc__); sys.exit(1)
    which, side = args[0], Path(args[1])
    out_p = Path(args[2]) if len(args) > 2 else side.with_name(side.name.replace("_session.json", f"_stepmap_{which}_DRAFT.json"))
    d = draft(which, side, claimed); out_p.write_text(json.dumps(d, indent=1) + "\n")
    print(f"DRAFT step map ({which}) written to {out_p}: {len(d['steps'])} steps mapped, {len(d['lost'])} not found, {len(d['extra'])} extra")
    print(f"\nTO CONFIRM ({len(d['_to_confirm'])}):" if d["_to_confirm"] else "\nnothing to confirm; still read the map before confirming it")
    for i, t in enumerate(d["_to_confirm"], 1): print(f"  {i}. {t}")
    if d["_notes"]: print("\nnotes (no action needed):"); [print(f"  - {n}") for n in d["_notes"]]
    print("\nThis is a draft: no scorer was run. Next: settle the items above in the file, then confirm_step_map.py.")


if __name__ == "__main__":
    main()
