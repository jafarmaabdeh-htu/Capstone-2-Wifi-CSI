"""Question 2 on CSI-Bench's three-room homes (exploratory; fixed before scoring in aba3339 and its addendum 5694bd2).
Each sample holds three device links. Per home and band:
  (i)   our untrained room rule: the room is the link with the strongest fast statistic;
  (ii)  rule H's idea, label-free: each link's fast statistic ranked among that link's own values over the home's walking
        samples, and the room is the link with the highest rank;
  both with the device-to-room assignment set at set-up: the permutation of the three links over rooms 1-3 that names
  the most of the first 40 % of one-person samples (in session order) right; scored on the other 60 %;
  (iii) an UPPER BOUND, not our method: a logistic regression on the three links' fast, slow and projection statistics,
        trained in the same home, five folds grouped by recording session.
One person: the room named (chance 1/3). Two people in two rooms: both rooms from the two strongest links (chance 1/3).

    .venv-ml/bin/python -I phase1/analysis/2026-12-23_q2_csibench_rooms.py CSIB_FEATURES_JSON
"""
import itertools, json, sys
from collections import defaultdict
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
ROOM = {"1": 0, "10": 1, "100": 2}; PAIR = {"11": {0, 1}, "101": {0, 2}, "110": {1, 2}}


def main():
    R = [r for r in json.load(open(sys.argv[1])) if r.get("task") == "Localization" and r.get("fast") is not None]
    S = defaultdict(dict)
    for r in R: S[(r["building"], r["rec"])][int(r["link"]) - 1] = r
    samples = []
    for (b, rec), L in S.items():
        if len(L) != 3: continue
        r0 = L[0]; sess = rec.split("|")[0]
        samples.append(dict(home=b, rec=rec, sess=sess, room=r0["room"], f=np.array([L[k]["fast"] for k in range(3)]),
                            x=np.array([L[k][s] if L[k].get(s) is not None else 0.0 for k in range(3) for s in ("fast", "slow", "proj")])))
    print("=" * 110); print("QUESTION 2 ON CSI-BENCH'S THREE-ROOM HOMES (three links per sample)"); print("=" * 110)
    tot = defaultdict(list)
    for home in sorted(set(s["home"] for s in samples)):
        H = [s for s in samples if s["home"] == home]; one = sorted([s for s in H if s["room"] in ROOM], key=lambda s: s["sess"]); two = [s for s in H if s["room"] in PAIR]
        if len(one) < 10: print(f"  {home}: only {len(one)} one-person samples, not scored"); continue
        k = int(round(0.4 * len(one))); setup, rest = one[:k], one[k:]
        walk = [s["f"] for s in H if s["room"] in ROOM or s["room"] in PAIR]; W = np.array(walk)
        rank = lambda f: np.array([np.mean(W[:, j] <= f[j]) for j in range(3)])
        def best_perm(score_fn):
            return max(itertools.permutations(range(3)), key=lambda p: sum(p[int(np.argmax(score_fn(s["f"])))] == ROOM[s["room"]] for s in setup))
        out = {}
        for name, fn in (("(i) strongest link", lambda f: f), ("(ii) ranks (H)", rank)):
            p = best_perm(fn)
            acc1 = np.mean([p[int(np.argmax(fn(s["f"])))] == ROOM[s["room"]] for s in rest])
            acc2 = np.mean([{p[j] for j in np.argsort(fn(s["f"]))[-2:]} == PAIR[s["room"]] for s in two]) if two else np.nan
            out[name] = (acc1, acc2, p); tot[name + " one"].append(acc1); tot[name + " two"].append(acc2)
        # (iii) upper bound: trained in the same home, folds grouped by session
        X = np.array([s["x"] for s in one]); y = np.array([ROOM[s["room"]] for s in one]); g = np.array([s["sess"] for s in one]); pred = np.zeros(len(y), int)
        nf = min(5, len(set(g)))
        if nf >= 2 and len(set(y)) == 3:
            for tr, te in GroupKFold(nf).split(X, y, g):
                if len(set(y[tr])) < 3: pred[te] = -1; continue
                m = LogisticRegression(max_iter=3000).fit((X[tr] - X[tr].mean(0)) / (X[tr].std(0) + 1e-9), y[tr]); pred[te] = m.predict((X[te] - X[tr].mean(0)) / (X[tr].std(0) + 1e-9))
            ub = float(np.mean(pred == y)); tot["(iii) upper bound"].append(ub)
        else: ub = np.nan
        print(f"  {home:34s} one person: {len(one)} ({len(rest)} scored), two people: {len(two)}")
        for name, (a1, a2, p) in out.items(): print(f"      {name:20s}: one person's room {a1:.2f}, both rooms of two {a2:.2f} (assignment {p})")
        print(f"      (iii) upper bound, trained in the home: one person's room {ub:.2f}")
    print("\n  MEAN OVER HOMES (chance 0.33): " + "; ".join(f"{k} {np.nanmean(v):.2f} ({len(v)})" for k, v in tot.items()))


if __name__ == "__main__":
    main()
