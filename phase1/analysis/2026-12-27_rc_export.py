"""RC exports (27 December 2026; registered with docs/results/2026-12-27_rc_registration.md before any recording).

  blind SESSION.json [more]     The frozen Room A export (2026-12-27_roomA_export.py, imported unchanged): trials BT_01..BT_28,
                                given main 2 and SW_A, yellow's lines only, the counting rule of 27 December (at least
                                119.0 s, yellow at most 10 % loss, the last take counts), random serial numbers. Into
                                phase1/export/blind_rc_roomA (+ _key; both git-ignored).
  endblock SESSION.json [more]  The end block, NOT blind (every card says what it is): EB_1..EB_4 under serial numbers equal to
                                their own numbers, the optional second empty-house recording "main 3" as a given recording,
                                with the same pieces as the blind export (last take, counting rule, yellow's lines only,
                                re-basing). Also the breath counts typed into the page's Notes, read from the raw files'
                                note events: a note gives a count when it holds "breath" and a number, or is a number alone;
                                it belongs to the trial it names (EB_3 or EB_4), otherwise to the one of EB_3 and EB_4 whose
                                last take stopped most recently before the note was typed; the last such note counts.
                                Into phase1/export/rc_endblock (git-ignored).

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-27_rc_export.py blind phase1/data/<stamp>_session.json [more]
    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-27_rc_export.py endblock phase1/data/<stamp>_session.json [more]
"""
import contextlib, importlib.util, io, json, math, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m
    with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(m)
    return m


ax = _load("ax", HERE / "2026-12-27_roomA_export.py"); bx = ax.bx       # bx with the Room A test's two replaced pieces
BLIND_DIR = ROOT / "phase1/export/blind_rc_roomA"
EB_DIR = ROOT / "phase1/export/rc_endblock"
EB_CODES = ("EB_1", "EB_2", "EB_3", "EB_4"); EB_GIVEN = ("main 3",); COUNTED = ("EB_3", "EB_4")
COUNT_RE = re.compile(r"breath\D{0,12}?(\d{1,3})", re.I); ALONE_RE = re.compile(r"^\s*(\d{1,3})\s*$"); NAMED_RE = re.compile(r"EB[\s_-]?([34])", re.I)


def blind(side_paths, out_dir=BLIND_DIR):
    return ax.export(side_paths, out_dir=out_dir)


def eb_takes(side_paths):
    """bx.takes() for the end block's codes, with the same rules (deleted and replaced segments left out)"""
    by = {}
    for sp in side_paths:
        side = json.loads(Path(sp).read_text()); rep = bx.corrections.replaced(bx.corrections.load(Path(sp)))
        for g in side["segments"]:
            if g.get("deleted") or g["id"] in rep or g.get("t_start") is None or g.get("t_stop") is None: continue
            ps = g.get("plan_step") or ""
            if ps in EB_CODES or ps in EB_GIVEN: by.setdefault(ps, []).append((g["t_start"], str(sp), g))
    for ps in by: by[ps].sort(key=lambda x: x[0])
    return by


def notes(side_paths):
    """every note typed into the page, [(time, text)], from the raw files' event lines '# <time> EVENT {json}'"""
    out = []
    for sp in side_paths:
        side = json.loads(Path(sp).read_text())
        with open(bx.raw_of(sp, side), "rb") as fh:
            for line in fh:
                if not line.startswith(b"# "): continue
                p = line[2:].rstrip(b"\r\n").split(b" ", 2)
                if len(p) < 3 or p[1] != b"EVENT": continue
                try: t, e = float(p[0]), json.loads(p[2])
                except ValueError: continue
                if isinstance(e, dict) and e.get("kind") == "note": out.append((t, str(e.get("text", ""))))
    return sorted(out)


def breath_counts(stops, nts):
    """stops: {EB_3 / EB_4: the stop time of its last take}; nts: [(time, text)] -> {code: {count, text, time}}"""
    out = {}
    for t, txt in sorted(nts):
        nm = NAMED_RE.search(txt); rest = NAMED_RE.sub(" ", txt)          # the trial's name is not read as the count
        m = COUNT_RE.search(rest) or ALONE_RE.match(rest)
        if not m: continue
        owner = f"EB_{nm.group(1)}" if nm else None
        if owner is None:
            for c in sorted(stops, key=stops.get):
                if t >= stops[c]: owner = c
        if owner in stops: out[owner] = dict(count=int(m.group(1)), text=txt, time=t)
    return out


def endblock(side_paths, out_dir=EB_DIR):
    side_paths = [str(x) for x in side_paths]; by = eb_takes(side_paths); out_dir = Path(out_dir)
    if out_dir.exists() and any(out_dir.iterdir()): print(f"STOP: {out_dir} is not empty"); sys.exit(2)
    out_dir.mkdir(parents=True, exist_ok=True)
    counted, notc = [], []
    for c in EB_CODES:
        if c not in by: notc.append((c, "not recorded")); continue
        _, sp, g = by[c][-1]; good, why = ax.counts1(g)
        if good: counted.append((c, sp, g))
        else: notc.append((c, "; ".join(why) + f" (last of {len(by[c])} take(s))"))
    gsegs = [(c,) + by[c][-1][1:] for c in EB_GIVEN if c in by]
    wins = {}
    for c, sp, g in counted: wins.setdefault(sp, []).append((("T", c), g["t_start"], g["t_stop"]))
    for c, sp, g in gsegs: wins.setdefault(sp, []).append((("G", c), g["t_start"], g["t_stop"]))
    rows = {}
    for sp, w in wins.items():
        side = json.loads(Path(sp).read_text()); rows.update(bx.collect(bx.raw_of(sp, side), w))
    titems = []
    for c, sp, g in counted:
        n = int(c.split("_")[1]); shift = math.floor(g["t_start"]) - 1000 * n
        titems.append((n, dict(kind="endblock", code=c), g["t_start"], g["t_stop"], rows[("T", c)], shift))
    gitems = []
    for n, (c, sp, g) in enumerate(gsegs, 1):
        shift = math.floor(g["t_start"]) - 1000 * n
        gitems.append((n, dict(kind="given", name=c), g["t_start"], g["t_stop"], rows[("G", c)], shift))
    if titems: bx.write_set(out_dir / "trials.json", out_dir / "trials.csi.txt", titems, "The end block (not blind): EB_1..EB_4 under their own numbers.")
    if gitems: bx.write_set(out_dir / "given.json", out_dir / "given.csi.txt", gitems, "The optional second empty-house recording (main 3).")
    stops = {c: by[c][-1][2]["t_stop"] for c in COUNTED if c in by}
    man = dict(description="RC end-block export manifest (not blind): counts, what was not counted and why, the typed breath counts, file hashes.",
               sessions=[bx.rel(x) for x in side_paths], counted_codes=[c for c, _, _ in counted],
               not_counted=[dict(plan_step=c, why=w) for c, w in notc], given=[c for c, _, _ in gsegs],
               given_links={c: dict(duration=round(g["t_stop"] - g["t_start"], 1), links=g.get("links")) for c, _, g in gsegs},
               breath_counts=breath_counts(stops, notes(side_paths)),
               files={q.name: bx.sha(q) for q in sorted(out_dir.iterdir()) if q.is_file()})
    (out_dir / "manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    print(f"end block: exported {len(counted)} trials ({', '.join(man['counted_codes']) or 'none'}), given {man['given'] or 'none'}, "
          f"breath counts {({k: v['count'] for k, v in man['breath_counts'].items()}) or 'none'} to {out_dir}")
    for c, w in notc: print(f"  not counted: {c}: {w}")
    return out_dir


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) >= 2 and a[0] == "blind": blind(a[1:])
    elif len(a) >= 2 and a[0] == "endblock": endblock(a[1:])
    else: print(__doc__); sys.exit(2)
