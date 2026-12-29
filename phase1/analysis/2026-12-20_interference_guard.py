import sys, types, tempfile
from pathlib import Path
sys.path.insert(0, "/Users/camel/Documents/University/CSIWifi/phase1/session")
import session as S
side_path, side, raw_path, _, _ = S.open_review(Path(sys.argv[1]))
truth = {g["id"]: g.get("truth") for g in side["segments"]}
model = Path("/Users/camel/Documents/University/CSIWifi/phase1/session/model.json")
res = {}
for guard in (False, True):
    tmp = Path(tempfile.mkdtemp())
    sess = S.Session(types.SimpleNamespace(response="balanced", detector="acf", model_file=model, no_model=False, doors="closed",
                     mute=True, replay=None, site=None, person=None, no_loss_guard=not guard), lambda m: None, None)
    sess.review = {"file": side_path.name, "edits_path": tmp / "e.json", "progress": 0.0, "done": False}
    sess.rebuild(side, raw_path, {})
    res[guard] = {g["id"]: g for g in sess.segments if g["kind"] == "test"}
    ev = [e["text"] for e in sess.events if e["kind"] == "interference"]
    print(f"guard {'ON ' if guard else 'OFF'}: {len(ev)} interference events, e.g. {ev[-3:] if ev else ''}")
print("\ntest | truth | guard OFF: said (share, named %) | guard ON: said (share, named %, paused %)")
right = {False: 0, True: 0}
for i in sorted(res[False]):
    a, b = res[False][i], res[True][i]
    def fmt(g):
        n = sum((g.get("pred_counts") or {}).values()); u = max(g.get("updates") or 1, 1)
        return f"{str(g.get('predicted') or 'Empty'):8s} ({100 * (g.get('predicted_share') or 0):3.0f} %, named {100 * n / u:3.0f} %, paused {100 * (g.get('paused_updates') or 0) / u:3.0f} %)"
    for guard, g in ((False, a), (True, b)):
        right[guard] += (g.get("predicted") or "Empty") == truth[i]
    print(f"#{i:2d} | {str(truth[i]):8s} | {fmt(a)} | {fmt(b)}")
print(f"\nright: guard off {right[False]} of {len(res[False])}, guard on {right[True]} of {len(res[True])}")
