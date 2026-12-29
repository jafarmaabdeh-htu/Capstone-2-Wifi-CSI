"""PLAN RA (docs/results/2026-12-27_ra_plan.md, committed 770395b before the truth join): tuning and other models
AFTER the Room A blind test. Not a blind result. Yellow alone. Prints everything; writes nothing but its own output.

    .venv-ml/bin/python -I phase1/analysis/2026-12-27_ra.py > phase1/analysis/2026-12-27_ra_output.txt
"""
import contextlib, importlib.util, io, json, sys, warnings
from collections import Counter
from pathlib import Path
import numpy as np
from scipy.stats import beta
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.tree import DecisionTreeClassifier

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m
    with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(m)
    return m


rs = _load("rs", HERE / "2026-12-27_roomA_scorer.py"); bs, ts, sns, S6 = rs.bs, rs.ts, rs.sns, rs.S6
sw = sys.modules["sw"]
TX = 3
CLS = ["empty", "walking", "standing", "sitting", "lying"]
KIND = {"empty": "empty", "walk": "walking", "stand": "standing", "sit": "sitting", "lie": "lying"}
BANDS = [(0.08, 0.15), (0.15, 0.30), (0.30, 0.50), (0.50, 0.80), (0.80, 1.20), (1.20, 2.0001)]
TODAY = ROOT / "phase1/data/2026-12-27_084520_session.json"
LIST = HERE / "2026-12-27_roomA_list.json"
R21 = {6: "walking", 23: "walking", 9: "standing", 17: "standing", 29: "standing", 31: "standing", 3: "sitting", 26: "sitting",
       12: "lying", 21: "lying", 1: "empty", 2: "empty", 33: "empty"}


def ci(k, n):
    if not n: return "-"
    lo = 0.0 if k == 0 else beta.ppf(0.025, k, n - k + 1); hi = 1.0 if k == n else beta.ppf(0.975, k + 1, n - k)
    return f"{k}/{n} ({k / n:.2f}; 95 % {lo:.2f}-{hi:.2f})"


def feats(d, g, a, b):
    """F1 fast level, F2 projection dB, r, F3 breathing share, F4 movement share, the six band log-shares"""
    A, B = g["t_start"] + a, g["t_start"] + b
    t, seq, amp, _ = ts.sel(d, A, B)
    f1 = ts.fast_level(d, A, B)
    idx, X = S6.blocks_idx(t, amp, A, B)
    r = float(sns.lag1_mean(sns.highpass(X @ sns.B3))) if len(idx) >= 40 else np.nan
    P = sns.highpass(X @ sns.B3) if len(idx) >= 40 else None
    if P is not None:
        f = np.fft.rfftfreq(len(P), sns.BLOCK_S); S = (np.abs(np.fft.rfft(P, axis=0)) ** 2).sum(1)
        tot = S[(f >= 0.08) & (f <= 2.0001)].sum()
        f3 = S[(f >= 0.10) & (f < 0.50)].sum() / tot
        bands = [np.log10(max(S[(f >= lo) & (f < hi)].sum() / tot, 1e-6)) for lo, hi in BANDS]
    else: f3, bands = np.nan, [np.nan] * 6
    sub = sw.subwindows(amp, seq); f4 = float(np.mean(sub > bs.WALK_CUT)) if len(sub) else np.nan
    return dict(F1=f1, F2=bs.mdb(r), r=r, F3=f3, F4=f4, bands=bands)


def table(rows, key):
    return np.array([[x[k] for k in ("F1", "F2", "F3", "F4")] + (x["bands"] if key == "fine" else []) for x in rows])


# ------------------------------------------------------------------ candidates
def best_cut(v, y):
    """the threshold on v with the best balanced accuracy for y (True above); ties: the middle of the tied cuts"""
    v, y = np.asarray(v, float), np.asarray(y, bool); s = np.sort(np.unique(v))
    if len(s) < 2 or y.all() or (~y).all(): return float(np.median(v))
    cuts = (s[:-1] + s[1:]) / 2; sc = []
    for c in cuts:
        p = v > c; sc.append((np.mean(p[y]) + np.mean(~p[~y])) / 2)
    sc = np.array(sc); top = cuts[sc >= sc.max() - 1e-12]; return float(np.median(top))


class C1:
    """the registered rules with their cuts refitted on the training trials (never says lying)"""
    def fit(self, R, y):
        f1 = np.array([x["F1"] for x in R]); f2 = np.array([x["F2"] for x in R]); rr = np.array([x["r"] for x in R]); y = np.array(y)
        self.walk = best_cut(f1, y == "walking")
        still = f1 <= self.walk
        self.line = best_cut(f2[still], y[still] != "empty") if still.sum() >= 2 else bs.WALK_CUT
        ss = np.isin(y, ["standing", "sitting"])
        self.stand = best_cut(rr[ss], y[ss] == "standing") if ss.sum() >= 2 else 0.5157
        return self

    def predict(self, R):
        out = []
        for x in R:
            if x["F1"] > self.walk: out.append("walking")
            elif x["F2"] > self.line: out.append("standing" if x["r"] > self.stand else "sitting")
            else: out.append("empty")
        return np.array(out)


class Centroid:
    def fit(self, X, y):
        self.mu, self.sd = X.mean(0), X.std(0) + 1e-9; Z = (X - self.mu) / self.sd; y = np.array(y)
        self.cls = sorted(set(y)); self.c = np.array([Z[y == k].mean(0) for k in self.cls]); return self

    def predict(self, X):
        Z = (X - self.mu) / self.sd; return np.array([self.cls[int(np.argmin(((self.c - z) ** 2).sum(1)))] for z in Z])


def make(name):
    if name == "C1": return C1()
    if name == "C2": return Centroid()
    if name in ("C3", "C5"): return LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto")
    if name == "C4": return DecisionTreeClassifier(max_depth=2, random_state=0)


def fitpred(name, Rtr, ytr, Rte):
    m = make(name)
    if name == "C1": return m.fit(Rtr, ytr).predict(Rte)
    key = "fine" if name == "C5" else "base"
    return m.fit(table(Rtr, key), np.array(ytr)).predict(table(Rte, key))


def bal(y, p, classes=CLS):
    rec = [np.mean(np.array(p)[np.array(y) == k] == k) for k in classes if np.any(np.array(y) == k)]; return float(np.mean(rec))


def improved(Rtr, ytr, rtr):
    """inner leave-one-round-out on the training rounds; returns the chosen candidate's name"""
    best, bname = -1, None
    for name in ("C1", "C2", "C3", "C4", "C5"):
        pred = np.empty(len(ytr), dtype=object)
        for r in sorted(set(rtr)):
            te = np.array(rtr) == r; tr = ~te
            pred[te] = fitpred(name, [x for x, m in zip(Rtr, tr) if m], list(np.array(ytr)[tr]), [x for x, m in zip(Rtr, te) if m])
        b = bal(ytr, pred)
        if b > best + 1e-12: best, bname = b, name
    return bname


def report(title, y, p, walks=None):
    y, p = np.array(y), np.array(p)
    k5 = int(np.sum(y == p)); print(f"  {title}: five classes {ci(k5, len(y))}, balanced {bal(y, p):.2f} (chance 0.20)")
    pe, ye = p == "empty", y == "empty"
    print(f"      presence: empty called empty {ci(int(np.sum(pe & ye)), int(ye.sum()))}; person called present {ci(int(np.sum(~pe & ~ye)), int((~ye).sum()))}")
    pers = ~ye; w = y[pers] == "walking"; pw = p[pers] == "walking"
    print(f"      walking against still (24 person trials): {ci(int(np.sum(w == pw)), int(pers.sum()))}")
    cm = Counter(zip(y, p))
    print("      confusion (truth: answers): " + "; ".join(f"{t}: " + ", ".join(f"{a} {cm[(t, a)]}" for a in CLS if cm[(t, a)]) for t in CLS))


# ------------------------------------------------------------------ main
def main():
    print("PLAN RA, after the Room A blind test (not a blind result). Yellow alone. Plan 770395b.\n")
    side = json.loads(TODAY.read_text()); L = {e["trial"]: e for e in json.loads(LIST.read_text())["trials"]}
    seg = {g["plan_step"]: g["id"] for g in side["segments"] if not g.get("deleted")}
    ids = [seg[f"BT_{n:02d}"] for n in range(1, 29)]
    segs, data, _ = ts.load(TODAY, ids + [seg["main 2"], seg["SW_A"]])
    y = [KIND[L[n]["kind"]] for n in range(1, 29)]; rnd = [L[n]["round"] for n in range(1, 29)]; mark = [L[n]["mark"] for n in range(1, 29)]
    for win in ((30.0, 100.0), (30.0, 120.0)):
        R = [feats(data[i][TX], segs[i], *win) for i in ids]
        print(f"=== WINDOW {int(win[0])}-{int(win[1])} s" + (" (the registered window)" if win == (30.0, 100.0) else " (the variant)"))
        if win == (30.0, 100.0):
            print("  features per trial (truth: F1 fast, F2 proj dB, r, F3 breathing share, F4 movement share):")
            for n, x in zip(range(1, 29), R):
                print(f"    #{n:2d} {y[n - 1]:8s}{('A' + str(mark[n - 1])) if mark[n - 1] and y[n - 1] == 'walking' else '  '} F1 {x['F1']:+.3f} F2 {x['F2']:+6.1f} r {x['r']:+.3f} F3 {x['F3']:.2f} F4 {x['F4']:.2f}")
        print("  EVALUATION 1, leave one round out (4 folds):")
        chosen = []
        for name in ("C1", "C2", "C3", "C4", "C5", "IMPROVED"):
            p = np.empty(28, dtype=object)
            for r in (1, 2, 3, 4):
                te = np.array(rnd) == r; tr = ~te
                Rtr = [x for x, m in zip(R, tr) if m]; ytr = list(np.array(y)[tr]); Rte = [x for x, m in zip(R, te) if m]
                nm = name
                if name == "IMPROVED": nm = improved(Rtr, ytr, list(np.array(rnd)[tr])); chosen.append((r, nm))
                p[te] = fitpred(nm, Rtr, ytr, Rte)
            report(name + (" (chosen per fold: " + ", ".join(f"round {r} {c}" for r, c in chosen) + ")" if name == "IMPROVED" else ""), y, p)
        # distance on the 12 walking trials, cuts refitted on the training rounds (midpoints of the class means of F1)
        wk = [i for i in range(28) if y[i] == "walking"]; k3 = kfn = 0; lines = []
        for r in (1, 2, 3, 4):
            tr = [i for i in wk if rnd[i] != r]; te = [i for i in wk if rnd[i] == r]
            m = {k: np.mean([R[i]["F1"] for i in tr if mark[i] == k]) for k in (1, 2, 3)}
            c12, c23 = (m[1] + m[2]) / 2, (m[2] + m[3]) / 2
            for i in te:
                v = R[i]["F1"]
                # the nearest training class mean: the plan's midpoint cuts when A1 > A2 > A3, and still defined when not
                c3 = min((1, 2, 3), key=lambda k: abs(v - m[k]))
                k3 += c3 == mark[i]; kfn += (v < c23) == (mark[i] == 3)
            lines.append(f"round {r}: A1 mean {m[1]:.3f}, A2 {m[2]:.3f}, A3 {m[3]:.3f}")
        print(f"  distance, 12 walking trials, cuts refitted on the training rounds: three classes {ci(k3, 12)} (chance 0.33); far against near {ci(kfn, 12)}")
        print("      training means: " + "; ".join(lines))
        if win == (30.0, 100.0):
            Rw = R
    # EVALUATION 2
    R = Rw
    print("\n=== EVALUATION 2, across nights (registered window)")
    wk = [i for i in range(28) if y[i] == "walking"]
    for nm, (hi, lo) in (("24 December's cuts", (0.324, 0.154)), ("today's registered cuts", (0.601, 0.248))):
        k3 = sum((1 if R[i]["F1"] > hi else 3 if R[i]["F1"] < lo else 2) == mark[i] for i in wk); kf = sum((R[i]["F1"] < lo) == (mark[i] == 3) for i in wk)
        print(f"  (a) {nm} {hi} / {lo} on today's 12 walks: three classes {ci(k3, 12)}, far against near {ci(kf, 12)}")
    kf = sum((R[i]["F1"] < 0.2178) == (mark[i] == 3) for i in wk); print(f"  (a) the house cut 0.2178: far against near {ci(kf, 12)}")
    s21, d21, _ = ts.load(bs.side(bs.S21), sorted(R21))
    R21f = [feats(d21[i][TX], s21[i], 30.0, 100.0) for i in sorted(R21)]; y21 = [R21[i] for i in sorted(R21)]
    print("  21 December's Room A steps (truth: F1, F2, r): " + "; ".join(f"#{i} {R21[i]} {x['F1']:+.3f} {x['F2']:+.1f} {x['r']:.2f}" for i, x in zip(sorted(R21), R21f)))
    for name in ("C1", "C2", "C3", "C4"):
        p = fitpred(name, R21f, y21, R); report(f"(b) {name} fitted on 21 Dec's 13 Room A steps, tested on today's 28", y, p)
        p2 = fitpred(name, R, y, R21f); k = int(np.sum(np.array(p2) == np.array(y21)))
        print(f"      the reverse, fitted on today's 28, tested on 21 Dec's 13 steps: {ci(k, 13)}; " + ", ".join(f"#{i} {t}->{a}" for i, t, a in zip(sorted(R21), y21, p2)))
    # LYING
    print("\n=== LYING")
    line = -12.16
    for n in range(1, 29):
        if y[n - 1] == "lying": print(f"  trial {n}: F2 {R[n - 1]['F2']:+.1f} dB ({R[n - 1]['F2'] - line:+.1f} dB from the line {line}), F1 {R[n - 1]['F1']:+.3f}, r {R[n - 1]['r']:.3f}, F3 {R[n - 1]['F3']:.2f}, F4 {R[n - 1]['F4']:.2f}")
    for key in ("base", "fine"):
        idx = [i for i in range(28) if y[i] in ("lying", "empty")]; k = 0
        for r in (1, 2, 3, 4):
            tr = [i for i in idx if rnd[i] != r]; te = [i for i in idx if rnd[i] == r]
            m = Centroid().fit(table([R[i] for i in tr], key), [y[i] for i in tr]); p = m.predict(table([R[i] for i in te], key))
            k += sum(a == y[i] for a, i in zip(p, te))
        print(f"  lying against empty, nearest centroid, leave one round out, {'F1-F4' if key == 'base' else 'F1-F4 + fine spectrum'}: {ci(k, 8)} (chance 0.50)")
    # THE SET-UP WALK
    print("\n=== THE SET-UP WALK: today against 24 December")
    M = json.loads(bs.T24_MAP.read_text()); s24, d24, _ = ts.load(bs.ROOT / M["session"], [M["steps"]["DW_A_long"]])
    for nm, g, d in (("today SW_A", segs[seg["SW_A"]], data[seg["SW_A"]][TX]), ("24 Dec DW_A_long", s24[M["steps"]["DW_A_long"]], d24[M["steps"]["DW_A_long"]][TX])):
        t, sq, amp, _ = ts.sel(d, g["t_start"], g["t_stop"]); sub = sw.subwindows(amp, sq); mv = sub[sub > bs.WALK_CUT]
        q = np.quantile(mv, [0.10, bs.LO_Q, 0.50, bs.HI_Q, 0.90])
        print(f"  {nm}: {len(t) / (g['t_stop'] - g['t_start']):.1f} packets/s; {len(sub)} sub-windows, {len(mv)} moving; moving quantiles 10/37.5/50/84.4/90 %: "
              + " / ".join(f"{x:.3f}" for x in q) + f"; all sub-windows' median {np.median(sub):.3f}")
    print("  today's walking trials by mark (F1, 30-100 s): " + "; ".join(f"A{k} " + ", ".join(f"{R[i]['F1']:.3f}" for i in wk if mark[i] == k) for k in (1, 2, 3)))
    print("  24 December's distance steps by mark (own board, 10-55 s): A1 0.377, 0.344, 0.367, 0.380; A2 0.271, 0.279, 0.248, 0.251; A3 0.040, 0.078, 0.068, 0.046 (result_T)")


if __name__ == "__main__":
    main()
