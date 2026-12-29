"""R1 (exploratory; plan docs/results/2026-12-23_r1_csibench_distance_plan.md, committed before running): distance in
public homes, CSI-Bench's walking samples at 0.5-3.5 m: order per home x device; four and three classes with no set-up
(homes or devices held out) and with one known 1.5 m walk at set-up; the same with F_p (Hu et al. 2024, as frozen for
tonight). Published held-out numbers printed beside.

    .venv-ml/bin/python -I phase1/analysis/2026-12-23_r1_csibench_distance.py CSIB_ACTIVITY_JSON
"""
import json, math, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; EXT = ROOT / "data/external/csibench_kaggle"
D4 = ["0.5", "1.5", "2.5", "3.5"]; C3 = {"0.5": "very close", "1.5": "close", "2.5": "close", "3.5": "far"}
PUBLISHED = "CSI-Bench (deep models, four classes): 77.5 % same places (86.4 % multi-task); 29.7 % new environment, 30.7 % new device, 30.3 % new user; chance 25 %"


def hampel(X, half=3, k=3.0):
    from numpy.lib.stride_tricks import sliding_window_view
    if len(X) < 2 * half + 1: return X
    W = sliding_window_view(np.pad(X, ((half, half), (0, 0)), mode="edge"), 2 * half + 1, axis=0)
    med = np.median(W, axis=-1); mad = 1.4826 * np.median(np.abs(W - med[..., None]), axis=-1)
    Y = X.copy(); bad = np.abs(X - med) > k * np.maximum(mad, 1e-12); Y[bad] = med[bad]; return Y


def fp_of(path, rate=100.0):
    import h5py
    with h5py.File(path, "r") as h: a = np.asarray(h["CSI_amps"][()], dtype=np.float64)[:, :, 0].T        # (time, subcarriers)
    keep = a.mean(0) > 0; a = a[:, keep]; n = a.shape[1]
    G = a ** 2; G = G / np.maximum(G.mean(1, keepdims=True), 1e-12); G = hampel(G)
    pairs = [(i, i + 1) for i in range(n - 1) if i != n // 2 - 1]                       # never bridge the middle (DC) pair
    P = np.array(pairs); out = []; T = len(G); w = int(2 * rate)
    for s in range(0, T - w + 1, int(rate)):
        Z = G[s:s + w] - G[s:s + w].mean(0); Z = Z / np.maximum(np.sqrt((Z ** 2).mean(0)), 1e-12)
        out.append(float(np.mean((Z[:, P[:, 0]] * Z[:, P[:, 1]]).mean(0))))
    return float(np.median(out)) if out else np.nan


def ranks(x):
    x = np.asarray(x, float); o = np.argsort(x, kind="stable"); r = np.empty(len(x)); r[o] = np.arange(len(x))
    for v in np.unique(x): m = x == v; r[m] = r[m].mean()
    return r


def spearman(x, y):
    rx, ry = ranks(x), ranks(y); rx, ry = rx - rx.mean(), ry - ry.mean(); d = math.sqrt((rx ** 2).sum() * (ry ** 2).sum())
    return float((rx * ry).sum() / d) if d > 0 else np.nan


def logodds(p): p = min(max(p, 1e-4), 1 - 1e-4); return 10 * math.log10(p / (1 - p))


def classify(train, test, key, shift=0.0, three=False):
    lab = (lambda s: C3[s["distance"]]) if three else (lambda s: s["distance"])
    cls = sorted({lab(s) for s in train})
    cen = {c: float(np.median([logodds(s[key]) for s in train if lab(s) == c])) + shift for c in cls}
    pred = [min(cen, key=lambda c: abs(cen[c] - logodds(s[key]))) for s in test]; truth = [lab(s) for s in test]
    acc = float(np.mean([p == t for p, t in zip(pred, truth)])) if test else np.nan
    bal = float(np.mean([np.mean([p == t for p, t in zip(pred, truth) if t == c]) for c in sorted(set(truth))])) if test else np.nan
    return acc, bal, len(test)


def main():
    R = [r for r in json.load(open(sys.argv[1])) if r.get("task") == "Multitask" and r.get("label") == "walking" and r.get("fast") is not None and r.get("distance") in D4]
    for r in R: r["home"] = r["building"].split()[-1]; r["fp"] = fp_of(r["path"])
    print("=" * 110); print(f"R1: DISTANCE IN PUBLIC HOMES (CSI-Bench walking at 0.5-3.5 m; {len(R)} samples, {len({r['home'] for r in R})} homes, {len({r['device'] for r in R})} devices)"); print("=" * 110)
    print(f"  {PUBLISHED}")
    keys = (("fast", "fast level"), ("slow", "slow level"), ("fp", "F_p"))
    print("\n(a) ORDER per home x device (Spearman of the measure with distance)")
    for key, name in keys:
        rhos = []
        for (h, d) in sorted({(r["home"], r["device"]) for r in R}):
            g = [r for r in R if r["home"] == h and r["device"] == d and r.get(key) is not None and np.isfinite(r[key])]
            if len({r["distance"] for r in g}) >= 3 and len(g) >= 6: rhos.append(spearman([float(r["distance"]) for r in g], [r[key] for r in g]))
        rhos = [x for x in rhos if np.isfinite(x)]
        print(f"  {name:10s}: {len(rhos)} groups; rho < 0 in {np.mean(np.array(rhos) < 0):.2f}; median rho {np.median(rhos):+.2f}")
    for key, name in keys:
        print(f"\n(b, c) CLASSES on the {name}")
        for split in ("home", "device"):
            res4, res3, resk4, resk3 = [], [], [], []
            for held in sorted({r[split] for r in R}):
                tr = [r for r in R if r[split] != held and r.get(key) is not None and np.isfinite(r[key])]
                te = [r for r in R if r[split] == held and r.get(key) is not None and np.isfinite(r[key])]
                a4 = classify(tr, te, key); a3 = classify(tr, te, key, three=True); res4.append(a4); res3.append(a3)
                if split == "home":
                    ref = float(np.median([logodds(s[key]) for s in tr if s["distance"] == "1.5"])); kk4 = []; kk3 = []
                    for dev in sorted({r["device"] for r in te}):
                        g = sorted([r for r in te if r["device"] == dev], key=lambda r: r["rec"]); setup = [r for r in g if r["distance"] == "1.5"][:1]
                        if not setup: continue
                        rest = [r for r in g if r is not setup[0]]; sh = logodds(setup[0][key]) - ref
                        kk4.append(classify(tr, rest, key, shift=sh)); kk3.append(classify(tr, rest, key, shift=sh, three=True))
                    if kk4:
                        n4 = sum(x[2] for x in kk4); resk4.append((sum(x[0] * x[2] for x in kk4) / n4, np.nan, n4)); resk3.append((float(np.mean([x[1] for x in kk3])), float(np.mean([x[1] for x in kk3])), sum(x[2] for x in kk3)))
            pool = lambda res: sum(x[0] * x[2] for x in res) / max(sum(x[2] for x in res), 1)
            print(f"  {split}s held out, no set-up: four classes {pool(res4):.2f} (per held-out {', '.join(f'{x[0]:.2f}' for x in res4)}); three classes balanced {np.mean([x[1] for x in res3]):.2f}")
            if split == "home" and resk4:
                print(f"  homes held out, one known 1.5 m walk per device at set-up: four classes {pool(resk4):.2f}; three classes balanced {np.mean([x[1] for x in resk3]):.2f}")
    both = [r for r in R if np.isfinite(r["fast"]) and np.isfinite(r["fp"])]
    print(f"\n(d) F_p against the fast level over all samples: Spearman {spearman([r['fast'] for r in both], [r['fp'] for r in both]):+.2f} ({len(both)} samples)")
    print("  median per distance (fast / F_p): " + "; ".join(f"{d} m {np.median([r['fast'] for r in R if r['distance'] == d]):+.2f} / {np.nanmedian([r['fp'] for r in R if r['distance'] == d]):+.2f}" for d in D4))


if __name__ == "__main__":
    main()
