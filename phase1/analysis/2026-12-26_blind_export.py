"""BLIND EXPORT, the blind test of 26 December 2026 (pre-registration docs/results/2026-12-26_blind_test_preregistration.md,
c39b3b2, sections 2 and 3). Run after the scorer is committed; the scorer then reads only what this writes.

From tonight's sidecar(s) (several only if the page was restarted; the last take across them counts) it reads only plan_step, start and stop times, deletion and the redo rule's numbers (duration, each
board's loss). For each trial BT_01..BT_36 the LAST take counts (a redo replaces the earlier take); it counts when it ran
at least 119.0 s with all three boards at most 10 % loss; otherwise it is listed as not counted and not exported.

Written (EXPORT_DIR, git-ignored under phase1/export/):
  trials.json + trials.csi.txt   each counted trial's CSI packet lines under a serial number 1..N drawn as a random
                                 permutation at export time (seed from os.urandom, kept only in the key); every packet
                                 time shifted by a whole number of seconds so that the trial starts at serial x 1000 s
                                 plus its own fractional second, written exactly (the 4 Hz block grid is kept); each board's packet
                                 counter re-based to 0 at its smallest value in the trial; the board clock field set to
                                 0; no other line. No plan_step, note, place, activity, mark, truth, cue, wall time,
                                 link summary or page answer is copied.
  given.json + given.csi.txt     "main 2" (the baseline), SW_A, SW_B, SW_C under their names, re-based the same way.
  manifest.json                  counts, the not-counted trials and why, sha256 of every file written.
KEY_DIR (EXPORT_DIR + "_key", git-ignored): key.json = serial -> recording id, plan_step, takes. The scorer never opens
it; it is committed with the truth join, after the answers.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-26_blind_export.py phase1/data/<stamp>_session.json [more sidecars of the night]
    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-26_blind_export.py --test      (D6: 24 December stand-ins in the scratch folder;
                                                                                          the scorer's values on the copy must equal the original's)
"""
import hashlib, json, math, os, re, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import corrections  # noqa: E402

TRIAL_RE = re.compile(r"^BT_(\d\d)$")
GIVEN = ("main 2", "SW_A", "SW_B", "SW_C")
MIN_DUR, MAX_LOSS = 119.0, 10.0
EXPORT_DIR = ROOT / "phase1/export/blind_2026-12-26"


def raw_of(side_p, side):
    rf = Path(side["raw_file"]); return rf if rf.is_absolute() else Path(side_p).with_name(side["raw_file"])


def takes(side_paths):
    """every take of each trial and given step across the night's session files (several if the page was restarted),
    in start-time order: {plan_step: [(t_start, session path, segment)]}"""
    by = {}
    for sp in side_paths:
        side = json.loads(Path(sp).read_text()); rep = corrections.replaced(corrections.load(Path(sp)))
        for g in side["segments"]:
            if g.get("deleted") or g["id"] in rep or g.get("t_start") is None or g.get("t_stop") is None: continue
            ps = g.get("plan_step") or ""
            if TRIAL_RE.match(ps) or ps in GIVEN: by.setdefault(ps, []).append((g["t_start"], str(sp), g))
    for ps in by: by[ps].sort(key=lambda x: x[0])
    return by


def counts(g):
    """the redo rule (pre-registration section 2): full length, all three boards, loss at most 10 % on every board"""
    dur = g["t_stop"] - g["t_start"]; links = g.get("links") or {}
    why = []
    if dur < MIN_DUR: why.append(f"{dur:.1f} s long")
    for tx in ("1", "2", "3"):
        if tx not in links: why.append(f"TX{tx} missing")
        elif float(links[tx].get("loss", 100.0)) > MAX_LOSS: why.append(f"TX{tx} lost {links[tx]['loss']} %")
    return not why, why


def collect(raw_p, wins):
    """{key: [(t, line parts)]} for C-lines with t0 <= t <= t1 (rawwin's inclusion)"""
    out = {k: [] for k, _, _ in wins}
    with open(raw_p, "rb") as fh:
        for line in fh:
            sp = line.find(b" ")
            if sp < 0 or line[sp + 1:sp + 3] != b"C,": continue
            try: t = float(line[:sp])
            except ValueError: continue
            for k, a, b in wins:
                if a <= t <= b: out[k].append((t, line[sp + 1:].rstrip(b"\r\n")))
    return out


def rebased(rows, shift):
    """packet lines with time - shift (a whole number of seconds), each board's counter - its smallest value, board clock 0"""
    parsed = []
    for t, body in rows:
        p = body.split(b",", 7)
        if len(p) < 8: continue
        try: tx, seq = int(p[1]), int(p[2])
        except ValueError: continue
        parsed.append((t, tx, seq, p))
    smin = {}
    for _, tx, seq, _ in parsed: smin[tx] = min(seq, smin.get(tx, seq))
    out = []
    for t, tx, seq, p in parsed:
        p = list(p); p[2] = str(seq - smin[tx]).encode(); p[3] = b"0"
        out.append(repr(t - shift).encode() + b" " + b",".join(p) + b"\n")    # t - shift is exact (Sterbenz); repr round-trips it
    return out


def write_set(path_json, path_raw, items, desc):
    """items = [(id, extra fields, t_start, t_stop, rows, shift)] -> a sidecar-like JSON and its raw file"""
    segs = []
    with open(path_raw, "wb") as fh:
        fh.write(b"# blind export of 26 December 2026: CSI packet lines only, times and counters re-based\n")
        for sid, extra, a, b, rows, shift in items:
            fh.writelines(rebased(rows, shift)); segs.append(dict(id=sid, **extra, t_start=a - shift, t_stop=b - shift))
    Path(path_json).write_text(json.dumps(dict(description=desc, raw_file=Path(path_raw).name, segments=segs), indent=1) + "\n")


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def rel(sp):
    q = Path(sp).resolve(); return str(q.relative_to(ROOT)) if q.is_relative_to(ROOT) else str(sp)


def export(side_paths, out_dir=EXPORT_DIR, trial_codes=None, given_codes=GIVEN):
    """side_paths: the night's session sidecar(s); for every plan_step the LAST take across them counts"""
    side_paths = [str(x) for x in side_paths]; by = takes(side_paths)
    out_dir = Path(out_dir); key_dir = out_dir.with_name(out_dir.name + "_key")
    if out_dir.exists() and any(out_dir.iterdir()): print(f"STOP: {out_dir} is not empty"); sys.exit(2)
    out_dir.mkdir(parents=True, exist_ok=True); key_dir.mkdir(parents=True, exist_ok=True)
    codes = trial_codes or [f"BT_{n:02d}" for n in range(1, 37)]
    counted, notc = [], []                                      # counted: (code, session path, segment)
    for c in codes:
        if c not in by: notc.append((c, "not recorded")); continue
        _, sp, g = by[c][-1]; good, why = counts(g)
        if good: counted.append((c, sp, g))
        else: notc.append((c, "; ".join(why) + f" (last of {len(by[c])} take(s))"))
    rng = np.random.default_rng(int.from_bytes(os.urandom(16), "little"))
    perm = [int(x) + 1 for x in rng.permutation(len(counted))]            # serial of the k-th counted trial
    gsegs = [(c,) + by[c][-1][1:] for c in given_codes if c in by]         # (code, session path, segment)
    wins = {}
    for (c, sp, g), s_ in zip(counted, perm): wins.setdefault(sp, []).append((("T", s_), g["t_start"], g["t_stop"]))
    for c, sp, g in gsegs: wins.setdefault(sp, []).append((("G", c), g["t_start"], g["t_stop"]))
    rows = {}
    for sp, w in wins.items():
        side = json.loads(Path(sp).read_text()); rows.update(collect(raw_of(sp, side), w))
    titems = []
    for (c, sp, g), s_ in sorted(zip(counted, perm), key=lambda x: x[1]):
        shift = math.floor(g["t_start"]) - 1000 * s_
        titems.append((s_, dict(kind="blind"), g["t_start"], g["t_stop"], rows[("T", s_)], shift))
    gitems = []
    for n, (c, sp, g) in enumerate(gsegs, 1):
        shift = math.floor(g["t_start"]) - 1000 * n
        gitems.append((n, dict(kind="given", name=c), g["t_start"], g["t_stop"], rows[("G", c)], shift))
    write_set(out_dir / "trials.json", out_dir / "trials.csi.txt", titems, "Blind trials: serial numbers only (pre-registration c39b3b2, section 3).")
    write_set(out_dir / "given.json", out_dir / "given.csi.txt", gitems, "The recordings given to the system: the baseline (main 2) and the set-up walks.")
    key = dict(description="The blind export's key: serial -> recording. The scorer never opens this file; it is committed with the truth join.",
               sessions=[rel(x) for x in side_paths],
               trials={str(s_): dict(session=rel(sp), segment=g["id"], plan_step=c, takes=len(by[c])) for (c, sp, g), s_ in zip(counted, perm)},
               given={c: dict(session=rel(sp), segment=g["id"], takes=len(by[c])) for c, sp, g in gsegs})
    (key_dir / "key.json").write_text(json.dumps(key, indent=1) + "\n")
    man = dict(description="Blind export manifest (no truth): counts, trials not counted under the redo rule, file hashes.",
               sessions=len(side_paths), counted=len(counted), not_counted=[dict(plan_step=c, why=w) for c, w in notc],
               given=[c for c, _, _ in gsegs], missing_given=[c for c in given_codes if c not in by],
               files={q.name: sha(q) for q in sorted(out_dir.iterdir()) if q.is_file()})
    (out_dir / "manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    print(f"exported {len(counted)} trials under serial numbers, {len(gsegs)} given recordings ({', '.join(c for c, _, _ in gsegs)}) "
          f"from {len(side_paths)} session file(s) to {out_dir}")
    for c, w in notc: print(f"  not counted: {c}: {w}")
    if man["missing_given"]: print(f"  given recordings missing: {man['missing_given']}")
    print(f"key (never read by the scorer): {key_dir / 'key.json'}")
    return out_dir, key_dir


def test():
    """D6: export 24 December stand-ins (as if trials), then compare the scorer's values on the copy with the original"""
    import importlib.util, contextlib, io
    spec = importlib.util.spec_from_file_location("bs", HERE / "2026-12-26_blind_scorer.py"); bs = importlib.util.module_from_spec(spec)
    with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(bs)
    S24 = ROOT / "phase1/data/2026-12-24_205425_session.json"; M = json.loads((ROOT / "phase1/data/2026-12-24_205425_stepmap_T.json").read_text())
    # stand-ins: DM steps as walking trials, PM_sit, PM_lie, the Empty tests; given: baseline and the two long walks
    pick = {"DM1_A1": "BT_01", "DM1_C3": "BT_03", "DM2_B2": "BT_04", "DM_E1": "BT_02", "PM_sit": "BT_05", "PM_lie": "BT_06", "DM_E2": "BT_11"}
    seg_of = {code: M["steps"][s] for s, code in pick.items()}
    side = json.loads(S24.read_text()); fake = dict(side); fake_segs = []
    for g in side["segments"]:
        g = dict(g)
        for code, sid in seg_of.items():
            if g["id"] == sid: g["plan_step"] = code
        if g["id"] == M["steps"]["DW_A_long"]: g["plan_step"] = "SW_A"
        if g["id"] == M["steps"]["DW_C_long"]: g["plan_step"] = "SW_C"
        if g["id"] == M["baseline"]: g["plan_step"] = "main 2"
        if g.get("plan_step", "").startswith("BT_") or g.get("plan_step") in GIVEN:
            pass
        elif g.get("plan_step"): g["plan_step"] = "x-" + g["plan_step"]
        fake_segs.append(g)
    fake["segments"] = fake_segs
    scratch = Path("/private/tmp/claude-501/s/441199467075/scratchpad/blind_export_test")
    scratch.mkdir(parents=True, exist_ok=True)
    for p in scratch.glob("**/*"):
        if p.is_file(): p.unlink()
    fp = scratch / "2026-12-24_205425_session.json"; fake["raw_file"] = str(S24.with_name(side["raw_file"]))
    fp.write_text(json.dumps(fake))
    out_dir, key_dir = export([fp], scratch / "export", trial_codes=sorted(seg_of))
    key = json.loads((key_dir / "key.json").read_text())
    tj = json.loads((out_dir / "trials.json").read_text()); serials = [g["id"] for g in tj["segments"]]
    es, ed, _ = bs.ts.load(out_dir / "trials.json", serials)
    os_, od, _ = bs.ts.load(S24, sorted(seg_of.values()))
    worst = 0.0; n = 0
    for s in serials:
        sid = key["trials"][str(s)]["segment"]
        for a, b in ((30.0, 100.0), (0.0, 30.0), (10.0, 55.0)):
            v1, v2 = bs.values(ed[s], es[s], a, b), bs.values(od[sid], os_[sid], a, b)
            for tx in (1, 2, 3):
                for x, y in ((v1["fast"][tx], v2["fast"][tx]), ((v1["r"] or {}).get(tx, np.nan), (v2["r"] or {}).get(tx, np.nan))):
                    if np.isfinite(x) or np.isfinite(y): worst = max(worst, abs(x - y)); n += 1
        if es[s]["t_start"] > 1e6 or es[s]["t_start"] < 1000 * s: print(f"  serial {s}: start time not re-based ({es[s]['t_start']})"); worst = np.inf
    gj = json.loads((out_dir / "given.json").read_text()); print(f"  given: {[g['name'] for g in gj['segments']]}")
    leak = [w for w in ("plan_step", "note", "place", "activity", "mark", "truth", "DM", "PM", "Room") if w in (out_dir / "trials.json").read_text()]
    first = open(out_dir / "trials.csi.txt", "rb").read(4000).decode(errors="replace").splitlines()[1:3]
    print(f"  first exported lines: {[l[:60] for l in first]}")
    print(f"D6 the export changes no number: largest difference {worst:.2e} over {n} values (fast level and projection r, 3 windows, 3 boards); "
          f"label words in trials.json: {leak or 'none'} -> {'REPRODUCED' if worst < 1e-9 and not leak else 'DIFFERS'}")


if __name__ == "__main__":
    if "--test" in sys.argv: test()
    elif len(sys.argv) >= 2: export(sys.argv[1:])
    else: print(__doc__); sys.exit(2)
