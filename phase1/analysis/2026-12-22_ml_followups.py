"""ML follow-ups (exploratory, numpy only), on the feature table of 2026-12-22_ml_features.py.

ML-2 the honest activity table: movement features only, each feature standardised within its night (over all of that
     night's windows, no labels), trained on 2026-12-21 round 1 (and the nobody-home recordings before it, #1 and #2),
     scored on round 2, the floor marks and the later nobody-home recording (#33); four classes, lying and nobody home
     merged into "nothing seen"; all six model families against the four-way rule of S1 (walking if the best fast
     statistic is above 0.05, else standing above the size cut, else sitting above the presence level, else nothing seen;
     both cuts on the projection, from the training part only); 20 s and 50 s windows.
ML-3 the confusion of the forest and of the rule on the same windows.
ML-4 Hallway against room walks as a rule: one feature (orange's fast statistic) or both hallway-side boards (orange and
     white) above their cuts, each cut set on one session and scored on the others; then the rule on the between-step
     windows of 2026-12-21 (from the whole-night run of 2026-12-22_s10_timeline.py) and on the stretch at the Mac.
ML-5 which movement families still matter: drop one family at a time (fast, slow, projection, structure, band share,
     size, cross-board) for presence and for the room of a walker, one session held out; logistic and forest.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_ml_followups.py FEATURES_NPZ S10_WINDOWS_JSON
"""
import json, sys
from collections import Counter
from datetime import datetime
from pathlib import Path
import numpy as np
src = (Path(__file__).parent / "2026-12-22_ml_models.py").read_text(); head = src.split("fi = {n: i for i, n in enumerate(NAMES)}")[0]
G = {"__name__": "mlm"}; exec(compile(head, "ml_models_head", "exec"), G)
NAMES, X_all, META, MODELS, Std, bal_acc, auc, session_folds, run_task = G["NAMES"], G["X_all"], G["META"], G["MODELS"], G["Std"], G["bal_acc"], G["auc"], G["session_folds"], G["run_task"]
fi = {n: i for i, n in enumerate(NAMES)}; ROOT = Path(__file__).resolve().parents[2]
R1 = {3, 4, 5, 6, 7, 8, 10, 11, 12, 14, 15, 29, 30}; ST21 = "2026-12-21_223210"
FAM = {"fast": ("fast_", "max_fast"), "slow": ("slow_", "max_slow"), "projection": ("proj_", "max_proj"), "structure": ("top1_", "max_top1"), "band share": ("low_",), "size": ("lvar_", "lwhite_"), "cross-board": ("env_",)}
def fam_cols(fams): return np.array([i for i, n in enumerate(NAMES) if any(n.startswith(p) for f in fams for p in FAM[f])])
MOVE = ("fast", "slow", "projection", "structure", "band share", "cross-board")

# per-night scaling (no labels): every feature standardised within its session
Xn = X_all.copy()
for st in sorted({m["st"] for m in META}):
    for L in (20, 50):
        ii = np.array([i for i, m in enumerate(META) if m["st"] == st and m["L"] == L])
        if len(ii): Xn[ii] = Std().fit(X_all[ii])(X_all[ii])

print("ML-2 / ML-3: activity in four classes on 2026-12-21, trained on round 1 (and nobody home #1, #2), scored on round 2, the marks and #33; movement features, scaled within the night")
CL = ("walking", "standing", "sitting", "nothing seen")
for L in (20, 50):
    I = np.array([i for i, m in enumerate(META) if m["st"] == ST21 and m["L"] == L]); M = [META[i] for i in I]
    y = np.array([CL.index("nothing seen" if m["act"] in ("lying", "empty") else m["act"]) for m in M])
    train = np.array([(m["sid"] in R1 and not m["mark"]) or (m["act"] == "empty" and m["sid"] in (1, 2)) for m in M]); test = ~train
    cols = fam_cols(MOVE); X = Xn[I][:, cols]; tr, te = np.where(train)[0], np.where(test)[0]
    out = {}
    for name, mk in MODELS.items():
        s = Std().fit(X[tr]); out[name] = mk().fit(s(X[tr]), y[tr], 4).predict(s(X[te]))
    # the four-way rule of S1, cuts on the training part (raw features)
    Xr = X_all[I]; f, pj = Xr[:, fi["max_fast"]], Xr[:, fi["max_proj"]]
    st_tr = pj[tr][y[tr] == 1]; si_tr = pj[tr][y[tr] == 2]; size_cut = (st_tr.min() + si_tr.max()) / 2 if len(st_tr) and len(si_tr) else np.nan
    e_tr = pj[tr][np.array([M[i]["act"] == "empty" for i in tr])]; pres = np.percentile(e_tr, 99)
    rule = np.array([0 if f[i] > 0.05 else (1 if pj[i] > size_cut else (2 if pj[i] > pres else 3)) for i in te]); out["rule (S1 four-way)"] = rule
    print(f"\n  {L} s windows: training {len(tr)} ({dict(Counter(CL[v] for v in y[tr]))}), scored {len(te)} ({dict(Counter(CL[v] for v in y[te]))}); rule cuts from the training part: size {size_cut:+.3f}, presence {pres:+.3f}")
    print("  | model | balanced accuracy | walking | standing | sitting | nothing seen |")
    for name, p in out.items():
        yt = y[te]; print(f"  | {name} | {bal_acc(yt, p, 4):.2f} | " + " | ".join(f"{np.mean(p[yt == c] == c):.2f}" if np.any(yt == c) else "-" for c in range(4)) + " |")
    if L == 50 or L == 20:
        for name in ("forest", "rule (S1 four-way)"):
            p = out[name]; yt = y[te]
            print(f"  confusion, {name} ({L} s; rows truth, columns walking / standing / sitting / nothing seen): " + "; ".join(f"{CL[c]} " + "/".join(str(int(np.sum((yt == c) & (p == k)))) for k in range(4)) for c in range(4)))

print("\nML-4: Hallway against room walks as a rule (20 s windows of the walking steps; a cut set on one session, scored on the others)")
I = np.array([i for i, m in enumerate(META) if m["L"] == 20 and m["act"] == "walking" and m["room"] in ("Room A", "Room B", "Room C", "Hallway") and not m["mark"]])
M = [META[i] for i in I]; h = np.array([m["room"] == "Hallway" for m in M]); sts = np.array([m["st"] for m in M]); fo, fw = X_all[I, fi["fast_o"]], X_all[I, fi["fast_w"]]
print(f"  windows: Hallway {h.sum()} (steps {len({(m['st'], m['sid']) for m in M if m['room'] == 'Hallway'})}), rooms {(~h).sum()}; per session Hallway/rooms " + ", ".join(f"{st[5:16]} {np.sum(h & (sts == st))}/{np.sum(~h & (sts == st))}" for st in sorted(set(sts))))
def gap(pos, neg):
    v = np.unique(np.concatenate([pos, neg])); best = None
    for c in v:
        a = (np.mean(pos > c) + np.mean(neg <= c)) / 2
        if best is None or a > best[0] + 1e-12: best = (a, c)
    hi = min([x for x in v if x > best[1]], default=best[1]); return (best[1] + hi) / 2
for st in sorted(set(sts)):
    cal = sts == st
    if h[cal].sum() == 0: continue
    c1 = gap(fo[cal & h], fo[cal & ~h]); cw = gap(fw[cal & h], fw[cal & ~h]); oth = ~cal
    r1 = fo[oth] > c1; r2 = (fo[oth] > c1) & (fw[oth] > cw)
    print(f"  cuts from {st[5:16]}: orange fast > {c1:.3f} -> other sessions Hallway {np.sum(r1 & h[oth])}/{h[oth].sum()}, rooms called Hallway {np.sum(r1 & ~h[oth])}/{(~h[oth]).sum()}; "
          f"orange > {c1:.3f} and white > {cw:.3f} -> Hallway {np.sum(r2 & h[oth])}/{h[oth].sum()}, rooms {np.sum(r2 & ~h[oth])}/{(~h[oth]).sum()}")
# the rule on 2026-12-21's between-step windows (whole-night run: 50 s windows every 25 s)
res = json.loads(Path(sys.argv[2]).read_text()); side = json.loads((ROOT / f"phase1/data/{ST21}_session.json").read_text())
segs = sorted([g for g in side["segments"] if not g.get("deleted") and g.get("t_start")], key=lambda g: g["t_start"]); t0, t1 = segs[0]["t_start"], segs[-1]["t_stop"]
starts = np.arange(t0, t1 - 50, 25.0); c21 = gap(fo[(sts == ST21) & h], fo[(sts == ST21) & ~h]); cw21 = gap(fw[(sts == ST21) & h], fw[(sts == ST21) & ~h])
between, mac = [], []
for a, L_ in zip(starts, res):
    if any(g["t_start"] < a + 50 and a < g["t_stop"] for g in segs): continue
    f_ = [x["f"] for x in L_]; row = (datetime.fromtimestamp(a).strftime("%H:%M"), f_[0], f_[1])
    (mac if datetime(2026, 12, 22, 0, 49, 30).timestamp() <= a <= datetime(2026, 12, 22, 1, 3, 30).timestamp() else between).append(row)
for name, rows in (("between steps (walks to and from the Mac)", between), ("the stretch at the Mac, 00:50-01:03", mac)):
    o = np.array([r[1] for r in rows]); w = np.array([r[2] for r in rows])
    print(f"  {name}: {len(rows)} windows of 50 s; with 21 Dec's cuts (orange {c21:.3f}, white {cw21:.3f}) called Hallway: orange alone {np.sum(o > c21)}, both {np.sum((o > c21) & (w > cw21))}")

print("\nML-5: drop one movement family at a time (one session held out; balanced accuracy, logistic / forest)")
I20 = np.array([i for i, m in enumerate(META) if m["L"] == 20]); M20 = [META[i] for i in I20]; y1 = np.array([int(m["act"] != "empty") for m in M20])
Iw = np.array([i for i, m in enumerate(META) if m["L"] == 20 and m["act"] == "walking" and m["room"] in ("Room A", "Room B", "Room C")]); Mw = [META[i] for i in Iw]
yw = np.array([("Room A", "Room B", "Room C").index(m["room"]) for m in Mw])
sub = {"logistic": MODELS["logistic"], "forest": MODELS["forest"]}
print("  | features | presence, logistic | presence, forest | walker's room, logistic | walker's room, forest |")
for drop in (None,) + MOVE + ("size (added)",):
    fams = [f for f in MOVE if f != drop] + (["size"] if drop == "size (added)" else [])
    cols = fam_cols(fams)
    r1 = run_task("", None, X_all[I20], y1, ("n", "p"), session_folds(M20), models=sub, feat_idx=cols, report=False)
    r3 = run_task("", None, X_all[Iw], yw, ("A", "B", "C"), session_folds(Mw), models=sub, feat_idx=cols, report=False)
    lab = "all movement families" if drop is None else ("movement + size" if drop == "size (added)" else f"without {drop}")
    print(f"  | {lab} | {bal_acc(y1, r1['logistic'], 2):.2f} | {bal_acc(y1, r1['forest'], 2):.2f} | {bal_acc(yw, r3['logistic'], 3):.2f} | {bal_acc(yw, r3['forest'], 3):.2f} |")

print("\nML-4 (cont.): one cut on all four sessions pooled, and its leave-one-session-out version")
cp = gap(fo[h], fo[~h]); print(f"  pooled cut on orange's fast statistic {cp:.3f}: Hallway {np.sum(fo[h] > cp)}/{h.sum()}, rooms called Hallway {np.sum(fo[~h] > cp)}/{(~h).sum()} (in-sample)")
for st in sorted(set(sts)):
    oth = sts != st; c = gap(fo[oth & h], fo[oth & ~h]); te = sts == st
    print(f"  cut from the other sessions {c:.3f} -> {st[5:16]}: Hallway {np.sum(fo[te & h] > c)}/{np.sum(te & h)}, rooms called Hallway {np.sum(fo[te & ~h] > c)}/{np.sum(te & ~h)}")
o = np.array([r[1] for r in between]); om = np.array([r[1] for r in mac])
print(f"  with the pooled cut: between-step windows called Hallway {np.sum(o > cp)}/{len(o)}, at the Mac {np.sum(om > cp)}/{len(om)}")
print("  room walks' orange fast by session (median, max): " + ", ".join(f"{st[5:16]} {np.median(fo[(sts == st) & ~h]):.2f}/{fo[(sts == st) & ~h].max():.2f}" for st in sorted(set(sts))))
print("  Hallway walks' orange fast by session (median, min): " + ", ".join(f"{st[5:16]} {np.median(fo[(sts == st) & h]):.2f}/{fo[(sts == st) & h].min():.2f}" for st in sorted(set(sts)) if np.any((sts == st) & h)))
