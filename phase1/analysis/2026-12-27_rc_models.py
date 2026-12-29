"""RC (confirmation; DRAFT, not registered): the frozen models M27 and M27-z, fitted on all 28 trials of 27 December.
Written 27 December after RA, RA-2 and RB (all after the blind test). Stores plain numbers in JSON (no pickle) and checks
that the stored numbers give the same answers as scikit-learn on the 28 trials.

    .venv-ml/bin/python -I phase1/analysis/2026-12-27_rc_models.py

The model: RA's C5 (LDA, solver "lsqr", shrinkage "auto"), on the 10 features of `2026-12-27_ra.py` feats() over 30-100 s:
F1 fast level, F2 projection dB, F3 breathing share, F4 movement share, and the six band log-shares.
M27-z: the same with F1, F2 (as r), F3 and F4 replaced by robust z against the session's own empty-house recording
(`2026-12-27_rb2.py` empty_ref / znorm, unchanged); the bands stay as they are.
"""
import contextlib, hashlib, importlib.util, io, json, sys
from pathlib import Path
import numpy as np
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m
    with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(m)
    return m


rb2 = _load("rb2", HERE / "2026-12-27_rb2.py"); ra = rb2.ra; ts = ra.ts
FEATS = ["F1", "F2", "F3", "F4", "band_0.08-0.15", "band_0.15-0.30", "band_0.30-0.50", "band_0.50-0.80", "band_0.80-1.20", "band_1.20-2.0"]
OUT = {"M27": HERE / "2026-12-27_rc_M27.json", "M27z": HERE / "2026-12-27_rc_M27z.json"}
TRAIN = HERE / "2026-12-27_rc_train27.json"


def vec(x):
    return [x["F1"], x["F2"], x["F3"], x["F4"]] + list(x["bands"])


def main():
    side = json.loads(rb2.TODAY.read_text()); L = {e["trial"]: e for e in json.loads(ra.LIST.read_text())["trials"]}
    seg = {g["plan_step"]: g for g in side["segments"] if not g.get("deleted")}
    ids = [seg[f"BT_{n:02d}"]["id"] for n in range(1, 29)]
    s27, d27, _ = ts.load(rb2.TODAY, ids + [seg["main 2"]["id"]])
    y = [ra.KIND[L[n]["kind"]] for n in range(1, 29)]
    X = [ra.feats(d27[i][3], s27[i], 30.0, 100.0) for i in ids]
    ref = rb2.empty_ref([(s27[seg["main 2"]["id"]], d27[seg["main 2"]["id"]][3])])
    Z = [rb2.znorm(x, ref) for x in X]
    rnd = [L[n]["round"] for n in range(1, 29)]
    TRAIN.write_text(json.dumps(dict(description="27 Dec's 28 training trials for RC (features as M27; z features as M27z)", features=FEATS,
                                     X=[vec(x) for x in X], Xz=[vec(z) for z in Z], y=y, round=rnd, trial=list(range(1, 29))), indent=1) + "\n")
    print(f"wrote {TRAIN.name} (sha256 {hashlib.sha256(TRAIN.read_bytes()).hexdigest()[:16]})")
    for name, rows in (("M27", X), ("M27z", Z)):
        A = np.array([vec(x) for x in rows]); m = LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto").fit(A, y)
        model = dict(description=f"RC {name} (DRAFT, not registered): RA's C5 fitted on all 28 trials of 27 Dec, 30-100 s, yellow alone. "
                                 "Answer = classes[argmax(X @ coef.T + intercept)], X in the order of 'features'.",
                     features=FEATS, z_against_own_empty=(name == "M27z"), classes=[str(c) for c in m.classes_],
                     coef=m.coef_.tolist(), intercept=m.intercept_.tolist(),
                     fitted_on="2026-12-27_084520, trials BT_01..BT_28 (list 2026-12-27_roomA_list.json)",
                     reference_27dec_empty={k: [float(v[0]), float(v[1]), int(v[2])] for k, v in ref.items()} if name == "M27z" else None)
        dec = A @ np.array(model["coef"]).T + np.array(model["intercept"])
        mine = [model["classes"][k] for k in np.argmax(dec, 1)]; theirs = list(m.predict(A))
        assert mine == theirs, f"{name}: stored numbers differ from scikit-learn"
        OUT[name].write_text(json.dumps(model, indent=1) + "\n")
        print(f"{name}: wrote {OUT[name].name} (sha256 {hashlib.sha256(OUT[name].read_bytes()).hexdigest()[:16]}); stored numbers = scikit-learn on all 28; "
              f"on its own training trials {sum(a == b for a, b in zip(mine, y))}/28 (not a test)")


if __name__ == "__main__":
    main()
