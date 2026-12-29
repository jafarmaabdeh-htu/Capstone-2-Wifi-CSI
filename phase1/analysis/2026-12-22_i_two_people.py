"""I (exploratory, a FORECAST, not a measurement): people counting by adding one-person recordings. Read-only.

For small movements the amplitude changes add, so a two-person window is approximated by adding the fluctuations of two
one-person windows (per link and subcarrier: the per-packet normalised amplitude on a 100 Hz grid, mean removed). The
noise is added twice (pessimistic by up to 3 dB); shadowing between people is ignored. Feature per link: the power of the
fluctuation in 0.08-10 Hz, averaged over the 107 subcarriers (powers of independent sources add). Each window's
noise is estimated from its own 20-40 Hz floor (times the empty house's ratio of band to floor power), so a
change of a link's noise level between recordings (white's state changes) does not enter.
Room patterns: the median noise-free feature vector of the pattern walks of each room. A window is written as a
non-negative mix of the three room patterns (NNLS); the count is the number of rooms with a clear share:
 absolute: share >= 0.25 of that room's typical walker;   relative: share >= 0.2 of the largest share.
Honest protocol: patterns from one half of the walks, test sums from the other half only, both directions
(Part 1 walks -> Part 2 sums; Part 2 walks -> Part 1 sums). Tonight's session, 50 s windows from 10 s after each start.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_i_two_people.py TRACE_DIR CACHE_DIR
"""
import importlib.util
import itertools
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
import ampcache  # noqa: E402

spec = importlib.util.spec_from_file_location("nt", ROOT / "phase1/analysis/2026-12-22_night_tracker_rule.py")
nt = importlib.util.module_from_spec(spec); spec.loader.exec_module(nt)
STAMP = "2026-12-21_223210"; ROOMS = ("Room A", "Room B", "Room C"); LINK = {"Room C": 0, "Room B": 1, "Room A": 2}
N = 5000; FREQ = np.fft.rfftfreq(N, 0.01); BAND = (FREQ >= 0.08) & (FREQ <= 10.0); FLOOR = (FREQ >= 20.0) & (FREQ <= 40.0)
KEEP = BAND | FLOOR; KB, KF = BAND[KEEP], FLOOR[KEEP]


def spectrum(c, a):
    out = []
    for tx in (1, 2, 3):
        t, _, _, amp = ampcache.window(c, tx, a - 0.05, a + 50.05)
        g = a + np.arange(N) * 0.01; X = np.empty((N, amp.shape[1]))
        for k in range(amp.shape[1]):
            X[:, k] = np.interp(g, t, amp[:, k])
        X -= X.mean(0); out.append(np.fft.rfft(X, axis=0)[KEEP])
    return out                                                   # 3 x (bins, 107) complex


def powers(specs):
    """Per link: (power in 0.08-10 Hz, power in the 20-40 Hz floor band) of the summed fluctuation, mean over subcarriers."""
    S = [sum(s[k] for s in specs) for k in range(3)]
    return np.array([[np.mean(np.sum(np.abs(x[KB]) ** 2, 0)), np.mean(np.sum(np.abs(x[KF]) ** 2, 0))] for x in S]) / N ** 2


R = None                                                         # per link: empty-house ratio of band power to floor power


def feat(specs):
    """Noise-free motion power per link: band power minus the noise expected from the window's own 20-40 Hz floor."""
    P = powers(specs)
    return P[:, 0] - R * P[:, 1]


def nnls3(W, y):
    best = (np.inf, np.zeros(3))
    for r in range(1, 4):
        for S in itertools.combinations(range(3), r):
            s, *_ = np.linalg.lstsq(W[:, S], y, rcond=None)
            if (s >= 0).all():
                full = np.zeros(3); full[list(S)] = s; res = np.sum((W @ full - y) ** 2)
                if res < best[0]:
                    best = (res, full)
    return best[1]


def main():
    tdir, cache = Path(sys.argv[1]), Path(sys.argv[2])
    d = nt.load(tdir / f"rawtrace_{STAMP}.npz"); c = ampcache.load(cache, STAMP)
    _, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{STAMP}_session.json")
    ok = [g for g in segs if g["kind"] == "teach" and g["id"] not in rep and g["place"] in ROOMS]
    walk = {1: [g for g in ok if g["act"] == "walking" and not g.get("mark")], 2: [g for g in ok if g["act"] == "walking" and g.get("mark")]}
    stand = {1: [g for g in ok if g["act"] == "standing" and not g.get("mark")], 2: [g for g in ok if g["act"] == "standing" and g.get("mark")]}
    empty = [(g, g["t_start"] + 50 * i) for g in segs if g["kind"] in ("baseline", "test") for i in range(6)]
    print("walks: part 1 " + ", ".join(f"#{g['id']} {g['place'][-1]}" for g in walk[1]) + "; part 2 " + ", ".join(f"#{g['id']} {g['place'][-1]}" for g in walk[2]))
    SP = {}
    for g in walk[1] + walk[2] + stand[1] + stand[2]:
        SP[g["id"]] = spectrum(c, g["t_start"] + 10)
    E = [spectrum(c, a) for _, a in empty]
    global R
    R = np.median([powers([e])[:, 0] / powers([e])[:, 1] for e in E], 0); noise = np.zeros(3)
    print("empty house: band power / floor power per link " + "/".join(f"{v:.2f}" for v in R) + "; each window's noise is taken from its own 20-40 Hz floor")
    print("check, empty windows after removing their own noise (should be about 0): median " + "/".join(f"{v:+.1e}" for v in np.median([feat([e]) for e in E], 0)))
    for direction, (pat_part, test_part) in {"patterns part 1 -> test part 2": (1, 2), "patterns part 2 -> test part 1": (2, 1)}.items():
        W = np.column_stack([np.median([feat([SP[g["id"]]]) - noise for g in walk[pat_part] if g["place"] == r], 0) for r in ROOMS])
        print(f"\n{direction}. Room patterns (columns A/B/C, rows TX1/TX2/TX3, noise removed):")
        for k in range(3):
            print("   TX%d " % (k + 1) + " ".join(f"{W[k, j]:9.2e}" for j in range(3)))
        tw = walk[test_part]; ts = stand[test_part]; rng = np.random.default_rng(5)
        scenes = []
        for g in tw:                                                         # one walker, with an empty window added (fair control)
            scenes.append(("1 walker", {g["place"]}, [SP[g["id"]], E[rng.integers(len(E))]], 2, g["place"]))
        for g1, g2 in itertools.combinations(tw, 2):
            if g1["place"] != g2["place"]:
                scenes.append(("2 walkers, 2 rooms", {g1["place"], g2["place"]}, [SP[g1["id"]], SP[g2["id"]]], 2, None))
            else:
                scenes.append(("2 walkers, same room", {g1["place"]}, [SP[g1["id"]], SP[g2["id"]]], 2, g1["place"]))
        for g1, g2, g3 in itertools.combinations(tw, 3):
            if len({g1["place"], g2["place"], g3["place"]}) == 3:
                scenes.append(("3 walkers, 3 rooms", set(ROOMS), [SP[g1["id"]], SP[g2["id"]], SP[g3["id"]]], 3, None))
        for g in ts:
            scenes.append(("1 standing", {g["place"]}, [SP[g["id"]], E[rng.integers(len(E))]], 2, g["place"]))
            for w in tw:
                if w["place"] != g["place"]:
                    scenes.append(("walker + standing elsewhere", {w["place"], g["place"]}, [SP[w["id"]], SP[g["id"]]], 2, g["place"]))
        rows = []
        for name, truth, specs, m, extra in scenes:
            y = feat(specs) - m * noise; s = nnls3(W, y)
            rows.append((name, truth, s, extra))
        for mode in ("absolute", "relative"):
            print(f"  count rule {mode}:")
            for name in ("1 walker", "2 walkers, 2 rooms", "3 walkers, 3 rooms", "2 walkers, same room", "1 standing", "walker + standing elsewhere"):
                rr = [r for r in rows if r[0] == name]
                if not rr:
                    continue
                named = []
                for _, truth, s, extra in rr:
                    clear = s >= (0.25 if mode == "absolute" else 0.2 * max(s.max(), 1e-12))
                    named.append({ROOMS[j] for j in range(3) if clear[j]})
                cnt = Counter(len(x) for x in named)
                exact = sum(x == t for x, (_, t, _, _) in zip(named, rr))
                txt = f"    {name:28s} n={len(rr):3d}: rooms counted " + ", ".join(f"{k}: {v}" for k, v in sorted(cnt.items())) + f"; exactly the true rooms {exact}/{len(rr)}"
                if name == "walker + standing elsewhere":
                    txt += f"; the standing person's room named {sum(r[3] in x for x, r in zip(named, rr))}/{len(rr)}"
                if name == "1 standing":
                    txt += f"; named {sum(r[3] in x for x, r in zip(named, rr))}/{len(rr)}"
                print(txt)
        one = [r[2].sum() for r in rows if r[0] == "1 walker"]; two = [r[2].sum() for r in rows if r[0] == "2 walkers, same room"]
        if one and two:
            a = np.mean([(t > o) + 0.5 * (t == o) for t in two for o in one])
            print(f"  same room: total share, 2 walkers vs 1 walker (+ empty): AUC {a:.2f} (n = {len(two)} vs {len(one)}); medians {np.median(two):.2f} vs {np.median(one):.2f}")


if __name__ == "__main__":
    main()
