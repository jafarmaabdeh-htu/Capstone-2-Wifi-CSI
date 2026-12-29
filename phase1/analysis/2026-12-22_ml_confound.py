"""ML stage 3 (exploratory): are the models' lying detections real movement, or level and gain features that drift with
the hour? Feature groups: movement (fast, slow, proj, top1, low, the envelope correlations, the maxima), size (lvar,
lwhite), level and gain (rssi, rssi_sd, loss, upper). T2 (activity, 2026-12-21, whole steps held out) with each group
set; the level features' class means and their relation to the clock; lying against each nobody-home recording alone.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_ml_confound.py FEATURES_NPZ
"""
import importlib.util, json, sys
from datetime import datetime
from pathlib import Path
import numpy as np
spec = importlib.util.spec_from_file_location("mlm", Path(__file__).parent / "2026-12-22_ml_models.py")
src = (Path(__file__).parent / "2026-12-22_ml_models.py").read_text(); head = src.split("fi = {n: i for i, n in enumerate(NAMES)}")[0]
G = {"__name__": "mlm"}; sys_argv = sys.argv; exec(compile(head, "ml_models_head", "exec"), G)
NAMES, X_all, META = G["NAMES"], G["X_all"], G["META"]; sel, group_folds, run_task, bal_acc, auc, MODELS = G["sel"], G["group_folds"], G["run_task"], G["bal_acc"], G["auc"], G["MODELS"]
fam = lambda n: n.split("_")[0] if not n.startswith("max_") and not n.startswith("env_") else ("max" if n.startswith("max_") else "env")
MOVE = [i for i, n in enumerate(NAMES) if fam(n) in ("fast", "slow", "proj", "top1", "low", "env", "max")]
SIZE = [i for i, n in enumerate(NAMES) if fam(n) in ("lvar", "lwhite")]
LEVEL = [i for i, n in enumerate(NAMES) if fam(n) in ("rssi", "loss", "upper")] + [i for i, n in enumerate(NAMES) if n.startswith("rssi_sd")]
LEVEL = sorted(set(LEVEL))
CL2 = ("walking", "standing", "sitting", "lying", "empty")
sub = {k: MODELS[k] for k in ("logistic", "naive Bayes", "forest")}
for L in (20, 50):
    I = sel(L, st="2026-12-21_223210"); M = [META[i] for i in I]; X = X_all[I]; y = np.array([CL2.index(m["act"]) for m in M]); folds = group_folds([f"{m['sid']}" for m in M], y, nf=8)
    print(f"\nT2 activity, 21 Dec, {L} s windows, steps held out: recall per class (walking / standing / sitting / lying / nobody home) and balanced accuracy")
    for gname, cols in (("movement only", MOVE), ("movement + size", MOVE + SIZE), ("level and gain only", LEVEL), ("all", list(range(len(NAMES))))):
        out = run_task("", None, X, y, CL2, folds, models=sub, feat_idx=np.array(cols), report=False)
        print(f"  {gname:20s}: " + "; ".join(f"{m} {bal_acc(y, p, 5):.2f} (" + "/".join(f"{np.mean(p[y == c] == c):.2f}" for c in range(5)) + ")" for m, p in out.items()))
I = sel(20, st="2026-12-21_223210"); M = [META[i] for i in I]; X = X_all[I]; act = np.array([m["act"] for m in M]); clock = np.array([m["a"] for m in M]); sid = np.array([m["sid"] for m in M])
fi = {n: i for i, n in enumerate(NAMES)}
print("\nlevel and gain features by class, 21 Dec (20 s windows, median), and their rank correlation with the clock inside each class")
def spear(a, b): ra = np.argsort(np.argsort(a)); rb = np.argsort(np.argsort(b)); return float(np.corrcoef(ra, rb)[0, 1])
for f in ("rssi_sd_y", "upper_w", "lwhite_o", "rssi_w", "upper_y", "rssi_sd_o", "lwhite_y"):
    j = fi[f]; line = []
    for a in CL2:
        v = X[act == a, j]; line.append(f"{a} {np.median(v):+.3f}")
    nonly = act != "empty"
    print(f"  {f:10s}: " + ", ".join(line) + f" | with the clock, person windows {spear(X[nonly, j], clock[nonly]):+.2f}")
print("\nlying against each nobody-home recording alone (AUC; 0.5 = no information)")
for f in ("rssi_sd_y", "upper_w", "lwhite_o", "max_proj", "max_slow"):
    j = fi[f]; ly = X[act == "lying", j]
    print(f"  {f:10s}: " + ", ".join(f"vs #{s} ({datetime.fromtimestamp(clock[sid == s].min()).strftime('%H:%M')}) {auc(ly, X[(act == 'empty') & (sid == s), j]):.2f}" for s in sorted(set(sid[act == 'empty']))))
