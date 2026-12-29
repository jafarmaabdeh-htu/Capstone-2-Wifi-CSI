"""Walking in and out at the edges of the 2026-12-20 session's segments (user alone, pressing START
and STOP at the Mac), and what is left after the suggested trims.

Rebuilds the recorded session with phase1/session/session.py's review code (the same pipeline as
the live page), without changing anything on disk, and prints per segment: the suggested trim, the
part kept, and how often the threshold rule saw motion before and after the trim.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-20_walkback.py [phase1/data/STAMP_session.json]
"""
import sys
import tempfile
import time
import types
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "phase1" / "session"))
import session as S  # noqa: E402

path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "phase1/data/2026-12-20_003531_session.json"
side_path, side, raw_path, _, _ = S.open_review(path)
tmp = Path(tempfile.mkdtemp())
args = types.SimpleNamespace(response="balanced", model_file=tmp / "model.json", no_model=True,
                             doors=side.get("doors"), mute=True, replay=None)
sess = S.Session(args, lambda m: None, None)
sess.review = {"file": side_path.name, "edits_path": tmp / "edits.json", "progress": 0.0, "done": False}
t0 = time.time()
sess.rebuild(side, raw_path, {})          # the recording as made: no saved edits
print(f"{side_path.name}: rebuilt from {raw_path.name} in {time.time() - t0:.0f} s ({sess.bad_lines} damaged lines)\n")
print("Thresholds (baseline segments, rebuilt): " + "; ".join(
    f"#{s['id']}: " + ", ".join(f"TX{k} {v['threshold']}" for k, v in sorted(s['baseline'].items()))
    for s in sess.segments if s['kind'] == 'baseline' and s.get('baseline')))
print()
for s in sess.segments:
    sug = s.get("trim_suggested")
    line = f"#{s['id']} {sess.describe(s)[len(str(s['id'])) + 2:]}{' (deleted by the user)' if s['deleted'] else ''}, {s['duration']} s"
    print(line)
    if s["kind"] == "baseline":
        print(f"   {'walking seen: ' + sug['why'] if sug else 'no walking seen at the edges'}; {sess.verdict(s)}")
        continue
    before = s.get("moving_share")
    if sug:
        sess.set_trim(s["id"], sug["start"], sug["end"])
        seen = f"walking seen: {sug['why']} -> ignore the first {sug['start']} s and the last {sug['end']} s"
    else:
        seen = "no walking seen at the edges"
    after = s.get("moving_share")
    print(f"   {seen}")
    print(f"   motion seen by the threshold rule: {100 * before:.0f} % of the time before the trim, "
          f"{100 * after:.0f} % after; {sess.verdict(s)}")
