"""Part 2 of the 2026-12-21 session (distance on 11 floor marks, Home, Down Stairs, alone), read-only.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-21_part2.py phase1/data/2026-12-21_223210_session.json

Rebuilds the session with the page's own code (5 s means of the page's 63 features per 0.5 s window, against the
22:34 baseline) and applies the corrections file (segments 46 and 47, plan steps 54 and 55, were walking in a
small circle, labelled standing by mistake).

Marks: A1-A3 (Room A, distance to TX3 yellow), B1-B3 (Room B, TX2 white), C1-C3 (Room C, TX1 orange) at 0.5,
1.75 and 3.7 m; E1, E2 (Entrance, RX pink) at 0.5 and 1.75 m. Targets: nearest board (TX1 / TX2 / TX3 / RX, which
is also the room), bin (very close < 1 m, close 1-2.5 m, far > 2.5 m, Q12) and both (the mark itself).

Still: 22 steps standing on the marks (two rounds, by occurrence in time order). Moving: 9 steps walking in a
small circle on the room marks (one round). Honest checks only: leave one step out; round 1 -> 2 and 2 -> 1
(still); leave one ROOM out (the bin must carry over to a room and board the model never saw).

Feature views: all three links (page 63 / door-independent 33 / static 30) and the nearest board's OWN link
(its 21 features; for the Entrance marks the mean of the three links, since every link ends at pink): own-all
21, own door-independent 11 (motion, 8 band spreads, slow variation, motion against the still level), own static
10 (8 shape bands, shape RMS, RSSI). Static features move when a door is left in another position (Part 1),
so they are door-confounded everywhere except on the Entrance marks.
"""
import importlib.util
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("da", ROOT / "phase1/analysis/2026-12-21_distance_activity.py")
da = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(da)
sys.path.insert(0, str(Path(__file__).parent))
import corrections  # noqa: E402

S, M, PER = da.S, da.M, da.PER
SETS = {"page (63)": list(range(63)), "door-independent (33)": da.SETS["micro-motion (33)"],
        "slow variation (3)": da.SETS["slow variation (3)"], "static (30)": da.SETS["static (30)"]}
OWN = {"own link, all (21)": list(range(21)), "own link, door-independent (11)": list(range(9)) + [19, 20],
       "own link, static (10)": list(range(9, 19))}
LINK_OF = {"TX1": 0, "TX2": 1, "TX3": 2}
BINS = ("very close", "close", "far")


def own_view(X, board):
    k = LINK_OF.get(board)
    if k is None:                                   # RX: every link ends at pink
        return (X[:, 0:PER] + X[:, PER:2 * PER] + X[:, 2 * PER:3 * PER]) / 3
    return X[:, k * PER:(k + 1) * PER]


def run(steps, label, view, cols, kind, folds):
    pairs, per = [], []
    for tr, te in folds:
        T = [s for s in steps if s["id"] in tr]; E = [s for s in steps if s["id"] in te]
        if not E or len({s[label] for s in T}) < 2:
            continue
        Xtr = np.vstack([s[view][:, cols] for s in T]); ytr = sum([[s[label]] * len(s[view]) for s in T], [])
        for s in E:
            pred = da.fit_predict(kind, Xtr, ytr, s[view][:, cols])
            pairs += [(s[label], q) for q in pred]
            maj, n = Counter(pred).most_common(1)[0]
            per.append((s["id"], s[label], maj, n / len(pred), s["mark"]))
    return pairs, per


def folds_for(steps, how):
    ids = [s["id"] for s in steps]
    if how == "leave one step out":
        return [([i for i in ids if i != j], [j]) for j in ids]
    if how.startswith("round"):
        a, b = (1, 2) if how == "round 1 -> 2" else (2, 1)
        return [([s["id"] for s in steps if s["round"] == a], [s["id"] for s in steps if s["round"] == b])]
    rooms = sorted({s["room"] for s in steps})
    return [([s["id"] for s in steps if s["room"] != r], [s["id"] for s in steps if s["room"] == r]) for r in rooms]


def study(title, steps, label, hows, views, best_out=None):
    labs = Counter(s[label] for s in steps)
    print(f"\n{title}: {len(steps)} steps, labels {dict(labs)}; always answering the most common: "
          f"{max(labs.values())}/{len(steps)} steps")
    best = None
    for how in hows:
        for vname, (view, sets) in views.items():
            for sname, cols in sets.items():
                for kind in ("LDA", "NC"):
                    pairs, per = run(steps, label, view, cols, kind, folds_for(steps, how))
                    if not pairs:
                        continue
                    m = M.from_pairs(pairs); right = sum(1 for _, t, p, _, _ in per if t == p)
                    print(f"  {how:18s} {sname:32s} {kind:3s}: windows {100 * m['accuracy']:5.1f} % (macro-F1 {m['macro_f1']:.2f}), steps {right}/{len(per)}")
                    if best is None or (right, m["accuracy"]) > (best[0], best[1]["accuracy"]):
                        best = (right, m, how, sname, kind, per)
    if best:
        right, m, how, sname, kind, per = best
        print(f"  best: {how}, {sname}, {kind}: steps {right}/{len(per)}; per step: "
              + "; ".join(f"#{i} {mk} {t}->{p} ({100 * sh:.0f}%)" for i, t, p, sh, mk in per))
        if best_out is not None:
            best_out[title] = best
    return best


def motion_table(steps, title):
    print(f"\n{title}")
    print("  step  mark  round  dist  page motion  own link: motion-vs-still  log motion  slow    | other links' motion-vs-still")
    vals = []
    for s in sorted(steps, key=lambda s: (s["mark"], s["id"])):
        X = s["X"]; k = LINK_OF.get(s["board"])
        mv = [float(np.median(X[:, j * PER + 20])) for j in range(3)]
        own = own_view(X, s["board"])
        o20, o0, o19 = (float(np.median(own[:, c])) for c in (20, 0, 19))
        others = [f"{mv[j]:+.2f}" for j in range(3) if j != k]
        print(f"  #{s['id']:2d}  {s['mark']:4s}  {s['round']}      {s['dist']:4.2f}  {'-' if s['moving'] is None else f'{100 * s['moving']:3.0f} %':>6s}"
              f"       {o20:+.2f}             {o0:+.2f}      {o19:+.2f}  | {' '.join(others)}")
        vals.append((s["dist"], o20, o0, o19, s["moving"] if s["moving"] is not None else np.nan, s["room"]))
    v = np.array([x[:5] for x in vals], float)
    rk = lambda x: np.argsort(np.argsort(x)).astype(float)
    for c, name in ((1, "own motion-vs-still"), (2, "own log motion"), (3, "own slow variation"), (4, "page motion share")):
        ok = ~np.isnan(v[:, c])
        rho = float(np.corrcoef(rk(v[ok, 0]), rk(v[ok, c]))[0, 1])
        print(f"  rank correlation with distance, {name}: {rho:+.2f} "
              f"({'larger when nearer' if rho < -0.4 else 'larger when farther' if rho > 0.4 else 'no clear trend'})")
    for room in sorted({x[5] for x in vals}):
        sub = np.array([x[:2] for x in vals if x[5] == room], float)
        if len(sub) >= 3 and len(set(sub[:, 0])) > 1:
            rho = float(np.corrcoef(rk(sub[:, 0]), rk(sub[:, 1]))[0, 1])
            print(f"    {room}: own motion-vs-still by distance " + ", ".join(f"{d:.2f} m {m:+.2f}" for d, m in sorted(map(tuple, sub))) + f" (rho {rho:+.2f})")


def main():
    side_path = Path(sys.argv[1])
    sess, side = da.rebuild(side_path)
    corr = corrections.load(side_path)
    done = corrections.apply(sess.segments, corr)
    print(f"corrections applied: {done or 'none'}")
    stored = {g["id"]: g for g in side["segments"]}
    marks = (side.get("site_info") or {}).get("marks") or {}
    order = sorted([g for g in sess.segments if not g["deleted"] and g["kind"] == "teach" and g.get("mark")], key=lambda g: g["t_start"])
    seen, steps = Counter(), []
    for g in order:
        st = stored.get(g["id"], {})
        dist = st.get("mark_dist") or (marks.get(g["mark"]) or {}).get("dist_m") or {}
        near, prox = S.mark_proximity(dist) if dist else (None, None)
        X, ts = da.rows(sess, g)
        if not len(X) or not near:
            continue
        seen[(g["mark"], g["activity"])] += 1
        s = {"id": g["id"], "mark": g["mark"], "room": g.get("place"), "activity": g["activity"], "round": seen[(g["mark"], g["activity"])],
             "board": near, "bin": prox, "both": f"{near} {prox}", "dist": float(min(dist.values())), "X": X,
             "moving": st.get("moving_share"), "wall": st.get("start_wall")}
        s["own"] = own_view(X, near)
        steps.append(s)
    still = [s for s in steps if s["activity"] == "standing"]
    moving = [s for s in steps if s["activity"] == "walking"]
    print(f"still steps: {len(still)} (round 1: {sum(s['round'] == 1 for s in still)}, round 2: {sum(s['round'] == 2 for s in still)}); "
          f"moving steps: {len(moving)}")
    all_views = {"three links": ("X", SETS), "own link": ("own", OWN)}
    best = {}

    print("\n=== STILL: standing on the marks ===")
    study("S1. Still, nearest board (TX1 / TX2 / TX3 / RX)", still, "board", ("leave one step out", "round 1 -> 2", "round 2 -> 1"), {"three links": ("X", SETS)}, best)
    study("S2. Still, bin (very close / close / far)", still, "bin", ("leave one step out", "round 1 -> 2", "round 2 -> 1", "leave one room out"), all_views, best)
    study("S3. Still, board and bin (the mark)", still, "both", ("leave one step out", "round 1 -> 2", "round 2 -> 1"), {"three links": ("X", SETS)}, best)
    ent = [s for s in still if s["board"] == "RX"]
    print("\nS4. Entrance marks (no door involved): static change against the baseline per step, per link (shape RMS dB | RSSI dB)")
    for s in sorted(ent, key=lambda s: (s["mark"], s["id"])):
        v = [(float(np.median(s["X"][:, k * PER + 17])), float(np.median(s["X"][:, k * PER + 18]))) for k in range(3)]
        print(f"  #{s['id']} {s['mark']} ({s['dist']} m from pink, round {s['round']}): " + "   ".join(f"TX{k + 1} {a:.2f} | {b:+.1f}" for k, (a, b) in enumerate(v)))
    if len({s["bin"] for s in ent}) == 2:
        study("S4b. Entrance only, E1 vs E2 (static allowed here)", ent, "bin", ("leave one step out", "round 1 -> 2", "round 2 -> 1"), {"three links": ("X", SETS)}, best)
    motion_table(still, "S5. Still: motion level against the measured distance to the nearest board")

    print("\n=== MOVING: small circles on the room marks (one round) ===")
    study("M1. Moving, nearest board", moving, "board", ("leave one step out",), {"three links": ("X", SETS)}, best)
    study("M2. Moving, bin (very close / close / far)", moving, "bin", ("leave one step out", "leave one room out"), all_views, best)
    study("M3. Moving, board and bin", moving, "both", ("leave one step out",), {"three links": ("X", SETS)}, best)
    motion_table(moving, "M4. Moving: motion level against the measured distance to the nearest board")

    print("\n=== WHITE (TX2, Room B) against its baseline on the B marks, next to the other rooms' own boards ===")
    for s in sorted(steps, key=lambda s: s["id"]):
        k = LINK_OF.get(s["board"])
        if k is None:
            continue
        print(f"  #{s['id']} {s['mark']} {s['activity']:8s}: own board TX{k + 1} shape {float(np.median(s['X'][:, k * PER + 17])):.2f} dB, "
              f"RSSI {float(np.median(s['X'][:, k * PER + 18])):+.1f} dB; white shape {float(np.median(s['X'][:, PER + 17])):.2f}, RSSI {float(np.median(s['X'][:, PER + 18])):+.1f}")

    print("\n=== SIDE BY SIDE (best honest result per question, steps right) ===")
    for k, (right, m, how, sname, kind, per) in best.items():
        print(f"  {k[:52]:52s} {right}/{len(per)} steps, {100 * m['accuracy']:.0f} % of windows ({how}, {sname}, {kind})")


if __name__ == "__main__":
    main()
