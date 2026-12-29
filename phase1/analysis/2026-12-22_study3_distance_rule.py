"""Study 3 (pre-registered, amendment 1): a physical rule for distance. Read-only.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_study3_distance_rule.py phase1/data/2026-12-21_223210_session.json

Dynamic-to-static ratio of a step on a link (dB) = 10 log10 of the median over 1 s windows of the mean over the 107
usable subcarriers of var / mean^2 of the per-packet normalised amplitude. Sensing-SNR theory (Wang et al.,
IMWUT 2022; arXiv:2412.13208): ratio_dB = C_board - 20 log10(r_T * r_R). PRIMARY: r_T alone (taped), slope fixed at
-20 dB per decade, one-point calibration per room (each mark calibrates once, the other two are predicted).
Secondary: r_T * r_R with r_R from the not-to-scale sketch; the fitted slope; the original pre-registered rule
(fitted power law, leave one room out, with and without normalising by the board's whole-room walking).
"""
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
import corrections  # noqa: E402
import rawwin  # noqa: E402
import svgplot  # noqa: E402

IMG = ROOT / "docs/results/img"
OWN = {"Room A": 3, "Room B": 2, "Room C": 1}                 # board at the room's door
WALKS = {"Room A": (6, 23), "Room B": (10, 27), "Room C": (14, 32)}   # Part 1 whole-room walks (18 replaced by 32)
# approximate plan coordinates (m), hallway frame: x east from the hallway's west wall, y north from its south wall.
# Sketch only (docs/img/new_site_floor_plan_2026-12-19.png, not to scale); pink's spot in the entrance is a guess.
PINK = (1.0, -1.5)
DOOR_Y = {"Room A": 0.8, "Room B": 0.8, "Room C": 3.9}
def mark_xy(room, r_t):
    depth = max(r_t - 0.3, 0.1)                               # board about 0.3 m from the doorway, mark straight in
    return (3.8 + depth, DOOR_Y[room]) if room == "Room A" else (-depth, DOOR_Y[room])
def r_rx(room, r_t):
    x, y = mark_xy(room, r_t); return math.hypot(x - PINK[0], y - PINK[1])
BIN = lambda d: "very close" if d < 1.0 else ("close" if d <= 2.5 else "far")


def ratio_db(t, csi):
    amp = np.abs(csi[:, rawwin.GOOD]).astype(np.float64)
    amp = amp / np.maximum(amp.mean(1, keepdims=True), 1e-9)
    vals = []
    for s in np.arange(t[0], t[-1] - 1.0, 1.0):
        w = amp[(t >= s) & (t < s + 1.0)]
        if len(w) >= 50:
            m = w.mean(0); vals.append(float(np.mean(w.var(0) / np.maximum(m ** 2, 1e-12))))
    return 10 * math.log10(np.median(vals)) if vals else float("nan")


def one_point(steps, use_rr=False):
    """steps: [(room, r_t, ratio)] one per mark of a round. Returns predictions [(room, true r_t, predicted r_t)]."""
    out = []
    by_room = defaultdict(list)
    for s in steps:
        by_room[s[0]].append(s)
    for room, ss in by_room.items():
        for c in ss:
            C = c[2] + 20 * math.log10(c[1] * (r_rx(room, c[1]) if use_rr else 1.0))
            for i in ss:
                if i is c:
                    continue
                if use_rr:                                     # solve r_t * r_R(r_t) = 10^((C - ratio)/20) on a fine grid
                    target = 10 ** ((C - i[2]) / 20); grid = np.linspace(0.2, 6.0, 2000)
                    prod = np.array([g * r_rx(room, g) for g in grid]); pred = float(grid[np.argmin(abs(np.log(prod / target)))])
                else:
                    pred = 10 ** ((C - i[2]) / 20)
                out.append((room, i[1], pred))
    return out


def summarise(name, preds):
    right = sum(BIN(p) == BIN(t) for _, t, p in preds)
    err = [abs(p - t) for _, t, p in preds]; lerr = [abs(math.log10(p / t)) for _, t, p in preds]
    print(f"  {name}: bins right {right}/{len(preds)}, median distance error {np.median(err):.2f} m, "
          f"median factor {10 ** np.median(lerr):.2f}x")
    return right, len(preds)


def main():
    side_path = Path(sys.argv[1]); side = json.loads(side_path.read_text())
    corr = corrections.load(side_path); relab = {r["segment"]: r["corrected"] for r in corr.get("relabel", [])}
    segs = {g["id"]: g for g in side["segments"] if g.get("duration") and not g["deleted"]}
    marked = [g for g in segs.values() if g["kind"] == "teach" and g.get("mark")]
    for g in marked:
        g["activity"] = relab.get(g["id"], g["activity"])
    wins = [(g["id"], g["t_start"], g["t_stop"]) for g in marked] + [(i, segs[i]["t_start"], segs[i]["t_stop"]) for w in WALKS.values() for i in w]
    data = rawwin.load(side_path.parent / side["raw_file"], wins)
    R = {sid: {tx: ratio_db(data[sid][tx][0], data[sid][tx][2]) for tx in (1, 2, 3)} for sid in data}
    walk_ref = {room: float(np.mean([R[i][OWN[room]] for i in ids])) for room, ids in WALKS.items()}
    seen, rows = defaultdict(int), []
    for g in sorted(marked, key=lambda g: g["t_start"]):
        seen[(g["mark"], g["activity"])] += 1
        d = g.get("mark_dist") or {}
        room = g.get("place"); r_t = float(min(d.values()))
        rows.append({"id": g["id"], "mark": g["mark"], "room": room, "act": g["activity"], "round": seen[(g["mark"], g["activity"])],
                     "r_t": r_t, "ratio": R[g["id"]], "own": R[g["id"]][OWN[room]] if room in OWN else float(np.mean(list(R[g["id"]].values())))})
    print("Dynamic-to-static ratio (dB) per step: own board, and all three links (TX1 orange, TX2 white, TX3 yellow)")
    for r in sorted(rows, key=lambda r: (r["act"], r["room"], r["r_t"], r["round"])):
        rr = f"{r_rx(r['room'], r['r_t']):.1f}" if r["room"] in OWN else "-"
        print(f"  #{r['id']:2d} {r['mark']:3s} {r['act']:8s} round {r['round']} r_T {r['r_t']:4.2f} m (r_R about {rr} m): own {r['own']:+6.1f}   "
              + " ".join(f"{r['ratio'][tx]:+6.1f}" for tx in (1, 2, 3)))
    print("  Part 1 whole-room walking, own board: " + ", ".join(f"{k} {v:+.1f} dB" for k, v in walk_ref.items()))

    res = {}
    for act, label in (("walking", "SMALL CIRCLES (primary)"), ("standing", "STANDING (control)")):
        rs = [r for r in rows if r["act"] == act and r["room"] in OWN]
        print(f"\n{label}: {len(rs)} steps")
        rounds = sorted({r["round"] for r in rs})
        allp, allp_rr = [], []
        for rd in rounds:
            st = [(r["room"], r["r_t"], r["own"]) for r in rs if r["round"] == rd]
            allp += one_point(st); allp_rr += one_point(st, use_rr=True)
        res[act] = summarise("one-point calibration, r_T alone, slope -20 dB/decade (PRIMARY)", allp)
        summarise("one-point calibration, r_T * r_R (sketch), slope -20 dB/decade", allp_rr)
        # fitted slope with room intercepts
        X = np.array([[1.0 if r["room"] == k else 0.0 for k in OWN] + [math.log10(r["r_t"])] for r in rs]); y = np.array([r["own"] for r in rs])
        b = np.linalg.lstsq(X, y, rcond=None)[0]
        Xp = np.array([[1.0 if r["room"] == k else 0.0 for k in OWN] + [math.log10(r["r_t"] * r_rx(r["room"], r["r_t"]))] for r in rs])
        bp = np.linalg.lstsq(Xp, y, rcond=None)[0]
        print(f"  fitted slope (room intercepts): {b[-1]:+.1f} dB per decade of r_T, {bp[-1]:+.1f} dB per decade of r_T*r_R (theory -20)")
        for room in OWN:
            sub = sorted((r["r_t"], r["own"]) for r in rs if r["room"] == room)
            if len(sub) >= 3:
                d, v = np.array(sub).T
                rho = float(np.corrcoef(np.argsort(np.argsort(d)), np.argsort(np.argsort(v)))[0, 1])
                print(f"    {room}: " + ", ".join(f"{a:.2f} m {c:+.1f} dB" for a, c in sub) + f"  (rank correlation {rho:+.2f})")
        # secondary: the original pre-registered rule, fitted power law, leave one room out, raw and normalised by walking
        for norm in (False, True):
            ok = tot = 0
            for held in OWN:
                tr = [r for r in rs if r["room"] != held]; te = [r for r in rs if r["room"] == held]
                yy = lambda r: r["own"] - (walk_ref[r["room"]] if norm else 0.0)
                A = np.array([[1.0, math.log10(r["r_t"])] for r in tr]); coef = np.linalg.lstsq(A, np.array([yy(r) for r in tr]), rcond=None)[0]
                for r in te:
                    pred = 10 ** ((yy(r) - coef[0]) / coef[1]) if coef[1] != 0 else float("nan")
                    ok += BIN(pred) == BIN(r["r_t"]); tot += 1
            print(f"  fitted power law, leave one room out, {'normalised by whole-room walking' if norm else 'raw'}: bins right {ok}/{tot}")
    right, n = res["walking"]
    print(f"\npre-registered pass for moving (>= 13 of 18 bins right): {'PASS' if right >= 13 else 'FAIL'} ({right}/{n})")
    ent = [r for r in rows if r["room"] not in OWN]
    if ent:
        print("Entrance (receiver side, standing): " + "; ".join(f"#{r['id']} {r['mark']} {r['r_t']} m: " + " ".join(f"{r['ratio'][tx]:+.1f}" for tx in (1, 2, 3)) for r in sorted(ent, key=lambda r: (r['r_t'], r['id']))))
    # figure
    own_all = [r["own"] for r in rows if r["room"] in OWN]
    fig = svgplot.Fig(title="Study 3: dynamic-to-static ratio on the room's own board against distance",
                      xlabel="distance from the mark to the room's board, r_T (m, log scale)", ylabel="ratio (dB)", logx=True, xlim=(0.35, 5.0),
                      ylim=(min(own_all) - 4, max(own_all) + 4))
    for room in OWN:
        col = svgplot.PALETTE[room]
        for act, hollow in (("walking", False), ("standing", True)):
            pts = [(r["r_t"], r["own"]) for r in rows if r["room"] == room and r["act"] == act]
            fig.points([p[0] for p in pts], [p[1] for p in pts], color=col, r=5, hollow=hollow,
                       label=f"{room}, {'small circles' if act == 'walking' else 'standing'}")
        circ = [(r["r_t"], r["own"]) for r in rows if r["room"] == room and r["act"] == "walking"]
        if circ:
            c0 = np.mean([v + 20 * math.log10(d) for d, v in circ])
            xs = np.geomspace(0.4, 4.5, 20); fig.line(xs, c0 - 20 * np.log10(xs), color=col, width=1.5, dash="5,4")
    fig.text(0.4, fig.ylim[0] + 1.0, "dashed: theory, -20 dB per decade, through each room's circles", size=10)
    p = IMG / "2026-12-21_s3_distance_rule.svg"; fig.save(p)
    import subprocess
    subprocess.run(["qlmanage", "-t", "-s", "1400", "-o", str(IMG), str(p)], capture_output=True, timeout=60)
    if (IMG / (p.name + ".png")).exists():
        (IMG / (p.name + ".png")).rename(p.with_suffix(".png"))
    print(f"figure: {p.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
