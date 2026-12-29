"""Exploration D (pre-registered in amendment 3): a floor-plan tracker with an Entrance class. Read-only.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_floorplan_tracker.py TRACE_DIR

TRACE_DIR holds fulltrace_<stamp>.npz from `2026-12-22_replay_trace.py --full` for 2026-12-21_223210 (tonight, the
test night), 2026-12-20_020702 and 2026-12-20_222340 (the training nights). Room model: shrunk LDA (the page's) on the
3 slow-variation features plus the common-mode cue (smallest / largest link motion score), moving ticks only; classes
Room A, B, C, Hallway, Entrance ("at the Mac": the 8 s before every Start press). Tracker: HMM over Away, Entrance,
Hallway, Room A, B, C with the floor plan's neighbours; online forward filter. Controls: the same filter with uniform
transitions; T0 / T1 / T2 (Study 1b) recomputed on the same gap-free trace with the 4-class room model.
"""
import json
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
P_MOVE, P_STILL, EPS_AWAY = 0.05, 0.0005, 0.02
UNKNOWN = [("23:27:55", "23:31:50"), ("00:51:00", "01:04:30")]


def load(path):
    z = np.load(path, allow_pickle=False)
    d = {k: z[k] for k in ("t", "motion", "z", "lossy", "pv")}
    d["meta"] = json.loads(str(z["meta"]))
    zz = np.where(np.isnan(d["z"]), np.nan, d["z"])
    with np.errstate(invalid="ignore", divide="ignore"):
        d["cm"] = np.nanmin(zz, 1) / np.nanmax(zz, 1)
    d["X"] = np.column_stack([d["pv"], d["cm"]])
    d["ok"] = d["motion"] & ~d["lossy"].any(1) & np.isfinite(d["X"]).all(1)
    return d


def labels_train(d):
    """Training labels on moving ticks: walking steps / room blind tests by place, Entrance before each press."""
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
        lab = labels_train(d); sel = d["ok"] & np.isin(lab, list(classes))
        X.append(d["X"][sel]); y += list(lab[sel])
    return S.LDA().fit(np.vstack(X), y), Counter(y)


def epoch(day, hms):
    h, m, s = map(int, hms.split(":"))
    return (datetime.combine(day, datetime.min.time()) + timedelta(days=1 if h < 12 else 0, hours=h, minutes=m, seconds=s)).timestamp()


def truth_of(d, side_path):
    corr = corrections.load(side_path); rep = corrections.replaced(corr); relab = {r["segment"]: r["corrected"] for r in corr.get("relabel", [])}
    t = d["t"]; day = datetime.fromisoformat(d["meta"]["started"]).date()
    truth = np.full(len(t), None, dtype=object); kind = np.full(len(t), "", dtype=object); sid = np.zeros(len(t), int)
    segs = sorted([g for g in d["meta"]["segments"] if not g.get("deleted")], key=lambda g: g["t_start"])
    press = {int(k): v for k, v in d["meta"]["press"].items()}
    for k, g in enumerate(segs):
        act = relab.get(g["id"], g.get("activity")); sel = (t >= g["t_start"]) & (t <= g["t_stop"])
        if g["kind"] in ("baseline", "test"):
            truth[sel] = "Away"; kind[sel] = "nobody home"
        elif g["id"] in rep:
            kind[sel] = "replaced"
        elif act in ("standing", "sitting", "lying"):
            truth[sel] = g["place"] if g["place"] in ROOMS else "Entrance"
            kind[sel] = "still in a room" if g["place"] in ROOMS else "still in the entrance"
        elif act == "walking":
            truth[sel] = g["place"]; kind[sel] = "walking"
        sid[sel] = g["id"]
        p = press.get(g["id"])
        if p:
            pe = (t >= p - 8) & (t <= p - 1); truth[pe] = "Entrance"; kind[pe] = "at the Mac"
        if k + 1 < len(segs) and press.get(segs[k + 1]["id"]):
            b = (t >= g["t_stop"] + 30) & (t < press[segs[k + 1]["id"]] - 8)
            truth[b] = "Entrance"; kind[b] = "between steps"
    for a, b in UNKNOWN:
        u = (t >= epoch(day, a)) & (t <= epoch(day, b)); truth[u] = None; kind[u] = ""
    return truth, kind, sid, segs, rep, relab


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
    cls = list(model.classes); prior = np.array([1.0 / len(cls)] * len(cls))
    P = np.zeros((len(d["t"]), len(cls)))
    ok = d["ok"]
    if ok.any():
        P[ok] = model.proba(d["X"][ok])[0]
    a = np.full(n, 1.0 / n); out = []
    for i in range(len(d["t"])):
        a = a @ (Tm if d["motion"][i] else Ts)
        if ok[i]:
            L = np.ones(n)
            lik = P[i] / prior
            for c, v in zip(cls, lik):
                L[idx[c]] = v
            L[idx["Away"]] = EPS_AWAY * lik.max()
            a = a * L
        a /= a.sum(); out.append(STATES[int(a.argmax())])
    return np.array(out, dtype=object)


def baseline_trackers(d, model4):
    """T0 / T1 / T2 on the gap-free trace: 2 s majority (share >= 0.6) of the 4-class room model while moving."""
    cls = list(model4.classes); pred = np.full(len(d["t"]), None, dtype=object)
    ok = d["ok"]
    if ok.any():
        pred[ok] = np.array(cls, dtype=object)[model4.proba(d["X"][ok])[0].argmax(1)]
    t = d["t"]; named = np.full(len(t), None, dtype=object); j = 0; win = []
    for i in range(len(t)):
        if pred[i] is not None:
            win.append((t[i], pred[i]))
        win = [w for w in win if t[i] - w[0] <= 2.0]
        if d["motion"][i] and win:
            c, nn = Counter(p for _, p in win).most_common(1)[0]
            if nn / len(win) >= 0.6:
                named[i] = c
    outs = {}
    for v in ("T0", "T1", "T2"):
        held, ep, out = None, [], []
        for i in range(len(t)):
            if d["motion"][i]:
                ep.append((t[i], named[i], pred[i]))
                out.append(named[i] if v == "T0" else (named[i] or held)); continue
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


def score(name, out, truth, kind, sid, segs, rep, relab):
    st = [g for g in segs if g["kind"] == "teach" and g["id"] not in rep and relab.get(g["id"], g.get("activity")) in ("standing", "sitting", "lying") and g["place"] in ROOMS]
    shares = [(g["id"], g["place"], bool(g.get("mark")), float(np.mean(out[sid == g["id"]] == g["place"]))) for g in st if (sid == g["id"]).any()]
    claim = lambda k: float(np.mean([o in ROOMS for o in out[kind == k]])) if (kind == k).any() else float("nan")
    walk = kind == "walking"; scored = np.array([x is not None for x in truth])
    acc = float(np.mean(out[scored] == truth[scored]))
    halves = sum(s[-1] >= 0.5 for s in shares)
    r = {"still_mean": np.mean([s[-1] for s in shares]), "still_half": halves, "n_still": len(shares),
         "p1": sum(s[-1] >= 0.5 for s in shares if not s[2]), "n_p1": sum(1 for s in shares if not s[2]),
         "p2": sum(s[-1] >= 0.5 for s in shares if s[2]), "n_p2": sum(1 for s in shares if s[2]),
         "between": claim("between steps"), "nobody": claim("nobody home"), "entrance": claim("still in the entrance"),
         "atmac": claim("at the Mac"), "walk": float(np.mean(out[walk] == truth[walk])) if walk.any() else float("nan"), "acc": acc}
    print(f"  {name:28s} still steps right (>= half) {r['still_half']:2d}/{r['n_still']} (postures {r['p1']}/{r['n_p1']}, marks {r['p2']}/{r['n_p2']}), "
          f"mean {100 * r['still_mean']:3.0f} %; room claimed: between steps {100 * r['between']:3.0f} %, at the Mac {100 * r['atmac']:3.0f} %, "
          f"nobody home {100 * r['nobody']:3.0f} %, entrance marks {100 * r['entrance']:3.0f} %; walking {100 * r['walk']:3.0f} %; per tick (6 states) {100 * acc:3.0f} %")
    return r, shares


def main():
    tdir = Path(sys.argv[1])
    tonight = load(tdir / "fulltrace_2026-12-21_223210.npz")
    others = [load(tdir / f"fulltrace_{s}.npz") for s in ("2026-12-20_020702", "2026-12-20_222340")]
    for d in [tonight] + others:
        print(f"{d['meta']['session']}: {len(d['t'])} ticks {datetime.fromtimestamp(d['t'][0]):%H:%M:%S}-{datetime.fromtimestamp(d['t'][-1]):%H:%M:%S}, "
              f"largest gap {np.diff(d['t']).max():.1f} s, moving {100 * d['motion'].mean():.0f} %, {len(d['meta']['press'])} presses")
    m5, n5 = fit(others, ROOMS + ("Hallway", "Entrance")); m4, n4 = fit(others, ROOMS + ("Hallway",))
    print(f"room model trained on the 2026-12-20 nights: {dict(n5)} moving ticks")
    # cross-night check of the 5-class model on tonight's labelled moving ticks, and the reverse
    for name, tr, te in (("other nights -> tonight", others, [tonight]), ("tonight -> other nights", [tonight], others)):
        m, _ = fit(tr, ROOMS + ("Hallway", "Entrance"))
        X, y = [], []
        for d in te:
            lab = labels_train(d); sel = d["ok"] & np.isin(lab, list(m.classes)); X.append(d["X"][sel]); y += list(lab[sel])
        pr = np.array(m.classes)[m.proba(np.vstack(X))[0].argmax(1)]; y = np.array(y)
        rec = {c: f"{100 * np.mean(pr[y == c] == c):.0f}%" for c in m.classes if (y == c).any()}
        print(f"  5-class room model, {name}: {100 * np.mean(pr == y):.0f} % of moving ticks; recall {rec}")
    side_path = ROOT / "phase1/data/2026-12-21_223210_session.json"
    truth, kind, sid, segs, rep, relab = truth_of(tonight, side_path)
    print(f"\nscored ticks tonight: {sum(x is not None for x in truth)} of {len(truth)} ({dict(Counter(k for k in kind if k))})")
    res = {}
    for v, out in baseline_trackers(tonight, m4).items():
        res[v] = (score(f"{v} (4-class room model)", out, truth, kind, sid, segs, rep, relab), out)
    for layout in (True, False):
        out = hmm(tonight, m5, layout)
        name = "HMM, floor plan" if layout else "HMM, no layout (control)"
        res[name] = (score(name, out, truth, kind, sid, segs, rep, relab), out)
    r = res["HMM, floor plan"][0][0]
    ok = r["still_half"] >= 0.8 * r["n_still"] and r["between"] <= 0.10 and r["nobody"] <= 0.10
    print(f"\npre-registered pass (>= 80 % still steps, <= 10 % between steps, <= 10 % nobody home): {'PASS' if ok else 'FAIL'}")
    print(f"primary (amendment 2, D): per-tick accuracy with the floor plan {100 * r['acc']:.0f} % vs without {100 * res['HMM, no layout (control)'][0][0]['acc']:.0f} %")
    print("HMM per still step: " + "; ".join(f"#{i} {p[-1]}{'(m)' if mk else ''} {100 * s:.0f}%" for i, p, mk, s in res["HMM, floor plan"][0][1]))
    # timeline
    t0 = tonight["t"][0]
    fig = svgplot.Fig(w=1150, h=380, title="Where is the person? Truth against three trackers over the whole night (10 s blocks)",
                      xlabel="hours after the session start (22:33)", ylabel="", xlim=(0, (tonight["t"][-1] - t0) / 3600 + 0.02), ylim=(0, 5))
    rows = [("truth", truth), ("T0: page today", res["T0"][1]), ("T2: hold last room", res["T2"][1]), ("HMM: floor plan", res["HMM, floor plan"][1])]
    for r_, (name, arr) in enumerate(rows):
        y0 = 4 - r_
        fig.text(0.005, y0 + 0.78, name, size=11)
        for b in np.arange(tonight["t"][0], tonight["t"][-1], 10.0):
            sel = (tonight["t"] >= b) & (tonight["t"] < b + 10)
            vals = [x for x in arr[sel] if x is not None]
            if vals:
                lab = Counter(vals).most_common(1)[0][0]; lab = {"Away": "none"}.get(lab, lab)
                fig.band((b - t0) / 3600, (b + 10 - t0) / 3600, y0, y0 + 0.62, svgplot.PALETTE.get(lab, "#999"),
                         label={"none": "away (nobody home)"}.get(lab, lab))
    p = IMG / "2026-12-21_floorplan_tracker.svg"; fig.save(p)
    import subprocess
    subprocess.run(["qlmanage", "-t", "-s", "1500", "-o", str(IMG), str(p)], capture_output=True, timeout=60)
    if (IMG / (p.name + ".png")).exists():
        (IMG / (p.name + ".png")).rename(p.with_suffix(".png"))
    print(f"figure: {p.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
