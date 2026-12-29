"""U1 (b): replay a recorded session through the installed page's code (phase1/session/session.py, review mode, no
model file) and record, for every tick inside a baseline or blind test, the page's per-link motion levels (z: fast and
ACF parts against the baseline's thresholds), whether motion was on, and the room it showed. Output: JSON per session.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_u1_page_replay.py SESSION_JSON OUT_JSON
"""
import importlib.util, json, sys, tempfile, types
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; code = ROOT / "phase1/session"
sys.path.insert(0, str(code))
spec = importlib.util.spec_from_file_location("session", code / "session.py"); S = importlib.util.module_from_spec(spec); sys.modules["session"] = S; spec.loader.exec_module(S)
side_p, side, raw_path, _, edits = S.open_review(Path(sys.argv[1]))
tmp = Path(tempfile.mkdtemp())
sess = S.Session(types.SimpleNamespace(response="balanced", detector="acf", model_file=tmp / "m.json", no_model=True, doors="closed",
                                       mute=True, replay=None, site=None, person=None), lambda m: None, None)
sess.review = {"file": side_p.name, "edits_path": tmp / "e.json", "progress": 0.0, "done": False}
rec = []
orig = sess.tick
def tick():
    orig()
    seg = sess.active
    if seg is not None and seg.get("kind") in ("baseline", "test"):
        L = sess.live or {}
        rec.append({"id": seg["id"], "t": round(float(sess.data_time), 2), "motion": bool(L.get("motion")), "zmax": L.get("zmax"),
                    "z": {str(k): round(float(v), 3) for k, v in (L.get("z") or {}).items()}, "z_acf": L.get("z_acf"),
                    "shown": L.get("shown_place"), "interf": L.get("interference")})
sess.tick = tick
sess.rebuild(side, raw_path, edits)
segs = [{"id": s["id"], "kind": s["kind"], "truth": s.get("truth"), "t_start": s.get("t_start"), "t_stop": s.get("t_stop"),
         "pred_counts": s.get("pred_counts"), "predicted": s.get("predicted")} for s in sess.segments if s["kind"] in ("baseline", "test") and not s.get("deleted")]
Path(sys.argv[2]).write_text(json.dumps({"segments": segs, "ticks": rec}, default=str))
print("done", len(rec), "ticks;", [(s["id"], s["truth"], s["pred_counts"]) for s in segs])
