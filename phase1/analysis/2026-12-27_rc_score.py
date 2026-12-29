"""RC (confirmation): the scorer of a second Room A session in two stages, its join, and the end block.
Written 27 December after RA, RA-2 and RB; registered with docs/results/2026-12-27_rc_registration.md before the
coordinator's list existed on the Mac and before any recording. Nothing below is chosen on the new day.

  stage1 EXPORT_DIR OUT.json
      From the blind Room A export only (trials.json; given.json: main 2 and SW_A), for every serial:
      - FIXED: the registered Room A rules (2026-12-27_roomA_scorer.py: yellow's line pooled with the session's main 2,
        STAND_CUT 0.5157, the walking cut 0.05, SW_A's distance cuts, the house cut);
      - M27 and M27-z: the frozen models (2026-12-27_rc_M27.json, _M27z.json; LDA C5 on 10 features over 30-100 s);
      - EDGE: for every trial whose fast level is above 0.05, the spectral edge (2026-12-27_rb3b.py edge(), 90 % point,
        30-100 s) with the frozen cuts: very close under 5.96 Hz, far above 22.70 Hz, close in between;
      - BREATH (trials whose fast level is at or under 0.05): L2's detector on 30-90 and 60-120 s. YES if in either
        window the strongest rate is 12-22 per minute and S1 is above the largest S1 of the session's own empty-house
        recording (main 2; 60 s windows from 60 s every 30 s).
  stage2 EXPORT_DIR KEY.json LIST.json STAGE1.json OUT.json
      Only once STAGE1.json is committed (checked against git) and on the coordinator's word. Of the stored list it uses
      ONLY the rows of round 1 (trial number and kind). For every serial not in round 1:
      - ONE-ROUND: C5 (LDA lsqr, shrinkage auto, the same 10 features) fitted on round 1's counted trials;
      - M27+R1: C5 fitted on 27 December's 28 trials (2026-12-27_rc_train27.json) together with round 1's.
  join EXPORT_DIR STAGE1.json STAGE2.json KEY.json LIST.json
      Only once STAGE2.json is committed (checked). It reads the whole list. A round is complete when all seven of its
      trials were recorded (the export's manifest lists none of them as "not recorded"). The endpoints use the counted
      trials of the complete rounds (ONE-ROUND and M27+R1: of rounds 2 onwards) and need at least two complete rounds.
      Amendment 1: if round 1 lacks a counted trial of any of the five classes, ONE-ROUND and M27+R1 are descriptive only.
  endblock EXPORT_DIR KEY.json LIST.json STAGE2.json EB_DIR OUT.json
      After the join. Not blind: every card says what it is (EB_DIR from 2026-12-27_rc_export.py endblock).
      - EB_1 and EB_2 (standing still beside the bed): what every method calls them;
      - EB_3 and EB_4 (lying, breaths counted): L2's strongest rate, the median over its 30-90 s and 60-120 s windows,
        against the count divided by 2; met when within 2 per minute;
      - main 3 (the optional second empty-house recording): the breathing criterion's false alarms on its 60 s windows
        from 60 s every 30 s (strongest rate 12-22 per minute and S1 above main 2's largest).

    .venv-ml/bin/python -I phase1/analysis/2026-12-27_rc_score.py stage1 EXPORT_DIR OUT.json
"""
import contextlib, hashlib, importlib.util, io, json, re, subprocess, sys
from pathlib import Path
import numpy as np
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m
    with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(m)
    return m


rb3b = _load("rb3b", HERE / "2026-12-27_rb3b.py"); ra = rb3b.ra; rs, bs, ts, sns = ra.rs, ra.bs, ra.ts, ra.sns
rb2 = _load("rb2", HERE / "2026-12-27_rb2.py"); lr = _load("lr", HERE / "2026-12-25_l_resting.py")
MODELS = {"M27": HERE / "2026-12-27_rc_M27.json", "M27z": HERE / "2026-12-27_rc_M27z.json"}
TRAIN27 = HERE / "2026-12-27_rc_train27.json"
KIND = {"empty": "empty", "walk": "walking", "stand": "standing", "sit": "sitting", "lie": "lying"}
CLS = ["empty", "walking", "standing", "sitting", "lying"]
WIN = (30.0, 100.0)
TRIAL = re.compile(r"^BT_(\d\d)$")
RATE = (12.0, 22.0)            # BREATH: the strongest rate must lie here (per minute)
EB_TOL = 2.0                   # the end block: the detector within 2 per minute of the counted rate
MIN_ROUNDS = 2                 # the endpoints need at least two complete rounds


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def vec(x): return [x["F1"], x["F2"], x["F3"], x["F4"]] + list(x["bands"])


def apply(model, v):
    d = np.array(v) @ np.array(model["coef"]).T + np.array(model["intercept"]); return model["classes"][int(np.argmax(d))]


def act(a):
    if a.get("problem") or a["presence"] is None: return None
    return "empty" if a["presence"] == "empty" else a["activity"]


def committed(p):
    """the order of commits (registration, section 8): the file is tracked by git and unchanged against HEAD"""
    p = str(Path(p).resolve())
    tracked = subprocess.run(["git", "-C", str(ROOT), "ls-files", "--error-unmatch", p], capture_output=True).returncode == 0
    same = subprocess.run(["git", "-C", str(ROOT), "diff", "--quiet", "HEAD", "--", p], capture_output=True).returncode == 0
    return tracked and same


def _rate(Y):
    rb1 = sys.modules.get("rb1") or _load("rb1", HERE / "2026-12-27_rb1.py")
    return rb1.periodo_rate(Y, np.ones(len(Y), bool))


def breath_windows(d, g):
    out = []
    for a in (30.0, 60.0):
        X = lr.blocks5(d[0], d[2], g["t_start"] + a, g["t_start"] + a + 60.0)
        if X is None: out.append(None); continue
        Y = X @ sns.B3; s1, rate, _ = _rate(Y); out.append((s1, rate))
    return out


def empty_windows(g, d):
    """(S1, rate) of L2's detector on an empty-house recording's 60 s windows from 60 s every 30 s (d: yellow's data)"""
    out, a = [], g["t_start"] + 60.0
    while a + 60.0 <= g["t_stop"] + 1e-6:
        X = lr.blocks5(d[0], d[2], a, a + 60.0)
        if X is not None: s1, rate, _ = _rate(X @ sns.B3); out.append((s1, rate))
        a += 30.0
    return out


def load_export(E):
    E = Path(E).resolve()
    tj, gj = json.loads((E / "trials.json").read_text()), json.loads((E / "given.json").read_text())
    serials = [g["id"] for g in tj["segments"]]; named = {g["name"]: g["id"] for g in gj["segments"]}
    tsegs, tdata, _ = ts.load(E / "trials.json", serials); gsegs, gdata, _ = ts.load(E / "given.json", sorted(named.values()))
    return E, serials, named, tsegs, tdata, gsegs, gdata


def context(named, gsegs, gdata):
    """the session's own constants from its given recordings (main 2, SW_A); used by stage 1 and by the end block"""
    if "main 2" not in named: sys.exit("STOP: no main 2 in the export")
    gm, dm = gsegs[named["main 2"]], gdata[named["main 2"]]
    nulls = bs.null24() + [(gm, dm)]; line, nw = rs.line_from1(nulls, bs.LINE_LEN)
    scut, _, _ = bs.stand_cut(); hcut, _ = bs.house_cut()
    walks = {"Room A": bs.walk_subwindows(gsegs[named["SW_A"]], gdata[named["SW_A"]].get(3))} if "SW_A" in named else {}
    emp = [s1 for s1, _ in empty_windows(gm, dm[3])]
    return dict(line=line, nw=nw, scut=scut, hcut=hcut, walks=walks, M={k: json.loads(p.read_text()) for k, p in MODELS.items()},
                ref=rb2.empty_ref([(gm, dm[3])]), emp_max=float(max(emp)))


def answer(d, g, C):
    """every stage-1 method on one recording (d: its boards' data, g: its segment); also its features and breath windows"""
    v = rs.values1(d, g, *WIN); fixed = bs.answer(v, C["line"], C["scut"], C["walks"], C["hcut"])
    x = ra.feats(d[3], g, *WIN); z = rb2.znorm(x, C["ref"])
    m27, m27z = apply(C["M"]["M27"], vec(x)), apply(C["M"]["M27z"], vec(z))
    edge = rb3b.edge(d[3], g["t_start"] + WIN[0], g["t_start"] + WIN[1]) if x["F1"] > bs.WALK_CUT else None
    ecls = None if edge is None else {1: "very close", 2: "close", 3: "far"}[rb3b.cls3(edge)]
    bw = breath_windows(d[3], g)
    yes = (x["F1"] <= bs.WALK_CUT) and any(w is not None and RATE[0] <= w[1] <= RATE[1] and w[0] > C["emp_max"] for w in bw)   # still trials only
    row = dict(fixed=fixed, fixed_act=act(fixed), M27=m27, M27z=m27z, edge_hz=edge, edge_class=ecls,
               breath=dict(yes=bool(yes), windows=[None if w is None else dict(S1=round(w[0], 3), rate=round(w[1], 2)) for w in bw]),
               features=dict(zip(C["M"]["M27"]["features"], [round(float(u), 6) for u in vec(x)])))
    return row, x, bw


def stage1(export_dir, out_path):
    E, serials, named, tsegs, tdata, gsegs, gdata = load_export(export_dir)
    C = context(named, gsegs, gdata)
    rows = [dict(serial=k, **answer(tdata[k], tsegs[k], C)[0]) for k in serials]
    out = dict(description="RC stage 1: answers of the fixed rules, M27, M27-z, the spectral edge and the breathing criterion; "
                           "written before any truth of the session is read.",
               scorer_sha256=sha(__file__), models={k: sha(p) for k, p in MODELS.items()},
               export_trials_sha256=sha(E / "trials.csi.txt"), export_given_sha256=sha(E / "given.csi.txt"),
               export_manifest_sha256=sha(E / "manifest.json"),
               constants=dict(line_db=C["line"], line_windows=C["nw"], stand_cut=C["scut"], house_cut=C["hcut"],
                              edge_cuts=[rb3b.C12, rb3b.C23], breath_empty_max_S1=C["emp_max"],
                              empty_ref={k: list(v) for k, v in C["ref"].items()}),
               answers=rows)
    Path(out_path).write_text(json.dumps(out, indent=1) + "\n"); print(f"stage 1: wrote {out_path} ({len(rows)} serials)")
    return out


def round1(list_path):
    """ONLY the rows of round 1 of the stored list: {trial number: kind}; no other row is used"""
    return {int(e["trial"]): e["kind"] for e in json.loads(Path(list_path).read_text())["trials"] if e["round"] == 1}


def fit2(serials, tsegs, tdata, key_path, list_path):
    """ONE-ROUND and M27+R1 fitted as registered; also every serial's 10 features"""
    K = json.loads(Path(key_path).read_text())
    bt = {int(TRIAL.match(v["plan_step"]).group(1)): int(s) for s, v in K["trials"].items()}
    R1 = round1(list_path); r1 = {bt[n]: KIND[k] for n, k in R1.items() if n in bt}
    if len(set(r1.values())) < 2: sys.exit("STOP: round 1's counted trials hold fewer than two kinds")
    X = {k: vec(ra.feats(tdata[k][3], tsegs[k], *WIN)) for k in serials}
    tr = sorted(r1)
    m1 = LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto").fit(np.array([X[k] for k in tr]), [r1[k] for k in tr])
    T = json.loads(TRAIN27.read_text())
    m2 = LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto").fit(np.array(T["X"] + [X[k] for k in tr]), T["y"] + [r1[k] for k in tr])
    return m1, m2, tr, X, sorted(R1)


def stage2(export_dir, key_path, list_path, s1_path, out_path, require_committed=True):
    if require_committed and not committed(s1_path): sys.exit(f"STOP: {s1_path} is not committed: stage 2 waits for stage 1's commit")
    E, serials, named, tsegs, tdata, gsegs, gdata = load_export(export_dir)
    S1 = json.loads(Path(s1_path).read_text())
    if S1["export_trials_sha256"] != sha(E / "trials.csi.txt"): sys.exit("STOP: stage 1 was run on another export")
    m1, m2, tr, X, r1rows = fit2(serials, tsegs, tdata, key_path, list_path)
    te = [k for k in serials if k not in tr]
    rows = [dict(serial=k, one_round=str(m1.predict(np.array([X[k]]))[0]), m27_plus_r1=str(m2.predict(np.array([X[k]]))[0])) for k in te]
    out = dict(description="RC stage 2: C5 fitted on round 1 only, and on 27 Dec's 28 with round 1; answers for the later rounds. "
                           "Of the list, only round 1's rows were used.",
               scorer_sha256=sha(__file__), stage1_sha256=sha(s1_path), list_sha256=sha(list_path), round1_trials=r1rows,
               round1_serials=tr, train27_sha256=sha(TRAIN27), answers=rows)
    Path(out_path).write_text(json.dumps(out, indent=1) + "\n"); print(f"stage 2: wrote {out_path} ({len(rows)} serials; fitted on {len(tr)})")
    return out


def ci(k, n): return ra.ci(k, n)


def join(export_dir, s1_path, s2_path, key_path, list_path, require_committed=True):
    if require_committed and not committed(s2_path): sys.exit(f"STOP: {s2_path} is not committed: the join waits for stage 2's commit")
    E = Path(export_dir).resolve(); Man = json.loads((E / "manifest.json").read_text())
    S1 = json.loads(Path(s1_path).read_text()); S2 = json.loads(Path(s2_path).read_text())
    K = json.loads(Path(key_path).read_text()); Lst = json.loads(Path(list_path).read_text())["trials"]
    if S1["export_trials_sha256"] != sha(E / "trials.csi.txt"): sys.exit("STOP: stage 1 was run on another export")
    if S2.get("list_sha256") != sha(list_path): sys.exit("STOP: stage 2 used another list")
    truth = {e["trial"]: e for e in Lst}
    n_of = {int(s): int(TRIAL.match(v["plan_step"]).group(1)) for s, v in K["trials"].items()}
    nr = lambda x: int(TRIAL.match(x["plan_step"]).group(1))
    notrec = sorted(nr(x) for x in Man["not_counted"] if x["why"] == "not recorded")
    notcnt = sorted((nr(x), x["why"]) for x in Man["not_counted"] if x["why"] != "not recorded")
    rounds = sorted({e["round"] for e in Lst})
    complete = [r for r in rounds if not any(e["round"] == r and e["trial"] in notrec for e in Lst)]
    a1 = {r["serial"]: r for r in S1["answers"]}; a2 = {r["serial"]: r for r in S2["answers"]}
    r1_kinds = {KIND[e["kind"]] for e in Lst if e["round"] == 1 and e["trial"] in set(n_of.values())}
    lacking = [c for c in CLS if c not in r1_kinds]                    # amendment 1: then ONE-ROUND and M27+R1 are descriptive only
    print("RC JOIN. Every exported trial: n, round, truth -> fixed / M27 / M27-z / one-round / M27+R1 | edge | breath")
    print(f"  complete rounds {complete or 'none'} of {rounds}; not recorded: {notrec or 'none'}; recorded but not counted: "
          f"{['%d (%s)' % t for t in notcnt] or 'none'}")
    print(f"  round 1's counted trials hold " + ("all five classes" if not lacking else f"no {', no '.join(lacking)}: one-round and "
          f"M27+R1 are descriptive only (amendment 1)"))
    res = {m: [] for m in ("fixed", "M27", "M27z", "one_round", "m27_plus_r1")}; dist, br = [], []
    for s in sorted(a1, key=lambda s: n_of[s]):
        n = n_of[s]; t = truth[n]; y = KIND[t["kind"]]; r = a1[s]; q = a2.get(s, {}); inside = t["round"] in complete
        if inside:
            for m in ("fixed", "M27", "M27z"): res[m].append((y, r["fixed_act"] if m == "fixed" else r[m]))
            if t["round"] >= 2:
                for m in ("one_round", "m27_plus_r1"): res[m].append((y, q.get(m)))
            if y == "walking": dist.append((t["mark"], r["edge_class"], r["fixed"].get("class3"), r["fixed"].get("far_near")))
            br.append((y, r["breath"]["yes"]))
        print(f"  {n:2d} r{t['round']} {y:8s}{(' A' + str(t['mark'])) if y == 'walking' else '   '} -> {r['fixed_act']} / {r['M27']} / {r['M27z']} / "
              f"{q.get('one_round', '(round 1)')} / {q.get('m27_plus_r1', '(round 1)')} | {r['edge_class']} | {'breath' if r['breath']['yes'] else '-'}"
              f"{'' if inside else '   (its round is not complete: outside the endpoints)'}")
    if len(complete) < MIN_ROUNDS:
        print(f"\nFewer than {MIN_ROUNDS} complete rounds: no endpoint is stated (registration, section 2); the table is descriptive.")
        return
    print(f"\nENDPOINTS on the counted trials of the complete rounds {complete}; one-round and M27+R1 on those of rounds 2 onwards "
          f"(exact 95 % intervals)")
    for m, pairs in res.items():
        k = sum(a == b for a, b in pairs); ke = sum((a == "empty") == (b == "empty") for a, b in pairs)
        tag = ("   DESCRIPTIVE ONLY, not an endpoint (amendment 1: round 1 has no counted trial of " + ", ".join(lacking) + ")"
               if lacking and m in ("one_round", "m27_plus_r1") else "")
        print(f"  {m}: five classes {ci(k, len(pairs))}; empty or not {ci(ke, len(pairs))}; " + ", ".join(
            f"{c} {sum(a == b == c for a, b in pairs)}/{sum(a == c for a, _ in pairs)}" for c in CLS) + tag)
    nm = {1: "very close", 2: "close", 3: "far"}
    k3e = sum(e == nm[m] for m, e, _, _ in dist); k3f = sum(f == nm[m] for m, _, f, _ in dist)
    kfe = sum(e is not None and ((e == "far") == (m == 3)) for m, e, _, _ in dist); kff = sum((f == ("far" if m == 3 else "near")) for m, _, _, f in dist)
    print(f"  distance, walking trials: spectral edge three classes {ci(k3e, len(dist))}, far against near {ci(kfe, len(dist))}; "
          f"registered fast-level rule three classes {ci(k3f, len(dist))}, far against near {ci(kff, len(dist))}")
    kl = sum(b for y, b in br if y == "lying"); nl = sum(y == "lying" for y, _ in br)
    ke = sum(not b for y, b in br if y == "empty"); ne = sum(y == "empty" for y, _ in br)
    print(f"  breathing: lying called breathing {ci(kl, nl)}; nobody-home called not breathing {ci(ke, ne)}; "
          f"(descriptive) sitting {sum(b for y, b in br if y == 'sitting')}/{sum(y == 'sitting' for y, _ in br)}, standing {sum(b for y, b in br if y == 'standing')}/{sum(y == 'standing' for y, _ in br)}")


def endblock(export_dir, key_path, list_path, s2_path, eb_dir, out_path, require_committed=True):
    if require_committed and not committed(s2_path): sys.exit(f"STOP: {s2_path} is not committed: the end block comes after stage 2's commit")
    D = Path(eb_dir).resolve(); EM = json.loads((D / "manifest.json").read_text())
    E, serials, named, tsegs, tdata, gsegs, gdata = load_export(export_dir)
    S2 = json.loads(Path(s2_path).read_text())
    if S2.get("list_sha256") != sha(list_path): sys.exit("STOP: stage 2 used another list")
    C = context(named, gsegs, gdata); m1, m2, tr, X, _ = fit2(serials, tsegs, tdata, key_path, list_path)
    rows = []
    if EM["counted_codes"]:
        tj = json.loads((D / "trials.json").read_text()); ids = [g["id"] for g in tj["segments"]]
        es, ed, _ = ts.load(D / "trials.json", ids)
        for g in tj["segments"]:
            a, x, bw = answer(ed[g["id"]], es[g["id"]], C); v = np.array([vec(x)])
            row = dict(code=g["code"], fixed_act=a["fixed_act"], M27=a["M27"], M27z=a["M27z"], one_round=str(m1.predict(v)[0]),
                       m27_plus_r1=str(m2.predict(v)[0]), edge_class=a["edge_class"], breath=a["breath"])
            if g["code"] in ("EB_3", "EB_4"):
                rates = [w[1] for w in bw if w is not None]; det = float(np.median(rates)) if rates else None
                cnt = EM["breath_counts"].get(g["code"]); ref = None if cnt is None else cnt["count"] / 2.0
                row.update(detector_rate=det, count=None if cnt is None else cnt["count"], counted_rate=ref,
                           met=None if det is None or ref is None else bool(abs(det - ref) <= EB_TOL))
            rows.append(row)
    e2 = None
    if "main 3" in EM["given"]:
        gj = json.loads((D / "given.json").read_text()); gid = next(g["id"] for g in gj["segments"] if g["name"] == "main 3")
        gs, gd, _ = ts.load(D / "given.json", [gid]); W = empty_windows(gs[gid], gd[gid][3])
        fa = [bool(RATE[0] <= r <= RATE[1] and s > C["emp_max"]) for s, r in W]
        e2 = dict(windows=len(W), false_alarms=int(sum(fa)), largest_S1=float(max(s for s, _ in W)) if W else None,
                  main2_largest_S1=C["emp_max"])
    out = dict(description="RC end block (not blind): what every method calls the end block's trials; the detector's breathing "
                           "rate against the counted rate; the breathing criterion's false alarms on the second empty-house recording.",
               scorer_sha256=sha(__file__), eb_manifest_sha256=sha(D / "manifest.json"), not_counted=EM["not_counted"],
               trials=rows, empty2=e2)
    Path(out_path).write_text(json.dumps(out, indent=1) + "\n")
    print(f"RC END BLOCK (not blind; outside the blind endpoints). Not counted or not recorded: "
          f"{[x['plan_step'] + ' (' + x['why'] + ')' for x in EM['not_counted']] or 'none'}")
    for r in rows:
        extra = "" if "detector_rate" not in r else (f" | detector {r['detector_rate']}, counted {r['count']} breaths = {r['counted_rate']} per minute, "
                                                    f"met (within {EB_TOL:g}): {r['met']}")
        print(f"  {r['code']}: fixed {r['fixed_act']} / M27 {r['M27']} / M27-z {r['M27z']} / one-round {r['one_round']} / "
              f"M27+R1 {r['m27_plus_r1']} | edge {r['edge_class']} | {'breath' if r['breath']['yes'] else '-'}{extra}")
    print("  main 3: " + ("not recorded" if e2 is None else f"{e2['false_alarms']} of {e2['windows']} windows called breathing "
                          f"(largest S1 {e2['largest_S1']:.3f} against main 2's {e2['main2_largest_S1']:.3f})"))
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "stage1" and len(a) == 3: stage1(a[1], a[2])
    elif a and a[0] == "stage2" and len(a) == 6: stage2(*a[1:6])
    elif a and a[0] == "join" and len(a) == 6: join(*a[1:6])
    elif a and a[0] == "endblock" and len(a) == 7: endblock(*a[1:7])
    else: print(__doc__); sys.exit(2)
