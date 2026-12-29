"""The pooled room model (D-040): walks from both nights at Home, Down Stairs, each step against the baseline it
was recorded under (D-034: each link's slow variation against its baseline, 5 s mean, shrunk LDA).

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_pooled_room_model.py            # checks only
    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_pooled_room_model.py --install  # back up and install

Walks: 2026-12-20 02:07 (8: Room A, B, C, Hallway x 2) and 2026-12-21 22:32 (Room A, B, C, Hallway x 2; the
replaced walk #18, lossy, stays out: its redo #32 is in; corrections file). The 12 room blind tests of
2026-12-20 22:23 stay out of training: they are the outside test. The activity model in the installed file
(tonight's Train, 00:50:40) is kept as it is. --install first copies the installed model to
phase1/data/2026-12-21_223210_session.model.json (tonight's Train), then writes phase1/session/model.json.
"""
import importlib.util
import json
import shutil
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("pool", ROOT / "phase1/analysis/2026-12-20_room_model_pooling.py")
pool = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(pool)   # also keeps each step's baseline
sys.path.insert(0, str(Path(__file__).parent))
import corrections  # noqa: E402

S = pool.S
NIGHTS = [ROOT / "phase1/data/2026-12-20_020702_session.json", ROOT / "phase1/data/2026-12-21_223210_session.json"]
MODEL = ROOT / "phase1/session/model.json"
BACKUP = ROOT / "phase1/data/2026-12-21_223210_session.model.json"


def main():
    install = "--install" in sys.argv
    windows, used = [], {}
    for p in NIGHTS:
        rep = corrections.replaced(corrections.load(p))
        keep = [w for w in pool.walks(p) if int(w["id"].rsplit("#", 1)[1]) not in rep]
        used[p.name] = [w["id"] for w in keep]
        windows += [(row, w["place"], w["id"]) for w in keep for row in w["X"]]
        print(f"{p.name}: {len(keep)} walks {dict(Counter(w['place'] for w in keep))}"
              + (f", left out (replaced): {sorted(rep)}" if rep else ""))
    X = np.stack([r for r, _, _ in windows]); y = [l for _, l, _ in windows]
    lda = S.LDA().fit(X, y)
    check = S.evaluate(windows)
    ps = check.get("pairs_summary") or {}
    print(f"honest check ({check['method']}): {100 * check['accuracy']:.1f} % of windows, recall {check['recall']}, "
          f"macro-F1 {ps.get('macro_f1')}, walks right {check.get('walks_right') or check.get('segments_right')}")
    blind = pool.walks(pool.BLIND, kinds=("test",))
    steps, per_walk = pool.score(lda, blind)
    acc = float(np.mean([a == b for a, b in steps])); right = sum(1 for _, t, m, _ in per_walk if t == m)
    rec = {r: round(float(np.mean([b == r for a, b in steps if a == r])), 3) for r in sorted({a for a, _ in steps})}
    print(f"the 12 blind-test walks of 2026-12-20 22:23 (never trained on): {100 * acc:.1f} % of windows, walks {right}/{len(per_walk)}, recall {rec}")
    cur = json.loads(MODEL.read_text())
    info = dict(cur["info"])
    now = datetime.now().isoformat(timespec="seconds")
    info.update({"trained_at": now, "place_features": S.PLACE_FEATURES, "baseline_id": None,
                 "segments": [i for ids in used.values() for i in ids], "place_segments": [i for ids in used.values() for i in ids],
                 "pooled": {"built": now, "sessions": [p.name for p in NIGHTS], "walks": used,
                            "activity_from": f"{cur['info'].get('trained_at')} (this session's Train, kept as it was)",
                            "note": "Room model pooled across two nights, each walk against its own baseline (D-040)."}})
    info["place"] = {"labels": dict(Counter(y)), "check": check,
                     "blind_tests_2026-12-20": {"windows": round(acc, 4), "walks_right": [right, len(per_walk)], "recall": rec}}
    new = {"info": info, "place": lda.to_json(), "activity": cur.get("activity")}
    if not install:
        print("checks only (no --install): nothing written")
        return
    if not BACKUP.exists():
        shutil.copy2(MODEL, BACKUP)
        print(f"backed up the installed model ({cur['info'].get('trained_at')}) to {BACKUP.relative_to(ROOT)}")
    MODEL.write_text(json.dumps(new))
    back = json.loads(MODEL.read_text())
    S.LDA.from_json(back["place"]); S.LDA.from_json(back["activity"])
    assert back["info"]["place_features"] == S.PLACE_FEATURES
    print(f"installed {MODEL.relative_to(ROOT)} (room model pooled, built {now}); it loads with the page's own code")


if __name__ == "__main__":
    main()
