"""Question 2, one room or two decided by the system itself (exploratory; dated addition in
docs/results/2026-12-23_q2_csibench_rooms_results.md, committed before computing): "two rooms" if the second-strongest
link's fast statistic is at least r times the strongest's; r chosen on E01 only; applied unchanged to other homes.

    .venv-ml/bin/python -I phase1/analysis/2026-12-23_q2_one_or_two_rooms.py CHOOSE_ON_JSON [SCORE_JSON]
"""
import itertools, json, sys
from collections import defaultdict
import numpy as np
ROOM = {"1": 0, "10": 1, "100": 2}; PAIR = {"11": {0, 1}, "101": {0, 2}, "110": {1, 2}}; RS = [0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]


def homes(path):
    S = defaultdict(dict)
    for r in json.load(open(path)):
        if r.get("task") == "Localization" and r.get("fast") is not None: S[(r["building"], r["rec"])][int(r["link"]) - 1] = r
    H = defaultdict(list)
    for (b, rec), L in S.items():
        if len(L) == 3: H[b].append(dict(sess=rec.split("|")[0], room=L[0]["room"], f=np.clip(np.array([L[k]["fast"] for k in range(3)]), 0, None)))
    out = {}
    for b, X in H.items():
        one = sorted([s for s in X if s["room"] in ROOM], key=lambda s: s["sess"]); two = [s for s in X if s["room"] in PAIR]
        if len(one) < 10 or len({s["room"] for s in one}) < 3: continue
        k = int(round(0.4 * len(one))); setup = one[:k]
        p = max(itertools.permutations(range(3)), key=lambda p: sum(p[int(np.argmax(s["f"]))] == ROOM[s["room"]] for s in setup))
        out[b] = dict(p=p, one=one[k:], two=two)
    return out


def score(H, r):
    res = {}
    for b, D in H.items():
        ratio = lambda f: np.sort(f)[-2] / max(np.sort(f)[-1], 1e-12)
        fs = np.mean([ratio(s["f"]) >= r for s in D["one"]])
        both = np.mean([ratio(s["f"]) >= r and {D["p"][j] for j in np.argsort(s["f"])[-2:]} == PAIR[s["room"]] for s in D["two"]]) if D["two"] else np.nan
        called2 = np.mean([ratio(s["f"]) >= r for s in D["two"]]) if D["two"] else np.nan
        res[b] = dict(fs=fs, both=both, called2=called2, bal=(called2 + 1 - fs) / 2 if D["two"] else np.nan)
    return res


def main():
    E = homes(sys.argv[1]); E = {b: D for b, D in E.items() if " E01 " in b}
    r = max(RS, key=lambda r: np.nanmean([v["bal"] for v in score(E, r).values()]))
    print(f"r chosen on E01: {r}")
    for name, H in (("E01 (where r was chosen)", E),) + ((("other homes (scored with r unchanged)", {b: D for b, D in homes(sys.argv[2]).items() if " E01 " not in b}),) if len(sys.argv) > 2 else ()):
        for b, v in score(H, r).items():
            print(f"  {name}: {b}: one walker called two rooms {v['fs']:.2f} ({len(H[b]['one'])}); two walkers called two rooms {v['called2']:.2f}, with both rooms right {v['both']:.2f} ({len(H[b]['two'])}); balanced one/two {v['bal']:.2f}")


if __name__ == "__main__":
    main()
