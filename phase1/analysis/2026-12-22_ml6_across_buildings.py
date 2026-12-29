"""ML-6 B (exploratory; plan 71bfa18): trained models across buildings. S23's windows (ours, 3DO, Wallhack1.8k), 16
window statistics on one link (ours: the link with the largest plain slow value); walking against empty, and a person
against empty; leave one building out (primary), every ordered pair, and inside each building (five folds grouped by
recording); three versions of the features (raw; standardised per building with all its windows, no labels; relative
to the building's baseline windows); four families (scikit-learn defaults, fixed random_state; only the iteration
limits raised to converge); beside the fixed rule (best link's fast statistic above 0.05) and V1 with the labelled
baseline. Baseline windows are never scored.

    .venv-ml/bin/python -I phase1/analysis/2026-12-22_ml6_across_buildings.py S23_WINDOWS.json V1_THRESHOLDS.json OUT.json
"""
import json, sys, warnings
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
warnings.filterwarnings("ignore")
DS = ("ours", "3DO", "Wallhack"); BASE_OURS = {"2026-12-20_013941 #1", "2026-12-20_020702 #2", "2026-12-20_222340 #1", "2026-12-21_223210 #1"}
FEAT = ["fast", "z fast", "slow", "z slow", "projection", "z projection", "slow, trend removed", "slow, 0.1 Hz", "slow, 0.2 Hz",
        "log power 0-0.05 Hz", "log power 0.05-0.2 Hz", "log power 0.2-2 Hz", "trend share", "step share", "projection log power 0-0.05 Hz", "projection trend share"]
MODELS = {"logistic": lambda: LogisticRegression(max_iter=5000), "gradient boosting": lambda: HistGradientBoostingClassifier(random_state=0),
          "SVM (RBF)": lambda: SVC(random_state=0), "network (32)": lambda: MLPClassifier(hidden_layer_sizes=(32,), max_iter=5000, random_state=0)}


def features(l):
    p, q, s, sp = l["plain"], l["proj"], l["shape"], l["shape_proj"]
    return [l["fast"], l["zf"], p["reg"][0], p["reg"][1], q["reg"][0], q["reg"][1], p["a"][0], p["b"][0], p["c"][0],
            np.log10(max(s["dens"]["0-0.05"], 1e-6)), np.log10(max(s["dens"]["0.05-0.2"], 1e-6)), np.log10(max(s["dens"]["0.2-2"], 1e-6)), s["trend"], s["step"],
            np.log10(max(sp["dens"]["0-0.05"], 1e-6)), sp["trend"]]


def load(path, v1path):
    R = [r for r in json.loads(open(path).read()) if r["links"]]; V1 = json.loads(open(v1path).read()); rows = []
    for r in R:
        w = r["w"]; l = max(r["links"].values(), key=lambda l: l["plain"]["reg"][0])
        if w["ds"] == "ours": base = w["rec"] in BASE_OURS; pk = "ours|" + w["rec"].split(" #")[0]
        elif w["ds"] == "3DO": base = w["rec"].endswith("/b1"); pk = "3DO|" + w["rec"].split("/")[0]
        else: base = w["rec"].endswith("/b1") and w["b"] <= 330.0 + 1e-9; pk = "Wallhack|" + "/".join(w["rec"].split("/")[:2])
        bf = max(x["fast"] for x in r["links"].values()); bs = max(x["plain"]["reg"][0] for x in r["links"].values()); th = V1[pk]
        v1p = (bf > th["fast"]) or (bs > th["slow"])
        rows.append(dict(ds=w["ds"], rec=w["rec"], lab=w["lab"], base=bool(base), x=features(l), rule=bf > 0.05, v1_present=bool(v1p), v1_walk=bool(v1p and bf > 0.05)))
    return rows


def version(rows, v):
    X = np.array([r["x"] for r in rows], dtype=float); out = X.copy()
    if v == "raw": return out
    for ds in DS:
        m = np.array([r["ds"] == ds for r in rows])
        if v == "per building":
            mu, sd = X[m].mean(0), X[m].std(0); sd[sd == 0] = 1; out[m] = (X[m] - mu) / sd
        else:
            b = m & np.array([r["base"] for r in rows]); med = np.median(X[b], 0); mad = 1.4826 * np.median(np.abs(X[b] - med), 0)
            sdb = X[b].std(0); mad = np.where(mad > 0, mad, np.where(sdb > 0, sdb, 1.0)); out[m] = (X[m] - med) / mad
    return out


def score(model, Xtr, ytr, Xte):
    clf = make_pipeline(StandardScaler(), model()).fit(Xtr, ytr); p = clf.predict(Xte)
    s = clf.decision_function(Xte) if hasattr(clf, "decision_function") else clf.predict_proba(Xte)[:, 1]
    return p, s


def metrics(y, p, s):
    ba = balanced_accuracy_score(y, p); auc = roc_auc_score(y, s) if len(set(y)) == 2 else np.nan; return ba, auc


def main():
    rows = load(sys.argv[1], sys.argv[2]); res = {}
    print("ML-6 B (exploratory; plan 71bfa18): models across buildings")
    for ds in DS:
        sel = [r for r in rows if r["ds"] == ds]; print(f"  {ds}: {len(sel)} windows ({sum(r['base'] for r in sel)} baseline windows, never scored); " + ", ".join(f"{lab} {sum(r['lab'] == lab for r in sel)}" for lab in sorted({r['lab'] for r in sel})))
    for task in ("walking against empty", "person against empty"):
        T = [r for r in rows if (r["lab"] in ("walking", "empty")) or task == "person against empty"]; y = np.array([int(r["lab"] != "empty") for r in T])
        dsa = np.array([r["ds"] for r in T]); base = np.array([r["base"] for r in T]); recs = np.array([r["rec"] for r in T])
        print(f"\n=== {task}")
        for ds in DS:
            te = (dsa == ds) & ~base; yt = y[te]
            pr = np.array([r["rule"] for r in T])[te]; pv = np.array([r["v1_walk"] if task.startswith("walking") else r["v1_present"] for r in T])[te]
            print(f"  {ds}: scored {te.sum()} (person {yt.sum()}, empty {(1 - yt).sum()}); fixed rule (fast > 0.05) {balanced_accuracy_score(yt, pr):.2f}; V1 labelled {balanced_accuracy_score(yt, pv):.2f}")
        for v in ("raw", "per building", "baseline-relative"):
            X = version(T, v); print(f"  -- features {v}")
            for name, mk in MODELS.items():
                cells = []
                for ds in DS:
                    te = (dsa == ds) & ~base; tr = dsa != ds
                    p, s = score(mk, X[tr], y[tr], X[te]); ba, auc = metrics(y[te], p, s)
                    ins = np.where(dsa == ds)[0]; P = np.full(len(T), -1); Sc = np.full(len(T), np.nan)
                    for a, b in GroupKFold(n_splits=5).split(ins, y[ins], recs[ins]):
                        tri, tei = ins[a], ins[b]
                        if len(set(y[tri])) < 2: continue
                        p2, s2 = score(mk, X[tri], y[tri], X[tei]); P[tei] = p2; Sc[tei] = s2
                    m = te & (P >= 0); bai, auci = metrics(y[m], P[m], Sc[m])
                    pairs = []
                    for other in DS:
                        if other == ds: continue
                        p3, s3 = score(mk, X[dsa == other], y[dsa == other], X[te]); pairs.append((other, balanced_accuracy_score(y[te], p3)))
                    res[(task, v, name, ds)] = dict(lobo=ba, auc=auc, inside=bai, inside_auc=auci, pairs=pairs)
                    cells.append(f"{ds} {ba:.2f} (AUC {auc:.2f}; inside {bai:.2f}, gap {bai - ba:+.2f}; from " + ", ".join(f"{o} {b:.2f}" for o, b in pairs) + ")")
                print(f"     {name:18s} " + " | ".join(cells))
    best = {v: np.mean([res[(t, v, n, d)]["lobo"] for t in ("walking against empty", "person against empty") for n in MODELS for d in DS]) for v in ("raw", "per building", "baseline-relative")}
    print("\n  mean leave-one-building-out balanced accuracy over the four families, both tasks and three buildings: " + ", ".join(f"{v} {b:.3f}" for v, b in best.items())
          + f" -> works best: {max(best, key=best.get)}")
    gap = {v: np.mean([res[(t, v, n, d)]["inside"] - res[(t, v, n, d)]["lobo"] for t in ("walking against empty", "person against empty") for n in MODELS for d in DS]) for v in best}
    print("  mean gap (inside minus leave-one-out): " + ", ".join(f"{v} {g:+.3f}" for v, g in gap.items()))
    json.dump(dict(best=max(best, key=best.get), means=best), open(sys.argv[3], "w"))


if __name__ == "__main__":
    main()
