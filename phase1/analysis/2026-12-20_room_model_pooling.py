"""Room model (D-034, each link's slow variation vs its baseline, 5 s mean, shrunk LDA): the old model
against a new one and a pooled one, each tested on walks it never saw.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-20_room_model_pooling.py NEW_session.json

Sessions (rebuilt from their recordings with the page's own code; every step relative to the baseline it
was recorded under):
- OLD: phase1/data/2026-12-20_020702_session.json, 8 walks (Room A, B, C, Hallway x 2), the installed model.
- BLIND: phase1/data/2026-12-20_222340_session.json, the 12 room blind tests (truth as clicked).
- NEW: the session given (its walking teach steps).
Models: old (OLD walks), new (NEW walks), pooled (both). Tests: leave-one-walk-out inside each training set,
the other night's walks, and the 12 blind-test walks. Per 0.5 s step (5 s mean), per walk (majority).
Read-only: nothing is written except the printout.
"""
import sys
import tempfile
import types
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "phase1" / "session"))
import session as S  # noqa: E402

OLD = ROOT / "phase1/data/2026-12-20_020702_session.json"
BLIND = ROOT / "phase1/data/2026-12-20_222340_session.json"


def walks(path: Path, kinds=("teach",), activity="walking") -> list[dict]:
    """[{id, place, X (steps x 3)}] for the walking teach steps (or scored blind tests) of a session."""
    side_path, side, raw_path, edits_path, edits = S.open_review(path)
    tmp = Path(tempfile.mkdtemp())
    sess = S.Session(types.SimpleNamespace(response="balanced", detector="acf", model_file=tmp / "m.json", no_model=True,
                                           doors="closed", mute=True, replay=None, site=None, person=None),
                     lambda m: None, None)
    sess.review = {"file": side_path.name, "edits_path": tmp / "e.json", "progress": 0.0, "done": False}
    sess.rebuild(side, raw_path, edits)
    out = []
    for s in sess.segments:
        if s["deleted"] or s["kind"] not in kinds:
            continue
        if s["kind"] == "teach" and s.get("mark"):
            continue                       # floor-mark steps (small circles for distance) are not room walks
        label = s.get("truth") if s["kind"] == "test" else (s.get("place") if s.get("activity") == activity else None)
        if label not in ("Room A", "Room B", "Room C", "Hallway"):
            continue
        base = s.get("_base")            # the baseline in use when the segment was recorded (set below)
        rows, recent = [], []
        for w in sess._windows(s):
            pv = S.place_vector(w["raw"], s["_base_dict"]) if s.get("_base_dict") else None
            if pv is None:
                continue
            recent.append(pv); recent = recent[-S.PLACE_SMOOTH:]
            if len(recent) >= S.PLACE_SMOOTH // 2:
                rows.append(np.mean(recent, 0))
        if rows:
            out.append({"id": f"{side_path.stem[:17]}#{s['id']}", "place": label, "X": np.array(rows)})
    return out


# remember, for every segment, the baseline dict in use when it started (the rebuild replaces self.base later)
_orig_begin = S.Session._begin
def _begin(self, seg, t_start=None):
    _orig_begin(self, seg, t_start)
    seg["_base_dict"] = {tx: dict(b) for tx, b in (self.base or {}).items()}
S.Session._begin = _begin


def fit(ws):
    X = np.vstack([w["X"] for w in ws]); y = sum([[w["place"]] * len(w["X"]) for w in ws], [])
    return S.LDA().fit(X, y)


def score(model, ws):
    steps, per_walk = [], []
    for w in ws:
        p, _ = model.proba(w["X"]); pred = [model.classes[i] for i in p.argmax(1)]
        steps += [(w["place"], q) for q in pred]
        maj, n = Counter(pred).most_common(1)[0]
        per_walk.append((w["id"], w["place"], maj, n / len(pred)))
    return steps, per_walk


def report(name, steps, per_walk):
    acc = np.mean([a == b for a, b in steps]) if steps else float("nan")
    rec = {r: np.mean([b == r for a, b in steps if a == r]) for r in sorted({a for a, _ in steps})}
    right = sum(1 for _, t, m, _ in per_walk if t == m)
    print(f"  {name:58s} steps {100 * acc:5.1f} %  walks {right}/{len(per_walk)}  " +
          "  ".join(f"{r.replace('Room ', '')}: {100 * v:3.0f}%" for r, v in rec.items()))
    return per_walk


def loso(ws):
    steps, per_walk = [], []
    for i, w in enumerate(ws):
        m = fit(ws[:i] + ws[i + 1:])
        s, p = score(m, [w]); steps += s; per_walk += p
    return steps, per_walk


def main():
    new_path = Path(sys.argv[1])
    old_w, new_w = walks(OLD), walks(new_path)
    blind_w = walks(BLIND, kinds=("test",))
    print(f"walks: old {len(old_w)} ({Counter(w['place'] for w in old_w)}), new {len(new_w)} "
          f"({Counter(w['place'] for w in new_w)}), blind tests {len(blind_w)}")
    old_m, pooled = fit(old_w), None
    print("\nOLD model (02:07 walks, the one installed for the blind tests):")
    report("on the NEW session's walks (a fresh test, new baseline)", *score(old_m, new_w))
    report("on the 12 blind-test walks (22:25)", *score(old_m, blind_w))
    report("leave one walk out inside its 8 walks", *loso(old_w))
    if len({w["place"] for w in new_w}) >= 2:
        new_m = fit(new_w)
        print("\nNEW model (the NEW session's walks only, what tonight's Train makes):")
        report("on the 02:07 walks", *score(new_m, old_w))
        report("on the 12 blind-test walks", *score(new_m, blind_w))
        if all(sum(1 for w in new_w if w["place"] == p) >= 2 for p in {w["place"] for w in new_w}):
            report("leave one walk out inside its walks", *loso(new_w))
        pooled_w = old_w + new_w
        print("\nPOOLED model (both nights, each step against its own baseline):")
        report("on the 12 blind-test walks", *score(fit(pooled_w), blind_w))
        report("leave one walk out inside both nights", *loso(pooled_w))
        # leave one NIGHT out (the strict cross-time check)
        report("trained on 02:07, tested on NEW (= old on new)", *score(old_m, new_w))
        report("trained on NEW, tested on 02:07 (= new on old)", *score(new_m, old_w))
    per = score(old_m, new_w)[1]
    print("\nOLD model, each NEW walk: " + "; ".join(f"{i} {t} -> {m} ({100 * s:.0f} %)" for i, t, m, s in per))


if __name__ == "__main__":
    main()
