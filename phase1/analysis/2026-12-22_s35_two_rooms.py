"""S35 (exploratory; plan docs/results/2026-12-22_s35_plan.md, committed before any outcome): a rule that can name two
rooms, and "3 or more", on scenes built as in S34 (aligned complex sums of our own one-person recordings minus the
session's resting channel), with every free number chosen on one half of the recordings and scored on scenes built from
the other half (both directions). Families: two summands (S34's scenes) and three summands (for 3 walkers).
Rules: R0 the registered room rule; C1 a non-negative mix of room signatures (motion power); C2 power relative to each
board's own-room walker level; C3 label-free ranks of power (rule H's way); C4 the fast statistic relative to each
board's own-room walker level. Then the user's flow: rooms with a mover, then one walker or more per room (the own
board's quiet share).

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-22_s35_two_rooms.py
"""
import importlib.util, itertools, json, sys
from collections import Counter
from multiprocessing import get_context
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import rawwin  # noqa: E402
_m = importlib.util.spec_from_file_location("s34", HERE / "2026-12-22_s34_synthetic.py"); s34 = importlib.util.module_from_spec(_m); sys.modules["s34"] = s34; _m.loader.exec_module(s34)
sns, hs = s34.sns, s34.hs
ROOMS = ("Room A", "Room B", "Room C"); OWN = {"Room A": 3, "Room B": 2, "Room C": 1}; BROOM = {3: "Room A", 2: "Room B", 1: "Room C"}; NAME = {1: "orange", 2: "white", 3: "yellow"}
BASE = {"2026-12-21_223210": 1, "2026-12-20_020702": 2}
HALVES = {"2026-12-21_223210": {"H1": dict(walk={"Room A": [6, 47, 53], "Room B": [10, 48, 54], "Room C": [14, 46, 52]}, stand={"Room A": [29], "Room B": [24], "Room C": [4]}, empty=[(2, (60, 260))]),
                                "H2": dict(walk={"Room A": [23, 50], "Room B": [27, 51], "Room C": [32, 49]}, stand={"Room A": [31], "Room B": [30], "Room C": [20]}, empty=[(33, (60, 260))])},
          "2026-12-20_020702": {"H1": dict(walk={"Room A": [3], "Room B": [4], "Room C": [5]}, stand={}, empty=[(2, (60, 160))]),
                                "H2": dict(walk={"Room A": [9], "Room B": [10], "Room C": [8]}, stand={}, empty=[(2, (160, 260))])}}
WIN = {50: ((10.0, 60.0), (60.0, 110.0), (110.0, 160.0)), 100: ((10.0, 110.0),)}
CAP = 4
G = {}


def quiet_parts(t, A, a0, n):
    """block E's quiet-second parts (score_helper_and_second_place.quiet_arrays, one link, n x 10 ms); equal to the frozen
    function for 50 s (checked in S33)"""
    g = a0 + np.arange(n) * hs.E_GRID; X = np.empty((n, A.shape[1]))
    for k in range(A.shape[1]): X[:, k] = np.interp(g, t, A[:, k])
    X -= X.mean(0); f = np.fft.rfftfreq(n, hs.E_GRID); kb = (f >= hs.E_BAND[0]) & (f <= hs.E_BAND[1]); kf = (f >= hs.E_FLOOR[0]) & (f <= hs.E_FLOOR[1])
    S = np.fft.rfft(X, axis=0); x = np.fft.irfft(np.where(kb[:, None], S, 0), n=n, axis=0); y = np.fft.irfft(np.where(kf[:, None], S, 0), n=n, axis=0)
    P = (x ** 2).mean(1).reshape(-1, int(round(1 / hs.E_GRID))).mean(1); FL = (y ** 2).mean()
    return P, FL, np.mean(np.sum(np.abs(S[kb]) ** 2, 0)) / n ** 2, np.mean(np.sum(np.abs(S[kf]) ** 2, 0)) / n ** 2


def segment_windows(st, half, kind, L):
    """[(room, sid, (a, b))] for the half's walks / stands / empties, windows of length L"""
    H = HALVES[st][half]; dur = G["dur"][st]; out = []
    if kind == "empty":
        for sid, (lo, hi) in H["empty"]:
            a = lo
            while a + L <= hi + 1e-6: out.append((None, sid, (float(a), float(a + L)))); a += L
        return out
    for room, sids in H[kind].items():
        for sid in sids:
            for w in WIN[L]:
                if w[1] <= dur[sid] + 1e-6: out.append((room, sid, w))
    return out


def scenes(st, half, L):
    """scene specs: (family, kind, truth_rooms_moving, counts, stander_room, parts)"""
    W = segment_windows(st, half, "walk", L); S = segment_windows(st, half, "stand", L); E = segment_windows(st, half, "empty", L); out = []
    def capped(groups):
        """combinations of windows from different recordings, at most CAP per recording group"""
        per = {}
        for combo in itertools.product(*groups):
            key = tuple(sorted(x[1] for x in combo))
            if len(set(x[1] for x in combo)) < len(combo): continue
            if per.get(key, 0) >= CAP: continue
            per[key] = per.get(key, 0) + 1; yield combo
    # family 2
    for i, j in itertools.combinations(range(len(E)), 2): out.append((2, "nobody", {}, None, [E[i], E[j]]))
    for k, w in enumerate(W): out.append((2, "one walker", {w[0]: 1}, None, [w, E[k % len(E)]])) if E else None
    for r in ROOMS:
        ws = [w for w in W if w[0] == r]
        for x, y in itertools.combinations(sorted(set(w[1] for w in ws)), 2):
            for combo in capped([[w for w in ws if w[1] == x], [w for w in ws if w[1] == y]]): out.append((2, "two in one room", {r: 2}, None, list(combo)))
    for r1, r2 in itertools.combinations(ROOMS, 2):
        for x in sorted(set(w[1] for w in W if w[0] == r1)):
            for y in sorted(set(w[1] for w in W if w[0] == r2)):
                for combo in capped([[w for w in W if w[1] == x], [w for w in W if w[1] == y]]): out.append((2, "two rooms", {r1: 1, r2: 1}, None, list(combo)))
    for w_room in ROOMS:
        for s_room in ROOMS:
            for x in sorted(set(w[1] for w in W if w[0] == w_room)):
                for y in sorted(set(s[1] for s in S if s[0] == s_room)):
                    for combo in capped([[w for w in W if w[1] == x], [s for s in S if s[1] == y]]):
                        out.append((2, "walker + stander, " + ("same room" if w_room == s_room else "two rooms"), {w_room: 1}, s_room, list(combo)))
    # family 3
    for i, j, k in itertools.combinations(range(len(E)), 3): out.append((3, "nobody", {}, None, [E[i], E[j], E[k]]))
    if len(E) >= 2:
        for n_, w in enumerate(W):
            i = n_ % len(E); out.append((3, "one walker", {w[0]: 1}, None, [w, E[i], E[(i + 1) % len(E)]]))
    for r in ROOMS:
        ws = [w for w in W if w[0] == r]; sids = sorted(set(w[1] for w in ws))
        for x, y in itertools.combinations(sids, 2):
            for c_, combo in enumerate(capped([[w for w in ws if w[1] == x], [w for w in ws if w[1] == y]])): out.append((3, "two in one room", {r: 2}, None, list(combo) + [E[c_ % len(E)]])) if E else None
        for x, y, z in itertools.combinations(sids, 3):
            for combo in capped([[w for w in ws if w[1] == s_] for s_ in (x, y, z)]): out.append((3, "three in one room", {r: 3}, None, list(combo)))
    for r1, r2 in itertools.combinations(ROOMS, 2):
        for x in sorted(set(w[1] for w in W if w[0] == r1)):
            for y in sorted(set(w[1] for w in W if w[0] == r2)):
                for c_, combo in enumerate(capped([[w for w in W if w[1] == x], [w for w in W if w[1] == y]])): out.append((3, "two rooms", {r1: 1, r2: 1}, None, list(combo) + [E[c_ % len(E)]])) if E else None
    for x in sorted(set(w[1] for w in W if w[0] == "Room A")):
        for y in sorted(set(w[1] for w in W if w[0] == "Room B")):
            for z in sorted(set(w[1] for w in W if w[0] == "Room C")):
                for combo in capped([[w for w in W if w[1] == s_] for s_ in (x, y, z)]): out.append((3, "three rooms", {"Room A": 1, "Room B": 1, "Room C": 1}, None, list(combo)))
    for r in ROOMS:
        for r2 in ROOMS:
            if r2 == r: continue
            pair_sids = sorted(set(w[1] for w in W if w[0] == r))
            for x, y in itertools.combinations(pair_sids, 2):
                for z in sorted(set(w[1] for w in W if w[0] == r2)):
                    for combo in capped([[w for w in W if w[1] == s_] for s_ in (x, y, z)]): out.append((3, "two in one room + one", {r: 2, r2: 1}, None, list(combo)))
    return out


def build(st, parts, tx):
    """aligned sum of the parts minus (n - 1) resting channels, packets paired by sequence offset; X's clock"""
    arrs = []
    for room, sid, (a, b) in parts:
        t, seq, raw, al = G["data"][st][sid][tx]; t0 = G["t0"][st][sid]; i, j = np.searchsorted(t, [t0 + a, t0 + b]); arrs.append((t[i:j], seq[i:j], al[i:j], t0 + a, t0 + b))
    if any(len(x[0]) == 0 for x in arrs): return None
    rel = [x[1] - x[1][0] for x in arrs]; common = rel[0]
    for r in rel[1:]: common = np.intersect1d(common, r)
    idx = [np.searchsorted(r, common) for r in rel]
    H = sum(x[2][ix].astype(np.complex128) for x, ix in zip(arrs, idx)) - (len(arrs) - 1) * G["rest"][st][tx]
    return arrs[0][0][idx[0]], arrs[0][1][idx[0]], H, arrs[0][3], arrs[0][4]


def work(job):
    st, half, L, sc = job; fam, kind, truth, stander, parts = sc; out = {}
    for tx in (1, 2, 3):
        r = build(st, parts, tx)
        if r is None or len(r[0]) < sns.FAST_PKTS: return job, None
        t, seq, H, A, B = r; amp = sns.perfield(H)
        P, FL, BP, FP = quiet_parts(t, amp, A, int(round((B - A) / hs.E_GRID)))
        out[tx] = dict(fast=sns.fast_stat(amp, seq), P=P, FL=FL, ratio=BP / FP)
    return job, out


def nnls3(S, p):
    """non-negative least squares for 3 unknowns by exhaustive active sets"""
    best = (np.inf, np.zeros(3))
    for k in range(1, 4):
        for cols in itertools.combinations(range(3), k):
            M = S[:, cols]; w, *_ = np.linalg.lstsq(M, p, rcond=None)
            if (w < 0).any(): continue
            full = np.zeros(3); full[list(cols)] = w; r = float(np.sum((S @ full - p) ** 2))
            if r < best[0]: best = (r, full)
    return best[1]


def main():
    for st in HALVES:
        side = json.loads((ROOT / f"phase1/data/{st}_session.json").read_text()); segs = {g["id"]: g for g in side["segments"]}
        sids = {BASE[st]}
        for h in HALVES[st].values():
            for d in (h["walk"], h["stand"]):
                for v in d.values(): sids.update(v)
            sids.update(e[0] for e in h["empty"])
        G.setdefault("t0", {})[st] = {s: segs[s]["t_start"] for s in sids}; G.setdefault("dur", {})[st] = {s: segs[s]["t_stop"] - segs[s]["t_start"] for s in sids}
        walks = {x for h in HALVES[st].values() for v in h["walk"].values() for x in v}; stands = {x for h in HALVES[st].values() for v in h["stand"].values() for x in v}
        span = lambda s: (9, 161) if s in walks else ((9, 111) if s in stands else (59, 301))
        need = [(s, segs[s]["t_start"] + span(s)[0], segs[s]["t_start"] + min(G["dur"][st][s], span(s)[1] - 1) + 1) for s in sids]
        D = rawwin.load(ROOT / "phase1/data" / side["raw_file"], need); G.setdefault("data", {})[st] = {}
        for s in sids:
            G["data"][st][s] = {}
            for tx, (t, seq, csi) in D.get(s, {}).items():
                t, seq, csi = s34.clean(t, seq, csi); G["data"][st][s][tx] = (t, seq, None, s34.align(csi).astype(np.complex64))
        del D
        G.setdefault("rest", {})[st] = {}
        for tx in (1, 2, 3):
            t, seq, raw, al = G["data"][st][BASE[st]][tx]; i = np.searchsorted(t, G["t0"][st][BASE[st]] + 60); G["rest"][st][tx] = al[i:].mean(0).astype(np.complex128)
    jobs = [(st, half, L, sc) for st in HALVES for half in ("H1", "H2") for L in (50, 100) for sc in scenes(st, half, L)]
    print(f"S35: {len(jobs)} scene windows; counts by (family, kind, length): " + "; ".join(f"{k} {v}" for k, v in sorted(Counter((j[3][0], j[3][1], j[2]) for j in jobs).items())), flush=True)
    with get_context("fork").Pool(8) as pool: res = pool.map(work, jobs, chunksize=8)
    data = [(j, v) for j, v in res if v is not None]; print(f"  built: {len(data)}; left out (too few paired packets): {len(res) - len(data)}")
    analyse(data)


def feats(v, rho):
    p = np.array([np.mean(v[tx]["P"] - rho[tx] * v[tx]["FL"]) for tx in (1, 2, 3)]); f = np.array([v[tx]["fast"] for tx in (1, 2, 3)])
    qs = np.array([np.mean(v[tx]["P"] < hs.E_QUIET_K * rho[tx] * v[tx]["FL"]) for tx in (1, 2, 3)])
    Q = float(np.mean(sum(v[tx]["P"] for tx in (1, 2, 3)) < hs.E_QUIET_K * sum(rho[tx] * v[tx]["FL"] for tx in (1, 2, 3))))
    return p, f, qs, Q


def analyse(data):
    BOARDS = (1, 2, 3); ROOM_OF_IDX = {0: "Room C", 1: "Room B", 2: "Room A"}      # index 0 orange (C), 1 white (B), 2 yellow (A)
    RIDX = {"Room C": 0, "Room B": 1, "Room A": 2}

    def prep(train, test, fam, L):
        T = [(j, v) for j, v in data if j[1] == train and j[2] == L and j[3][0] == fam]; V = [(j, v) for j, v in data if j[1] == test and j[2] == L and j[3][0] == fam]
        rho = {}
        for st in HALVES:
            emp = [v for j, v in T if j[0] == st and j[3][1] == "nobody"]
            if not emp: emp = [v for j, v in data if j[0] == st and j[1] == train and j[2] == L and j[3][1] == "nobody"]      # the other family's nobody scenes (same half and length)
            if not emp: emp = [v for j, v in data if j[0] == st and j[1] == train and j[3][1] == "nobody"]                    # else any length (a ratio of two noise powers)
            rho[st] = {tx: float(np.median([e[tx]["ratio"] for e in emp])) if emp else 1.0 for tx in BOARDS}
        F = lambda lst: [(j, *feats(v, rho[j[0]])) for j, v in lst]
        return F(T), F(V)

    def refs(T):
        one = [x for x in T if x[0][3][1] == "one walker"]; sig = np.zeros((3, 3)); Lp = np.zeros(3); Ff = np.zeros(3); pool = {b: [] for b in range(3)}
        for r in ROOMS:
            ps = np.array([x[1] for x in one if list(x[0][3][2])[0] == r]); fs = np.array([x[2] for x in one if list(x[0][3][2])[0] == r])
            sig[:, RIDX[r]] = np.clip(np.median(ps, 0), 0, None); Lp[RIDX[r]] = np.median(ps[:, RIDX[r]]); Ff[RIDX[r]] = np.median(fs[:, RIDX[r]])
        for x in one:
            for b in range(3): pool[b].append(x[1][b])
        return sig, Lp, Ff, {b: np.sort(pool[b]) for b in range(3)}

    def named(rule, c, x, R):
        sig, Lp, Ff, pool = R; p, f = x[1], x[2]
        if rule == "R0": return set() if f.max() <= sns.WALK_FAST else {ROOM_OF_IDX[int(np.argmax(f))]}
        if rule == "C1": w = nnls3(sig, p); return {ROOM_OF_IDX[b] for b in range(3) if w[b] >= c}
        if rule == "C2": return {ROOM_OF_IDX[b] for b in range(3) if p[b] / max(Lp[b], 1e-12) >= c}
        if rule == "C3": return {ROOM_OF_IDX[b] for b in range(3) if np.searchsorted(pool[b], p[b]) / len(pool[b]) >= c}
        if rule == "C4": return {ROOM_OF_IDX[b] for b in range(3) if f[b] / max(Ff[b], 1e-12) >= c}

    GRID = {"R0": [None], "C1": np.round(np.arange(0.05, 2.01, 0.05), 2), "C2": np.round(np.arange(0.05, 2.01, 0.05), 2), "C3": np.round(np.arange(0.05, 0.991, 0.02), 2), "C4": np.round(np.arange(0.05, 2.01, 0.05), 2)}
    def crit(rule, c, T, R, kinds):
        acc = []
        for k in kinds:
            xs = [x for x in T if x[0][3][1] == k]
            if xs: acc.append(np.mean([named(rule, c, x, R) == set(x[0][3][2]) for x in xs]))
        return float(np.mean(acc)) if acc else np.nan

    out_rows = {}
    for fam in (2, 3):
        kinds_sel = ("nobody", "one walker", "two rooms") + (("three rooms",) if fam == 3 else ())
        for L in (50, 100):
            for train, test in (("H1", "H2"), ("H2", "H1")):
                T, V = prep(train, test, fam, L)
                if not T or not V or not any(x[0][3][1] == "one walker" for x in T): continue
                R = refs(T); chosen = {}
                for rule in GRID:
                    best = max(((crit(rule, c, T, R, kinds_sel), c) for c in GRID[rule]), key=lambda z: (np.nan_to_num(z[0], nan=-1), -(z[1] or 0)))
                    chosen[rule] = best
                # per-room count cut on the own board's quiet share: one walker vs two in that room (training)
                kcut = {}
                for r in ROOMS:
                    b = RIDX[r]; one = [x[3][b] for x in T if x[0][3][1] == "one walker" and list(x[0][3][2])[0] == r]; two = [x[3][b] for x in T if x[0][3][1] == "two in one room" and list(x[0][3][2])[0] == r]
                    if one and two:
                        cands = np.unique(np.concatenate([one, two])); kcut[r] = max(((np.mean(np.array(one) >= c) + np.mean(np.array(two) < c)) / 2, c) for c in cands)[1]
                for x in V:
                    out_rows.setdefault((fam, L), []).append((train, x, {rule: named(rule, chosen[rule][1], x, R) for rule in GRID}, chosen, kcut, R))
    report(out_rows, RIDX, ROOM_OF_IDX)


def report(out_rows, RIDX, ROOM_OF_IDX):
    print("\n(a) WHY THE REGISTERED ROOM RULE NAMES ROOM A WITH WALKERS IN B AND C (family 2, 50 s, both test halves): the windows where it does")
    rows = out_rows.get((2, 50), [])
    bc = [r for r in rows if r[1][0][3][1] == "two rooms" and set(r[1][0][3][2]) == {"Room B", "Room C"}]
    for tr, x, nm, ch, kc, R in bc:
        if nm["R0"] == {"Room A"}:
            sig, Lp, Ff, pool = R; f, p = x[2], x[1]
            print(f"  {x[0][0][:10]} {x[0][1]} parts {[(pp[1], pp[2]) for pp in x[0][3][4]]}: fast orange/white/yellow {f[0]:+.3f}/{f[1]:+.3f}/{f[2]:+.3f} "
                  f"(own-room walker medians {Ff[0]:+.3f}/{Ff[1]:+.3f}/{Ff[2]:+.3f}; relative {f[0] / Ff[0]:.2f}/{f[1] / Ff[1]:.2f}/{f[2] / Ff[2]:.2f}); "
                  f"motion power {p[0]:.2e}/{p[1]:.2e}/{p[2]:.2e} (relative {p[0] / Lp[0]:.2f}/{p[1] / Lp[1]:.2f}/{p[2] / Lp[2]:.2f})")
    print(f"  R0 named Room A in {sum(r[2]['R0'] == {'Room A'} for r in bc)} of {len(bc)} B+C windows here")
    for (fam, L), rows in sorted(out_rows.items()):
        print(f"\n{'=' * 110}\nFAMILY {fam} ({'two' if fam == 2 else 'three'} summands), {L} s windows; test windows pooled over both directions")
        ch = {}
        for r in rows: ch.setdefault(r[0], r[3])
        print("  numbers chosen on the training half (criterion: exact set right, averaged over the kinds): " + "; ".join(f"train {tr}: " + ", ".join(f"{k} {v[1]} ({v[0]:.2f})" for k, v in c.items() if k != "R0") + f", R0 ({c['R0'][0]:.2f})" for tr, c in ch.items()))
        kinds = sorted(set(r[1][0][3][1] for r in rows), key=lambda k: ["nobody", "one walker", "two in one room", "two rooms", "walker + stander, same room", "walker + stander, two rooms", "three rooms", "two in one room + one", "three in one room"].index(k))
        print(f"  {'kind':30s} {'n':>4s} | " + " | ".join(f"{rule:^27s}" for rule in ("R0", "C1", "C2", "C3", "C4")))
        print(f"  {'':30s} {'':>4s} | " + " | ".join(f"{'exact  part  wrong  2+rooms':27s}" for _ in range(5)))
        for k in kinds:
            xs = [r for r in rows if r[1][0][3][1] == k]; n = len(xs); cells = []
            for rule in ("R0", "C1", "C2", "C3", "C4"):
                ex = sum(r[2][rule] == set(r[1][0][3][2]) for r in xs); truth = [set(r[1][0][3][2]) for r in xs]
                part = sum((r[2][rule] != t) and len(r[2][rule] & t) > 0 for r, t in zip(xs, truth)); wrong = sum(len(r[2][rule] - t) > 0 for r, t in zip(xs, truth))
                multi = sum(len(r[2][rule]) >= 2 for r in xs); cells.append(f"{ex:3d}   {part:3d}   {wrong:3d}    {multi:3d}  ")
            print(f"  {k:30s} {n:4d} | " + " | ".join(f"{c:27s}" for c in cells))
        print("  (exact = the named set equals the rooms with a mover; part = overlaps but not equal; wrong = a room without a mover named; 2+rooms = two or more rooms named)")
        st_rows = [r for r in rows if r[1][0][3][1].startswith("walker + stander")]
        if st_rows: print("  the standing person's room named (stander in another room): " + ", ".join(f"{rule} {sum((r[1][0][3][3] in r[2][rule]) for r in st_rows if r[1][0][3][3] not in r[1][0][3][2])} of {sum(r[1][0][3][3] not in r[1][0][3][2] for r in st_rows)}" for rule in ("R0", "C1", "C2", "C3", "C4")))
        # quiet ordering
        Qk = {}
        for r in rows: Qk.setdefault(sum(r[1][0][3][2].values()), []).append(r[1][4])
        line = []
        for a, b in ((1, 2), (2, 3)):
            if a in Qk and b in Qk: line.append(f"{b} against {a} walkers AUC {sns.auc([-q for q in Qk[b]], [-q for q in Qk[a]]):.2f} ({len(Qk[b])} vs {len(Qk[a])})")
        print("  the registered quiet-second share (fewer quiet seconds = more walkers): medians " + ", ".join(f"{k} walkers {np.median(v):.2f}" for k, v in sorted(Qk.items())) + "; " + "; ".join(line))
        # the flow: best rule on training (by its criterion value), per-room counts
        def flow(r):
            c = r[3]; best_rule = max(("C1", "C2", "C3", "C4"), key=lambda k: np.nan_to_num(c[k][0], nan=-1)); rooms = r[2][best_rule]; out = {}
            for rm in rooms:
                kc = r[4].get(rm); out[rm] = 1 if kc is None or r[1][3][RIDX[rm]] >= kc else 2
            return best_rule, out
        def label(d):
            if not d: return "nobody"
            return " + ".join(f"{rm[-1]}{'x1' if n_ == 1 else 'x2+'}" for rm, n_ in sorted(d.items()))
        def tlabel(t): return "nobody" if not t else " + ".join(f"{rm[-1]}{'x1' if n_ == 1 else 'x2+'}" for rm, n_ in sorted(t.items()))
        conf = {}; ex = Counter(); tot = Counter(); used = Counter()
        for r in rows:
            k = r[1][0][3][1]; rule, out = flow(r); used[rule] += 1; t = {rm: min(n_, 2) for rm, n_ in r[1][0][3][2].items()}
            conf.setdefault(k, Counter())[("exact" if out == t else ("rooms right, count wrong" if set(out) == set(t) else ("a room missing or extra" if set(out) & set(t) or (not out and not t) else "other")))] += 1
            ex[k] += out == t; tot[k] += 1
        print(f"  THE FLOW (rooms by the candidate best on its training half: {dict(used)}; per room 'x1' or 'x2+' by the own board's quiet share):")
        for k in kinds:
            print(f"    {k:30s}: exact {ex[k]} of {tot[k]}; " + ", ".join(f"{a} {b}" for a, b in conf[k].most_common()))
        # confusion by output label for the main kinds
        cm = {}
        for r in rows:
            k = r[1][0][3][1]; rule, out = flow(r); cm.setdefault(k, Counter())[label(out)] += 1
        print("    outputs per kind (A/B/C with x1 or x2+):")
        for k in kinds: print(f"      {k:30s}: " + ", ".join(f"{a} {b}" for a, b in cm[k].most_common(6)))


if __name__ == "__main__":
    main()
