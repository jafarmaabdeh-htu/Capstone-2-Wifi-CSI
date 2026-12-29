"""PLAN RA-2 (docs/results/2026-12-27_ra2_plan.md, a82f0b7; added after RA's outcome was seen): checks of RA's 28 of 28.
RA's procedure is imported unchanged from 2026-12-27_ra.py (features, candidates C1-C5, the inner choice). Prints only.

    .venv-ml/bin/python -I phase1/analysis/2026-12-27_ra2.py > phase1/analysis/2026-12-27_ra2_output.txt
"""
import contextlib, importlib.util, io, itertools, json, sys
from collections import Counter
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m
    with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(m)
    return m


ra = _load("ra", HERE / "2026-12-27_ra.py")
ts, bs = ra.ts, ra.bs
CLS = ra.CLS


class C6:
    """the plain rule: the registered chain with a lying answer; every cut refitted on the training trials"""
    def fit(self, R, y):
        f1 = np.array([x["F1"] for x in R]); f2 = np.array([x["F2"] for x in R]); rr = np.array([x["r"] for x in R]); y = np.array(y)
        self.walk = ra.best_cut(f1, y == "walking"); nw = f1 <= self.walk
        self.empty = ra.best_cut(f2[nw], y[nw] != "empty")
        still = nw & np.isin(y, ["standing", "sitting", "lying"])
        self.lie = ra.best_cut(f2[still], y[still] != "lying")
        ss = nw & np.isin(y, ["standing", "sitting"])
        self.sit = ra.best_cut(rr[ss], y[ss] == "standing")
        return self

    def predict(self, R):
        out = []
        for x in R:
            if x["F1"] > self.walk: out.append("walking")
            elif x["F2"] <= self.empty: out.append("empty")
            elif x["F2"] <= self.lie: out.append("lying")
            elif x["r"] <= self.sit: out.append("sitting")
            else: out.append("standing")
        return np.array(out)

    def cuts(self):
        return f"fast {self.walk:+.3f} | empty at or under {self.empty:+.1f} dB | lying at or under {self.lie:+.1f} dB | sitting r at or under {self.sit:.3f}"


def fp(name, Rtr, ytr, Rte):
    """one candidate's predictions, or None if it cannot be fitted"""
    try:
        if name == "C6": return C6().fit(Rtr, ytr).predict(Rte)
        return ra.fitpred(name, Rtr, ytr, Rte)
    except Exception as e:  # noqa: BLE001
        return None


def nested(R, y, rnd, train_rounds, test_rounds):
    """RA's improved model: the inner choice on the training rounds, then fitted on all of them and used on the test rounds"""
    tr = [i for i in range(len(y)) if rnd[i] in train_rounds]; te = [i for i in range(len(y)) if rnd[i] in test_rounds]
    if len(set(rnd[i] for i in tr)) < 2: return None, None, te
    name = ra.improved([R[i] for i in tr], [y[i] for i in tr], [rnd[i] for i in tr])
    return name, ra.fitpred(name, [R[i] for i in tr], [y[i] for i in tr], [R[i] for i in te]), te


def loro_improved(R, y, rnd):
    p = np.empty(len(y), dtype=object); names = []
    for r in (1, 2, 3, 4):
        name, pr, te = nested(R, y, rnd, {1, 2, 3, 4} - {r}, {r}); p[te] = pr; names.append(name)
    return p, names


def counts(y, p):
    y, p = np.array(y), np.array(p); per = {k: (int(np.sum((y == k) & (p == k))), int(np.sum(y == k))) for k in CLS}
    return int(np.sum(y == p)), len(y), per


def fmt(y, p):
    k, n, per = counts(y, p)
    return f"{ra.ci(k, n)}; " + ", ".join(f"{c} {a}/{b}" for c, (a, b) in per.items() if b)


def main():
    print("PLAN RA-2, added after RA's outcome was seen (plan a82f0b7). RA's procedure unchanged.\n")
    side = json.loads(ra.TODAY.read_text()); L = {e["trial"]: e for e in json.loads(ra.LIST.read_text())["trials"]}
    seg = {g["plan_step"]: g for g in side["segments"] if not g.get("deleted")}
    ids = [seg[f"BT_{n:02d}"]["id"] for n in range(1, 29)]
    segs, data, _ = ts.load(ra.TODAY, ids)
    y = [ra.KIND[L[n]["kind"]] for n in range(1, 29)]; rnd = [L[n]["round"] for n in range(1, 29)]
    R = [ra.feats(data[i][ra.TX], segs[i], 30.0, 100.0) for i in ids]

    # 1. LEAKAGE AUDIT
    print("=== 1. LEAKAGE AUDIT (code: phase1/analysis/2026-12-27_ra.py)")
    durs = [segs[i]["t_stop"] - segs[i]["t_start"] for i in ids]
    delays = [seg[f"BT_{n:02d}"].get("delay") for n in range(1, 29)]
    print(f"  - feats() (line 42): each trial's features come from its own packets between t_start + 30 s and t_start + 100 s (line 44, ts.sel);")
    print("    t_start is the recording's start (the START sound), after the start delay, so the delay never enters a feature.")
    print("    No feature uses main 2, SW_A, the list, the trial's number, its clock time or another trial.")
    print(f"  - Lengths {min(durs):.1f}-{max(durs):.1f} s: every 30-100 s and 30-120 s window is complete. Start delays {sorted(set(delays))} s: before t_start.")
    print("  - Scaling: Centroid.fit (line 96) takes the means and spreads of the rows it is given. fitpred (line 111) fits a new model")
    print("    on the training rows only. improved (line 122) refits inside each inner fold on the inner training rounds only.")
    print("    LDA's covariance and shrinkage are estimated inside fit, so on the training rows only.")
    print("  - C5: 4 + 6 = 10 features against 21 training trials of 5 classes. LDA solver lsqr with shrinkage 'auto' (Ledoit-Wolf, line 107);")
    print("    no other reduction.")
    rho = {}
    for f in ("F1", "F2", "F3", "F4"):
        rows = []
        for k in CLS:
            idx = [i for i in range(28) if y[i] == k]; v = np.array([R[i][f] for i in idx]); o = np.array(idx, float)
            rv, ro = np.argsort(np.argsort(v)), np.argsort(np.argsort(o)); rows.append(float(np.corrcoef(rv, ro)[0, 1]) if len(idx) > 2 else np.nan)
        rho[f] = rows
    print("  - Order in the session: Spearman of each feature against the trial number within each class (empty, walking, standing, sitting, lying):")
    for f, rows in rho.items(): print(f"      {f}: " + ", ".join(f"{x:+.2f}" for x in rows))

    # 2. SHUFFLE TEST
    print("\n=== 2. SHUFFLE TEST of the whole nested procedure (labels shuffled within each round)")
    p0, names0 = loro_improved(R, y, rnd); k0 = int(np.sum(np.array(p0) == np.array(y)))
    pres0 = int(np.sum((np.array(p0) == "empty") == (np.array(y) == "empty")))
    print(f"  the real labels: {k0}/28 (inner choices {names0}); presence {pres0}/28")
    rng = np.random.default_rng(20261227); runs = 1000; ks, kp = [], []
    for _ in range(runs):
        ysh = list(y)
        for r in (1, 2, 3, 4):
            idx = [i for i in range(28) if rnd[i] == r]; perm = rng.permutation(idx)
            for a, b in zip(idx, perm): ysh[a] = y[b]
        p, _ = loro_improved(R, ysh, rnd)
        ks.append(int(np.sum(np.array(p) == np.array(ysh)))); kp.append(int(np.sum((np.array(p) == "empty") == (np.array(ysh) == "empty"))))
    ks, kp = np.array(ks), np.array(kp)
    print(f"  {runs} runs, five classes right: median {np.median(ks):.0f}, 95th percentile {np.percentile(ks, 95):.0f}, largest {ks.max()}; "
          f"runs at or above {k0}: {int(np.sum(ks >= k0))} -> p = {(1 + np.sum(ks >= k0)) / (1 + runs):.4f}")
    print(f"  presence right: median {np.median(kp):.0f}, 95th percentile {np.percentile(kp, 95):.0f}, largest {kp.max()}; "
          f"runs at or above {pres0}: {int(np.sum(kp >= pres0))} -> p = {(1 + np.sum(kp >= pres0)) / (1 + runs):.4f}")
    print("  distribution of right of 28: " + ", ".join(f"{k}:{c}" for k, c in sorted(Counter(ks.tolist()).items())))
    li = [i for i in range(28) if y[i] in ("lying", "empty")]; res = []
    for swaps in itertools.product((0, 1), repeat=4):
        yl = {i: y[i] for i in li}
        for r, s in zip((1, 2, 3, 4), swaps):
            if s:
                a, b = [i for i in li if rnd[i] == r]; yl[a], yl[b] = yl[b], yl[a]
        k = 0
        for r in (1, 2, 3, 4):
            tr = [i for i in li if rnd[i] != r]; te = [i for i in li if rnd[i] == r]
            m = ra.Centroid().fit(ra.table([R[i] for i in tr], "base"), [yl[i] for i in tr]); p = m.predict(ra.table([R[i] for i in te], "base"))
            k += sum(a == yl[i] for a, i in zip(p, te))
        res.append(k)
    print(f"  lying against empty (nearest centroid, F1-F4), all 16 swaps within rounds: right of 8 = {res}; the real labels {res[0]}; "
          f"swaps at or above it: {sum(x >= res[0] for x in res)} of 16 -> exact p = {sum(x >= res[0] for x in res) / 16:.4f}")

    # 3. LESS TRAINING, FORWARD IN TIME
    print("\n=== 3. LESS TRAINING")
    for trs in ({1}, {1, 2}, {1, 2, 3}):
        tes = {1, 2, 3, 4} - trs; te = [i for i in range(28) if rnd[i] in tes]; yt = [y[i] for i in te]
        tr = [i for i in range(28) if rnd[i] in trs]
        print(f"  forward: trained on rounds {sorted(trs)}, tested on rounds {sorted(tes)} ({len(te)} trials)")
        for name in ("C1", "C2", "C3", "C4", "C5", "C6"):
            p = fp(name, [R[i] for i in tr], [y[i] for i in tr], [R[i] for i in te])
            extra = (" | cuts " + C6().fit([R[i] for i in tr], [y[i] for i in tr]).cuts()) if name == "C6" else ""
            print(f"    {name}: " + ("cannot be fitted (one example per class)" if p is None else fmt(yt, p)) + extra)
        name, p, _ = nested(R, y, rnd, trs, tes)
        print("    improved: " + ("needs at least two training rounds" if p is None else f"(chose {name}) " + fmt(yt, p)))
    for ntr in (1, 2):
        print(f"  every choice of {ntr} training round(s), pooled ({4 if ntr == 1 else 6} choices x {28 - 7 * ntr} tests):")
        for name in ("C1", "C2", "C3", "C4", "C5", "C6", "improved"):
            Y, P, bad = [], [], 0
            for trs in itertools.combinations((1, 2, 3, 4), ntr):
                tes = set((1, 2, 3, 4)) - set(trs); te = [i for i in range(28) if rnd[i] in tes]
                if name == "improved":
                    _, p, _ = nested(R, y, rnd, set(trs), tes)
                else:
                    tr = [i for i in range(28) if rnd[i] in trs]; p = fp(name, [R[i] for i in tr], [y[i] for i in tr], [R[i] for i in te])
                if p is None: bad += 1; continue
                Y += [y[i] for i in te]; P += list(p)
            print(f"    {name}: " + (fmt(Y, P) if Y else "not computable") + (f" ({bad} choices could not be fitted)" if bad else ""))

    # 4. THE PLAIN RULE, leave one round out
    print("\n=== 4. THE PLAIN RULE C6, leave one round out, cuts per fold")
    p = np.empty(28, dtype=object)
    for r in (1, 2, 3, 4):
        tr = [i for i in range(28) if rnd[i] != r]; te = [i for i in range(28) if rnd[i] == r]
        m = C6().fit([R[i] for i in tr], [y[i] for i in tr]); p[te] = m.predict([R[i] for i in te])
        print(f"    test round {r}: {m.cuts()}")
    print(f"  C6, leave one round out: {fmt(y, p)}")
    cm = Counter(zip(y, p)); print("    confusion (truth: answers): " + "; ".join(f"{t}: " + ", ".join(f"{a} {cm[(t, a)]}" for a in CLS if cm[(t, a)]) for t in CLS))
    m = C6().fit(R, y); print(f"  C6 fitted on all 28 (for the report's picture, not a test): {m.cuts()}")


if __name__ == "__main__":
    main()
