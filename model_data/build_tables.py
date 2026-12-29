"""Makes steps.csv and features.csv from the project's own files. You only need it to rebuild the tables.

steps.csv     one row per labelled step of every session. The labels are the corrected ones: the sidecars in phase1/data,
              then the label corrections of 21 December, then the truth lists of the two registered blind tests.
features.csv  one row per step, window and link: the ten values the models use, computed from the ready files in
              phase1/export with the project's own code (feats() in phase1/analysis/2026-12-27_ra.py).

    python model_data/build_tables.py            needs the ready files of all sessions (python model_data/download.py)
"""
import contextlib, csv, importlib.util, io, json, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parent; A = ROOT / "phase1/analysis"; sys.path.insert(0, str(HERE))
import csi_data  # noqa: E402

NUMBER = {"2026-12-20_003531": "", "2026-12-20_013941": 1, "2026-12-20_020702": 1, "2026-12-20_222340": 2, "2026-12-21_223210": 3,
          "2026-12-24_205425": 4, "2026-12-27_084520": 5, "2026-12-28_053714": 6}
BLIND = {"2026-12-27_084520": ("2026-12-27_roomA_list.json", "2026-12-27_roomA_key.json"),
         "2026-12-28_053714": ("2026-12-27_rc_list.json", "2026-12-28_rc_key.json")}
STATE = {"empty": "empty", "walk": "walking", "stand": "standing", "sit": "sitting", "lie": "lying"}
DIST = {"1": (0.5, "very close"), "2": (1.75, "close"), "3": (3.7, "far")}
STILL = {"standing": "standing still", "sitting": "sitting on the bed", "lying": "lying on the bed"}
CIRCLES = range(46, 55)                       # 21 December: small circles on the marks (two of them recorded as "standing")
FIELDS = ["session", "session_no", "step", "plan_step", "state", "room", "people", "movement", "mark", "distance_m", "distance_class",
          "use", "trial", "round", "from_s", "to_s", "links", "note", "file"]


def corrected(stamp):
    p = ROOT / f"phase1/data/{stamp}_session.corrections.json"
    c = json.loads(p.read_text()) if p.exists() else {}
    return {r["segment"]: r["corrected"] for r in c.get("relabel", [])}, {r["segment"]: r["by"] for r in c.get("replaced", [])}


def rows_of(stamp):
    side = json.loads((ROOT / f"phase1/data/{stamp}_session.json").read_text()); relabel, replaced = corrected(stamp); truth = {}
    if stamp in BLIND:
        lst, key = (json.loads((A / f).read_text()) for f in BLIND[stamp]); by_trial = {t["trial"]: t for t in lst["trials"]}
        truth = {v["segment"]: by_trial[int(v["plan_step"][3:])] for v in key["trials"].values()}
    away = "person one floor up" if stamp < "2026-12-24" else "person out of the building"
    for s in side["segments"]:
        i, code = s["id"], s.get("plan_step") or ""; trim = s.get("trim") or [0, 0]; length = s["t_stop"] - s["t_start"]
        r = dict.fromkeys(FIELDS, ""); mark = s.get("mark") or ""; use, note = "open", ""
        if i in truth:                                                      # the registered blind tests
            t = truth[i]; state = STATE[t["kind"]]; room = "Room A" if t["room"] else "none"; mark = f"A{t['mark']}" if t["mark"] else ""
            use, r["trial"], r["round"] = "blind", t["trial"], t["round"]
        elif s["kind"] == "test":                                           # the page's live blind tests, and the nobody-home tests
            state, room = ("empty", "none") if s["truth"] == "Empty" else ("walking", s["truth"])
            use = "blind" if stamp == "2026-12-20_222340" else "open"
            r["trial"] = i - 1 if use == "blind" else ""
        elif s["kind"] == "baseline": state, room = "empty", "none"
        else: state, room = relabel.get(i, s["activity"]), s["place"]
        if state == "empty": move, note, mark = "", away, ""
        elif state != "walking": move = STILL[state] + (" on the mark" if mark else "")
        elif stamp.startswith("2026-12-21") and i in CIRCLES: move = "small circle on the mark"
        elif code.startswith("DM") or i in truth: move = "side steps on the mark"
        elif code.startswith(("DW", "SW")): move = f"walks between marks 1 and {mark[1]}, with pauses"; note = f"0.5 to {DIST[mark[1]][0]} m from the door board"
        else: move = "walking along the hallway" if room == "Hallway" else "walking around the room"
        if code in ("PM_sit", "PM_lie"): move += ", a small movement every 20 s from 30 s on"
        if i in relabel: note = "recorded as standing, corrected"
        if s.get("deleted"):
            use, note = "excluded", ("recorded again as step 2" if stamp == "2026-12-20_020702" else "deleted together with the walks of this session" if state == "empty" else "deleted after recording: the walk back to the computer is inside")
        elif i in replaced: use, note = "excluded", f"recorded again as step {replaced[i]}: " + ("packet loss" if i == 18 else "strong movement during the step, cause not known")
        elif stamp == "2026-12-20_013941" and i == 3: use, note = "excluded", "one-off test with the yellow board moved into Room A"
        elif stamp == "2026-12-20_222340" and i in (9, 10): note += "; radio interference, TX1 and TX2 lost 7 to 23 % of their packets"
        dist = DIST.get(mark[1:]) if mark and not code.startswith(("DW", "SW")) and mark[0] in "ABC" else ((0.5, "very close") if mark == "E1" else (1.75, "close") if mark == "E2" else None)
        r.update(session=f"{stamp}_session", session_no=NUMBER[stamp], step=i, plan_step=code, state=state, room=room, people=0 if state == "empty" else 1,
                 movement=move, mark=mark, distance_m=dist[0] if dist else "", distance_class=dist[1] if dist else "", use=use, note=note,
                 file=f"{stamp}_session/seg{i:03d}_{s['kind']}.npz", from_s=round(trim[0], 1), to_s=round(length - trim[1], 1))
        with np.load(csi_data.EXPORT / r["file"]) as z: r["links"] = " ".join(str(k) for k in (1, 2, 3) if f"tx{k}_t" in z)
        if code.startswith("DM4_"):                                         # round 4: side steps for a minute, then standing still
            yield dict(r, to_s=60.0); yield dict(r, state="standing", movement=STILL["standing"] + " on the mark", from_s=60.0); continue
        yield r


def windows(r):
    """the project's windows: 70 s from second 30 on where the step is long enough, else 10 to 55 s"""
    a, b = float(r["from_s"]), float(r["to_s"])
    if b - a < 99.5: return [(a + 10.0 if a >= 60.0 else max(a, 10.0), min((a if a >= 60.0 else 0.0) + 55.0, b))]
    return [(30.0 + 70.0 * k, 100.0 + 70.0 * k) for k in range(20) if 100.0 + 70.0 * k <= b + 1e-6]


def model_code():
    spec = importlib.util.spec_from_file_location("ra", A / "2026-12-27_ra.py"); m = importlib.util.module_from_spec(spec); sys.modules["ra"] = m
    with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(m)
    return m


def features_of(r, ra, link):
    """the ten values (and r) of every window of one step on one link, by the project's own code"""
    d, g = csi_data.packets(r, link); d = ra.ts.hs.prep(*d, keep_complex=True)
    for a, b in windows(r):
        x = ra.feats(d, g, a, b)
        if not np.isfinite([x["F1"], x["F2"], x["F3"], x["F4"]] + x["bands"]).all(): continue
        yield (a, b), dict(zip(csi_data.FEATURES, [x["F1"], x["F2"], x["F3"], x["F4"]] + x["bands"]), r=x["r"])


def main():
    rows = [r for stamp in NUMBER for r in rows_of(stamp)]
    with open(HERE / "steps.csv", "w", newline="") as fh: w = csv.DictWriter(fh, FIELDS); w.writeheader(); w.writerows(rows)
    print(f"steps.csv: {len(rows)} rows"); ra = model_code(); n = 0
    keep = ["session", "session_no", "step", "plan_step", "state", "room", "distance_m", "distance_class", "use", "trial", "round"]
    with open(HERE / "features.csv", "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(keep + ["link", "window_from_s", "window_to_s"] + csi_data.FEATURES + ["r"])
        for r in rows:
            for link in map(int, r["links"].split()):
                for (a, b), x in features_of(r, ra, link):
                    w.writerow([r[k] for k in keep] + [link, f"{a:g}", f"{b:g}"] + [repr(float(x[k])) for k in csi_data.FEATURES + ["r"]]); n += 1
    print(f"features.csv: {n} rows")


if __name__ == "__main__": main()
