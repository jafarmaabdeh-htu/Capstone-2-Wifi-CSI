"""Question 2, a slow-statistic room reading (exploratory; NOT the registered rule; fixed on 23 December before scoring in
addenda 2 and 3 of docs/results/2026-12-23_b3_group3_csibench_adaptation.md). Our house first, then each CSI-Bench rooms
file given (label:path), per home and band:
  (i)   the strongest link by a statistic, with the device-to-room assignment set at set-up (the permutation of the three
        links over rooms 1-3 that names the most of the first 40 % of one-person samples right, in session order, by the
        same statistic); scored on the other 60 %;
  (ii)  rule H on that statistic: each link's value ranked among that link's own values over the home's walking samples;
  (iii) a ceiling, trained in the home (logistic regression, five folds grouped by session) on the slow and projection
        statistics (the slow reading's) and, where the fast statistic exists, on fast, slow and projection (as registered).
Each of (i) and (ii) is given by the fast statistic (registered) where it exists and by the slow statistic (this reading).

    .venv-ml/bin/python -I phase1/analysis/2026-12-23_q2_slow_reading.py A2_KOFN_WINDOWS_JSON LABEL:CSIB_ROOMS_JSON [...]
"""
import itertools, json, sys
from collections import defaultdict
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
ROOM = {"1": 0, "10": 1, "100": 2}; PAIR = {"11": {0, 1}, "101": {0, 2}, "110": {1, 2}}
TAG = "not the registered rule; a slow-statistic reading fixed on 23 December before scoring"


def v(x): return -9.0 if x is None or not np.isfinite(x) else float(x)


def house(path):
    K = [w for w in json.load(open(path))["10.0"] if w["act"] == "walking" and all(w["links"].get(str(t)) for t in (1, 2, 3))]
    print("OUR HOUSE, every walking 10 s window of rooms A-C in the four sessions (boards at the doors; installation's board-to-room mapping)")
    names = ["Room C", "Room B", "Room A"]; res = defaultdict(list)
    for w in K:
        if w["truth"] not in names: continue
        for key in ("fast", "slow"):
            res[(key, "all")].append(names[int(np.argmax([v(w["links"][str(t)][key]) for t in (1, 2, 3)]))] == w["truth"])
            res[(key, w["st"])].append(res[(key, "all")][-1])
    for key, lab in (("fast", "registered rule (strongest fast statistic)"), ("slow", f"strongest slow statistic [{TAG}]")):
        print(f"  {lab}: {np.mean(res[(key, 'all')]):.2f} of {len(res[(key, 'all')])}; per session " + ", ".join(f"{st} {np.mean(res[(key, st)]):.2f}" for st in sorted({w['st'] for w in K}) if res[(key, st)]))
    print("  (the Hallway has no board: neither rule can name it)")


def homes(label, path):
    R = [r for r in json.load(open(path)) if r.get("task") == "Localization"]
    S = defaultdict(dict)
    for r in R: S[(r["building"], r["rec"])][int(r["link"]) - 1] = r
    samples = []
    for (b, rec), L in S.items():
        if len(L) != 3: continue
        samples.append(dict(home=b, sess=rec.split("|")[0], room=L[0]["room"], fast=np.array([v(L[k].get("fast")) for k in range(3)]), slow=np.array([v(L[k].get("slow")) for k in range(3)]),
                            has_fast=all(L[k].get("fast") is not None for k in range(3)), sp=np.array([v(L[k].get(s)) for k in range(3) for s in ("slow", "proj")]),
                            fsp=np.array([v(L[k].get(s)) for k in range(3) for s in ("fast", "slow", "proj")])))
    print(f"\nCSI-BENCH ROOMS, {label}")
    for home in sorted(set(s["home"] for s in samples)):
        H = [s for s in samples if s["home"] == home]; one = sorted([s for s in H if s["room"] in ROOM], key=lambda s: s["sess"]); two = [s for s in H if s["room"] in PAIR]
        if len(one) < 10 or len({s["room"] for s in one}) < 3: print(f"  {home}: not three rooms with enough one-person samples, not scored"); continue
        k = int(round(0.4 * len(one))); setup, rest = one[:k], one[k:]
        print(f"  {home}: one person {len(one)} ({len(rest)} scored), two people {len(two)}")
        for key in ("fast", "slow"):
            if key == "fast" and not all(s["has_fast"] for s in H): print("      fast statistic: none here (30 a second), so the registered rule cannot be scored"); continue
            W = np.array([s[key] for s in H if s["room"] in ROOM or s["room"] in PAIR])
            rank = lambda f: np.array([np.mean(W[:, j] <= f[j]) for j in range(3)])
            for name, fn in (("(i) strongest link", lambda f: f), ("(ii) ranks (H)", rank)):
                p = max(itertools.permutations(range(3)), key=lambda p: sum(p[int(np.argmax(fn(s[key])))] == ROOM[s["room"]] for s in setup))
                a1 = np.mean([p[int(np.argmax(fn(s[key])))] == ROOM[s["room"]] for s in rest])
                a2 = np.mean([{p[j] for j in np.argsort(fn(s[key]))[-2:]} == PAIR[s["room"]] for s in two]) if two else np.nan
                tag = "registered" if key == "fast" else TAG
                print(f"      {name} by the {key} statistic [{tag}]: one person's room {a1:.2f}; both rooms of two {a2:.2f} (assignment {p})")
        for feat, lab in (("fsp", "fast, slow, projection (registered ceiling)"), ("sp", f"slow and projection [{TAG}]")):
            if feat == "fsp" and not all(s["has_fast"] for s in H): continue
            X = np.array([s[feat] for s in one]); y = np.array([ROOM[s["room"]] for s in one]); g = np.array([s["sess"] for s in one]); pred = np.zeros(len(y), int)
            for tr, te in GroupKFold(min(5, len(set(g)))).split(X, y, g):
                if len(set(y[tr])) < 3: pred[te] = -1; continue
                mu, sd = X[tr].mean(0), X[tr].std(0) + 1e-9; pred[te] = LogisticRegression(max_iter=3000).fit((X[tr] - mu) / sd, y[tr]).predict((X[te] - mu) / sd)
            print(f"      (iii) ceiling, trained in the home on {lab}: {np.mean(pred == y):.2f}")


def main():
    print("=" * 110); print(f"QUESTION 2, A SLOW-STATISTIC ROOM READING ({TAG})"); print("=" * 110)
    house(sys.argv[1])
    for arg in sys.argv[2:]:
        label, path = arg.split(":", 1); homes(label, path)


if __name__ == "__main__":
    main()
