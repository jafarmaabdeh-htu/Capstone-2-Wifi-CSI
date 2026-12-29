import sys, json, time, types, tempfile
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
sys.path.insert(0, "/Users/camel/Documents/University/CSIWifi/phase1/session")
import session as S
tmp = Path(tempfile.mkdtemp()); S.MODEL_FILE = tmp / "live_model.json"     # never touch the real one
side_path, side, raw_path, _, _ = S.open_review(Path(sys.argv[1]))
def mk(model_file, no_model):
    a = types.SimpleNamespace(response="balanced", detector="acf", model_file=model_file, no_model=no_model, doors="closed", mute=True, replay=None)
    s = S.Session(a, lambda m: None, None)
    s.review = {"file": side_path.name, "edits_path": tmp / "e.json", "progress": 0.0, "done": False}
    return s
# 1. all 8 walks: the page's own honest check
s1 = mk(tmp / "m_all.json", True); t0 = time.time(); s1.rebuild(side, raw_path, {})
print(f"rebuilt in {time.time() - t0:.0f} s; segments:", [(g["id"], g["kind"], g.get("place"), g["deleted"]) for g in s1.segments])
print("Train (all walks):", s1.train())
print("   confusion:", json.dumps(s1.model["info"]["place"]["check"].get("confusion")))
# 2. round 1 only -> model; then replay round 2 through the live path with that model
teach = [g for g in s1.segments if g["kind"] == "teach" and not g["deleted"]]
r1 = [g["id"] for g in teach if g["id"] <= 6]; r2 = [g["id"] for g in teach if g["id"] > 6]
for g in s1.segments:
    if g["kind"] == "teach" and g["id"] in r2: g["deleted"] = True
s1.model_file = tmp / "m_r1.json"
print("Train (round 1 only):", s1.train())
class Probe(S.Session):
    def tick(self):
        super().tick()
        seg = self.active
        if seg and seg["kind"] == "teach":
            self.shown[seg["id"]].append(self.live.get("shown_place") or ("(still)" if not self.live.get("motion") else "?"))
s2 = Probe(types.SimpleNamespace(response="balanced", detector="acf", model_file=tmp / "m_r1.json", no_model=False, doors="closed", mute=True, replay=None), lambda m: None, None)
s2.shown = defaultdict(list)
s2.review = {"file": side_path.name, "edits_path": tmp / "e2.json", "progress": 0.0, "done": False}
s2.rebuild(side, raw_path, {})
print("\nlive page with the round-1 model, what it showed during each walk (share of the time):")
for g in teach:
    c = Counter(s2.shown[g["id"]]); n = sum(c.values()) or 1
    tag = "TEST (round 2)" if g["id"] in r2 else "seen in training"
    print(f"  #{g['id']} {g['place']:8s} {tag:17s}: " + ", ".join(f"{k} {100 * v / n:.0f}%" for k, v in c.most_common(4)))
