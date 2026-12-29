import sys, json, time, types, tempfile
from pathlib import Path
import numpy as np
sys.path.insert(0, "/Users/camel/Documents/University/CSIWifi/phase1/session")
import session as S
path, det, resp = sys.argv[1], sys.argv[2], sys.argv[3]
side_path, side, raw_path, _, _ = S.open_review(Path(path))
tmp = Path(tempfile.mkdtemp())
args = types.SimpleNamespace(response=resp, detector=det, model_file=tmp / "m.json", no_model=True, doors="closed", mute=True, replay=None)
sess = S.Session(args, lambda m: None, None)
sess.review = {"file": side_path.name, "edits_path": tmp / "e.json", "progress": 0.0, "done": False}
t0 = time.time(); sess.rebuild(side, raw_path, {}); el = time.time() - t0
out = {"session": side_path.name[:17], "det": det, "resp": resp, "secs": round(el), "steps": {}, "fa": {}}
for s in sess.segments:
    if s["kind"] == "teach":
        sug = s.get("trim_suggested")
        if sug:
            sess.set_trim(s["id"], sug["start"], sug["end"])
        out["steps"][s["id"]] = round(100 * s["moving_share"])
    elif s["kind"] == "baseline" and s["baseline_id"] > 1:     # recorded while an earlier baseline was in use
        a, b = s["t_start"], s["t_stop"]
        on = [t for t, w, v in sess.transitions if w == "motion" and v is True and a <= t <= b]
        out["fa"][s["id"]] = round(len(on) / ((b - a) / 300), 1)
    if s["kind"] == "baseline" and s.get("baseline"):
        out.setdefault("thr", {})[s["id"]] = s.get("acf_thresholds")
print(json.dumps(out))
