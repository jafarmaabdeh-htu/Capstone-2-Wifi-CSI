"""Part 1 of the 2026-12-21 session (posture, Home, Down Stairs, alone), read-only.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-21_part1.py phase1/data/2026-12-21_223210_session.json

Rebuilds the session with the page's own code (5 s means of the page's 63 features per 0.5 s window, every
step against the 22:34 baseline; floor-mark steps of Part 2 left out). Plan steps 3-28 are segments 3-28; the redos recorded with the Mac's Wi-Fi
off replace their originals: 29 -> 9 (Room A standing), 30 -> 13 (Room B standing), 31 -> 17 (Room A
standing), 32 -> 18 (Room C walking). The originals stay out of every training set; 9, 13 and 17 (standing; recorded
again because they showed strong movement, cause not established) are scored as their own group. Empty tests: segments 2 (Wi-Fi on) and 33 (Wi-Fi off).

Feature sets (per link, x3): page = all 63; door-independent = motion, 8 band spreads, slow variation, motion
against the still level (33: nothing measured against the baseline's signal shape or RSSI); slow variation (3);
static = 8 signal-shape bands, shape RMS and RSSI against the baseline (30: these move when a door is left in
another position). Classifiers: shrunk LDA (the page's) and nearest centroid. Honest checks only: leave one
step out; one answer per step = majority of its windows.

 1. Activity: walking / standing / sitting / lying; a plain motion-share rule for walking vs still; standing vs
    sitting+lying; sitting vs lying; the original standing steps as their own group.
 2. Still person vs nobody home; room for a still person; does a room answer ride on door state (can the same
    features name the room of the PREVIOUS step, where the person no longer is?).
 3. The door effect: each link's static change against the baseline per step, with who was where.
 4. Tonight's walks: the room model per walk (leave one walk out) and each walk's slow variation per link.
"""
import importlib.util
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("da", ROOT / "phase1/analysis/2026-12-21_distance_activity.py")
da = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(da)
sys.path.insert(0, str(Path(__file__).parent))
import corrections  # noqa: E402
S, M, PER = da.S, da.M, da.PER

REPLACED = {9: 29, 13: 30, 17: 31, 18: 32}          # original segment -> its Wi-Fi-off redo
DISTRACTED = (9, 13, 17)
EMPTY_TESTS = (2, 33)
STILL = ("standing", "sitting", "lying")
SETS = {"page (63)": list(range(63)),
        "door-independent (33)": da.SETS["micro-motion (33)"],
        "slow variation (3)": da.SETS["slow variation (3)"],
        "static (30)": da.SETS["static (30)"]}
LINKS = {1: "TX1 orange (Room C door)", 2: "TX2 white (Room B door)", 3: "TX3 yellow (Room A door)"}


def loso(steps, label, cols, kind):
    pairs, per = [], []
    for s in steps:
        T = [x for x in steps if x is not s]
        if len({x[label] for x in T}) < 2:
            continue
        Xtr = np.vstack([x["X"][:, cols] for x in T]); ytr = sum([[x[label]] * len(x["X"]) for x in T], [])
        pred = da.fit_predict(kind, Xtr, ytr, s["X"][:, cols])
        pairs += [(s[label], q) for q in pred]
        maj, n = Counter(pred).most_common(1)[0]
        per.append((s["id"], s[label], maj, n / len(pred), s["room"]))
    return pairs, per


def apply(train, test, label, cols, kind):
    Xtr = np.vstack([x["X"][:, cols] for x in train]); ytr = sum([[x[label]] * len(x["X"]) for x in train], [])
    out = []
    for s in test:
        pred = da.fit_predict(kind, Xtr, ytr, s["X"][:, cols]); c = Counter(pred)
        out.append((s["id"], s.get(label), {k: round(100 * v / len(pred)) for k, v in c.most_common()}))
    return out


def step_table(per, title):
    labels = sorted({t for _, t, _, _, _ in per} | {p for _, _, p, _, _ in per})
    print(f"    {title}: true (rows) vs answer per step (columns)")
    print("      " + " " * 14 + "".join(f"{l[:10]:>11s}" for l in labels))
    for t in labels:
        row = Counter(p for _, tt, p, _, _ in per if tt == t)
        if sum(row.values()):
            print(f"      {t[:14]:14s}" + "".join(f"{row.get(p, 0):11d}" for p in labels))


def study(title, steps, label, show_best=True, sets=SETS):
    print(f"\n{title}: {len(steps)} steps, labels {dict(Counter(s[label] for s in steps))}")
    chance = max(Counter(s[label] for s in steps).values()) / len(steps)
    res = {}
    for sname, cols in sets.items():
        for kind in ("LDA", "NC"):
            pairs, per = loso(steps, label, cols, kind)
            if not pairs:
                continue
            m = M.from_pairs(pairs)
            right = sum(1 for _, t, p, _, _ in per if t == p)
            res[(sname, kind)] = (m, per)
            print(f"  {sname:22s} {kind:3s}: windows {100 * m['accuracy']:5.1f} % (macro-F1 {m['macro_f1']:.2f}), steps {right}/{len(per)}")
    print(f"  (always answering the most common label: {100 * chance:.0f} % of steps)")
    if show_best and res:
        for key in (("page (63)", "LDA"), max(res, key=lambda k: res[k][0]["accuracy"])):
            m, per = res[key]
            step_table(per, f"{key[0]} {key[1]}")
            wrong = [f"#{i} {t}->{p} ({100 * sh:.0f} %)" for i, t, p, sh, _ in per if t != p]
            print(f"    wrong steps: {'; '.join(wrong) or 'none'}")
            rooms = sorted({r for *_, r in per if r})
            print("    per room: " + ", ".join(f"{r} {sum(1 for _, t, p, _, rr in per if rr == r and t == p)}/{sum(1 for *_, rr in per if rr == r)}" for r in rooms))
    return res


def main():
    side_path = Path(sys.argv[1])
    sess, side = da.rebuild(side_path)
    corr = corrections.load(side_path)
    corrections.apply(sess.segments, corr)
    assert not corr or corrections.replaced(corr) == REPLACED, "corrections file and REPLACED disagree"
    stored = {g["id"]: g for g in side["segments"]}
    order = sorted([g for g in sess.segments if not g["deleted"] and g["kind"] in ("teach", "test")
                    and not g.get("mark")], key=lambda g: g["t_start"])        # Part 2 (floor marks) is analysed in part2.py
    steps, prev_room = [], None
    for g in order:
        X, ts = da.rows(sess, g)
        if not len(X):
            continue
        st = stored.get(g["id"], {})
        steps.append({"id": g["id"], "kind": g["kind"], "X": X, "t": ts, "t_start": g["t_start"], "wall": st.get("start_wall"),
                      "room": g.get("place") if g["kind"] == "teach" else "nobody home",
                      "activity": g.get("activity") if g["kind"] == "teach" else "empty",
                      "presence": "still person" if g.get("activity") in STILL else ("nobody home" if g["kind"] == "test" else "walking"),
                      "moving": st.get("moving_share"), "prev_room": prev_room or "none yet"})
        if g["kind"] == "teach":
            prev_room = g.get("place")
    by_id = {s["id"]: s for s in steps}
    teach = [s for s in steps if s["kind"] == "teach" and s["id"] not in REPLACED]
    still = [s for s in teach if s["activity"] in STILL]
    for s in teach + [by_id[i] for i in DISTRACTED if i in by_id]:
        s["posture2"] = "standing" if s["activity"] == "standing" else ("sitting/lying" if s["activity"] in STILL else "walking")
        s["mover"] = "walking" if s["activity"] == "walking" else "still"
    print(f"steps: {len(teach)} teach (originals {sorted(REPLACED)} replaced by their redos), {len(still)} still; "
          f"empty tests {[i for i in EMPTY_TESTS if i in by_id]}")

    # 1. ACTIVITY
    print("\n=== 1. ACTIVITY ===")
    study("1a. Activity (walking / standing / sitting / lying), leave one step out", teach, "activity")
    print("\n1b. Walking vs still from the page's own motion share (walking if motion was seen in at least half the step):")
    ok = [(s["id"], s["activity"], s["moving"]) for s in teach if s["moving"] is not None]
    right = sum(1 for _, a, m in ok if (m >= 0.5) == (a == "walking"))
    print(f"  {right}/{len(ok)} steps right; walking steps' motion {sorted(round(100 * m) for _, a, m in ok if a == 'walking')} %; "
          f"still steps' motion {sorted(round(100 * m) for _, a, m in ok if a != 'walking')} %")
    study("1c. Standing vs sitting/lying (still steps only)", still, "posture2")
    study("1d. Sitting vs lying", [s for s in still if s["activity"] in ("sitting", "lying")], "activity")
    print("\n1e. Micro-motion per still step: page motion share; median over 5 s windows of each link's 'motion against the still level' (log)")
    for s in sorted(still + [by_id[i] for i in DISTRACTED if i in by_id] + [by_id[i] for i in EMPTY_TESTS if i in by_id], key=lambda s: (s["activity"], s["id"])):
        mv = [float(np.median(s["X"][:, k * PER + 20])) for k in range(3)]
        tag = " (original, strong movement)" if s["id"] in DISTRACTED else (" (redo, Wi-Fi off)" if s["id"] in REPLACED.values() else "")
        print(f"  #{s['id']:2d} {s['wall']} {s['room']:11s} {s['activity']:8s} motion {'-' if s['moving'] is None else f'{100 * s['moving']:3.0f}'} %  "
              f"links {mv[0]:+.2f} {mv[1]:+.2f} {mv[2]:+.2f}  max {max(mv):+.2f}{tag}")
    print("\n1f. The original standing steps (9, 13, 17: recorded again, strong movement, cause not established) through models trained on every other step:")
    for sname in ("page (63)", "door-independent (33)"):
        for i, _, shares in apply(teach, [by_id[i] for i in DISTRACTED if i in by_id], "activity", SETS[sname], "LDA"):
            print(f"  {sname:22s} #{i} {by_id[i]['room']} standing -> {shares}")

    # 2. STILL PERSON
    print("\n=== 2. STILL PERSON ===")
    empties = [by_id[i] for i in EMPTY_TESTS if i in by_id]
    study("2a. Still person vs nobody home (still steps against the two empty tests)", still + empties, "presence")
    study("2b. Room for a still person (Room A / B / C)", still, "room")
    for s in still:
        s["prev"] = s["prev_room"]
    study("2c. Door-state check: the room of the PREVIOUS step, from a still step's features (the person is no longer there)", still, "prev", show_best=False)
    print("\n2d. Nobody home, through room models trained on the still steps (which room would they name?):")
    for sname in ("door-independent (33)", "static (30)", "page (63)"):
        for i, _, shares in apply(still, empties, "room", SETS[sname], "LDA"):
            print(f"  {sname:22s} empty test #{i} ({by_id[i]['wall']}, last room used before it: {by_id[i]['prev_room']}) -> {shares}")

    # 3. DOORS
    print("\n=== 3. THE DOOR EFFECT ===")
    print("Static change against the 22:34 baseline per step (median of 5 s windows): shape RMS dB | RSSI dB, per link")
    print(f"  {'step':>5s} {'time':8s} {'where':11s} {'activity':8s} {'previous':9s}  " + "   ".join(LINKS[k].split(' (')[0] for k in (1, 2, 3)))
    rows = []
    for s in steps:
        v = [(float(np.median(s["X"][:, k * PER + 17])), float(np.median(s["X"][:, k * PER + 18]))) for k in range(3)]
        rows.append((s, v))
        print(f"  #{s['id']:3d} {s['wall']} {s['room']:11s} {s['activity']:8s} {s['prev_room']:9s}  " + "   ".join(f"{a:4.2f} | {b:+5.1f}" for a, b in v)
              + ("  (replaced)" if s["id"] in REPLACED else ""))
    door_of = {1: "Room C", 2: "Room B", 3: "Room A"}
    print("\nPer link: static level on still steps with the person OUTSIDE that link's room (door effect), inside it (person + door), nobody home:")
    for k in (1, 2, 3):
        out = [v[k - 1] for s, v in rows if s["activity"] in STILL and s["room"] != door_of[k] and s["id"] not in REPLACED]
        inn = [v[k - 1] for s, v in rows if s["activity"] in STILL and s["room"] == door_of[k] and s["id"] not in REPLACED]
        emp = [(s["id"], v[k - 1]) for s, v in rows if s["id"] in EMPTY_TESTS]
        f = lambda xs: f"shape {np.mean([a for a, _ in xs]):.2f} dB (range {min(a for a, _ in xs):.2f}-{max(a for a, _ in xs):.2f}), RSSI {np.mean([b for _, b in xs]):+.1f}" if xs else "-"
        print(f"  {LINKS[k]}: outside ({len(out)}) {f(out)}; inside ({len(inn)}) {f(inn)}; "
              + "; ".join(f"empty #{i} shape {a:.2f} RSSI {b:+.1f}" for i, (a, b) in emp))

    # 4. TONIGHT'S WALKS
    print("\n=== 4. TONIGHT'S WALKS (room model features, slow variation per link against the baseline) ===")
    walks = []
    for g in order:
        if g["kind"] != "teach" or g.get("activity") != "walking":
            continue
        rws, recent = [], []
        for w in sess._windows(g):
            pv = S.place_vector(w["raw"], sess.base)
            if pv is None:
                continue
            recent.append(pv); recent = recent[-S.PLACE_SMOOTH:]
            if len(recent) >= S.PLACE_SMOOTH // 2:
                rws.append(np.mean(recent, 0))
        if rws:
            walks.append({"id": g["id"], "place": g.get("place"), "X": np.array(rws), "room": g.get("place"), "wall": stored.get(g["id"], {}).get("start_wall")})
    for label, ws in (("all 9 walks (as the page trained)", walks), ("without #18 (lossy; #32 is its redo)", [w for w in walks if w["id"] != 18])):
        steps_p, per = [], []
        for w in ws:
            T = [x for x in ws if x is not w]
            m = S.LDA().fit(np.vstack([x["X"] for x in T]), sum([[x["place"]] * len(x["X"]) for x in T], []))
            p, _ = m.proba(w["X"]); pred = [m.classes[i] for i in p.argmax(1)]
            steps_p += [(w["place"], q) for q in pred]; c = Counter(pred)
            per.append((w, {k: round(100 * v / len(pred)) for k, v in c.most_common()}))
        acc = np.mean([a == b for a, b in steps_p])
        print(f"  leave one walk out, {label}: windows {100 * acc:.0f} %, walks right {sum(1 for w, sh in per if max(sh, key=sh.get) == w['place'])}/{len(per)}")
        for w, sh in per:
            med = np.median(w["X"], 0)
            print(f"    #{w['id']:2d} {w['wall']} {w['place']:8s} -> {sh}   slow vs baseline TX1 {med[0]:+.2f} TX2 {med[1]:+.2f} TX3 {med[2]:+.2f}")


if __name__ == "__main__":
    main()
