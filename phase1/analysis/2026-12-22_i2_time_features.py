"""I2 (exploratory, a FORECAST): people count from TIME instead of averages, inside the same simulation as I (one-person
recordings added; patterns are not needed here, so all walks are test material, still never summed with themselves).
Per link, the 0.08-10 Hz fluctuation of the summed window is brought back to time and its power taken per second
(mean over subcarriers), 50 seconds per window.
 1. Independent time courses across links: the 3 x 3 correlation over time of log per-second power; scores: the mean
    pairwise correlation (lower = more independent sources) and the second eigenvalue's share. One walker (+ an empty
    window, the doubled-noise control) against two walkers in two rooms; two against three.
 2. Quiet moments: per second, the motion power summed over the links (noise taken from each window's own 20-40 Hz
    floor); scores: 10th percentile / median of the per-second power, and the share of seconds under the window's own
    noise level x 2. Two walkers in the same room against one walker (+ empty).

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_i2_time_features.py TRACE_DIR CACHE_DIR
"""
import importlib.util
import itertools
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("ip", ROOT / "phase1/analysis/2026-12-22_i_two_people.py")
ip = importlib.util.module_from_spec(spec); spec.loader.exec_module(ip)
nt, ampcache = ip.nt, ip.ampcache


def per_second(specs):
    """Per link: per-second band power (50 values) and the window's floor power per second (scalar)."""
    out, floors = [], []
    for k in range(3):
        S = sum(s[k] for s in specs); full = np.zeros((ip.N // 2 + 1, S.shape[1]), complex)
        full[ip.KEEP] = np.where(ip.KB[:, None], S, 0); x = np.fft.irfft(full, n=ip.N, axis=0)          # band 0.08-10 Hz
        full2 = np.zeros_like(full); full2[ip.KEEP] = np.where(ip.KF[:, None], S, 0); y = np.fft.irfft(full2, n=ip.N, axis=0)
        p = (x ** 2).mean(1).reshape(50, 100).mean(1); out.append(p); floors.append((y ** 2).mean())
    return np.array(out), np.array(floors)


def auc(pos, neg):
    return float(np.mean([(p > n) + 0.5 * (p == n) for p in pos for n in neg]))


def main():
    tdir, cache = Path(sys.argv[1]), Path(sys.argv[2])
    d = nt.load(tdir / f"rawtrace_{ip.STAMP}.npz"); c = ampcache.load(cache, ip.STAMP)
    _, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{ip.STAMP}_session.json")
    walks = [g for g in segs if g["kind"] == "teach" and g["id"] not in rep and g["place"] in ip.ROOMS and g["act"] == "walking"]
    empty = [g["t_start"] + 50 * i for g in segs if g["kind"] in ("baseline", "test") for i in range(6)]
    SP = {g["id"]: ip.spectrum(c, g["t_start"] + 10) for g in walks}; E = [ip.spectrum(c, a) for a in empty]
    ratio = np.median([ip.powers([e])[:, 0] / ip.powers([e])[:, 1] for e in E], 0)                 # band / floor, empty house
    rng = np.random.default_rng(11)

    def scores(specs):
        P, fl = per_second(specs); L = np.log(P)
        C = np.corrcoef(L); iu = np.triu_indices(3, 1); ev = np.sort(np.linalg.eigvalsh(C))[::-1]
        motion = np.clip(P - (ratio * fl)[:, None] * (ip.N // 2) / (ip.N // 2), 0, None).sum(0)   # noise-removed power, summed over links
        noise = (ratio * fl).sum()
        return dict(meancorr=float(np.mean(C[iu])), ev2=float(ev[1] / ev.sum()), q10=float(np.percentile(motion, 10) / max(np.median(motion), 1e-12)),
                    quiet=float(np.mean(P.sum(0) < 2 * noise)))
    one = [scores([SP[g["id"]], E[rng.integers(len(E))]]) | {"room": g["place"]} for g in walks]
    two = [scores([SP[a["id"]], SP[b["id"]]]) for a, b in itertools.combinations(walks, 2) if a["place"] != b["place"]]
    three = [scores([SP[a["id"]], SP[b["id"]], SP[x["id"]]]) for a, b, x in itertools.combinations(walks, 3) if len({a["place"], b["place"], x["place"]}) == 3]
    same = [scores([SP[a["id"]], SP[b["id"]]]) for a, b in itertools.combinations(walks, 2) if a["place"] == b["place"]]
    print(f"scenes: one walker {len(one)}, two in two rooms {len(two)}, three in three rooms {len(three)}, two in the same room {len(same)}")
    print("1. correlation of the three links' per-second log power over 50 s")
    for room in ip.ROOMS:
        v = [s["meancorr"] for s in one if s["room"] == room]
        print(f"   one real walker in {room} (+ empty): mean pairwise correlation median {np.median(v):+.2f} (range {min(v):+.2f} to {max(v):+.2f})")
    print(f"   two walkers in two rooms: median {np.median([s['meancorr'] for s in two]):+.2f}; three in three rooms: median {np.median([s['meancorr'] for s in three]):+.2f}")
    print(f"   AUC two-rooms vs one (lower mean correlation = two): {auc([-s['meancorr'] for s in two], [-s['meancorr'] for s in one]):.2f}; "
          f"second eigenvalue share: {auc([s['ev2'] for s in two], [s['ev2'] for s in one]):.2f}")
    print(f"   AUC three vs two: mean correlation {auc([-s['meancorr'] for s in three], [-s['meancorr'] for s in two]):.2f}; second eigenvalue {auc([s['ev2'] for s in three], [s['ev2'] for s in two]):.2f}")
    print("2. quiet moments, two walkers in the same room against one walker (+ empty)")
    print(f"   10th percentile / median of per-second motion: one {np.median([s['q10'] for s in one]):.2f}, two {np.median([s['q10'] for s in same]):.2f}; AUC (higher = two) {auc([s['q10'] for s in same], [s['q10'] for s in one]):.2f}")
    print(f"   share of quiet seconds (under twice the noise): one {np.median([s['quiet'] for s in one]):.2f}, two {np.median([s['quiet'] for s in same]):.2f}; AUC (lower = two) {auc([-s['quiet'] for s in same], [-s['quiet'] for s in one]):.2f}")


if __name__ == "__main__":
    main()
