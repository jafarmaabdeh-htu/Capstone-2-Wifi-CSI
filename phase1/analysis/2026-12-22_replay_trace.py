"""Replay a session with the page's own code and save a per-tick trace (read-only on the session).

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_replay_trace.py phase1/data/STAMP_session.json OUT.npz [--full]

--full replays the whole stream: the review rebuild normally skips data more than PRE_S + LONG_S before a segment
(between steps); --full raises PRE_S to 600 s in this process only (the page's file is untouched), so no gap between steps is skipped.

Per 0.2 s tick: data time, the page's motion flag, each link's motion score z (TX1, TX2, TX3; NaN when absent),
which links were lossy (D-036), and the room model's input (each link's slow variation against the baseline, the
page's 5 s mean, D-034; NaN until available). The session's segments, Start presses (from its log) and baselines go
into the same file as JSON. No room model is loaded: rooms are fitted afterwards from the trace.
"""
import json
import re
import sys
import tempfile
import types
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "phase1" / "session"))
import session as S  # noqa: E402


class Probe(S.Session):
    def tick(self):
        super().tick()
        z = self.live.get("z") or {}
        pv = np.mean(self.slow_hist, 0) if len(self.slow_hist) >= S.PLACE_SMOOTH // 2 else None
        self.rows.append((self.data_time, bool(self.live.get("motion")), [z.get(tx, np.nan) for tx in (1, 2, 3)],
                          [tx in (self.lossy or {}) for tx in (1, 2, 3)],
                          list(pv) if pv is not None and len(pv) == 3 else [np.nan] * 3, self.base_id or 0))


def main():
    side_path, out = Path(sys.argv[1]), Path(sys.argv[2])
    if "--full" in sys.argv:
        S.PRE_S = 600.0                 # covers every gap between steps (longest about 4 min) without unbounded history
    side_p, side, raw_path, _, edits = S.open_review(side_path)
    tmp = Path(tempfile.mkdtemp())
    sess = Probe(types.SimpleNamespace(response="balanced", detector="acf", model_file=tmp / "m.json", no_model=True, doors="closed",
                                       mute=True, replay=None, site=None, person=None), lambda m: None, None)
    sess.rows = []
    sess.review = {"file": side_p.name, "edits_path": tmp / "e.json", "progress": 0.0, "done": False}
    sess.rebuild(side, raw_path, edits)
    day = datetime.fromisoformat(side["started"]).date()
    press = {}
    logp = ROOT / "phase1/logs" / (side.get("run_log") or "")
    if logp.is_file():
        for m in re.finditer(r"^(\d\d):(\d\d):(\d\d)\s+page: /start -> #(\d+) .*?starts in", logp.read_text(errors="replace"), re.M):
            h, mi, s = int(m[1]), int(m[2]), int(m[3])
            press[int(m[4])] = (datetime.combine(day, datetime.min.time()) + timedelta(days=1 if h < 12 else 0, hours=h, minutes=mi, seconds=s)).timestamp()
    segs = [{k: g.get(k) for k in ("id", "kind", "place", "activity", "mark", "t_start", "t_stop", "deleted", "truth", "baseline_id", "delay", "start_wall")}
            for g in side["segments"] if g.get("duration")]
    r = sess.rows
    np.savez_compressed(out, t=np.array([x[0] for x in r]), motion=np.array([x[1] for x in r]), z=np.array([x[2] for x in r], float),
                        lossy=np.array([x[3] for x in r]), pv=np.array([x[4] for x in r], float), base=np.array([x[5] for x in r]),
                        meta=json.dumps({"session": side_p.name, "segments": segs, "press": press, "started": side["started"]}))
    print(f"{side_p.name}: {len(r)} ticks, {len(press)} Start presses -> {out}")


if __name__ == "__main__":
    main()
