"""ML-6 A (exploratory; plan 71bfa18): ML-2's leak-closed home table again, with scikit-learn's standard families.
Exactly ML-2's protocol (2026-12-22_ml_followups.py): 2026-12-21, movement features only, each standardised within its
night (no labels); trained on round 1 (and nobody home #1, #2), scored on round 2, the floor marks and #33; four
classes (walking, standing, sitting, nothing seen = lying or nobody home); 20 s and 50 s windows; against the S1
four-way rule with its cuts from the training part. Defaults with a fixed random_state; only the iteration limits of
the logistic and the network are raised so that they converge. Nothing tuned.

    .venv-ml/bin/python -I phase1/analysis/2026-12-22_ml6_home_table.py FEATURES_NPZ
"""
import json, sys, warnings
from collections import Counter
import numpy as np
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.svm import SVC
warnings.filterwarnings("ignore")
Z = np.load(sys.argv[1], allow_pickle=True)          # our own feature table (2026-12-22_ml_features.py), not external data
X_all = Z["X"].astype(np.float64); NAMES = [str(n) for n in Z["names"]]; META = json.loads(str(Z["meta"])); fi = {n: i for i, n in enumerate(NAMES)}
R1 = {3, 4, 5, 6, 7, 8, 10, 11, 12, 14, 15, 29, 30}; ST21 = "2026-12-21_223210"
FAM = {"fast": ("fast_", "max_fast"), "slow": ("slow_", "max_slow"), "projection": ("proj_", "max_proj"), "structure": ("top1_", "max_top1"), "band share": ("low_",), "cross-board": ("env_",)}
MOVE = ("fast", "slow", "projection", "structure", "band share", "cross-board")
COLS = np.array([i for i, n in enumerate(NAMES) if any(n.startswith(p) for f in MOVE for p in FAM[f])])
MODELS = {"logistic": lambda: LogisticRegression(max_iter=5000), "random forest": lambda: RandomForestClassifier(random_state=0),
          "extra trees": lambda: ExtraTreesClassifier(random_state=0), "gradient boosting": lambda: HistGradientBoostingClassifier(random_state=0),
          "SVM (RBF)": lambda: SVC(random_state=0), "network (32)": lambda: MLPClassifier(hidden_layer_sizes=(32,), max_iter=5000, random_state=0)}
CL = ("walking", "standing", "sitting", "nothing seen")


def std_fit(X):
    mu, sd = np.nanmean(X, 0), np.nanstd(X, 0); sd[~np.isfinite(sd) | (sd == 0)] = 1.0; return lambda Y: np.nan_to_num((Y - mu) / sd)


def bal_acc(y, p, k): return float(np.mean([np.mean(p[y == c] == c) for c in range(k) if np.any(y == c)]))


Xn = X_all.copy()
for st in sorted({m["st"] for m in META}):
    for L in (20, 50):
        ii = np.array([i for i, m in enumerate(META) if m["st"] == st and m["L"] == L])
        if len(ii): Xn[ii] = std_fit(X_all[ii])(X_all[ii])
print("ML-6 A: ML-2's home table with scikit-learn's families (exploratory; plan 71bfa18)")
print(f"features: {len(COLS)} movement features (as ML-2)")
for L in (20, 50):
    I = np.array([i for i, m in enumerate(META) if m["st"] == ST21 and m["L"] == L]); M = [META[i] for i in I]
    y = np.array([CL.index("nothing seen" if m["act"] in ("lying", "empty") else m["act"]) for m in M])
    train = np.array([(m["sid"] in R1 and not m["mark"]) or (m["act"] == "empty" and m["sid"] in (1, 2)) for m in M]); tr, te = np.where(train)[0], np.where(~train)[0]
    X = Xn[I][:, COLS]; s = std_fit(X[tr]); out = {}
    for name, mk in MODELS.items(): out[name] = mk().fit(s(X[tr]), y[tr]).predict(s(X[te]))
    Xr = X_all[I]; f, pj = Xr[:, fi["max_fast"]], Xr[:, fi["max_proj"]]
    st_tr = pj[tr][y[tr] == 1]; si_tr = pj[tr][y[tr] == 2]; size_cut = (st_tr.min() + si_tr.max()) / 2
    e_tr = pj[tr][np.array([M[i]["act"] == "empty" for i in tr])]; pres = np.percentile(e_tr, 99)
    out["rule (S1 four-way)"] = np.array([0 if f[i] > 0.05 else (1 if pj[i] > size_cut else (2 if pj[i] > pres else 3)) for i in te])
    print(f"\n  {L} s windows: training {len(tr)} ({dict(Counter(CL[v] for v in y[tr]))}), scored {len(te)} ({dict(Counter(CL[v] for v in y[te]))})")
    print("  | model | balanced accuracy | walking | standing | sitting | nothing seen |")
    yt = y[te]
    for name, p in out.items():
        print(f"  | {name} | {bal_acc(yt, p, 4):.2f} | " + " | ".join(f"{np.mean(p[yt == c] == c):.2f}" if np.any(yt == c) else "-" for c in range(4)) + " |")
