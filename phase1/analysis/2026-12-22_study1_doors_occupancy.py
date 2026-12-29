"""Study 1 (pre-registered in docs/results/2026-12-21_studies_preregistration.md): door changes as a sensor, and an
occupancy tracker that keeps a still person in the room they walked into. Read-only.

    caffeinate -i ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_study1_doors_occupancy.py phase1/data/2026-12-21_223210_session.json

1a. For every visit (the person leaves the Mac, goes to the step's place, comes back), each link's static profile
    (per-packet normalised amplitude in dB, median) in the 20 s before the Start press against the 20 s back at the
    Mac (step end + 40 s, until the next press): RMS dB change. Visits to Room A / B / C use that room's door twice;
    Hallway, Entrance marks and nobody-home steps use no room door (controls).
1b. Replay of the whole night with the page's own code and the OLD room model (2026-12-20 02:07 walks), per 0.2 s
    tick; tracker variants T0 (room only while moving), T1 (keep the last motion episode's room), T2 (keep the room
    named in the last 5 s of named motion). Ticks while a link is lossy name no room (D-036).
Figures go to docs/results/img (SVG, plus PNG where macOS can render it).
"""
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import types
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "phase1" / "session")); sys.path.insert(0, str(Path(__file__).parent))
import session as S  # noqa: E402
import corrections  # noqa: E402
import rawwin  # noqa: E402
import svgplot  # noqa: E402

OLD_MODEL = ROOT / "phase1/data/2026-12-20_020702_session.model.json"
IMG = ROOT / "docs/results/img"
ROOMS = ("Room A", "Room B", "Room C")
DOOR_LINK = {"Room A": 3, "Room B": 2, "Room C": 1}          # the board at each room's door (TX3 yellow, TX2 white, TX1 orange)
LINK_NAME = {1: "TX1 orange (Room C)", 2: "TX2 white (Room B)", 3: "TX3 yellow (Room A)"}
UNKNOWN = [("23:27:55", "23:31:50", "the user checked Room B's door and white"),
           ("00:51:00", "01:04:30", "Wi-Fi on, screenshot, taping and measuring the 11 floor marks")]
rng = np.random.default_rng(20261222)


def epoch(day, hms):
    h, m, s = map(int, hms.split(":"))
    return (datetime.combine(day, datetime.min.time()) + timedelta(days=1 if h < 12 else 0, hours=h, minutes=m, seconds=s)).timestamp()


def auc(pos, neg):
    pos, neg = np.asarray(pos, float), np.asarray(neg, float)
    if not len(pos) or not len(neg):
        return float("nan")
    return float(((pos[:, None] > neg[None]) + 0.5 * (pos[:, None] == neg[None])).mean())


def perm_p(scores, labels, n=10000):
    scores, labels = np.asarray(scores, float), np.asarray(labels, bool)
    obs = auc(scores[labels], scores[~labels]); hit = 0
    for _ in range(n):
        lab = rng.permutation(labels)
        hit += auc(scores[lab], scores[~lab]) >= obs
    return obs, (hit + 1) / (n + 1)


def to_png(svg):
    try:
        subprocess.run(["qlmanage", "-t", "-s", "1400", "-o", str(svg.parent), str(svg)], capture_output=True, timeout=60)
        out = svg.with_name(svg.name + ".png")
        if out.exists():
            out.rename(svg.with_suffix(".png")); return svg.with_suffix(".png")
    except Exception:
        pass
    return None


class Probe(S.Session):
    def tick(self):
        super().tick()
        self.trace.append((self.data_time, bool(self.live.get("motion")), self.live.get("place") if self.motion else None,
                           self.motion_place if self.motion else None, bool(self.lossy)))


def main():
    side_path = Path(sys.argv[1]); IMG.mkdir(parents=True, exist_ok=True)
    side = json.loads(side_path.read_text()); day = datetime.fromisoformat(side["started"]).date()
    corr = corrections.load(side_path); rep = corrections.replaced(corr)
    relab = {r["segment"]: r["corrected"] for r in corr.get("relabel", []) if r["field"] == "activity"}
    unknown = [(epoch(day, a), epoch(day, b), why) for a, b, why in UNKNOWN]
    log = (ROOT / "phase1/logs" / side["run_log"]).read_text(errors="replace")
    press = {}
    for m in re.finditer(r"^(\d\d:\d\d:\d\d)\s+page: /start -> #(\d+) .*?starts in", log, re.M):
        press[int(m[2])] = epoch(day, m[1])
    segs = sorted([g for g in side["segments"] if g.get("duration") and not g["deleted"]], key=lambda g: g["t_start"])
    for g in segs:
        g["activity"] = relab.get(g["id"], g.get("activity"))
        g["press"] = press.get(g["id"], g["t_start"] - (g.get("delay") or 20))
        g["where"] = g.get("place") if g["kind"] == "teach" else "nobody home"
    in_unknown = lambda a, b: any(a < u1 and b > u0 for u0, u1, _ in unknown)

    # ---------- 1a: door changes across each visit, the person at the Mac before and after ----------
    vis, wins = [], []
    for k, g in enumerate(segs):
        nxt = segs[k + 1]["press"] if k + 1 < len(segs) else g["t_stop"] + 120
        b0, b1, a0, a1 = g["press"] - 20, g["press"] - 1, g["t_stop"] + 40, min(g["t_stop"] + 60, nxt - 1)
        if a1 - a0 < 10 or in_unknown(b0, a1):
            continue
        door = g["where"] if g["where"] in ROOMS else None
        vis.append({"id": g["id"], "where": g["where"], "door": door, "wall": g.get("start_wall")})
        wins += [((g["id"], "before"), b0, b1), ((g["id"], "after"), a0, a1)]
    data = rawwin.load(side_path.parent / side["raw_file"], wins)
    for v in vis:
        v["delta"] = {}
        for tx in (1, 2, 3):
            try:
                pb = np.median(rawwin.norm_db(data[(v["id"], "before")][tx][2]), 0)
                pa = np.median(rawwin.norm_db(data[(v["id"], "after")][tx][2]), 0)
                v["delta"][tx] = float(np.sqrt(np.mean((pa - pb) ** 2)))
            except KeyError:
                pass
    vis = [v for v in vis if len(v["delta"]) == 3]
    print(f"1a. {len(vis)} visits with both Mac windows ({sum(v['door'] is not None for v in vis)} through a room door, "
          f"{sum(v['door'] is None for v in vis)} controls: hallway, entrance, nobody home)")
    print("  visit  time      place        change at the Mac, dB: TX1 orange (C)  TX2 white (B)  TX3 yellow (A)   largest")
    for v in vis:
        big = max(v["delta"], key=v["delta"].get)
        print(f"  #{v['id']:2d}  {v['wall']}  {v['where']:11s}           {v['delta'][1]:5.2f}           {v['delta'][2]:5.2f}          {v['delta'][3]:5.2f}      TX{big}")
    s1a = {}
    for room, tx in DOOR_LINK.items():
        sc = [v["delta"][tx] for v in vis]; lab = [v["door"] == room for v in vis]
        a, p = perm_p(sc, lab)
        own = [s for s, l in zip(sc, lab) if l]; oth = [s for s, l in zip(sc, lab) if not l]
        s1a[room] = (a, p, np.median(own), np.median(oth), len(own), len(oth))
        print(f"  {LINK_NAME[tx]}: change after visits through its door, median {np.median(own):.2f} dB ({len(own)}), "
              f"after other visits {np.median(oth):.2f} dB ({len(oth)}); AUC {a:.2f}, permutation p {p:.4f}")
    rv = [v for v in vis if v["door"]]
    right = sum(1 for v in rv if max(v["delta"], key=v["delta"].get) == DOOR_LINK[v["door"]])
    from math import comb
    pb = sum(comb(len(rv), k) * (1 / 3) ** k * (2 / 3) ** (len(rv) - k) for k in range(right, len(rv) + 1))
    print(f"  attribution (the board with the largest change = the door used): {right}/{len(rv)} room visits (chance 1/3, binomial p {pb:.4f})")
    ctrl = [max(v["delta"].values()) for v in vis if not v["door"]]
    print(f"  controls' largest change: median {np.median(ctrl):.2f} dB, max {max(ctrl):.2f} dB")
    passed = sum(1 for a, p, *_ in s1a.values() if a >= 0.8 and p < 0.01)
    print(f"  pre-registered pass (AUC >= 0.8, p < 0.01 on 2 of 3 boards): {'PASS' if passed >= 2 else 'FAIL'} ({passed} of 3)")
    fig = svgplot.Fig(title="Study 1a: change at each board across a visit (person at the Mac before and after)",
                      xlabel="visit, in time order", ylabel="static change, RMS dB", ylim=(0, max(max(v['delta'].values()) for v in vis) * 1.1))
    for tx, col in ((1, svgplot.PALETTE["TX1"]), (2, svgplot.PALETTE["TX2"]), (3, svgplot.PALETTE["TX3"])):
        fig.points(range(len(vis)), [v["delta"][tx] for v in vis], color=col, r=4, label=LINK_NAME[tx])
    top = fig.ylim[1]
    for i, v in enumerate(vis):
        fig.band(i - 0.45, i + 0.45, -0.0, top * 0.03, svgplot.PALETTE.get(v["door"] or "none"),
                 label=("visit through " + v["door"]) if v["door"] else "no room door (control)")
    p1 = IMG / "2026-12-21_s1a_door_changes.svg"; fig.save(p1); to_png(p1)

    # ---------- 1b: occupancy tracker on the whole night ----------
    tmp = Path(tempfile.mkdtemp()); mf = tmp / "old_model.json"; mf.write_text(OLD_MODEL.read_text())
    sess = Probe(types.SimpleNamespace(response="balanced", detector="acf", model_file=mf, no_model=False, doors="closed",
                                       mute=True, replay=None, site=None, person=None), lambda m: None, None)
    sess.trace = []
    side_r, raw_path = S.open_review(side_path)[1:3]
    sess.review = {"file": side_path.name, "edits_path": tmp / "e.json", "progress": 0.0, "done": False}
    sess.rebuild(side_r, raw_path, {})
    tr = sess.trace
    print(f"\n1b. replay: {len(tr)} ticks with the OLD room model ({json.loads(OLD_MODEL.read_text())['info'].get('trained_at')})")
    T = np.array([x[0] for x in tr])

    def track(variant):
        out, held, ep = [], None, []
        for t, motion, place, mplace, lossy in tr:
            if lossy:
                place = mplace = None
            if motion:
                ep.append((t, mplace, place))
                out.append(mplace if variant == "T0" else (mplace or held))
                continue
            if ep:
                if variant == "T1":
                    named = [m for _, m, _ in ep if m]
                    if named: held = Counter(named).most_common(1)[0][0]
                elif variant == "T2":
                    named = [(tt, p) for tt, _, p in ep if p]
                    if named:
                        tl = named[-1][0]; held = Counter(p for tt, p in named if tt >= tl - 5.0).most_common(1)[0][0]
                ep = []
            out.append(None if variant == "T0" else held)
        return np.array(out, dtype=object)

    truth = np.full(len(T), None, dtype=object); kind = np.full(len(T), "", dtype=object); seg_of = np.zeros(len(T), int)
    for k, g in enumerate(segs):
        sel = (T >= g["t_start"]) & (T <= g["t_stop"])
        if g["kind"] in ("baseline", "test"):
            truth[sel] = "nobody"; kind[sel] = "nobody home"
        elif g["id"] in rep:
            kind[sel] = "replaced"
        elif g["activity"] in ("standing", "sitting", "lying"):
            truth[sel] = g["where"] if g["where"] in ROOMS else "not in a room"
            kind[sel] = "still in a room" if g["where"] in ROOMS else "still in the entrance"
        elif g["activity"] == "walking":
            truth[sel] = g["where"]; kind[sel] = "walking"
        seg_of[sel] = g["id"]
        if k + 1 < len(segs):
            bsel = (T >= g["t_stop"] + 30) & (T < segs[k + 1]["press"])
            truth[bsel] = "not in a room"; kind[bsel] = "between steps"
    for u0, u1, _ in unknown:
        u = (T >= u0) & (T <= u1); truth[u] = None; kind[u] = ""
    res = {}
    for variant in ("T0", "T1", "T2"):
        out = track(variant)
        st = [g for g in segs if g["kind"] == "teach" and g["id"] not in rep and g["activity"] in ("standing", "sitting", "lying") and g["where"] in ROOMS]
        shares = []
        for g in st:
            sel = seg_of == g["id"]
            shares.append((g["id"], g["where"], g["activity"], bool(g.get("mark")), float(np.mean(out[sel] == g["where"]))))
        between = kind == "between steps"; nob = kind == "nobody home"; ent = kind == "still in the entrance"; walk = kind == "walking"
        claim = lambda sel: float(np.mean([o in ROOMS for o in out[sel]])) if sel.any() else float("nan")
        wright = float(np.mean(out[walk] == truth[walk])) if walk.any() else float("nan")
        res[variant] = (shares, claim(between), claim(nob), claim(ent), wright, out)
        p1s = [s for s in shares if not s[3]]; p2s = [s for s in shares if s[3]]
        print(f"  {variant}: still steps in rooms: mean {100 * np.mean([s[-1] for s in shares]):.0f} % of the time right, "
              f"{sum(s[-1] >= 0.5 for s in shares)}/{len(shares)} steps at least half right "
              f"(Part 1 postures {sum(s[-1] >= 0.5 for s in p1s)}/{len(p1s)}, Part 2 marks {sum(s[-1] >= 0.5 for s in p2s)}/{len(p2s)}); "
              f"a room claimed between steps {100 * claim(between):.0f} %, nobody home {100 * claim(nob):.0f} %, "
              f"still in the entrance {100 * claim(ent):.0f} %; walking steps right {100 * wright:.0f} %")
    for variant in ("T1", "T2"):
        shares = res[variant][0]
        print(f"  {variant} per still step: " + "; ".join(f"#{i} {r[-1]}{'' if not mk else '(mark)'} {a[:3]} {100 * s:.0f}%" for i, r, a, mk, s in shares))
    for variant in ("T1", "T2"):
        shares, cb, cn, ce, wr, _ = res[variant]
        ok = np.mean([s[-1] >= 0.5 for s in shares]) >= 0.8 and cb <= 0.10
        print(f"  pre-registered pass for {variant} (>= 80 % of still steps right, <= 10 % room claims between steps): {'PASS' if ok else 'FAIL'}")
    # timeline figure (10 s blocks, majority)
    t0 = epoch(day, "22:30:00")
    fig = svgplot.Fig(w=1100, h=330, title="Study 1b: where the tracker puts the person (10 s blocks) against the truth",
                      xlabel="hours after 22:30", ylabel="", xlim=(0, 3.6), ylim=(0, 4))
    rows = [("truth", truth), ("T0 page today", res["T0"][5]), ("T2 last room held", res["T2"][5])]
    for r, (name, arr) in enumerate(rows):
        y0 = 3 - r
        fig.text(0.01, y0 + 0.8, name, size=11)
        for b in np.arange(T[0], T[-1], 10.0):
            sel = (T >= b) & (T < b + 10)
            vals = [x for x in arr[sel] if x is not None]
            if not vals:
                continue
            lab = Counter(vals).most_common(1)[0][0]
            lab = {"nobody": "none", "not in a room": "Entrance"}.get(lab, lab)
            fig.band((b - t0) / 3600, (b + 10 - t0) / 3600, y0, y0 + 0.7, svgplot.PALETTE.get(lab, "#999"),
                     label={"none": "nobody home", "Entrance": "not in a room"}.get(lab, lab))
    p2 = IMG / "2026-12-21_s1b_tracker_timeline.svg"; fig.save(p2); to_png(p2)
    print(f"\nfigures: {p1.relative_to(ROOT)}, {p2.relative_to(ROOT)} (+ PNG if rendered)")


if __name__ == "__main__":
    main()
