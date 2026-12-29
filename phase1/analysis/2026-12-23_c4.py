"""Part C4 (exploratory; plan docs/results/2026-12-23_c_plan.md, committed before any outcome): a short sit and lie at
set-up, learned on one occasion in a place and scored on another occasion there. Features: our statistics relative to
the set-up occasion's empty recording (median and robust spread), per link where there are several; a logistic regression
(balanced classes). Tasks: (a) a resting person (sitting or lying) against empty; (b) sitting against lying. Against the
place's V1 line from the same empty recording (five spreads) and, for (b), chance.

    .venv-ml/bin/python -I phase1/analysis/2026-12-23_c4.py A1_JSON B5_3DO_JSON BRESCIA_JSON [CSIBENCH_JSON]
"""
import json, sys
import numpy as np
from sklearn.linear_model import LogisticRegression
R1 = {3, 4, 5, 6, 7, 8, 10, 11, 12, 14, 15, 29, 30}


def rob(v):
    v = np.asarray(v, float); m = np.median(v); s = 1.4826 * np.median(np.abs(v - m)); return m, max(s, 1e-9)


def bal(y, p):
    y, p = np.asarray(y), np.asarray(p); cl = sorted(set(y)); return float(np.mean([np.mean(p[y == c] == c) for c in cl])) if len(cl) > 1 else np.nan


def run(name, setup, later, feats, v1keys):
    """setup / later: lists of (label, feature dict). Features relative to the set-up empty windows."""
    E = [f for l, f in setup if l == "empty"]
    if len(E) < 2: return
    st = {k: rob([f[k] for f in E]) for k in feats}
    X = lambda F: np.array([[(f[k] - st[k][0]) / st[k][1] for k in feats] for f in F])
    out = []
    # (a) resting against empty
    tr = [(l, f) for l, f in setup if l in ("empty", "sitting", "lying")]; te = [(l, f) for l, f in later if l in ("empty", "sitting", "lying")]
    if len({l for l, _ in te}) > 1 and any(l != "empty" for l, _ in tr):
        y = np.array([l != "empty" for l, _ in tr]); clf = LogisticRegression(max_iter=3000, class_weight="balanced").fit(X([f for _, f in tr]), y)
        yt = np.array([l != "empty" for l, _ in te]); p = clf.predict(X([f for _, f in te]))
        v1 = np.array([any((f[k] - st[k][0]) / st[k][1] > 5 for k in v1keys) for _, f in te])
        per = lambda pp: ", ".join(f"{lab} {int(np.sum(pp[[l == lab for l, _ in te]]))}/{sum(l == lab for l, _ in te)}" for lab in ("sitting", "lying", "empty") if any(l == lab for l, _ in te))
        out.append(f"(a) resting against empty: set-up {bal(yt, p):.2f} [{per(p)}] | empty recording only (V1) {bal(yt, v1):.2f} [{per(v1)}]")
    # (b) sitting against lying
    tr = [(l, f) for l, f in setup if l in ("sitting", "lying")]; te = [(l, f) for l, f in later if l in ("sitting", "lying")]
    if len({l for l, _ in tr}) == 2 and len({l for l, _ in te}) == 2:
        clf = LogisticRegression(max_iter=3000, class_weight="balanced").fit(X([f for _, f in tr]), [l for l, _ in tr]); p = clf.predict(X([f for _, f in te]))
        out.append(f"(b) sitting against lying: {bal(np.array([l for l, _ in te]), p):.2f} (chance 0.50; sitting {sum(l == 'sitting' for l, _ in te)}, lying {sum(l == 'lying' for l, _ in te)})")
    print(f"  {name:44s} " + (" || ".join(out) if out else "nothing to score"))


def main():
    print("=" * 120); print("C4: A SHORT SIT AND LIE AT SET-UP, scored on another occasion in the same place"); print("=" * 120)
    # our house: 21 December, round 1 against round 2; A1's 50 s windows, three links
    A = json.load(open(sys.argv[1])); H = []
    for w in A["windows"]:
        if w["st"] != "2026-12-21_223210" or w["short_empty"] or not all(w["links"].get(str(t)) for t in (1, 2, 3)): continue
        lab = {"empty": "empty"}.get(w["act"], w["act"]); rnd = "R1" if (w["seg"] in R1 or (lab == "empty" and w["seg"] in (1, 2))) else "R2"
        f = {f"{k}{t}": w["links"][str(t)][k] for t in (1, 2, 3) for k in ("fast", "slow", "proj")}
        H.append((rnd, lab, f))
    hf = [f"{k}{t}" for t in (1, 2, 3) for k in ("fast", "slow", "proj")]; hv = [f"{k}{t}" for t in (1, 2, 3) for k in ("fast", "slow")]
    for a, b in (("R1", "R2"), ("R2", "R1")):
        run(f"our house, set-up {a}, scored {b}", [(l, f) for r, l, f in H if r == a], [(l, f) for r, l, f in H if r == b], hf, hv)
    # 3DO: each day's set-up scored on each other day (B5's 20 s windows, one link)
    D = json.load(open(sys.argv[2])); days = sorted(set(w["building"] for w in D))
    for a in days:
        for b in days:
            if a == b: continue
            F = lambda d: [(w["label"], dict(fast=w["iv_fast"], slow=w["iv_slow"], proj=w["iv_proj"])) for w in D if w["building"] == d and w.get("iv_slow") is not None]
            run(f"3DO, set-up {a[4:]}, scored {b[4:]}", F(a), F(b), ["fast", "slow", "proj"], ["fast", "slow"])
    # Brescia 20 MHz, 12 July: empty captures 0-1 and sitting capture 1 as set-up; the rest scored
    B = [w for w in json.load(open(sys.argv[3])) if w["building"] == "Brescia 20 MHz" and "/12072024/" in w["rec"]]
    cap = lambda w: int(w["rec"].rsplit("capture", 1)[1])
    S = [("empty" if w["count"] == 0 else "sitting", dict(slow=w["slow"], proj=w["proj"])) for w in B if (w["count"] == 0 and cap(w) in (0, 1)) or (w["count"] == 1 and cap(w) == 1)]
    L = [("empty" if w["count"] == 0 else "sitting", dict(slow=w["slow"], proj=w["proj"])) for w in B if (w["count"] == 0 and cap(w) in (2, 3)) or (w["count"] == 1 and cap(w) in (2, 3))]
    run("Brescia 20 MHz, set-up captures, scored others", S, L, ["slow", "proj"], ["slow"])
    # CSI-Bench breathing (when downloaded): per device, early dates set-up, later dates scored
    if len(sys.argv) > 4:
        C = json.load(open(sys.argv[4])); devs = sorted(set(w["building"] for w in C))
        for d in devs:
            ws = sorted([w for w in C if w["building"] == d and w.get("slow") is not None and w.get("date")], key=lambda w: w["date"])
            dates = sorted(set(w["date"] for w in ws))
            if len(dates) < 2: continue
            cut = dates[len(dates) // 2]
            F = lambda sel: [("empty" if w["count"] == 0 else "lying", dict(slow=w["slow"], proj=w["proj"])) for w in ws if sel(w["date"])]
            run(f"{d}, early dates set-up, later dates scored", F(lambda x: x < cut), F(lambda x: x >= cut), ["slow", "proj"], ["slow"])


if __name__ == "__main__":
    main()
