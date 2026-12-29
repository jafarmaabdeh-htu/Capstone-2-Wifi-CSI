"""B5 (exploratory; plan docs/results/2026-12-23_b5_plan.md, committed before any outcome): do posture patterns carry
across buildings? Tests (a) public buildings only -> our house; (b) leave one building out; (c) our house only -> each
other building; (d) our 2026-12-21 round 1 (+ public) -> round 2 and back. Feature families of the plan, each alone and
all together; logistic regression, random forest, gradient boosting (defaults, scaled); balanced accuracy with 95 %
intervals by resampling whole recordings.

    .venv-ml/bin/python -I phase1/analysis/2026-12-23_b5_transfer.py FEATURES_JSON...
"""
import json, sys, warnings
from collections import Counter, defaultdict
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
warnings.filterwarnings("ignore")
FI = ["i_share_low", "i_share_mid", "i_share_high", "i_slope", "i_peak", "i_prom", "i_acf_time", "i_burst_rate", "i_burst_len", "i_gap_len", "i_kurt"]
FII = ["ii_fast_minus_slow", "ii_proj_minus_plain", "ii_smooth_share"]; FV = ["v_participation"]; FIV = ["iv_fast", "iv_slow", "iv_proj", "level"]
MODELS = {"logistic": lambda: LogisticRegression(max_iter=3000), "random forest": lambda: RandomForestClassifier(random_state=0), "gradient boosting": lambda: HistGradientBoostingClassifier(random_state=0)}
R1 = {3, 4, 5, 6, 7, 8, 10, 11, 12, 14, 15, 29, 30}


def bname(b): return "3DO" if b.startswith("3DO") else b


def load():
    W = []
    for p in sys.argv[1:]:
        for r in json.load(open(p)):
            r["bld"] = bname(r["building"]); W.append(r)
    # (iii): (i) and (ii) relative to the building's first 40 % of empty windows
    for b in set(w["bld"] for w in W):
        emp = sorted([w for w in W if w["bld"] == b and w["label"] == "empty"], key=lambda w: (w["rec"], w["A"])); base = emp[:max(1, int(round(0.4 * len(emp))))]
        for w in base: w["_base"] = True
        for k in FI + FII:
            v = np.array([w[k] for w in base if w.get(k) is not None and np.isfinite(w[k])]); m = np.median(v) if len(v) else 0.0; s = 1.4826 * np.median(np.abs(v - m)) if len(v) else 1.0
            for w in W:
                if w["bld"] == b: w["iii_" + k] = (w[k] - m) / max(s, 1e-9) if w.get(k) is not None and np.isfinite(w[k]) else 0.0
    return [w for w in W if not w.get("_base")]          # the T1 windows set the reference and are not scored


FAM = {"(i) shape in time": FI, "(ii) ratios": FII, "(iii) (i)+(ii) relative to the place's empty": ["iii_" + k for k in FI + FII], "(v) spread across subcarriers": FV,
       "(iv) plain sizes": FIV, "all size-free (i)+(ii)+(iii)+(v)": FI + FII + ["iii_" + k for k in FI + FII] + FV}


def X(ws, cols): return np.array([[w.get(c) if w.get(c) is not None and np.isfinite(w.get(c)) else 0.0 for c in cols] for w in ws], float)


def bal(y, p):
    cl = sorted(set(y)); return float(np.mean([np.mean(p[y == c] == c) for c in cl]))


def boot(y, p, groups, n=1000, seed=0):
    rng = np.random.default_rng(seed); g = np.array(groups); ug = np.unique(g); idx = {u: np.where(g == u)[0] for u in ug}; v = []
    for _ in range(n):
        ii = np.concatenate([idx[u] for u in rng.choice(ug, len(ug))])
        if len(set(y[ii])) == len(set(y)): v.append(bal(y[ii], p[ii]))
    return (float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))) if v else (np.nan, np.nan)


def run(train, test, classes, cols, model):
    tr = [w for w in train if w["label"] in classes]; te = [w for w in test if w["label"] in classes]
    if len(set(w["label"] for w in tr)) < len(classes) or len(set(w["label"] for w in te)) < 2: return None
    clf = make_pipeline(StandardScaler(), MODELS[model]()).fit(X(tr, cols), [w["label"] for w in tr]); p = clf.predict(X(te, cols)); y = np.array([w["label"] for w in te])
    return bal(y, p), boot(y, p, [w["rec"] for w in te]), len(te), Counter(zip(y, p))


def main():
    W = load(); blds = sorted(set(w["bld"] for w in W), key=lambda b: (b != "Our house", b))
    print("=" * 120); print("B5: do posture patterns carry across buildings? (20 s windows; balanced accuracy [95 % interval, resampling recordings]; chance 1 / number of classes)"); print("=" * 120)
    for b in blds: print(f"  {b}: " + ", ".join(f"{k} {v}" for k, v in sorted(Counter(w['label'] for w in W if w['bld'] == b).items())) + f"  ({len(set(w['rec'] for w in W if w['bld'] == b))} recordings)")
    tasks = {"sitting vs empty": ("sitting", "empty"), "lying vs empty": ("lying", "empty"), "sitting vs standing": ("sitting", "standing"), "empty / walking / sitting / lying": ("empty", "walking", "sitting", "lying")}
    house = [w for w in W if w["bld"] == "Our house"]; public = [w for w in W if w["bld"] != "Our house"]
    def show(title, train, test, classes):
        print(f"\n  {title}")
        for fam, cols in FAM.items():
            res = []
            for m in MODELS:
                r = run(train, test, classes, cols, m)
                if r: res.append(f"{m} {r[0]:.2f} [{r[1][0]:.2f}, {r[1][1]:.2f}]")
            if res: print(f"    {fam:48s}: " + "; ".join(res) + f"  (n {r[2] if r else 0})")
    for tname, classes in tasks.items():
        print("\n" + "-" * 120); print(f"TASK: {tname} (chance {1 / len(classes):.2f})"); print("-" * 120)
        if any(all(any(w['label'] == c for w in public) for c in classes) for _ in [0]) and all(any(w["label"] == c for w in house) for c in classes):
            show("(a) learn on the public buildings only, score on our house", public, house, classes)
        for b in blds:
            others = [w for w in W if w["bld"] != b]; tb = [w for w in W if w["bld"] == b]
            if all(any(w["label"] == c for w in tb) for c in classes[:2]):
                show(f"(b) leave {b} out (train on the other buildings)", others, tb, classes)
        for b in blds:
            if b == "Our house": continue
            tb = [w for w in W if w["bld"] == b]
            if all(any(w["label"] == c for w in tb) for c in classes[:2]):
                show(f"(c) learn on our house only, score on {b}", house, tb, classes)
        h21 = [w for w in house if w["rec"].startswith("2026-12-21")]
        r1 = [w for w in h21 if int(w["rec"].split("#")[1]) in R1 or (w["label"] == "empty" and int(w["rec"].split("#")[1]) in (1, 2))]; r2 = [w for w in h21 if w not in r1]
        if all(any(w["label"] == c for w in r2) for c in classes):
            show("(d1) our round 1 alone -> round 2", r1, r2, classes); show("(d2) our round 1 + all public buildings -> round 2", r1 + public, r2, classes)
            show("(d3) our round 2 alone -> round 1", r2, r1, classes); show("(d4) our round 2 + all public buildings -> round 1", r2 + public, r1, classes)
    # patterns: median per posture and building, for the size-free families' leading features
    print("\n" + "-" * 120); print("PATTERNS: median per posture and building (selected features)"); print("-" * 120)
    keys = ["i_share_low", "i_slope", "i_acf_time", "i_burst_rate", "ii_fast_minus_slow", "ii_smooth_share", "v_participation", "iii_i_share_low", "iii_ii_fast_minus_slow", "iv_slow"]
    for b in blds:
        for lab in ("empty", "walking", "standing", "sitting", "lying"):
            xs = [w for w in W if w["bld"] == b and w["label"] == lab]
            if xs: print(f"  {b:10s} {lab:8s} (n {len(xs):3d}): " + ", ".join(f"{k} {np.median([w.get(k) for w in xs if w.get(k) is not None]):+.2f}" for k in keys))


if __name__ == "__main__":
    main()
