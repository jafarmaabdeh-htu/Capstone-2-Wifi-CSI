"""Check (2026-12-22, before any recording): every recording row of the three sheets the user follows
(docs/test_day_next_session.md with its helper block, docs/test_day_second_place.md) against the frozen scorers' plans:
the page button (kind), place, activity, the blind test's truth, People and the recording length. Run it again whenever a
sheet is edited; a mismatch means the sheet and the scorer disagree, and one of them must be corrected before recording.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/check_sheets_against_plans.py
"""
import importlib.util, json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); sys.modules[n] = m; s.loader.exec_module(m); return m
hs = load("hs", HERE / "score_helper_and_second_place.py"); sns = hs.sns
ps = load("ps", HERE / "2026-12-22_p_helper_alone.py")
ts = load("ts", HERE / "2026-12-23_t_tonight.py")                 # plan T, the new blocks of 23 December (added that day, before recording)


def secs(txt):
    m = re.search(r"other… (\d+)", txt)
    if m: return int(m.group(1))
    m = re.search(r"(\d+) min", txt); return 60 * int(m.group(1)) if m else None


def sheet_codes(path):
    """The step codes of the sheet's recording rows, in order (the guide's list must have exactly these)."""
    out = []
    for line in open(path):
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) >= 7 and c[0] not in ("#", "") and not set(c[0]) <= set("-") and page(c[3]) is not None: out.append(c[1])
    return out


def page(txt):
    t = txt.lower()
    if t.startswith("baseline"): return dict(kind="baseline")
    if t.startswith("blind test"): return dict(kind="test", truth="Empty" if "empty" in t else None)
    if t.startswith("teach"):
        parts = [x.strip() for x in txt.split(",")]; out = dict(kind="teach", place=parts[1], act=parts[2])
        pp = [x for x in parts if x.startswith("People")]
        if pp: out["people"] = pp[0].split()[1]
        return out
    return None


def main():
    problems, n = [], 0
    def check(sheet, plan, step, pg, length):
        nonlocal n
        p = plan.get(step)
        if p is None: problems.append(f"{sheet}: step {step} is not in the scorer's plan"); return
        n += 1
        if pg is None: problems.append(f"{sheet} {step}: the page column could not be read"); return
        if pg["kind"] != p["kind"]: problems.append(f"{sheet} {step}: kind {pg['kind']} against the plan's {p['kind']}")
        if p["kind"] == "teach" and (pg.get("place") != p["place"] or pg.get("act") != p["act"]): problems.append(f"{sheet} {step}: {pg.get('place')} {pg.get('act')} against the plan's {p['place']} {p['act']}")
        if p["kind"] == "test" and pg.get("truth") != p["truth"]: problems.append(f"{sheet} {step}: truth {pg.get('truth')} against the plan's {p['truth']}")
        if p.get("people") and pg.get("people") != p["people"]: problems.append(f"{sheet} {step}: People {pg.get('people')} against the plan's {p['people']}")
        if length != p["length"]: problems.append(f"{sheet} {step}: records {length} s against the plan's {p['length']} s")
    for line in open(ROOT / "docs/test_day_next_session.md"):
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) == 6 and re.fullmatch(r"\d+a?", c[0]) and c[0] != "1": check("step sheet", sns.PLAN, c[0], page(c[3]), secs(c[4]))
        if len(c) == 6 and re.fullmatch(r"E\d", c[0]): check("helper block", hs.E_PLAN, c[0], page(c[2]), secs(c[3]))
        if len(c) == 6 and re.fullmatch(r"P\d", c[0]):
            pl = {k: dict(kind="teach", place=v[0], act=v[1], length=v[2], people="1") for k, v in ps.PLAN.items()}
            check("option P", pl, c[0], page(c[2]), secs(c[3]))
            if "Person P2" not in c[2]: problems.append(f"option P {c[0]}: the page column does not say Person P2")
    names = {"A": "Room A", "B": "Room B", "C": "Room C", "Hallway": "Hallway"}
    for line in open(ROOT / "docs/test_day_second_place.md"):
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) == 5 and re.fullmatch(r"F\d+(-F\d+)?", c[0]):
            if "-" in c[0]:
                a, b = [int(x[1:]) for x in c[0].split("-")]; places = [x.strip() for x in re.search(r"order: (.*)$", c[1]).group(1).split(",")]
                for k, pl in zip(range(a, b + 1), places): check("second-place sheet", hs.F_PLAN, f"F{k}", dict(kind="teach", place=names[pl], act="walking"), secs(c[3]))
            else: check("second-place sheet", hs.F_PLAN, c[0], page(c[2]), secs(c[3]))
    tonight = ROOT / "docs/test_day_2026-12-23.md"
    if tonight.exists():
        seen = set()
        for line in open(tonight):
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            hit = [i for i, x in enumerate(c) if x in ts.PLAN]
            if not hit or len(c) < hit[0] + 5: continue
            i = hit[0]; st = c[i]; pl = ts.PLAN[st]; seen.add(st); pg = page(c[i + 2].replace(" (or C)", ""))
            plan_one = {st: dict(pl, place=pl.get("place"))}
            check("tonight's sheet", plan_one, st, pg, secs(c[i + 4]))
            if pl.get("mark") and f"mark {pl['mark']}" not in c[i + 2]: problems.append(f"tonight's sheet {st}: the page column does not set mark {pl['mark']}")
            if pl.get("note") and c[i + 3] != pl["note"]: problems.append(f"tonight's sheet {st}: note {c[i + 3]!r} against the plan's {pl['note']!r}")
            # the registered steps on tonight's sheet (block D, option D2, steps 3-9 as "main N")
        for line in open(tonight):
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            for i, x in enumerate(c):
                key = x[5:] if x.startswith("main ") else x
                if (x.startswith("main ") or x.startswith("D_") or x.startswith("D2_")) and key in sns.PLAN and len(c) >= i + 5:
                    check("tonight's sheet (registered)", sns.PLAN, key, page(c[i + 2]), secs(c[i + 4])); break
        missing = [x for x in ts.ORDER if x not in seen]
        if missing: problems.append(f"tonight's sheet: plan T steps with no row: {missing}")
    # the page's step guide (added 2026-12-24, before any recording with it): its saved step list equals what the sheet gives
    # now, every recording step in it agrees with the scorers' plans, and its timed actions fall at plan T's frozen times
    guide = ROOT / "phase1/plans/2026-12-23_sheet_steps.json"
    if tonight.exists() and guide.exists():
        gp = load("guide_plan", ROOT / "phase1/session/guide_plan.py")
        saved = json.loads(guide.read_text(encoding="utf-8"))
        if saved != gp.build(tonight): problems.append(f"{guide.name}: differs from what the sheet gives now: run phase1/session/guide_plan.py")
        recs = [it for it in saved["items"] if it["type"] == "record"]
        if [it["code"] for it in recs] != [x for x in sheet_codes(tonight)]: problems.append(f"{guide.name}: its recording steps are not the sheet's, in the sheet's order")
        for it in recs:
            key = it["code"][5:] if it["code"].startswith("main ") else it["code"]
            pg = dict(kind=it["kind"], place=it.get("place"), act=it.get("activity"), truth=it.get("truth"), people=it.get("people"))
            if key in ts.PLAN:
                pl = ts.PLAN[key]; check("guide's step list", {key: dict(pl, place=pl.get("place"))}, key, pg, it["record_for"])
                if (pl.get("mark") or "") != (it.get("mark") or ""): problems.append(f"guide's step list {key}: mark {it.get('mark')!r} against the plan's {pl.get('mark')!r}")
                if (pl.get("note") or "") != (it.get("note") or ""): problems.append(f"guide's step list {key}: note {it.get('note')!r} against the plan's {pl.get('note')!r}")
                if sorted(pl.get("places") or [pl.get("place")] if pl.get("place") else []) != sorted(it.get("places") or ([it["place"]] if it.get("place") else [])):
                    problems.append(f"guide's step list {key}: places {it.get('places')} against the plan's {pl.get('places') or pl.get('place')}")
            elif key in sns.PLAN: check("guide's step list (registered)", sns.PLAN, key, pg, it["record_for"])
            elif key != "check": problems.append(f"guide's step list: {it['code']} is in no scorer's plan")
            cues = [c[0] for c in it.get("cues") or []]
            want = ([60] if key.startswith("DM4_") else [c for c, _ in ts.DW_CUES] if key.startswith("DW_") else
                    [int(c) for c in ts.PM_CUES] if key in ("PM_sit", "PM_lie") else [])
            if cues != want: problems.append(f"guide's step list {key}: timed actions at {cues} s, plan T's at {want} s")
            if key.startswith("DM4_") and not (ts.MOVE[1] < 60 < ts.STILL[0]): problems.append("plan T's DM round 4 windows do not straddle 1:00")
            words = [c[1] for c in it.get("cues") or []]
            if key in ("PM_sit", "PM_lie") and any(words[k] != words[k % 6] for k in range(len(words))): problems.append(f"guide's step list {key}: the movements do not repeat every 2 minutes")
    print(f"{n} sheet rows checked against the scorers' plans")
    print("\n".join(problems) if problems else "every row agrees with the scorer's plan (kind, place, activity, truth, People, length)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
