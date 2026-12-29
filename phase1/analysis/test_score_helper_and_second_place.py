"""Equivalence test for the frozen analysis of blocks E and F (score_helper_and_second_place.py): what is new there
against the verified code it was written from, on the same input.

 1. Quiet seconds (block E's one registered measure): the frozen quiet_arrays / quiet_share against
    2026-12-22_i2_time_features.py (per_second) with 2026-12-22_i_two_people.py (spectrum, powers), given the very same
    amplitudes (code equality, 1e-9 relative); then against the amplitude cache those scripts read (CSI_PERFIELD=1, stored
    as float16: 2e-3 relative, and quiet shares within one second of fifty).
 2. Rule H's feature: the session replayed through the page code pinned in the script (PAGE_COMMIT) against the frozen
    extract of the feature cache the H study used (frozen/h_feature_reference_2026-12-20_020702.npz), 1e-12; and the
    page code installed now (phase1/session) against the pinned code, 1e-12, so that a later merge of the page branch
    cannot move rule H's feature unnoticed.
 3. Rule H's decision: the frozen rule_h against the H study's own scaled / predict (2026-12-22_h_labelfree_room.py) on
    that extract, window by window (identical answers).
 4. Block C's rules as block F applies them: the packet cleaning (prep) against score_next_session.Session.load
    (identical arrays), the statistics against link_stats (1e-12), V1's thresholds and every call (presence by V1 and
    J1b-z, walking, strongest board) against block C's code with the same random streams (identical).
 5. The exact interval (clopper_pearson) against published values (1e-4).

    ~/.venvs/csi-wifi/bin/python phase1/analysis/test_score_helper_and_second_place.py AMPCACHE_DIR
"""
import ast, importlib.util, json, os, sys, types
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
import rawwin, ampcache  # noqa: E402
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m); return m
hs = load("hs", HERE / "score_helper_and_second_place.py"); sns = hs.sns
ip = load("ip", HERE / "2026-12-22_i_two_people.py"); i2 = load("i2", HERE / "2026-12-22_i2_time_features.py")
FAIL = []
def check(name, a, b, tol, rel=False):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = float(np.max(np.abs(a - b) / (np.maximum(np.abs(b), 1e-300) if rel else 1))) if a.size else 0.0
    ok = a.shape == b.shape and d <= tol
    print(f"  {'ok  ' if ok else 'FAIL'} {name:70s} max |difference|{' (relative)' if rel else ''} {d:.2e} (tolerance {tol:.0e})"); (None if ok else FAIL.append(name))
def same(name, a, b):
    ok = a == b; print(f"  {'ok  ' if ok else 'FAIL'} {name:70s} {'identical' if ok else f'DIFFER: {a} | {b}'}"); (None if ok else FAIL.append(name))

STAMP = "2026-12-21_223210"; side_p = ROOT / f"phase1/data/{STAMP}_session.json"; side = json.loads(side_p.read_text()); segs = {g["id"]: g for g in side["segments"]}
raw = ROOT / "phase1/data" / side["raw_file"]
# windows: (name, segment, seconds after its start) -- walks from 10 s as i2 takes them, the rest as block E does
QW = [("walking #6 +10 s", 6, 10.0), ("walking #23 +10 s", 23, 10.0), ("walking #23 +60 s", 23, 60.0), ("sitting #3 +60 s", 3, 60.0),
      ("Empty #2 +60 s", 2, 60.0), ("Empty #33 +110 s", 33, 110.0), ("baseline #1 +0 s", 1, 0.0), ("baseline #1 +50 s", 1, 50.0)]
D = rawwin.load(raw, [(n, segs[i]["t_start"] + a - 1.0, segs[i]["t_start"] + a + 52.0) for n, i, a in QW])
data = {n: {tx: hs.prep(*v) for tx, v in D[n].items()} for n, _, _ in QW}

print("1. quiet seconds: the frozen code against i2 / i_two_people")
print(" a. the same amplitudes given to both (code equality)")
os.environ["CSI_PERFIELD"] = "0"
res = {}
for n, i, a in QW:
    A = segs[i]["t_start"] + a; links = hs.links_at(data[n], A)
    c = {tx: (lk[0], np.zeros(len(lk[0]), np.int64), np.zeros(len(lk[0]), np.int16), lk[1]) for tx, lk in zip((1, 2, 3), links)}   # a cache made of the frozen code's own packets
    spec = ip.spectrum(c, A); P_ref, fl_ref = i2.per_second([spec]); pw = ip.powers([spec])
    P, FL, BP, FP = hs.quiet_arrays(links, A); res[n] = (P, FL, BP, FP)
    check(f"{n}: per-second band power (3 x 50)", P, P_ref, 1e-9, rel=True); check(f"{n}: floor power", FL, fl_ref, 1e-9, rel=True)
    check(f"{n}: band and floor powers of the spectrum", np.c_[BP, FP], pw, 1e-9, rel=True)
emp = [n for n, _, _ in QW if n.startswith(("Empty", "baseline"))]
ratio_ref = np.median([res[n][2] / res[n][3] for n in emp], 0)
for n, _, _ in QW:
    P, FL, _, _ = res[n]; motion_ref = float(np.mean(P.sum(0) < 2 * (ratio_ref * FL).sum()))   # i2's line: quiet=float(np.mean(P.sum(0) < 2 * noise)), noise = (ratio * fl).sum()
    check(f"{n}: quiet-second share", hs.quiet_share(P, FL, ratio_ref), motion_ref, 0.0)
print(" b. against the amplitude cache i2 read (per field, float16 storage)")
os.environ["CSI_PERFIELD"] = "1"
cdir = Path(sys.argv[1]) if len(sys.argv) > 1 else None
if cdir and (cdir / STAMP).exists():
    cc = ampcache.load(cdir, STAMP); rc = {}
    for n, i, a in QW:
        A = segs[i]["t_start"] + a; spec = ip.spectrum(cc, A); P_ref, fl_ref = i2.per_second([spec]); pw = ip.powers([spec]); rc[n] = (P_ref, fl_ref, pw)
        P, FL, BP, FP = res[n]
        check(f"{n}: per-second band power, against the cache", P, P_ref, 2e-3, rel=True); check(f"{n}: floor power, against the cache", FL, fl_ref, 2e-3, rel=True)
    ratio_c = np.median([rc[n][2][:, 0] / rc[n][2][:, 1] for n in emp], 0)
    check("empty-house band-to-floor ratio, against the cache", np.median([res[n][2] / res[n][3] for n in emp], 0), ratio_c, 2e-3, rel=True)
    for n, _, _ in QW:
        P, FL, _, _ = res[n]; check(f"{n}: quiet-second share, against the cache", hs.quiet_share(P, FL, ratio_ref), float(np.mean(rc[n][0].sum(0) < 2 * (ratio_c * rc[n][1]).sum())), 0.02)
else:
    print("  (skipped: no amplitude cache given)")

print("\n2. rule H's feature: the replay at the pinned page commit against the H study's feature cache, and the installed page against the pin")
ref = np.load(HERE / "frozen/h_feature_reference_2026-12-20_020702.npz", allow_pickle=True)
side2 = ROOT / "phase1/data/2026-12-20_020702_session.json"
pin = hs.h_features(side2); now = hs.h_features(side2, page_dir=ROOT / "phase1/session")
Pp = np.vstack([pin[i][1] for i in ref["ids"][np.r_[True, ref["ids"][1:] != ref["ids"][:-1]]]]); Tp = np.concatenate([pin[i][0] for i in ref["ids"][np.r_[True, ref["ids"][1:] != ref["ids"][:-1]]]])
check(f"pinned page {hs.PAGE_COMMIT[:7]}: window times (2026-12-20_020702, {len(ref['t'])} windows)", Tp, ref["t"], 1e-12)
check(f"pinned page {hs.PAGE_COMMIT[:7]}: place vectors", Pp, ref["P"], 1e-12)
for i in pin:
    check(f"installed page (phase1/session) against the pin, segment #{i}", now[i][1], pin[i][1], 1e-12)

print("\n3. rule H's decision: the frozen rule_h against the H study's scaled / predict, window by window")
study = (HERE / "2026-12-22_h_labelfree_room.py").read_text(); tree = ast.parse(study)
g = dict(np=np, P=ref["P"], sess=np.array(["s"] * len(ref["P"])), walk=ref["walk"], sessions=["s"], OWN_ROOM={0: "Room C", 1: "Room B", 2: "Room A"})
for node in tree.body:
    if isinstance(node, ast.FunctionDef) and node.name in ("scaled", "predict"): exec(ast.get_source_segment(study, node), g)
study_pred = g["predict"](g["scaled"]("rank"), hs.H_RANK); frozen_pred = hs.rule_h(ref["P"][ref["walk"]], ref["P"])
same(f"rule H answers, all {len(ref['P'])} windows (h = {hs.H_RANK})", list(frozen_pred), list(study_pred))
for hh in (0.20, 0.50, 0.80):
    old = hs.H_RANK; hs.H_RANK = hh; fp = hs.rule_h(ref["P"][ref["walk"]], ref["P"]); hs.H_RANK = old
    same(f"rule H answers at h = {hh} (the threshold is used the same way)", list(fp), list(g["predict"](g["scaled"]("rank"), hh)))

print("\n4. block C's rules as block F applies them")
WC = [("walk", 6, (10.0, 60.0)), ("stand", 4, (10.0, 60.0)), ("empty", 33, (60.0, 110.0)), ("walk2", 27, (10.0, 60.0)), ("sit", 7, (10.0, 60.0))]
S = sns.Session.__new__(sns.Session); S.steps = {k: i for k, i, _ in WC + [("base", 1, None)]}; S.redos = {}; S.segs = segs; S.raw_p = raw; S.lost = {}
S.load()
Rr = hs.Run.__new__(hs.Run); Rr.keymap = dict(S.steps); Rr.all = segs; Rr.dry = True
Dd = rawwin.load(raw, [(k, segs[i]["t_start"], segs[i]["t_stop"]) for k, i in Rr.keymap.items()]); Rr.data = {k: {tx: hs.prep(*v) for tx, v in Dd[k].items()} for k in Rr.keymap}
for k in Rr.keymap:
    for tx in sorted(S.data[k]):
        a, b = S.data[k][tx], Rr.data[k][tx]
        same(f"packet cleaning, {k} #{Rr.keymap[k]} TX{tx}: times, sequence numbers, amplitudes", (a[0].tolist() == b[0].tolist(), a[1].tolist() == b[1].tolist(), bool(np.array_equal(a[2], b[2]))), (True, True, True))
for k, i, (a, b) in WC:
    for tx in (1, 2, 3):
        x, y = hs.stats(Rr, k, tx, a, b), sns.link_stats(S, k, tx, a, b, proj=True)
        check(f"statistics, {k} #{i} TX{tx} (fast, plain slow, projection)", [x["fast"], x["slow"], x["proj"]], [y["fast"], y["slow"], y["proj"]], 1e-12)
dur = segs[1]["t_stop"] - segs[1]["t_start"]; Fv, Sv, Fc, Sc = [], [], [], []
for a in np.arange(sns.DROP_S, dur - sns.V1_WIN + 1e-6, sns.V1_STEP):
    st = {tx: hs.stats(Rr, "base", tx, a, a + sns.V1_WIN) for tx in Rr.data["base"]}; Fv.append(sns.best(st, "fast")); Sv.append(sns.best(st, "slow"))
    sc = {tx: sns.link_stats(S, "base", tx, a, a + sns.V1_WIN, proj=False) for tx in S.data["base"]}; Fc.append(sns.best(sc, "fast")); Sc.append(sns.best(sc, "slow"))
thr = sns.v1_thresholds(Fv, Sv); thr_c = sns.v1_thresholds(Fc, Sc); check("V1 thresholds from the baseline #1 (block F's way against block C's)", thr, thr_c, 1e-12)
rf, rc_ = np.random.default_rng(2), np.random.default_rng(2)
for k, i, (a, b) in WC:
    calls, room, _ = hs.f_call(Rr, k, a, b, thr, rf)
    st = {tx: sns.link_stats(S, k, tx, a, b, proj=False) for tx in S.data[k]}; z = {tx: sns.zlink(S, k, tx, a, b, rc_) for tx in S.data[k]}          # block C's lines
    bf, bs = sns.best(st, "fast"), sns.best(st, "slow")
    pres = {"V1": (bf > thr_c[0]) or (bs > thr_c[1]), "J1b-z": any((zf > sns.J1_Z) or (zs > sns.J1_Z) for zf, zs in z.values())}
    room_c = sns.BOARD_ROOM[max(st, key=lambda tx: st[tx]["fast"] if np.isfinite(st[tx]["fast"]) else -np.inf)]
    call_c = {m: ("not present" if not pres[m] else ("walking" if bf > sns.WALK_FAST else "still")) for m in ("J1b-z", "V1")}
    same(f"calls, {k} #{i} {a:.0f}-{b:.0f} s: {calls['J1b-z']} / {calls['V1']}, strongest board {room}", (calls, room), (call_c, room_c))

print("\n5. the exact 95 % interval against published values")
for (k, n), (lo, hi) in {(0, 8): (0.0, 0.3694), (1, 20): (0.0013, 0.2487), (3, 20): (0.0321, 0.3789), (20, 20): (0.8316, 1.0)}.items():
    check(f"Clopper-Pearson {k} of {n}", hs.clopper_pearson(k, n), (lo, hi), 1e-4)

print(f"\n{'ALL CHECKS PASSED' if not FAIL else 'FAILED: ' + ', '.join(FAIL)}")
sys.exit(1 if FAIL else 0)
