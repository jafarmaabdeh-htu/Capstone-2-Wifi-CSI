"""Tonight's session, read-only: posture, distance and the still person (D-038 branches).

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-21_distance_activity.py phase1/data/STAMP_session.json

Rebuilds the session with the page's own code. Every teach step gives 0.5 s windows of the page's 63 features
(per link: motion, 8 band spreads, 8 signal-shape bands and RMS against the baseline, RSSI against the baseline,
slow variation, motion against the still level), averaged over 5 s inside the step. Feature sets: static
(signal shape + RSSI, 30), micro-motion (33), slow variation (3), all (63). Classifiers: shrunk LDA and nearest
centroid. Honest checks only: leave one step out, and round 1 -> round 2 / round 2 -> round 1 (the first and
second step with the same labels, in time order). One answer per step = majority of its windows.

Questions:
 A. Distance for a still person: floor-mark steps standing still on the mark (two rounds), nearest board
    and very close / close / far from the distances stored with each step (D-021, Q12).
 A2. Distance while moving: the optional third round, small circles (activity walking) on the room marks, one
    round only: leave one ROOM out for very close / close / far, and a table of each link's motion level
    against the measured distance to its board (does it grow as the person gets nearer?).
 B. Room for a still person: unmarked standing / sitting / lying steps.
 C. Activity: unmarked steps, standing / sitting / lying / walking; confusion overall and per room.
 D. Still person vs empty house: still steps against the empty-house blind tests.
 E. Drift: the static features during the empty-house tests (nobody home) against time since the baseline,
    next to the same features for still people.
 F. The empty-house blind tests as the page scored them (room named, interference pause, checks).
"""
import json
import sys
import tempfile
import types
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "phase1" / "session"))
import metrics as M  # noqa: E402
import session as S  # noqa: E402

PER = 21
# tonight's 62-step plan (docs/test_day_2026-12-21.md): (number, kind, place, activity, mark)
_R1 = [("Room A", "sitting"), ("Room C", "standing"), ("Room B", "lying"), ("Room A", "walking"), ("Room B", "sitting"),
       ("Room C", "lying"), ("Room A", "standing"), ("Room B", "walking"), ("Room C", "sitting"), ("Room A", "lying"),
       ("Room B", "standing"), ("Room C", "walking"), ("Hallway", "walking")]
_R2 = [("Room B", "lying"), ("Room A", "standing"), ("Room C", "walking"), ("Room B", "sitting"), ("Room C", "standing"),
       ("Room A", "lying"), ("Room C", "sitting"), ("Room A", "walking"), ("Room B", "standing"), ("Room C", "lying"),
       ("Room A", "sitting"), ("Room B", "walking"), ("Hallway", "walking")]
_ROOM = {"A": "Room A", "B": "Room B", "C": "Room C", "E": "Entrance"}
_D1 = ["A1", "C3", "B2", "E1", "C1", "A3", "B1", "C2", "E2", "A2", "B3"]
_D2 = ["B2", "C1", "A1", "E1", "C3", "A3", "C2", "B1", "A2", "E2", "B3"]
_D3 = ["C2", "A1", "B3", "C1", "A2", "B1", "C3", "A3", "B2"]
PLAN = ([(1, "baseline", None, None, None), (2, "test", None, None, None)]
        + [(3 + i, "teach", p, a, None) for i, (p, a) in enumerate(_R1)]
        + [(16 + i, "teach", p, a, None) for i, (p, a) in enumerate(_R2)]
        + [(29, "test", None, None, None)]
        + [(32 + i, "teach", _ROOM[m[0]], "standing", m) for i, m in enumerate(_D1)]
        + [(43 + i, "teach", _ROOM[m[0]], "standing", m) for i, m in enumerate(_D2)]
        + [(54 + i, "teach", _ROOM[m[0]], "walking", m) for i, m in enumerate(_D3)])


def plan_round(number):
    if 3 <= number <= 15 or 32 <= number <= 42:
        return 1
    if 16 <= number <= 28 or 43 <= number <= 53:
        return 2
    return 3 if 54 <= number <= 62 else 0


def match_plan(segments):
    """Map recorded segments (time order) to plan numbers. A segment matching the step just matched again
    is a repeat: the later one replaces it. Returns ({segment id: plan number}, [unmatched segment ids])."""
    mapping, used, unmatched, pos = {}, {}, [], 0
    for g in segments:
        key = (g["kind"], g.get("place") if g["kind"] == "teach" else None,
               g.get("activity") if g["kind"] == "teach" else None, (g.get("mark") or None) if g["kind"] == "teach" else None)
        found = None
        for j in range(max(0, pos - 1), len(PLAN)):
            n, kind, place, act, mark = PLAN[j]
            if (kind, place, act, mark) == key:
                found = j; break
        if found is None:
            unmatched.append(g["id"]); continue
        n = PLAN[found][0]
        if n in used:                      # a repeat of a step already recorded: keep the later one
            mapping.pop(used[n], None)
        mapping[g["id"]] = n; used[n] = g["id"]; pos = found + 1
    return mapping, unmatched
SETS = {"static (30)": [k * PER + j for k in range(3) for j in range(9, 19)],
        "micro-motion (33)": [k * PER + j for k in range(3) for j in list(range(0, 9)) + [19, 20]],
        "slow variation (3)": [k * PER + 19 for k in range(3)],
        "all (63)": list(range(63))}
STILL = ("standing", "sitting", "lying")


def rebuild(path):
    side_path, side, raw_path, _, edits = S.open_review(path)
    tmp = Path(tempfile.mkdtemp())
    sess = S.Session(types.SimpleNamespace(response="balanced", detector="acf", model_file=tmp / "m.json", no_model=True,
                                           doors="closed", mute=True, replay=None, site=None, person=None), lambda m: None, None)
    sess.review = {"file": side_path.name, "edits_path": tmp / "e.json", "progress": 0.0, "done": False}
    sess.rebuild(side, raw_path, edits)
    return sess, side


def rows(sess, seg):
    """5 s means of the 63 page features (against the baseline in use), and each window's time."""
    base, txs = sess.base, sorted(sess.base)
    out, ts, recent = [], [], []
    for w in sess._windows(seg):
        if any(tx not in w["raw"] for tx in txs):
            continue
        recent.append(np.concatenate([S.features(w["raw"][tx], base[tx]) for tx in txs])); recent = recent[-S.PLACE_SMOOTH:]
        if len(recent) >= S.PLACE_SMOOTH // 2:
            out.append(np.mean(recent, 0)); ts.append(w["t"])
    return np.array(out), np.array(ts)


def fit_predict(kind, Xtr, ytr, Xte):
    if kind == "LDA":
        m = S.LDA().fit(Xtr, ytr); p, _ = m.proba(Xte); return [m.classes[i] for i in p.argmax(1)]
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-6
    cls = sorted(set(ytr)); y = np.array(ytr)
    C = np.stack([((Xtr[y == c] - mu) / sd).mean(0) for c in cls])
    return [cls[i] for i in ((((Xte - mu) / sd)[:, None, :] - C[None]) ** 2).sum(2).argmin(1)]


def run(steps, target, cols, kind, folds):
    pairs, maj = [], []
    for tr, te in folds:
        T = [s for s in steps if s["id"] in tr]; E = [s for s in steps if s["id"] in te]
        if len({s["y"][target] for s in T}) < 2 or not E:
            continue
        Xtr = np.vstack([s["X"][:, cols] for s in T]); ytr = sum([[s["y"][target]] * len(s["X"]) for s in T], [])
        for s in E:
            pred = fit_predict(kind, Xtr, ytr, s["X"][:, cols])
            pairs += [(s["y"][target], q) for q in pred]
            maj.append((s["y"][target], Counter(pred).most_common(1)[0][0], s.get("room")))
    return pairs, maj


def study(title, steps, target):
    """Every feature set and classifier, leave one step out and round 1 <-> 2; the best one in full."""
    print(f"\n{title}: {len(steps)} steps, labels {dict(Counter(s['y'][target] for s in steps))}")
    if len({s["y"][target] for s in steps}) < 2:
        print("  not enough different labels"); return
    ids = [s["id"] for s in steps]
    r1 = [s["id"] for s in steps if s["round"] == 1]; r2 = [s["id"] for s in steps if s["round"] == 2]
    folds = {"leave one step out": [([i for i in ids if i != j], [j]) for j in ids], "round 1 -> 2": [(r1, r2)], "round 2 -> 1": [(r2, r1)]}
    best = None
    chance = max(Counter(s["y"][target] for s in steps).values()) / len(steps)
    for fname, fold in folds.items():
        for sname, cols in SETS.items():
            for kind in ("LDA", "NC"):
                pairs, maj = run(steps, target, cols, kind, fold)
                if not pairs:
                    continue
                m = M.from_pairs(pairs)
                print(f"  {fname:18s} {sname:20s} {kind:3s}: windows {100 * m['accuracy']:5.1f} % (macro-F1 {m['macro_f1']:.2f}), "
                      f"steps {sum(1 for a, b, _ in maj if a == b)}/{len(maj)}")
                if fname == "leave one step out" and (best is None or m["accuracy"] > best[0]["accuracy"]):
                    best = (m, sname, kind, maj)
    print(f"  (always guessing the most common label: {100 * chance:.0f} % of steps)")
    if best:
        print(M.markdown(f"{title}: best leave-one-step-out ({best[1]}, {best[2]}), per window", best[0], "windows"))
        return best


def main():
    sess, side = rebuild(Path(sys.argv[1]))
    stored = {g["id"]: g for g in side.get("segments", [])}
    marks = (side.get("site_info") or {}).get("marks") or {}
    base_t = next((g["t_stop"] for g in side.get("segments", []) if g["kind"] == "baseline" and not g.get("deleted")), None)
    teach, rounds, steps_all = [], Counter(), []
    order = sorted([g for g in sess.segments if not g["deleted"]], key=lambda g: g["t_start"])
    plan_no, unmatched = match_plan(order)
    print(f"plan steps matched: {len(plan_no)} of {len(PLAN)}; not in the plan: {unmatched or 'none'}; "
          f"plan numbers missing: {[n for n, *_ in PLAN if n not in plan_no.values()] or 'none'}")
    # rounds from place, activity and floor mark in time order (not from step numbers): the n-th step with
    # the same labels is round n; the same labels twice in a row = a repeat, the later one counts
    keyed, prev_key = [], None
    for g in [g for g in order if g["kind"] == "teach" and g["baseline_id"] == sess.base_id]:
        k = (g.get("place"), g.get("activity"), g.get("mark") or "")
        if keyed and k == prev_key:
            keyed[-1] = g
        else:
            keyed.append(g)
        prev_key = k
    occurrence = Counter()
    round_of = {}
    for g in keyed:
        k = (g.get("place"), g.get("activity"), g.get("mark") or "")
        occurrence[k] += 1; round_of[g["id"]] = occurrence[k]
    for s in keyed:
        g = stored.get(s["id"], {})
        dist = g.get("mark_dist") or (marks.get(s.get("mark") or "") or {}).get("dist_m")
        rnd = round_of[s["id"]]
        X, ts = rows(sess, s)
        if not len(X):
            continue
        near, prox = S.mark_proximity(dist) if dist else (None, None)
        steps_all.append({"id": s["id"], "round": rnd, "plan": plan_no.get(s["id"]), "X": X, "t": ts, "room": s.get("place"),
                          "marked": bool(s.get("mark")), "activity": s.get("activity"),
                          "y": {"place": s.get("place"), "activity": s.get("activity"), "board": near, "bin": prox,
                                "both": f"{near} {prox}" if near else None}})
    marked = [s for s in steps_all if s["marked"] and s["y"]["board"] and s["activity"] == "standing"]
    moving = [s for s in steps_all if s["marked"] and s["y"]["board"] and s["activity"] == "walking"]
    plain = [s for s in steps_all if not s["marked"]]
    # A. distance for a still person
    best_still = study("A. Distance, still (nearest board)", marked, "board")
    study("A. Distance, still (very close / close / far)", marked, "bin")
    study("A. Distance, still (board and bin)", marked, "both")
    # A2. distance while moving (small circles, one round)
    best_move = None
    print(f"\nA2. Distance while moving (small circles on the marks): {len(moving)} steps")
    if moving:
        rooms = sorted({s["room"] for s in moving})
        for sname, cols in SETS.items():
            for kind in ("LDA", "NC"):
                folds = [([s["id"] for s in moving if s["room"] != r], [s["id"] for s in moving if s["room"] == r]) for r in rooms]
                pairs, maj = run(moving, "bin", cols, kind, folds)
                if pairs:
                    m = M.from_pairs(pairs)
                    print(f"  leave one room out  {sname:20s} {kind:3s}: windows {100 * m['accuracy']:5.1f} % (macro-F1 {m['macro_f1']:.2f}), "
                          f"steps {sum(1 for a, b, _ in maj if a == b)}/{len(maj)}")
                    if best_move is None or m["accuracy"] > best_move[0]["accuracy"]:
                        best_move = (m, sname, kind)
        print("  each link's motion against the still level (median, log) and the measured distance to its board:")
        print("    mark  room     nearest       " + "  ".join(f"TX{k} dist / motion / slow" for k in (1, 2, 3)))
        trend = {1: [], 2: [], 3: []}
        for s in sorted(moving, key=lambda s: s["id"]):
            g = stored.get(s["id"], {}); d = g.get("mark_dist") or {}
            cells = []
            for k in (1, 2, 3):
                mot = float(np.median(s["X"][:, (k - 1) * PER + 20])); slow = float(np.median(s["X"][:, (k - 1) * PER + 19]))
                dk = d.get(f"TX{k}")
                cells.append(f"{dk if dk is not None else '–':>4} m / {mot:+.2f} / {slow:+.2f}")
                if dk is not None:
                    trend[k].append((float(dk), mot))
            print(f"    {stored.get(s['id'], {}).get('mark', ''):5s} {s['room']:8s} {str(s['y']['both']):13s} " + "   ".join(cells))
        for k, v in trend.items():
            if len(v) >= 4:
                dd, mm = np.array(v).T
                rd, rm = np.argsort(np.argsort(dd)), np.argsort(np.argsort(mm))
                rho = float(np.corrcoef(rd, rm)[0, 1])
                print(f"  TX{k}: rank correlation of motion with distance {rho:+.2f} ({'grows as the person gets nearer' if rho < -0.5 else 'no clear trend'})")
    if best_still or best_move:
        print("\n  which carries very close / close / far?  still (leave one step out): "
              + (f"{100 * best_still[0]['accuracy']:.0f} % of windows" if best_still else "no data")
              + "; moving (leave one room out): " + (f"{100 * best_move[0]['accuracy']:.0f} % of windows" if best_move else "no data"))
    # B. room for a still person
    still = [s for s in plain if s["activity"] in STILL]
    study("B. Room for a still person (standing / sitting / lying, no mark)", still, "place")
    # C. activity
    act = [s for s in plain if s["activity"] in STILL + ("walking",)]
    best = study("C. Activity (no mark)", act, "activity")
    if best:
        for room in sorted({r for _, _, r in best[3] if r}):
            mm = [(a, b) for a, b, r in best[3] if r == room]
            print(f"  {room}: steps {sum(1 for a, b in mm if a == b)}/{len(mm)} right")
    # D. still person vs empty house
    empties = [g for g in sess.segments if g["kind"] == "test" and not g["deleted"] and stored.get(g["id"], {}).get("truth") == "Empty"]
    emp = []
    for n, g in enumerate(sorted(empties, key=lambda g: g["t_start"])):
        X, ts = rows(sess, g)
        if len(X):
            emp.append({"id": f"E{g['id']}", "round": min(n + 1, 2), "X": X, "t": ts, "room": None, "y": {"presence": "empty"}})
    pres = [{**s, "y": {"presence": "still person"}} for s in steps_all if s["activity"] in STILL] + emp
    if emp:
        study("D. Still person vs empty house", pres, "presence")
    else:
        print("\nD. no empty-house blind tests with windows")
    # E. drift: static features with nobody home, against time since the baseline
    print("\nE. Drift: RMS signal-shape change (dB) and RSSI change per link against the baseline, 1-min means")
    rms_cols = [k * PER + 17 for k in range(3)]; rssi_cols = [k * PER + 18 for k in range(3)]
    for e in emp:
        for a in range(0, len(e["X"]), 120):
            chunk = e["X"][a:a + 120]
            mins = (e["t"][a] - base_t) / 60 if base_t else float("nan")
            print(f"  empty {e['id']} at {mins:5.1f} min after the baseline: shape RMS " + " ".join(f"{v:.2f}" for v in chunk[:, rms_cols].mean(0))
                  + " | RSSI " + " ".join(f"{v:+.1f}" for v in chunk[:, rssi_cols].mean(0)))
    if steps_all:
        stl = [s for s in steps_all if s["activity"] in STILL]
        if stl:
            Xs = np.vstack([s["X"] for s in stl])
            print("  still people (all still steps): shape RMS " + " ".join(f"{v:.2f}" for v in Xs[:, rms_cols].mean(0))
                  + " | RSSI " + " ".join(f"{v:+.1f}" for v in Xs[:, rssi_cols].mean(0)))
    # F. the page's own scoring of the empty-house blind tests
    print("\nF. Empty-house blind tests as the page scored them:")
    for g in side.get("segments", []):
        if g.get("kind") == "test" and g.get("truth") == "Empty":
            u = max(g.get("updates") or round((g.get("duration") or 60) / 0.2), 1)
            print(f"  #{g['id']} {g.get('start_wall')} {g.get('duration')} s: page said {g.get('predicted') or 'nothing (right)'}; "
                  f"room named {100 * sum((g.get('pred_counts') or {}).values()) / u:.0f} % of the time; "
                  f"interference pause {100 * (g.get('paused_updates') or 0) / u:.0f} %; checks: {'; '.join(g.get('quality') or []) or 'none'}")


if __name__ == "__main__":
    main()
