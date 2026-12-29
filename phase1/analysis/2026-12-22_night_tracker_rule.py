"""The whole night from the raw-stream traces (`2026-12-22_raw_trace.py`). Read-only. Three parts:

1. Floor-plan tracker (amendment 3; deviation: its inputs come from the raw-stream trace, not the page's replay).
   Motion: a link's fast lag-1 above its 99th percentile with nobody home (that session's baseline and Empty tests),
   on a link losing under 10 % of packets. Room model: shrunk LDA (the page's) on the room features (each link's slow
   variation minus its baseline median) plus the common-mode cue (smallest / largest link motion relative to its
   threshold), moving ticks only, classes Room A, B, C, Hallway, Entrance (the 8 s before every Start press); for
   tonight trained only on the two 2026-12-20 sessions. HMM over Away, Entrance, Hallway, Room A, B, C with the floor
   plan's neighbours (0.05 per neighbour per 0.5 s tick while moving... scaled from amendment 3's 0.2 s: 0.125;
   0.00125 while still); Away explains movement with 0.02 of the largest likelihood; forward filter. Control: uniform
   transitions. T0 / T1 / T2 recomputed with the 4-class model.
2. A training-free activity rule (exploratory): thresholds only from nobody-home windows
   (99th percentile, windows of the same length): fast lag-1 above it -> walking; else slow lag-1 (4 Hz blocks, trend
   below 0.08 Hz removed) above it -> standing; else resting or empty. Every step of the night, 50 s from 10 s after the
   start; standing detection against window length (10, 20, 30, 60 s).
3. One figure of the night: fast and slow statistics per link and the labelled steps.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_night_tracker_rule.py TRACE_DIR
"""
import json
import subprocess
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "phase1" / "session")); sys.path.insert(0, str(Path(__file__).parent))
import session as S  # noqa: E402
import corrections  # noqa: E402
import svgplot  # noqa: E402

IMG = ROOT / "docs/results/img"
ROOMS = ("Room A", "Room B", "Room C")
STATES = ("Away", "Entrance", "Hallway", "Room A", "Room B", "Room C")
NEIGH = {"Away": ["Entrance"], "Entrance": ["Away", "Hallway"], "Hallway": ["Entrance", "Room A", "Room B", "Room C"],
         "Room A": ["Hallway"], "Room B": ["Hallway"], "Room C": ["Hallway"]}
P_MOVE, P_STILL, EPS_AWAY = 0.125, 0.00125, 0.02           # amendment 3's per-0.2 s values, per 0.5 s tick
UNKNOWN = [("23:27:55", "23:31:50"), ("00:51:00", "01:04:30")]
OWN_ROOM = {0: "Room C", 1: "Room B", 2: "Room A"}         # link index -> room at its door
OWN_LINK = {v: k for k, v in OWN_ROOM.items()}


def epoch(day, hms):
    h, m, s = map(int, hms.split(":"))
    return (datetime.combine(day, datetime.min.time()) + timedelta(days=1 if h < 12 else 0, hours=h, minutes=m, seconds=s)).timestamp()


def load(path):
    z = np.load(path); d = {k: z[k] for k in ("t", "fast", "svar", "loss", "base_med", "tb", "B")}
    d["meta"] = json.loads(str(z["meta"]))
    nob = np.zeros(len(d["t"]), bool)
    for g in d["meta"]["segments"]:
        if not g.get("deleted") and (g["kind"] == "baseline" or (g["kind"] == "test" and g.get("truth") == "Empty")):
            nob |= (d["t"] >= g["t_start"]) & (d["t"] <= g["t_stop"])
    d["nob"] = nob
    d["thr"] = np.array([np.nanpercentile(d["fast"][nob, k], 99) for k in range(3)])
    clean = d["loss"] < 0.10
    zrel = np.where(clean, d["fast"] / d["thr"], np.nan)
    d["motion"] = np.nan_to_num(zrel, nan=0).max(1) > 1.0
    with np.errstate(invalid="ignore", divide="ignore"):
        zc = np.clip(zrel, 0, None); d["cm"] = np.nanmin(zc, 1) / np.nanmax(zc, 1)
    d["X"] = np.column_stack([d["svar"] - d["base_med"], d["cm"]])
    d["ok"] = d["motion"] & clean.all(1) & np.isfinite(d["X"]).all(1)
    return d


def labels_train(d):
    lab = np.full(len(d["t"]), None, dtype=object)
    for g in d["meta"]["segments"]:
        if g.get("deleted"):
            continue
        place = g.get("place") if g["kind"] == "teach" and g.get("activity") == "walking" and not g.get("mark") else (g.get("truth") if g["kind"] == "test" else None)
        if place in ROOMS + ("Hallway",):
            lab[(d["t"] >= g["t_start"]) & (d["t"] <= g["t_stop"])] = place
    for p in d["meta"]["press"].values():
        lab[(d["t"] >= p - 8) & (d["t"] <= p - 1)] = "Entrance"
    return lab


def fit(ds, classes):
    X, y = [], []
    for d in ds:
        lab = labels_train(d); sel = d["ok"] & np.isin(lab, list(classes)); X.append(d["X"][sel]); y += list(lab[sel])
    return S.LDA().fit(np.vstack(X), y), Counter(y)


def hmm(d, model, layout=True):
    n = len(STATES); idx = {s: i for i, s in enumerate(STATES)}
    def T(p):
        M = np.zeros((n, n))
        for s, i in idx.items():
            nb = NEIGH[s] if layout else [x for x in STATES if x != s]
            for x in nb:
                M[i, idx[x]] = p
            M[i, i] = 1 - p * len(nb)
        return M
    Tm, Ts = T(P_MOVE), T(P_STILL)
    cls = list(model.classes); prior = 1.0 / len(cls)
    P = np.zeros((len(d["t"]), len(cls)))
    if d["ok"].any():
        P[d["ok"]] = model.proba(d["X"][d["ok"]])[0]
    a = np.full(n, 1.0 / n); out = []
    for i in range(len(d["t"])):
        a = a @ (Tm if d["motion"][i] else Ts)
        if d["ok"][i]:
            L = np.ones(n); lik = P[i] / prior
            for c, v in zip(cls, lik):
                L[idx[c]] = v
            L[idx["Away"]] = EPS_AWAY * lik.max(); a = a * L
        a /= a.sum(); out.append(STATES[int(a.argmax())])
    return np.array(out, dtype=object)


def simple_trackers(d, m4):
    cls = np.array(m4.classes, dtype=object); pred = np.full(len(d["t"]), None, dtype=object)
    if d["ok"].any():
        pred[d["ok"]] = cls[m4.proba(d["X"][d["ok"]])[0].argmax(1)]
    t = d["t"]; named = np.full(len(t), None, dtype=object); win = []
    for i in range(len(t)):
        if pred[i] is not None:
            win.append((t[i], pred[i]))
        win = [w for w in win if t[i] - w[0] <= 2.0]
        if d["motion"][i] and win:
            c, k = Counter(p for _, p in win).most_common(1)[0]
            if k / len(win) >= 0.6:
                named[i] = c
    outs = {}
    for v in ("T0", "T1", "T2"):
        held, ep, out = None, [], []
        for i in range(len(t)):
            if d["motion"][i]:
                ep.append((t[i], named[i], pred[i])); out.append(named[i] if v == "T0" else (named[i] or held)); continue
            if ep:
                if v == "T1":
                    nm = [x for _, x, _ in ep if x]
                    if nm: held = Counter(nm).most_common(1)[0][0]
                elif v == "T2":
                    nm = [(tt, p) for tt, _, p in ep if p]
                    if nm:
                        tl = nm[-1][0]; held = Counter(p for tt, p in nm if tt >= tl - 5).most_common(1)[0][0]
                ep = []
            out.append(None if v == "T0" else held)
        outs[v] = np.array(out, dtype=object)
    return outs


def truth_of(d, side_path):
    corr = corrections.load(side_path); rep = corrections.replaced(corr); relab = {r["segment"]: r["corrected"] for r in corr.get("relabel", [])}
    t = d["t"]; day = datetime.fromisoformat(d["meta"]["started"]).date()
    truth = np.full(len(t), None, dtype=object); kind = np.full(len(t), "", dtype=object); sid = np.zeros(len(t), int)
    segs = sorted([g for g in d["meta"]["segments"] if not g.get("deleted")], key=lambda g: g["t_start"])
    press = {int(k): v for k, v in d["meta"]["press"].items()}
    for k, g in enumerate(segs):
        g["act"] = relab.get(g["id"], g.get("activity")); sel = (t >= g["t_start"]) & (t <= g["t_stop"])
        if g["kind"] in ("baseline", "test"):
            truth[sel] = "Away"; kind[sel] = "nobody home"
        elif g["id"] in rep:
            kind[sel] = "replaced"
        elif g["act"] in ("standing", "sitting", "lying"):
            truth[sel] = g["place"] if g["place"] in ROOMS else "Entrance"
            kind[sel] = "still in a room" if g["place"] in ROOMS else "still in the entrance"
        elif g["act"] == "walking":
            truth[sel] = g["place"]; kind[sel] = "walking"
        sid[sel] = g["id"]
        p = press.get(g["id"])
        if p:
            pe = (t >= p - 8) & (t <= p - 1); truth[pe] = "Entrance"; kind[pe] = "at the Mac"
        if k + 1 < len(segs) and press.get(segs[k + 1]["id"]):
            b = (t >= g["t_stop"] + 30) & (t < press[segs[k + 1]["id"]] - 8); truth[b] = "Entrance"; kind[b] = "between steps"
    for a, b in UNKNOWN:
        u = (t >= epoch(day, a)) & (t <= epoch(day, b)); truth[u] = None; kind[u] = ""
    return truth, kind, sid, segs, rep


def score(name, out, truth, kind, sid, segs, rep):
    st = [g for g in segs if g["kind"] == "teach" and g["id"] not in rep and g["act"] in ("standing", "sitting", "lying") and g["place"] in ROOMS]
    sh = [(g, float(np.mean(out[sid == g["id"]] == g["place"]))) for g in st if (sid == g["id"]).any()]
    claim = lambda k: float(np.mean([o in ROOMS for o in out[kind == k]])) if (kind == k).any() else float("nan")
    walk = kind == "walking"; sc = np.array([x is not None for x in truth])
    r = dict(name=name, half=sum(s >= 0.5 for _, s in sh), n=len(sh), p1=sum(s >= 0.5 for g, s in sh if not g.get("mark")),
             n1=sum(1 for g, _ in sh if not g.get("mark")), p2=sum(s >= 0.5 for g, s in sh if g.get("mark")), n2=sum(1 for g, _ in sh if g.get("mark")),
             mean=np.mean([s for _, s in sh]), between=claim("between steps"), atmac=claim("at the Mac"), nobody=claim("nobody home"),
             entr=claim("still in the entrance"), walk=float(np.mean(out[walk] == truth[walk])), acc=float(np.mean(out[sc] == truth[sc])))
    print(f"  {name:26s} | still steps right {r['half']:2d}/{r['n']} (postures {r['p1']}/{r['n1']}, marks {r['p2']}/{r['n2']}), mean {100 * r['mean']:3.0f} % "
          f"| room claimed: nobody home {100 * r['nobody']:3.0f} %, between steps {100 * r['between']:3.0f} %, at the Mac {100 * r['atmac']:3.0f} %, "
          f"entrance marks {100 * r['entr']:3.0f} % | walking {100 * r['walk']:3.0f} % | per tick {100 * r['acc']:3.0f} %")
    return r


def slow_lag1(d, a, b):
    sel = (d["tb"] >= a) & (d["tb"] < b); X = d["B"][sel].astype(np.float64)      # (blocks, 3, 107)
    out = []
    for k in range(3):
        x = X[:, k]; good = np.isfinite(x).all(1); x = x[good]
        if len(x) < 20:
            out.append(np.nan); continue
        x = x - x.mean(0)
        if (b - a) >= 20:
            f = np.fft.rfftfreq(len(x), 0.25); F = np.fft.rfft(x, axis=0); F[f < 0.08] = 0; x = np.fft.irfft(F, n=len(x), axis=0)
        else:
            tt = np.arange(len(x)) - (len(x) - 1) / 2; x = x - np.outer(tt, (tt @ x) / (tt @ tt))
        out.append(float(np.mean((x[:-1] * x[1:]).sum(0) / np.maximum((x ** 2).sum(0), 1e-12))))
    return np.array(out)


def fast_med(d, a, b):
    sel = (d["t"] >= a) & (d["t"] < b) & (d["loss"] < 0.10).all(1)
    return np.nanmedian(d["fast"][sel], 0) if sel.any() else np.full(3, np.nan)


def main():
    tdir = Path(sys.argv[1]); IMG.mkdir(parents=True, exist_ok=True)
    tonight = load(tdir / "rawtrace_2026-12-21_223210.npz")
    others = [load(tdir / f"rawtrace_{s}.npz") for s in ("2026-12-20_020702", "2026-12-20_222340")]
    for d in [tonight] + others:
        print(f"{d['meta']['session']}: {len(d['t'])} ticks, largest gap {np.diff(d['t']).max():.1f} s, motion thresholds {np.round(d['thr'], 3)}, "
              f"moving {100 * d['motion'].mean():.0f} %, moving with nobody home {100 * d['motion'][d['nob']].mean():.1f} %")
    # ---------- 1. tracker ----------
    m5, n5 = fit(others, ROOMS + ("Hallway", "Entrance")); m4, _ = fit(others, ROOMS + ("Hallway",))
    print(f"\n1. room model trained on the 2026-12-20 sessions: {dict(n5)} moving ticks")
    for name, tr, te in (("2026-12-20 -> tonight", others, [tonight]), ("tonight -> 2026-12-20", [tonight], others)):
        m, _ = fit(tr, ROOMS + ("Hallway", "Entrance")); X, y = [], []
        for d in te:
            lab = labels_train(d); sel = d["ok"] & np.isin(lab, list(m.classes)); X.append(d["X"][sel]); y += list(lab[sel])
        pr = np.array(m.classes)[m.proba(np.vstack(X))[0].argmax(1)]; y = np.array(y)
        print(f"  5-class room model, {name}: {100 * np.mean(pr == y):.0f} % of moving ticks; recall "
              + ", ".join(f"{c} {100 * np.mean(pr[y == c] == c):.0f}%" for c in m.classes if (y == c).any()))
    side_path = ROOT / "phase1/data/2026-12-21_223210_session.json"
    truth, kind, sid, segs, rep = truth_of(tonight, side_path)
    print(f"  scored ticks tonight: {sum(x is not None for x in truth)} ({dict(Counter(k for k in kind if k))})")
    res = {}
    for v, out in simple_trackers(tonight, m4).items():
        res[v] = (score(f"{v} (4-class room model)", out, truth, kind, sid, segs, rep), out)
    for layout in (True, False):
        out = hmm(tonight, m5, layout); nm = "HMM, floor plan" if layout else "HMM, uniform (control)"
        res[nm] = (score(nm, out, truth, kind, sid, segs, rep), out)
    r = res["HMM, floor plan"][0]
    ok = r["half"] >= 0.8 * r["n"] and r["between"] <= 0.10 and r["nobody"] <= 0.10
    print(f"  pre-registered pass (>= 80 % still steps, <= 10 % between steps, <= 10 % nobody home): {'PASS' if ok else 'FAIL'}; "
          f"primary: per tick {100 * r['acc']:.0f} % with the floor plan vs {100 * res['HMM, uniform (control)'][0]['acc']:.0f} % uniform")
    # ---------- 2. training-free activity rule ----------
    print("\n2. training-free activity rule (thresholds: 99th percentile of nobody-home windows of the same length)")
    def nob_windows(d, L, step=5.0):
        ws = []
        for g in d["meta"]["segments"]:
            if not g.get("deleted") and (g["kind"] == "baseline" or (g["kind"] == "test" and g.get("truth") == "Empty")):
                ws += [(a, a + L) for a in np.arange(g["t_start"], g["t_stop"] - L + 1e-9, step)]
        return ws
    thr = {}
    for L in (10, 20, 30, 50, 60):
        ws = nob_windows(tonight, L)
        thr[L] = (np.nanpercentile([np.nanmax(fast_med(tonight, a, b)) for a, b in ws], 99),
                  np.nanpercentile([np.nanmax(slow_lag1(tonight, a, b)) for a, b in ws], 99), len(ws))
        print(f"  {L:2d} s windows: {thr[L][2]} nobody-home windows; thresholds fast {thr[L][0]:.3f}, slow {thr[L][1]:.3f}")
    rows = []
    for g in segs:
        if g["kind"] == "teach" and g["id"] in rep:
            continue
        a, b = g["t_start"] + 10, g["t_start"] + 60
        f, s = fast_med(tonight, a, b), slow_lag1(tonight, a, b)
        true = "empty" if g["kind"] in ("baseline", "test") else g["act"]
        if g["kind"] in ("baseline", "test"):
            parts = [(g["t_start"] + i * 50, g["t_start"] + (i + 1) * 50) for i in range(6)]
        else:
            parts = [(a, b)]
        for a_, b_ in parts:
            f, s = fast_med(tonight, a_, b_), slow_lag1(tonight, a_, b_)
            pred = "walking" if np.nanmax(f) > thr[50][0] else ("standing" if np.nanmax(s) > thr[50][1] else "resting or empty")
            room = None
            if pred == "walking":
                room = OWN_ROOM[int(np.nanargmax(f))]
            elif pred == "standing":
                room = OWN_ROOM[int(np.nanargmax(s))]
            rows.append((g, true, pred, room))
    labs_t = ("walking", "standing", "sitting", "lying", "empty"); labs_p = ("walking", "standing", "resting or empty")
    print("  confusion (rows: truth, 50 s from 10 s after the start; nobody-home steps cut into 50 s chunks):")
    print("    " + " " * 10 + "".join(f"{p:>18s}" for p in labs_p))
    for tl in labs_t:
        c = Counter(p for _, t_, p, _ in rows if t_ == tl)
        print(f"    {tl:10s}" + "".join(f"{c.get(p, 0):18d}" for p in labs_p) + f"   (n={sum(c.values())})")
    for kind_, lab in (("walking", "walking"), ("standing", "standing")):
        rr = [(g, room) for g, t_, p, room in rows if t_ == kind_ and p == lab and g.get("place") in ROOMS]
        if rr:
            ok_ = sum(1 for g, room in rr if room == g["place"])
            print(f"  room from the strongest board, correctly detected {kind_} steps in rooms: {ok_}/{len(rr)} "
                  + "(" + ", ".join(f"{p}: {sum(1 for g, room in rr if g['place'] == p and room == p)}/{sum(1 for g, _ in rr if g['place'] == p)}" for p in ROOMS) + ")")
    print("  time to detect a standing person (slow lag-1 > nobody-home 99th percentile, window from 10 s after the start):")
    for L in (10, 20, 30, 60):
        stand = [g for g in segs if g["kind"] == "teach" and g["id"] not in rep and g["act"] == "standing"]
        rest = [g for g in segs if g["kind"] == "teach" and g["id"] not in rep and g["act"] in ("sitting", "lying")]
        det = lambda gs: sum(np.nanmax(slow_lag1(tonight, g["t_start"] + 10, g["t_start"] + 10 + L)) > thr[L][1] for g in gs if g["t_stop"] >= g["t_start"] + 10 + L - 1)
        ns = sum(1 for g in stand if g["t_stop"] >= g["t_start"] + 10 + L - 1); nr = sum(1 for g in rest if g["t_stop"] >= g["t_start"] + 10 + L - 1)
        print(f"    {L:2d} s: standing detected {det(stand)}/{ns}; sitting or lying flagged {det(rest)}/{nr}")
    # ---------- 3. figure of the night ----------
    t = tonight["t"]; t0 = t[0]; H = lambda x: (x - t0) / 3600
    fig = svgplot.Fig(w=1300, h=560, title="The whole night: fast lag-1 (top), slow lag-1 (middle) per link, and what was happening (bottom)",
                      xlabel=f"hours after {datetime.fromtimestamp(t0):%H:%M}", ylabel="", xlim=(0, H(t[-1]) + 0.01), ylim=(0, 3.3))
    cols = {0: svgplot.PALETTE["TX1"], 1: svgplot.PALETTE["TX2"], 2: svgplot.PALETTE["TX3"]}
    names = {0: "TX1 orange (Room C)", 1: "TX2 white (Room B)", 2: "TX3 yellow (Room A)"}
    centers = np.arange(t0, t[-1], 10.0)
    fast10 = np.array([fast_med(tonight, c, c + 10) for c in centers]); slow20 = np.array([slow_lag1(tonight, c - 5, c + 15) for c in centers])
    for k in range(3):
        fig.line(H(centers + 5), 2.25 + np.clip(fast10[:, k], -0.05, 0.6) * 1.6, color=cols[k], width=1.2, label=names[k])
        fig.line(H(centers + 5), 1.15 + np.clip(slow20[:, k], -0.1, 0.9) * 1.0, color=cols[k], width=1.2)
    fig.line([0, H(t[-1])], [2.25 + thr[10][0] * 1.6] * 2, color="#000", width=0.8, dash="3,3")
    fig.line([0, H(t[-1])], [1.15 + thr[20][1]] * 2, color="#000", width=0.8, dash="3,3")
    fig.text(0.01, 3.2, "fast lag-1 (2 s, median per 10 s); dashed: nobody-home 99th percentile", size=11)
    fig.text(0.01, 2.12, "slow lag-1 (20 s windows, 4 Hz blocks)", size=11)
    bandcol = {"walking": "#882255", "standing": "#009E73", "sitting": "#56B4E9", "lying": "#0072B2", "empty": "#BBBBBB", "between steps": "#F0E442"}
    for g in segs:
        lab = "empty" if g["kind"] in ("baseline", "test") else g["act"]
        if lab in bandcol:
            fig.band(H(g["t_start"]), H(g["t_stop"]), 0.25, 0.85, bandcol[lab], label=lab)
    for k_, g in enumerate(segs[:-1]):
        nxt = segs[k_ + 1]
        if nxt["t_start"] - g["t_stop"] > 5:
            fig.band(H(g["t_stop"]), H(nxt["t_start"]), 0.25, 0.85, bandcol["between steps"], label="between steps")
    p = IMG / "2026-12-21_whole_night.svg"; fig.save(p)
    subprocess.run(["qlmanage", "-t", "-s", "1800", "-o", str(IMG), str(p)], capture_output=True, timeout=90)
    if (IMG / (p.name + ".png")).exists():
        (IMG / (p.name + ".png")).rename(p.with_suffix(".png"))
    # tracker timeline figure
    fig = svgplot.Fig(w=1300, h=380, title="Where is the person? Truth against the trackers (10 s blocks)", xlabel=f"hours after {datetime.fromtimestamp(t0):%H:%M}",
                      ylabel="", xlim=(0, H(t[-1]) + 0.01), ylim=(0, 5))
    for r_, (name, arr) in enumerate([("truth", truth), ("T0: page today", res["T0"][1]), ("T2: hold last room", res["T2"][1]), ("HMM: floor plan", res["HMM, floor plan"][1])]):
        y0 = 4 - r_; fig.text(0.005, y0 + 0.78, name, size=11)
        for c in centers:
            sel = (t >= c) & (t < c + 10); vals = [x for x in arr[sel] if x is not None]
            if vals:
                lab = Counter(vals).most_common(1)[0][0]; lab = {"Away": "none"}.get(lab, lab)
                fig.band(H(c), H(c + 10), y0, y0 + 0.62, svgplot.PALETTE.get(lab, "#999"), label={"none": "away"}.get(lab, lab))
    p = IMG / "2026-12-21_tracker_timeline.svg"; fig.save(p)
    subprocess.run(["qlmanage", "-t", "-s", "1800", "-o", str(IMG), str(p)], capture_output=True, timeout=90)
    if (IMG / (p.name + ".png")).exists():
        (IMG / (p.name + ".png")).rename(p.with_suffix(".png"))
    print("\nfigures: docs/results/img/2026-12-21_whole_night.*, 2026-12-21_tracker_timeline.*")


if __name__ == "__main__":
    main()
