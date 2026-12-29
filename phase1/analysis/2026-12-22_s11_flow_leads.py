"""S11 (exploratory): the whole cold-start flow again with the second round's leads, next to the registered flow, with
nothing tuned on what it is scored on.

R (registered, as in 2026-12-22_end_to_end.py): present if any link's fast or slow statistic is above 5 robust spreads of
the window's own shuffles (J1b-z); walking if the best fast statistic is above 0.05; room = the strongest board (fast for
walking, slow for still).
L (leads): inside each window, the gain-step correction fitted on packet differences (S8b "steps-diff"); present if the
packet-rate plane share (S5c (a)) is above its cut OR the slow smooth projection is above its cut; walking if the best
fast statistic is above 0.05; else standing if the slow statistic (best link, corrected) is above the size cut, else
sitting; room = the strongest board (fast for walking, slow for still).
Cuts: the plane-share cut on 2026-12-20 01:39 and 02:07 (walking against nobody home: the midpoint of the gap that
separates best); the projection cut between 2026-12-20 01:39 and 02:07's nobody-home windows and round 1's sitting of
2026-12-21; the size cut between round 1's standing and sitting. Scored: 2026-12-21 round 2 and the floor marks, its
nobody-home windows, and 2026-12-20 22:23 (walking tests and nobody home). Windows: the cold-start study's 50 s windows.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_s11_flow_leads.py PF_J1_JSON S5_DIR [FEATURES_NPY]
"""
import importlib.util, json, sys, time
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import rawwin
spec = importlib.util.spec_from_file_location("mm", ROOT / "phase1/analysis/2026-12-22_m_noise_anatomy.py"); mm = importlib.util.module_from_spec(spec); spec.loader.exec_module(mm)
B3 = mm.cosine_basis(3); GOOD = rawwin.GOOD; LF = rawwin.LTF[GOOD]; KC = rawwin.K108[GOOD]
J = json.loads(Path(sys.argv[1]).read_text()); S5 = Path(sys.argv[2]); TAUS = np.arange(-30e-9, 100.5e-9, 1e-9)
OWN_ROOM = {0: "Room C", 1: "Room B", 2: "Room A"}; R1 = {3, 4, 5, 6, 7, 8, 10, 11, 12, 14, 15, 29, 30}
FCOL = {f: np.where(LF == f)[0][np.argsort(KC[LF == f])] for f in (0, 1)}


def wline(kk, ph, w):
    sw = w.sum(-1, keepdims=True); kx = (w * kk).sum(-1, keepdims=True) / sw; px = (w * ph).sum(-1, keepdims=True) / sw
    sl = (w * (kk - kx) * (ph - px)).sum(-1, keepdims=True) / np.maximum((w * (kk - kx) ** 2).sum(-1, keepdims=True), 1e-12)
    return ph - px - sl * (kk - kx)


st5 = defaultdict(lambda: {0: [], 1: []})
for r in (r for p in sorted(S5.glob("s5_*.npy")) for r in np.load(p, allow_pickle=True)):
    if r["role"] == "empty":
        for f in (0, 1): st5[(r["st"], r["tx"])][f].append(r[f])
HW = {}
for f in (0, 1):
    kk = KC[FCOL[f]].astype(float)
    for ex in (1, 2, 3):
        ks = [k for k in st5 if k[1] != ex]; g = np.mean([np.mean([x["s"] for x in st5[k][f]], 0) for k in ks], 0); g /= g.mean()
        z = np.mean([np.exp(1j * wline(kk, np.unwrap(np.angle(np.mean([np.exp(1j * x["th"]) for x in st5[k][f]], 0))), np.ones(len(kk)))) for k in ks], 0)
        HW[(f, ex)] = (g, wline(kk, np.unwrap(np.angle(z)), np.ones(len(kk))))


def moving_mean(x, w=301):
    c = np.cumsum(np.vstack([np.zeros((1, x.shape[1])), x]), 0); n = len(x); h = w // 2
    lo = np.clip(np.arange(n) - h, 0, n); hi = np.clip(np.arange(n) + h + 1, 0, n)
    return (c[hi] - c[lo]) / (hi - lo)[:, None]


def plane_share(a, H, tx, pairs):
    out = []
    for f in (0, 1):
        cols = FCOL[f]; af = a[:, cols]; s = af.mean(0); s = s / s.mean(); kk = KC[cols].astype(float); amp = np.abs(H[:, cols])
        res = wline(kk[None, :], np.unwrap(np.angle(H[:, cols]), axis=1), amp ** 2); m = (amp * np.exp(1j * res)).mean(0)
        th = wline(kk, np.unwrap(np.angle(m)), np.abs(m) ** 2)
        y = (af - moving_mean(af)) / s; C = (y[pairs].T @ y[pairs + 1]) / len(pairs); C = (C + C.T) / 2
        n = len(s); P = np.eye(n) - np.ones((n, n)) / n; Cp = P @ C @ P; ev = np.linalg.eigvalsh(Cp); den = ev[-1] + ev[-2]
        g, thw = HW[(f, tx)]; w = g / s; ph = 2 * np.pi * (kk * 312.5e3)[:, None] * TAUS[None, :] + (th - thw)[:, None]
        U1 = P @ (w[:, None] * np.cos(ph)); U2 = P @ (w[:, None] * np.sin(ph)); q1 = U1 / np.linalg.norm(U1, axis=0)
        U2 = U2 - (q1 * U2).sum(0) * q1; q2 = U2 / np.maximum(np.linalg.norm(U2, axis=0), 1e-12)
        cap = (q1 * (Cp @ q1)).sum(0) + (q2 * (Cp @ q2)).sum(0); out.append(float(cap.max() / den) if den > 0 else 0.0)
    return float(np.mean(out))


def design(lvl):
    lab = np.zeros(len(lvl[0]), np.int64)
    for f in (0, 1):
        db = 20 * np.log10(lvl[f]); lab = lab * 1000 + np.round((db - np.median(db)) / 0.5).astype(np.int64) + 500
    vals, cnt = np.unique(lab, return_counts=True); keep = vals[cnt >= 30]
    return np.column_stack([(lab == v).astype(float) for v in keep]) if len(keep) else np.zeros((len(lab), 0))


def correct_diff(a, X, pairs):
    if X.shape[1] == 0: return a
    b = np.linalg.lstsq(X[pairs + 1] - X[pairs], a[pairs + 1] - a[pairs], rcond=None)[0]; fit = X @ b
    return a - (fit - fit.mean(0))


side21 = json.loads((ROOT / "phase1/data/2026-12-21_223210_session.json").read_text()); MARK = {g["id"]: g.get("mark") for g in side21["segments"]}
W = [w for w in J["windows"] if not w["label"].startswith("replaced")]
rows = []; tL = []
for st in sorted({w["stamp"] for w in W}):
    ws = [w for w in W if w["stamp"] == st]
    data = rawwin.load(ROOT / f"phase1/data/{st}_session.csi.txt", [(str(i), w["a"], w["b"]) for i, w in enumerate(ws)])
    for i, w in enumerate(ws):
        e = dict(w); e["L"] = {}
        for tx, (t, seq, csi) in data.get(str(i), {}).items():
            t0 = time.perf_counter()
            seq = np.asarray(seq).astype(np.int64); o = np.argsort(seq, kind="stable"); t, seq, csi = np.asarray(t)[o], seq[o], csi[o]
            H = csi[:, GOOD].astype(np.complex128); A = np.abs(H); lvl = {f: A[:, LF == f].mean(1) for f in (0, 1)}
            ok = (lvl[0] > 0) & (lvl[1] > 0); H, A, t, seq = H[ok], A[ok], t[ok], seq[ok]; lvl = {f: lvl[f][ok] for f in (0, 1)}
            a = A.copy()
            for f in (0, 1): a[:, LF == f] /= lvl[f][:, None]
            pairs = np.where(np.diff(seq) == 1)[0]; ac = correct_diff(a, design(lvl), pairs)
            Xb = mm.blocks(t, ac, w["a"], w["b"]); Xr = mm.blocks(t, a, w["a"], w["b"])
            e["L"][tx] = dict(plane=plane_share(ac, H, tx, pairs), proj=mm.lag1_mean(mm.highpass(Xb @ B3)), slow=mm.lag1_mean(mm.highpass(Xb)),
                              proj_raw=mm.lag1_mean(mm.highpass(Xr @ B3)), slow_raw=mm.lag1_mean(mm.highpass(Xr)))
            tL.append(time.perf_counter() - t0)
        if len(e["L"]) == 3: rows.append(e)
if len(sys.argv) > 3: np.save(sys.argv[3], np.array(rows, dtype=object), allow_pickle=True)      # optional: keep the per-window features
print(f"{len(rows)} windows with all three links; L's statistics took {np.median(tL) * 3:.2f} s per 50 s window (three links, median) on this Mac")


def role(e):
    if e["stamp"] == "2026-12-21_223210":
        if e["label"] == "empty": return "score"
        return "dev" if (e["sid"] in R1 and not MARK.get(e["sid"])) else "score"
    if e["stamp"] == "2026-12-20_222340": return "score"
    return "dev"


for e in rows:
    e["role"] = role(e); L = e["links"]; tx = (1, 2, 3)
    e["fast"] = max(x["f"] for x in L); e["zR"] = max(max((x["f"] - x["fm"]) / max(x["fs"], 1e-9), (x["s"] - x["sm"]) / max(x["ss"], 1e-9)) for x in L)
    e["plane"] = max(e["L"][k]["plane"] for k in tx); e["proj"] = max(e["L"][k]["proj"] for k in tx); e["slowc"] = max(e["L"][k]["slow"] for k in tx)
    e["room_fast"] = OWN_ROOM[int(np.argmax([x["f"] for x in L]))]; e["room_slow"] = OWN_ROOM[int(np.argmax([x["s"] for x in L]))]
    e["room_slowc"] = OWN_ROOM[int(np.argmax([e["L"][k]["slow"] for k in tx]))]


def gap_cut(pos, neg):
    allv = np.unique(np.concatenate([pos, neg])); best = None
    for c in allv:
        acc = (np.mean(pos > c) + np.mean(neg <= c)) / 2
        if best is None or acc > best[0] + 1e-12: best = (acc, c)
    hi = min([v for v in allv if v > best[1]], default=best[1]); return (best[1] + hi) / 2


dev20 = [e for e in rows if e["role"] == "dev" and e["stamp"].startswith("2026-12-20")]; dev21 = [e for e in rows if e["role"] == "dev" and e["stamp"] == "2026-12-21_223210"]
cut_plane = gap_cut(np.array([e["plane"] for e in dev20 if e["label"] == "walking"]), np.array([e["plane"] for e in dev20 if e["label"] == "empty"]))
cut_proj = gap_cut(np.array([e["proj"] for e in dev21 if e["label"] == "sitting"]), np.array([e["proj"] for e in dev20 if e["label"] == "empty"]))
cut_size = gap_cut(np.array([e["slowc"] for e in dev21 if e["label"] == "standing"]), np.array([e["slowc"] for e in dev21 if e["label"] == "sitting"]))
print(f"cuts: plane share {cut_plane:.2f} (20 Dec 01:39 + 02:07: {sum(e['label'] == 'walking' for e in dev20)} walking against {sum(e['label'] == 'empty' for e in dev20)} nobody home); "
      f"projection {cut_proj:+.3f} (round 1 sitting {sum(e['label'] == 'sitting' for e in dev21)} against 20 Dec nobody home); size {cut_size:+.3f} (round 1: {sum(e['label'] == 'standing' for e in dev21)} standing against {sum(e['label'] == 'sitting' for e in dev21)} sitting)")


def flow_R(e):
    if e["zR"] <= 5: return "nothing", None
    return ("walking", e["room_fast"]) if e["fast"] > 0.05 else ("still", e["room_slow"])


def flow_L(e):
    if not (e["plane"] > cut_plane or e["proj"] > cut_proj): return "nothing", None
    if e["fast"] > 0.05: return "walking", e["room_fast"]
    return ("standing" if e["slowc"] > cut_size else "sitting"), e["room_slowc"]


SC = [e for e in rows if e["role"] == "score"]
print("\nscored windows: " + ", ".join(f"{lab} {sum(e['label'] == lab for e in SC)}" for lab in ("walking", "standing", "sitting", "lying", "empty")) + " (sitting and lying: round 2 only, 3 recordings each)")
print("\n| truth | n | R found | R activity | R room | R all right | L found | L activity | L room | L all right |")
for lab in ("walking", "standing", "sitting", "lying", "empty"):
    E = [e for e in SC if e["label"] == lab]; line = [lab, str(len(E))]
    for fl, name in ((flow_R, "R"), (flow_L, "L")):
        out = [fl(e) for e in E]
        if lab == "empty":
            line += [f"{sum(o[0] == 'nothing' for o in out)}/{len(E)} right", "", "", ""]; continue
        found = [o[0] != "nothing" for o in out]
        if name == "R": act = [o[0] == ("walking" if lab == "walking" else "still") for o in out]
        else: act = [o[0] == lab if lab in ("walking", "standing", "sitting") else o[0] in ("sitting", "standing") for o in out]
        inroom = [e["room"] in ("Room A", "Room B", "Room C") for e in E]
        room = [o[1] == e["room"] for o, e in zip(out, E)]
        allr = [f and a and (r or not ir) for f, a, r, ir in zip(found, act, room, inroom)]
        line += [f"{sum(found)}", f"{sum(f and a for f, a in zip(found, act))}", f"{sum(f and r for f, r, ir in zip(found, room, inroom) if ir)}/{sum(inroom)}", f"{sum(allr)}"]
    print("| " + " | ".join(line) + " |")
print("\nL's confusion on the scored windows (rows truth; walking / standing / sitting / nothing seen):")
for lab in ("walking", "standing", "sitting", "lying", "empty"):
    c = Counter(flow_L(e)[0] for e in SC if e["label"] == lab)
    print(f"  {lab:8s}: " + " / ".join(str(c.get(k, 0)) for k in ("walking", "standing", "sitting", "nothing")))
print("\nwhat the strongest board does for sitting (all six, corrected slow statistic): " + ", ".join(f"#{e['sid']} {e['room']} -> {e['room_slowc']}" for e in rows if e["label"] == "sitting"))
print("by session (scored): " + "; ".join(f"{st[5:16]}: R right {sum((flow_R(e)[0] == 'nothing') == (e['label'] == 'empty') for e in SC if e['stamp'] == st)}/{sum(e['stamp'] == st for e in SC)}, L right {sum((flow_L(e)[0] == 'nothing') == (e['label'] == 'empty') for e in SC if e['stamp'] == st)}/{sum(e['stamp'] == st for e in SC)} (presence)" for st in sorted({e['stamp'] for e in SC})))
# run time of R's shuffle test, for one window, approximated by its slow part (500 block shuffles, three links)
e0 = SC[0]; X = np.random.default_rng(0).standard_normal((200, 107)); t0 = time.perf_counter()
for _ in range(3):
    for _ in range(500): mm.lag1_mean(mm.highpass(X[np.random.permutation(200)]))
print(f"R's slow shuffle part alone (500 shuffles x 3 links of a 200 x 107 block series): {time.perf_counter() - t0:.2f} s per window")
print("\nL's calls on nobody-home windows that were not 'nothing', and L's misses among the found classes:")
for e in SC:
    o = flow_L(e)
    if (e["label"] == "empty" and o[0] != "nothing") or (e["label"] in ("sitting", "lying") ):
        print(f"  {e['stamp'][5:16]} #{e['sid']} {e['label']:7s} {e.get('room')}: L says {o[0]} ({o[1]}); plane {e['plane']:.2f} (cut {cut_plane:.2f}), projection {e['proj']:+.3f} (cut {cut_proj:+.3f}), corrected slow {e['slowc']:+.3f}; R z {e['zR']:.1f}")
print("projection of the scored nobody-home windows: max " + f"{max(e['proj'] for e in SC if e['label'] == 'empty'):+.3f}" + "; plane max " + f"{max(e['plane'] for e in SC if e['label'] == 'empty'):.2f}")
