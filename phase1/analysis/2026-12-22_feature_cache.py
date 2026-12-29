"""Per-window feature cache for the exploration track (read-only on the sessions).

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_feature_cache.py OUT.npz SESSION.json [SESSION.json ...]

For every segment (baseline, test, teach) of each session: the page's 63 features (5 s means per 0.5 s window,
against the baseline in use) and the room model's 3 slow-variation features, with the window's time and the
segment's labels (corrections applied: relabels; replaced steps flagged).
"""
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("da", ROOT / "phase1/analysis/2026-12-21_distance_activity.py")
da = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(da)
sys.path.insert(0, str(Path(__file__).parent))
import corrections  # noqa: E402
S = da.S


def main():
    out, paths = Path(sys.argv[1]), [Path(p) for p in sys.argv[2:]]
    X, P, T, meta = [], [], [], []
    for path in paths:
        sess, side = da.rebuild(path)
        corr = corrections.load(path); corrections.apply(sess.segments, corr); rep = corrections.replaced(corr)
        stored = {g["id"]: g for g in side["segments"]}
        for g in sess.segments:
            if g["deleted"] or g["kind"] not in ("baseline", "test", "teach"):
                continue
            rows, pvs, ts, recent = [], [], [], []
            base = sess.base
            for w in sess._windows(g):
                if any(tx not in w["raw"] for tx in sorted(base)):
                    continue
                recent.append((np.concatenate([S.features(w["raw"][tx], base[tx]) for tx in sorted(base)]), S.place_vector(w["raw"], base)))
                recent = recent[-S.PLACE_SMOOTH:]
                if len(recent) >= S.PLACE_SMOOTH // 2 and all(r[1] is not None for r in recent):
                    rows.append(np.mean([r[0] for r in recent], 0)); pvs.append(np.mean([r[1] for r in recent], 0)); ts.append(w["t"])
            st = stored.get(g["id"], {})
            d = st.get("mark_dist") or {}
            for x, p, t in zip(rows, pvs, ts):
                X.append(x); P.append(p); T.append(t)
                meta.append({"session": path.stem[:17], "id": g["id"], "kind": g["kind"], "place": g.get("place"), "activity": g.get("activity"),
                             "truth": st.get("truth"), "mark": g.get("mark") or None, "dist": float(min(d.values())) if d else None,
                             "replaced": g["id"] in rep, "moving": st.get("moving_share")})
        print(f"{path.name}: {sum(1 for m in meta if m['session'] == path.stem[:17])} windows")
    np.savez_compressed(out, X=np.array(X), P=np.array(P), t=np.array(T), meta=json.dumps(meta))
    print(f"-> {out}: {len(meta)} windows")


if __name__ == "__main__":
    main()
