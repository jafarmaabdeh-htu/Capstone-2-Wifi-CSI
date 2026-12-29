"""STEP GUIDE PLAN (written 2026-12-24, before any recording with it): turns a step sheet into the step list that the
session page's guide shows (tools/session.sh --guide). Every step's page settings (button, place, activity, People,
floor mark, note, record length, start delay, the blind test's truth), its timed actions (the times and words the page
calls out) and the set-up lists are READ FROM THE SHEET'S TABLES AND LISTS, never typed here. Only the plain names and
one-line reasons of the tests (DISPLAY below) and the spoken short forms of the actions are this file's own: the user
does not use the plans' letters, and a cue must be short enough to understand through a closed door.

    ~/.venvs/csi-wifi/bin/python phase1/session/guide_plan.py [SHEET]           write the step list from the sheet
    ~/.venvs/csi-wifi/bin/python phase1/session/guide_plan.py [SHEET] --check   the saved step list equals what the sheet gives now

SHEET is a key of SHEETS below: 2026-12-23 (the default, the sheet recorded on 24 December), 2026-12-26 (the blind test,
added on 26 December; its blind trials are numbered cards), 2026-12-27 (the Room A blind test on yellow alone) or
2026-12-27-rc (the second Room A session, RC, registered on 27 December).

check_sheets_against_plans.py also checks the saved list against the sheet and every recording step against the
scorers' plans. The guide changes nothing on the sheet: if the sheet changes, run this again (the check says so).
"""
import hashlib, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHEET = ROOT / "docs/test_day_2026-12-23.md"
OUT = ROOT / "phase1/plans/2026-12-23_sheet_steps.json"
NOTE = ("The steps of the sheet of 23 December (docs/test_day_2026-12-23.md). The session is "
        "recorded on the night of 24 December; nothing else changed.")

# The plain names and the one-line reasons the guide shows; the codes stay as small labels and in the saved data. Keyed by the block, found from the step codes.
DISPLAY = {
    "start": ("Before you start", "Set up, then the empty-house recording that every test is compared with."),
    "DM": ("Distance test: side steps on the floor marks",
           "Does the signal show how far you are from the door board? One round showed it in Rooms A and C; "
           "four rounds tell whether it repeats."),
    "DW": ("Walks between the marks", "Does the signal show walking towards or away from a board, and roughly how far?"),
    "PM": ("Sitting and lying with small natural movements",
           "People are never statue-still: which small movements show, and how long the page must watch to find a "
           "resting person."),
    "D": ("Pink next to Room B (optional)", "Lying has not been found yet: this puts a link right past Room B's bed."),
    "HL": ("High board: white at the top of Room B's door (optional)", "Does a higher antenna see a lying person better?"),
    "P3": ("Pink 3.3 m further back (optional)", "Tests a better permanent spot for pink."),
    "DX": ("A link across Room B's bed (optional)",
           "Lying has not been found yet: white's line then runs right through the bed's head end, where the chest is."),
    "AB": ("Long sitting and lying tests (optional)", "The registered 10-minute sitting and lying tests, one per room."),
}
# The sheet of 26 December (the blind test, added 2026-12-26 before any recording of that night): its own plain names.
DISPLAY_1226 = {
    "start": ("Before you start", "Set up, then the empty-house recording that every answer is compared with."),
    "SW": ("Set-up walks: one walk per room",
           "Each room's walk sets that room's distance cuts, the way a new building would be set up."),
    "BT1": ("Blind test, first half (trials 1-18)",
            "Your list says what to do in each trial; the page and the rules never see it."),
    "BT2": ("Blind test, second half (trials 19-36)", "The same as the first half."),
    "DX": ("The bed test in Room B (last, optional)",
           "A still lying person has not been found yet: white's line then runs right through the bed, where the chest is."),
}
# The sheet of 27 December (the Room A blind test on yellow alone, added 2026-12-27 before any recording of it).
DISPLAY_1227 = {
    "start": ("Before you start", "Set up, then the empty-house recording that every answer is compared with."),
    "SW": ("Set-up walk in Room A", "The walk sets Room A's distance cuts, the way a new building would be set up."),
    "BT1": ("Blind test, rounds 1 and 2 (trials 1-14)", "Each card says what to do in that trial."),
    "BT2": ("Blind test, rounds 3 and 4 (trials 15-28)", "The same as rounds 1 and 2."),
}
# The RC sheet (the second Room A session, added 2026-12-27 after its registration 432985f and before any recording of it).
DISPLAY_RC = {
    "start": ("Before you start", "Set up, then the empty-house recording that every answer is compared with."),
    "SW": ("Set-up walk in Room A", "The walk sets Room A's distance cuts, the way a new building would be set up."),
    "BT1": ("Blind test, rounds 1 and 2 (trials 1-14)", "Each card says what to do in that trial."),
    "BT3": ("Blind test, round 3 (trials 15-21)", "The same as rounds 1 and 2; after it, three rounds are done as planned."),
    "BT4": ("Blind test, round 4 (trials 22-28, optional)",
            "The same again, only if you can finish all seven: a round counts only when all seven are recorded."),
    "EB": ("End block (optional, outside the blind test)",
           "Standing beside the bed, lying with counted breaths, and a second empty-house recording; nothing here is scored blind."),
}
SHEETS = {
    "2026-12-23": dict(sheet=SHEET, out=OUT, note=NOTE, display=DISPLAY),
    "2026-12-26": dict(sheet=ROOT / "docs/test_day_2026-12-26.md", out=ROOT / "phase1/plans/2026-12-26_sheet_steps.json",
                       note=("The steps of the sheet of 26 December (docs/test_day_2026-12-26.md): the blind test, the final "
                             "recording night. The blind trials are numbered cards; what each person trial is stays on the "
                             "tester's own list, never on the Mac."),
                       display=DISPLAY_1226),
    "2026-12-27": dict(sheet=ROOT / "docs/test_day_2026-12-27.md", out=ROOT / "phase1/plans/2026-12-27_sheet_steps.json",
                       note=("The steps of the sheet of 27 December (docs/test_day_2026-12-27.md): the Room A blind test on "
                             "yellow alone (orange's and white's antennas were cut). The blind trials are numbered cards; "
                             "each card says what to do."),
                       display=DISPLAY_1227),
    "2026-12-27-rc": dict(sheet=ROOT / "docs/test_day_2026-12-27_rc.md", out=ROOT / "phase1/plans/2026-12-27_sheet_steps_rc.json",
                          note=("The steps of the RC sheet (docs/test_day_2026-12-27_rc.md): the second Room A session on "
                                "yellow alone, registered on 27 December (docs/results/2026-12-27_rc_registration.md). The blind "
                                "trials are numbered cards; each card says what to do. Three rounds planned; round 4 and the end "
                                "block are optional."),
                          display=DISPLAY_RC),
}
ROOMS = ("Room A", "Room B", "Room C", "Hallway", "Entrance")


def md(s):
    """Markdown emphasis and code marks out, spaces tidied."""
    return " ".join(re.sub(r"\*\*|`", "", s).split())


def secs(txt):
    m = re.search(r"other… (\d+)", txt)
    if m: return int(m.group(1))
    m = re.search(r"(\d+) min", txt); return 60 * int(m.group(1)) if m else None


def clock(txt):
    m = re.fullmatch(r"(\d+):(\d\d)", txt.strip()); return 60 * int(m.group(1)) + int(m.group(2)) if m else None


def spoken(txt):
    """The words the page says at a timed action: the sheet's action up to its first ';', brackets read aloud."""
    s = md(txt).split(";")[0].strip()
    return re.sub(r"\s*\((or [^)]*)\)", r", \1", s)


def page(txt):
    """The sheet's page column: button, place (and the other room a step allows), activity, People, floor mark."""
    t, txt = txt.lower(), md(txt)
    if t.startswith("baseline"): return dict(kind="baseline", truth=None)
    if t.startswith("blind test"): return dict(kind="test", truth="Empty" if "empty" in t else None)
    if not t.startswith("teach"): return None
    parts = [x.strip() for x in txt.split(",")]
    place = parts[1]; places = [place]
    m = re.fullmatch(r"(Room ([ABC])) \(or ([ABC])\)", place)
    if m: place, places = m.group(1), [m.group(1), f"Room {m.group(3)}"]
    assert place in ROOMS, f"unknown place in {txt!r}"
    pp = [x for x in parts if x.startswith("People")]
    mk = re.search(r"\bmark ([A-C][1-3])\b", txt)
    return dict(kind="teach", place=place, places=places, activity=parts[2], people=pp[0].split()[1] if pp else "1",
                mark=mk.group(1) if mk else "")


def block_of(code, title):
    if code in ("set-up", "main 2", "W0"): return "start"
    if title.startswith("Side steps"): return "DM"
    if title.startswith("DW"): return "DW"
    if title.startswith("PM"): return "PM"
    if title.startswith("D-x"): return "DX"
    if title.startswith("Block D"): return "D"
    if title.startswith("HL"): return "HL"
    if title.startswith("P3"): return "P3"
    if title.startswith("PART 3"): return "AB"
    if title.startswith("SW"): return "SW"                                   # the sheet of 26 December
    if title.startswith("Blind test, half 1"): return "BT1"
    if title.startswith("Blind test, half 2"): return "BT2"
    if title.startswith("Blind test, round 3"): return "BT3"                # the RC sheet (registered 27 December)
    if title.startswith("Blind test, round 4"): return "BT4"
    if title.startswith("End block"): return "EB"
    raise ValueError(f"no block for {code!r} under {title!r}")


def build(sheet=SHEET, out=OUT, note=NOTE, display=DISPLAY):
    text = Path(sheet).read_text(encoding="utf-8")
    lines = text.splitlines()
    setup = {"ticks": [], "rules": [], "battery": [], "page": [], "measure": []}
    items, blocks, part, section, title, how, timing = [], {}, None, None, None, [], None
    para, bullets = [], []

    def flush_para():
        nonlocal title, how, para, timing
        if not para: return
        p = " ".join(para); para = []
        if p.startswith("**") and part:                                   # a test's bold title starts its block
            title = md(p[2:p.index("**", 2)]).rstrip(":.").strip()
            rest = md(p[p.index("**", 2) + 2:])
            how, timing = ([rest] if rest else []), None

    def bullet_target():
        if section == "Rules for every recording": return setup["rules"]
        if section and section.startswith("Battery rules"): return setup["battery"]
        if section == "On the page": return setup["page"]
        if part and title is not None: return how
        if part and part.startswith("PART 3"): return how
        return None

    def flush_bullets():
        nonlocal bullets
        tgt = bullet_target()
        if tgt is not None:
            for b in bullets:
                tgt.append(b)
        bullets = []

    i = 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("#"):
            flush_para(); flush_bullets()
            h = ln.lstrip("#").strip()
            if h.startswith("PART"):
                part, section, title, how, timing = md(h), None, None, [], None
                if h.startswith("PART 3"): title = "PART 3"
                while i + 1 < len(lines) and lines[i + 1].startswith("## ") and not lines[i + 1][3:].startswith("PART"):
                    i += 1; part += " " + md(lines[i][3:])                        # a heading that runs over two lines
            elif part and not h.startswith("PART"):
                part, section, title = None, h, None
            else:
                section = h
            i += 1; continue
        if ln.startswith("|"):
            flush_para(); flush_bullets()
            tbl = []
            while i < len(lines) and lines[i].startswith("|"):
                tbl.append([x.strip() for x in lines[i].strip().strip("|").split("|")]); i += 1
            head, rows = tbl[0], [r for r in tbl[2:]]
            if head[:2] == ["What", "Value"]:
                for r in rows:
                    setup["measure"].append(dict(what=md(r[0]), value=md(r[1]), tag=md(r[2]) if len(r) > 2 else ""))
            elif head[0] == "Time":
                timing = dict(cols=[md(h) for h in head[1:]], rows=[(r[0], [md(x) for x in r[1:]]) for r in rows])
            elif head[:2] == ["#", "Step"]:
                for r in rows:
                    items.append(row_item(r, part, title, how, timing, setup))
            continue
        if ln.startswith("- "):
            flush_para(); bullets.append(md(ln[2:])); i += 1; continue
        if ln.startswith("  ") and ln.strip() and bullets:
            s = ln.strip()
            bullets[-1] += (" " if not s.startswith("- ") else " · ") + md(s[2:] if s.startswith("- ") else s)
            i += 1; continue
        if not ln.strip():
            flush_para(); flush_bullets(); i += 1; continue
        if ln.strip() == "---":
            flush_para(); flush_bullets(); i += 1; continue
        flush_bullets(); para.append(ln.strip()); i += 1
    flush_para(); flush_bullets()

    for it in items:
        b = it["block"]
        if b not in blocks:
            blocks[b] = dict(id=b, title=display[b][0], why=display[b][1], part=it["part"], sheet_title=it.pop("_title"),
                             how=it.pop("_how"))
        else:
            it.pop("_title"); it.pop("_how")
    for n, it in enumerate(items):
        it["i"] = n
    counts = {t: sum(1 for x in items if x["type"] == t) for t in ("record", "move", "stop", "info")}
    return {"description": "Step list for the session page's guide (tools/session.sh --guide), generated from the step sheet "
                           "by phase1/session/guide_plan.py; check it with that script's --check or with "
                           "phase1/analysis/check_sheets_against_plans.py. Do not edit by hand.",
            "plan": Path(out).stem, "sheet": str(Path(sheet).resolve().relative_to(ROOT)) if Path(sheet).resolve().is_relative_to(ROOT) else str(sheet),
            "sheet_sha256": hashlib.sha256(Path(sheet).read_bytes()).hexdigest(), "note": note,
            "generated_by": "phase1/session/guide_plan.py", "counts": counts, "setup": setup,
            "blocks": list(blocks.values()), "items": items}


def row_item(r, part, title, how, timing, setup):
    num, code, where, pagecol = r[0], md(r[1]), md(r[2]), r[3]
    blk = block_of(code, title or "")
    base = dict(num=num, code=code, part=part, block=blk, where=where, _title="" if blk == "start" else title,
                _how=[] if blk == "start" else list(how))
    if "STOP POINT" in pagecol:
        return dict(base, type="stop", text=md(pagecol), code="", where="")
    minutes = float(r[7]) if len(r) > 7 and re.fullmatch(r"[\d.]+", r[7]) else None
    total = r[8] if len(r) > 8 and re.fullmatch(r"\d+:\d\d", r[8]) else ""
    if code in ("move", "back", "move + check"):
        return dict(base, type="move", text=where, minutes=minutes, total=total, check=blk if code == "move + check" else "",
                    fill="___" in where)
    pg = page(pagecol)
    if pg is None:
        if code == "set-up":
            setup["ticks"] = [md(x) for x in pagecol.split(",")]
        return dict(base, type="info", text=md(pagecol) if md(pagecol) not in ("—", "-", "") else where, minutes=minutes, total=total)
    note = md(r[4])
    rf, delay = secs(r[5]), int(r[6].split()[0])
    out = dict(base, type="record", page_text=md(pagecol), kind=pg["kind"], truth=pg.get("truth"), record_for=rf, delay=delay, note=note,
               note_fill="___" in note, minutes=minutes, total=total, cues=[],
               empty=pg["kind"] in ("baseline", "test") and "out of the building" in where)
    if pg["kind"] == "teach":
        out.update(place=pg["place"], places=pg["places"], activity=pg["activity"], people=pg["people"], mark=pg["mark"])
    else:
        out.update(place=None, places=[], activity=None, people=None, mark="")
    # timed actions: the walk table for DW, the movement table (its sitting or lying column) for PM, and round 4's
    # "side steps to 1:00, then still"; each as [seconds from the START sound, the spoken words, the sheet's words]
    m = re.search(r"side steps to (\d+:\d\d), then still", where)
    if m:
        out["cues"] = [[clock(m.group(1)), "stand still", "stop the side steps; stand still on the mark until the end sound"]]
    elif timing and pg["kind"] == "teach" and blk in ("DW", "PM", "SW"):
        col = 0
        if len(timing["cols"]) > 1:
            col = next(k for k, c in enumerate(timing["cols"]) if c.lower().startswith(pg["activity"]))
        for t, cells in timing["rows"]:
            for tt in t.split(","):
                s = clock(tt)
                if s is not None:
                    out["cues"].append([s, spoken(cells[col]), cells[col]])
        out["cues"].sort(key=lambda c: c[0])
    for s, _, _ in out["cues"]:
        assert 8 <= s <= rf - 8, f"{code}: a cue at {s} s is too near the start or the end ({rf} s)"
    return out


def main():
    names = [a for a in sys.argv[1:] if not a.startswith("--")]
    name = names[0] if names else "2026-12-23"
    if name not in SHEETS:
        sys.exit(f"unknown sheet {name!r}: one of {', '.join(SHEETS)}")
    cfg = SHEETS[name]; OUT = cfg["out"]
    built = build(cfg["sheet"], cfg["out"], cfg["note"], cfg["display"])
    if "--check" in sys.argv:
        saved = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else None
        ok = saved == built
        print(f"{OUT.relative_to(ROOT)} {'equals' if ok else 'DIFFERS FROM'} what {built['sheet']} gives now "
              f"({built['counts']['record']} recording steps, {built['counts']['stop']} stop points, "
              f"{built['counts']['move']} board moves, {built['counts']['info']} other cards)")
        sys.exit(0 if ok else 1)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(built, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}: {built['counts']}")


if __name__ == "__main__":
    main()
