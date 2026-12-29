"""Runs the project's models on its own recordings. It takes a few seconds and downloads nothing.

    python model_data/example.py                 from the feature table in this folder
    python model_data/example.py --from-files    first computes the features again from the ready files of the two sessions
                                                 (get them with: python model_data/download.py 2026-12-27 2026-12-28)

The two registered blind sessions, 27 December (28 trials) and 28 December (14 trials), Room A, yellow board alone. The
trials of 28 December are only ever tested on, except round 1 for the one-round and the combined model, as in the report.
"""
import json
import sys
import warnings

import numpy as np
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis

from csi_data import EXPORT, FEATURES, HERE, STATES, feature_table

CONSTANTS = HERE.parent / "phase1/analysis/2026-12-28_rc_stage1.json"       # the registered cuts of the fixed rules


def recompute():
    """the features of all 42 trials from the packets, by the project's own code, against the table"""
    import build_tables
    code, worst, n = build_tables.model_code(), 0.0, 0
    for session in (5, 6):
        X, _, rows = feature_table(use="blind", session_no=session)
        for x, row in zip(X, rows):
            step = dict(row, from_s=0, to_s=120, file=f"{row['session']}/seg{int(row['step']):03d}_test.npz")
            (_, again), = build_tables.features_of(step, code, 3)
            worst, n = max(worst, max(abs(again[k] - v) for k, v in zip(FEATURES, x))), n + 1
    print(f"features of {n} trials computed again from the files in {EXPORT.name}/: largest difference from the table {worst:.1e}\n")


def lda(X_train, y_train, X_test):
    warnings.filterwarnings("ignore", message="Only one sample available")  # round 1 holds some states only once
    return LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto").fit(X_train, y_train).predict(X_test)


def fixed_rules(X, rows):
    c = json.loads(CONSTANTS.read_text())["constants"]; out = []
    for x, row in zip(X, rows):
        if x[0] > 0.05: out.append("walking")                               # F1, the fast level
        elif x[1] <= c["line_db"]: out.append("empty")                      # F2, the slow level in dB
        else: out.append("standing" if float(row["r"]) > c["stand_cut"] else "sitting")
    return np.array(out)


def main():
    if "--from-files" in sys.argv: recompute()
    X5, y5, _ = feature_table(use="blind", session_no=5)                    # 27 December
    X6, y6, rows6 = feature_table(use="blind", session_no=6)                # 28 December
    first = np.array([r["round"] == "1" for r in rows6])
    answers = [("Fixed rules", 11, y6, fixed_rules(X6, rows6)),
               ("Carried-over model: LDA trained on 27 December", 10, y6, lda(X5, y5, X6)),
               ("One-round model: LDA trained on round 1 of the day", 7, y6[~first], lda(X6[first], y6[first], X6[~first])),
               ("Combined model: LDA trained on both", 6, y6[~first], lda(np.vstack([X5, X6[first]]), np.r_[y5, y6[first]], X6[~first]))]
    print("Tested on 28 December: empty, walking, standing, sitting or lying\n")
    print(f"{'Model':52s} {'right':>6s} {'report':>7s}   " + " ".join(f"{s:>9s}" for s in STATES)); same = True
    for name, report, truth, said in answers:
        k = int((truth == said).sum()); same &= k == report
        per = [f"{int((said[truth == s] == s).sum())}/{int((truth == s).sum())}" for s in STATES]
        print(f"{name:52s} {k:>3d}/{len(truth):<2d} {report:>4d}/{len(truth):<2d}   " + " ".join(f"{p:>9s}" for p in per))
    print("\nEvery number is the one in the report." if same else "\nSOMETHING DIFFERS FROM THE REPORT.")
    return 0 if same else 1


if __name__ == "__main__": sys.exit(main())
