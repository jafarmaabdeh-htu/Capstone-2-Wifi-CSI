"""A2 (exploratory; plan docs/results/2026-12-23_a2_plan.md, committed before any outcome): improvement candidates against
A1's registered flow on the same windows, each with its free numbers chosen on one part and scored on another.

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-23_a2_candidates.py PART AMPCACHE A1_JSON [OUT_JSON]
PART: rest   A2.1 sitting (both slow statistics, 50 and 100 s), A2.2 room of a still person, A2.3 three-level answer
      count  A2.4 one against two or more on built scenes (S35's halves)
      kofn   A2.5 consecutive-window decisions (10, 20, 50, 100 s windows)
      fixed  A2.6 the receiver's fixed pattern removed; A2.7 the within-window jitter correction (S8b)
"""
import importlib.util, json, os, sys, zlib
from collections import Counter
from multiprocessing import get_context
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import ampcache  # noqa: E402
_a = importlib.util.spec_from_file_location("a1", HERE / "2026-12-22_a1_before_table.py"); a1 = importlib.util.module_from_spec(_a); sys.modules["a1"] = a1
_argv = sys.argv; sys.argv = [_argv[0], _argv[2] if len(_argv) > 2 else "", ""]; _a.loader.exec_module(a1); sys.argv = _argv
sns = a1.sns; STAMPS = a1.STAMPS; ROOMS = a1.ROOMS; NAME = a1.NAME
R1 = {3, 4, 5, 6, 7, 8, 10, 11, 12, 14, 15, 29, 30}; ST21 = "2026-12-21_223210"; EMPTY_R1 = {1, 2}; EMPTY_R2 = {33}
_C = {}


def arr(st, tx, a, b):
    if st not in _C: _C[st] = ampcache.load(sys.argv[2], st)
    t, seq, rssi, amp = ampcache.window(_C[st], tx, a, b); o = np.argsort(np.asarray(seq), kind="stable")
    return np.asarray(t)[o], np.asarray(seq).astype(np.int64)[o], np.asarray(rssi, float)[o], np.asarray(amp, float)[o]


def zvals(st, a, b, seed, need_fast=True):
    rng = np.random.default_rng(seed); out = {}
    for tx in (1, 2, 3):
        t, seq, rssi, amp = arr(st, tx, a, b)
        if len(t) < sns.FAST_PKTS: out[tx] = None; continue
        X = sns.blocks(t, amp, a, b)
        zf, zs = sns.zlink_arrays(t, seq, amp, a, b, rng) if need_fast else (np.nan, sns.zlink_arrays(t, seq, amp, a, b, rng)[1])
        zp = sns.zlink_arrays(t, seq, amp, a, b, rng, use_proj=True)[1]
        out[tx] = dict(fast=float(sns.fast_stat(amp, seq)), slow=float(sns.lag1_mean(sns.highpass(X))) if len(X) >= 20 else np.nan,
                       proj=float(sns.lag1_mean(sns.highpass(X @ sns.B3))) if len(X) >= 20 else np.nan, zf=float(zf), zs=float(zs), zp=float(zp))
    return out


def rnd(w):
    """'R1' / 'R2' for 2026-12-21 windows (steps and nobody-home recordings), None elsewhere"""
    if w["st"] != ST21: return None
    if w["act"] == "empty": return "R1" if w["seg"] in EMPTY_R1 else "R2"
    return "R1" if w["seg"] in R1 else "R2"


def L(w, tx): return w["links"][str(tx)] if isinstance(w["links"], dict) and str(tx) in w["links"] else w["links"].get(tx)


# ------------------------------------------------------------------------------------------------ part: rest
def job100(w):
    return w, zvals(w["st"], w["a"], w["b"], zlib.crc32(f"{w['st']}{w['seg']}{w['off']}100".encode()))


def part_rest():
    A = json.load(open(sys.argv[3])); W = [w for w in A["windows"] if all(w["links"].get(str(tx)) for tx in (1, 2, 3)) and not w["short_empty"]]
    # 100 s windows: steps of 120 s and more from 10 s; nobody-home 5-minute recordings from 60 s (60-160, 160-260)
    W100 = []
    for st in STAMPS:
        for g in a1.segments(st):
            if g["act"] == "empty":
                if g["dur"] < 260: continue
                for k, off in enumerate((60.0, 160.0)): W100.append(dict(st=st, seg=g["id"], truth=g["truth"], act="empty", kind=g["kind"], a=g["t0"] + off, b=g["t0"] + off + 100, off=off))
            elif g["dur"] >= 110 - 1e-6 and g["act"] in ("walking", "standing", "sitting", "lying"):
                W100.append(dict(st=st, seg=g["id"], truth=g["truth"], act=g["act"], kind=g["kind"], a=g["t0"] + 10, b=g["t0"] + 110, off=10.0))
    with get_context("fork").Pool(8) as pool: R100 = pool.map(job100, W100, chunksize=2)
    R100 = [dict(w, links={str(k): v for k, v in z.items()}) for w, z in R100 if all(z.get(tx) for tx in (1, 2, 3))]
    if len(sys.argv) > 4: json.dump(dict(w100=R100), open(sys.argv[4], "w"))
    print("=" * 110); print("A2.1 SITTING: the larger of the plain slow and the projection J1b-z z (best board) above c; c chosen on one round of 21 December, scored on the other"); print("=" * 110)
    def zrest(w): return max(max(w["links"][str(tx)]["zs"], w["links"][str(tx)]["zp"] if w["links"][str(tx)]["zp"] is not None else -9) for tx in (1, 2, 3))
    def zreg(w): return max(max(w["links"][str(tx)]["zf"], w["links"][str(tx)]["zs"]) for tx in (1, 2, 3))
    GRID = np.round(np.arange(2.0, 8.01, 0.25), 2)
    for wl, WW in ((50, W), (100, R100)):
        print(f"\n  {wl} s windows")
        for tr, te in (("R1", "R2"), ("R2", "R1")):
            sit_tr = [zrest(w) for w in WW if rnd(w) == tr and w["act"] == "sitting"]; emp_tr = [zrest(w) for w in WW if rnd(w) == tr and w["act"] == "empty"]
            if not sit_tr or not emp_tr: print(f"    train {tr}: no windows"); continue
            # the cut: the lowest c that keeps every training nobody-home window below it (no false alarm on training), within the grid
            c = min([g for g in GRID if all(e <= g for e in emp_tr)], default=GRID[-1])
            sit_te = [w for w in WW if rnd(w) == te and w["act"] == "sitting"]; emp_te = [w for w in WW if rnd(w) == te and w["act"] == "empty"]
            other_emp = [w for w in WW if w["st"] != ST21 and w["act"] == "empty"]; e0139 = [w for w in other_emp if w["st"] == "2026-12-20_013941"]
            k = sum(zrest(w) > c for w in sit_te); fe = sum(zrest(w) > c for w in emp_te); fo = sum(zrest(w) > c for w in other_emp); f39 = sum(zrest(w) > c for w in e0139)
            kr = sum(zreg(w) > sns.J1_Z for w in sit_te); kp = sum(max((w["links"][str(tx)]["zp"] or -9) for tx in (1, 2, 3)) > sns.J1_Z for w in sit_te)
            fr = sum(zreg(w) > sns.J1_Z for w in emp_te + other_emp); fp = sum(max((w["links"][str(tx)]["zp"] or -9) for tx in (1, 2, 3)) > sns.J1_Z for w in emp_te + other_emp)
            print(f"    choose on {tr} (c = {c}: the lowest cut with no false alarm on {tr}'s {len(emp_tr)} nobody-home windows), score on {te}: sitting found {k} of {len(sit_te)}; "
                  f"false alarms {fe} of {len(emp_te)} ({te}'s nobody home) and {fo} of {len(other_emp)} on 20 December ({f39} of {len(e0139)} in the 01:39 baseline; without it {fo - f39} of {len(other_emp) - len(e0139)})")
            print(f"      A1 on the same windows: registered J1b-z sitting {kr} of {len(sit_te)}, false alarms {fr} of {len(emp_te) + len(other_emp)}; the projection's rule (z > 5) sitting {kp} of {len(sit_te)}, false alarms {fp} of {len(emp_te) + len(other_emp)}")
            for act in ("standing", "lying", "walking"):
                xs = [w for w in WW if rnd(w) == te and w["act"] == act]
                if xs: print(f"      at c = {c} also found: {act} {sum(zrest(w) > c for w in xs)} of {len(xs)}")
    # A2.2 room of a still person
    print("\n" + "=" * 110); print("A2.2 ROOM OF A STANDING OR SITTING PERSON (50 s windows): (i) each board's plain slow statistic as z against its own baseline windows; (ii) rule H's ranks among the session's walking windows"); print("=" * 110)
    base = {}
    for st in STAMPS:
        g = next(s for s in a1.segments(st) if s["kind"] == "baseline"); vals = {tx: {"slow": [], "proj": []} for tx in (1, 2, 3)}
        for off in np.arange(60.0, g["dur"] - 50 + 1e-6, 5.0):
            for tx in (1, 2, 3):
                t, seq, rssi, amp = arr(st, tx, g["t0"] + off, g["t0"] + off + 50); X = sns.blocks(t, amp, g["t0"] + off, g["t0"] + off + 50)
                if len(X) >= 20: vals[tx]["slow"].append(sns.lag1_mean(sns.highpass(X))); vals[tx]["proj"].append(sns.lag1_mean(sns.highpass(X @ sns.B3)))
        base[st] = {tx: {k: sns.rob(v) for k, v in d.items()} for tx, d in vals.items()}
    walks = {st: [w for w in W if w["st"] == st and w["act"] == "walking"] for st in STAMPS}
    for key in ("slow", "proj"):
        for act in ("standing", "sitting"):
            xs = [w for w in W if w["act"] == act and w["truth"] in ROOMS]
            reg = [sns.BOARD_ROOM[max((1, 2, 3), key=lambda tx: w["links"][str(tx)]["fast"])] for w in xs]
            zr = [sns.BOARD_ROOM[max((1, 2, 3), key=lambda tx: (w["links"][str(tx)][key] - base[w["st"]][tx][key][0]) / max(base[w["st"]][tx][key][1], 1e-9))] for w in xs]
            def rank(w, tx):
                ref = np.sort([v["links"][str(tx)][key] for v in walks[w["st"]] if v["links"][str(tx)][key] is not None]); return np.searchsorted(ref, w["links"][str(tx)][key]) / max(len(ref), 1)
            rr = [sns.BOARD_ROOM[max((1, 2, 3), key=lambda tx: rank(w, tx))] for w in xs]
            y = [w["truth"] for w in xs]
            def accs(p): return f"{np.mean([a_ == b_ for a_, b_ in zip(y, p)]):.2f} (A {np.mean([b_ == 'Room A' for a_, b_ in zip(y, p) if a_ == 'Room A']):.2f}, B {np.mean([b_ == 'Room B' for a_, b_ in zip(y, p) if a_ == 'Room B']):.2f}, C {np.mean([b_ == 'Room C' for a_, b_ in zip(y, p) if a_ == 'Room C']):.2f})"
            print(f"  {act:8s} ({len(xs)} windows), {key:4s}: registered (fast, raw) {accs(reg)} | (i) own-spread z {accs(zr)} | (ii) ranks {accs(rr)}")
    print("  Room A's standing windows, board by board (fast; plain slow as z against the baseline):")
    for w in [w for w in W if w["act"] == "standing" and w["truth"] == "Room A"]:
        print(f"    {w['st'][5:16]} #{w['seg']} {w['off']:.0f} s: fast " + " / ".join(f"{NAME[tx]} {w['links'][str(tx)]['fast']:+.3f}" for tx in (1, 2, 3)) + " | slow z " +
              " / ".join(f"{NAME[tx]} {(w['links'][str(tx)]['slow'] - base[w['st']][tx]['slow'][0]) / max(base[w['st']][tx]['slow'][1], 1e-9):+.1f}" for tx in (1, 2, 3)))
    # A2.3 three-level answer: miss rates per posture from A1's registered rule and A2.1's rule at the R1 cut
    print("\n" + "=" * 110); print("A2.3 THREE-LEVEL ANSWER for 'empty' (50 s windows): moving / someone at rest / nobody, with each posture's rate"); print("=" * 110)
    sit_tr = [zrest(w) for w in W if rnd(w) == "R1" and w["act"] == "empty"]; c = min([g for g in GRID if all(e <= g for e in sit_tr)], default=GRID[-1])
    def level(w, rest_rule):
        if zreg(w) > sns.J1_Z and max(w["links"][str(tx)]["fast"] for tx in (1, 2, 3)) > sns.WALK_FAST: return "moving"
        if zreg(w) > sns.J1_Z or (rest_rule and zrest(w) > c): return "at rest"
        return "nobody"
    for rest_rule in (False, True):
        print(f"  {'registered J1b-z only' if not rest_rule else f'with A2.1 rest rule (c = {c}, chosen on round 1)'}:")
        for act in ("walking", "standing", "sitting", "lying", "empty"):
            xs = [w for w in W if w["act"] == act]; cnt = Counter(level(w, rest_rule) for w in xs)
            print(f"    {act:8s} ({len(xs):3d}): " + ", ".join(f"{k} {cnt.get(k, 0)}" for k in ("moving", "at rest", "nobody")))


# ------------------------------------------------------------------------------------------------ part: count (A2.4)
def logistic_fit(X, y, iters=50):
    X1 = np.column_stack([np.ones(len(X)), X]); w = np.zeros(X1.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-X1 @ w)); W_ = p * (1 - p) + 1e-9; z = X1 @ w + (y - p) / W_
        w = np.linalg.solve(X1.T @ (X1 * W_[:, None]) + 1e-6 * np.eye(X1.shape[1]), X1.T @ (W_ * z))
    return w


def part_count():
    _m = importlib.util.spec_from_file_location("s35", HERE / "2026-12-22_s35_two_rooms.py"); s35 = importlib.util.module_from_spec(_m); sys.modules["s35"] = s35; _m.loader.exec_module(s35)
    s34 = s35.s34; G = s35.G
    for st in s35.HALVES:
        side = json.loads((ROOT / f"phase1/data/{st}_session.json").read_text()); segs = {g["id"]: g for g in side["segments"]}
        sids = {s35.BASE[st]}
        for h in s35.HALVES[st].values():
            for d in (h["walk"], h["stand"]):
                for v in d.values(): sids.update(v)
            sids.update(e[0] for e in h["empty"])
        G.setdefault("t0", {})[st] = {x: segs[x]["t_start"] for x in sids}; G.setdefault("dur", {})[st] = {x: segs[x]["t_stop"] - segs[x]["t_start"] for x in sids}
        walks = {x for h in s35.HALVES[st].values() for v in h["walk"].values() for x in v}; stands = {x for h in s35.HALVES[st].values() for v in h["stand"].values() for x in v}
        span = lambda x: (9, 161) if x in walks else ((9, 111) if x in stands else (59, 301))
        D = s35.rawwin.load(ROOT / "phase1/data" / side["raw_file"], [(x, segs[x]["t_start"] + span(x)[0], segs[x]["t_start"] + min(G["dur"][st][x], span(x)[1] - 1) + 1) for x in sids]); G.setdefault("data", {})[st] = {}
        for x in sids:
            G["data"][st][x] = {}
            for tx, (t, seq, csi) in D.get(x, {}).items():
                t, seq, csi = s34.clean(t, seq, csi); G["data"][st][x][tx] = (t, seq, None, s34.align(csi).astype(np.complex64))
        del D; G.setdefault("rest", {})[st] = {}
        for tx in (1, 2, 3):
            t, seq, raw, al = G["data"][st][s35.BASE[st]][tx]; i = np.searchsorted(t, G["t0"][st][s35.BASE[st]] + 60); G["rest"][st][tx] = al[i:].mean(0).astype(np.complex128)
    jobs = [(st, half, 50, sc) for st in s35.HALVES for half in ("H1", "H2") for sc in s35.scenes(st, half, 50)]
    with get_context("fork").Pool(8) as pool: res = pool.map(s35.work, jobs, chunksize=8)
    data = [(j, v) for j, v in res if v is not None]
    if os.environ.get("C3_DUMP"):          # Part C3: each built scene's total motion power, with its half's empty ratio (no rule chosen here)
        dump = []
        for st in s35.HALVES:
            for half in ("H1", "H2"):
                emp = [v for j, v in data if j[0] == st and j[1] == half and j[3][1] == "nobody"]
                r = {tx: float(np.median([e[tx]["ratio"] for e in emp])) if emp else 1.0 for tx in (1, 2, 3)}
                for j, v in data:
                    if j[0] != st or j[1] != half: continue
                    n = 0 if j[3][1] == "nobody" else sum(j[3][2].values()) + (1 if j[3][3] else 0)
                    TP = float(sum(np.mean(v[tx]["P"] - r[tx] * v[tx]["FL"]) for tx in (1, 2, 3)))
                    dump.append(dict(st=st, half=half, family=j[3][0], kind=j[3][1], n=n, TP=TP))
        json.dump(dump, open(os.environ["C3_DUMP"], "w")); print(f"C3 dump: {len(dump)} scenes")
    print("=" * 110); print(f"A2.4 ONE AGAINST TWO OR MORE (built scenes, S35's halves; 50 s; {len(data)} scenes); cut or model chosen on one half, scored on the other, both directions pooled"); print("=" * 110)
    for fam in (2, 3):
        rows = {"Q": [], "LR": []}; kinds = []
        for tr, te in (("H1", "H2"), ("H2", "H1")):
            def feats(half):
                out = []
                rho = {}
                for st in s35.HALVES:
                    emp = [v for j, v in data if j[0] == st and j[1] == tr and j[3][1] == "nobody"]
                    rho[st] = {tx: float(np.median([e[tx]["ratio"] for e in emp])) if emp else 1.0 for tx in (1, 2, 3)}
                for j, v in data:
                    if j[1] != half or j[3][0] != fam or j[3][1] == "nobody": continue
                    n = sum(j[3][2].values()) + (1 if j[3][3] else 0)
                    r = rho[j[0]]; Q = float(np.mean(sum(v[tx]["P"] for tx in (1, 2, 3)) < 2 * sum(r[tx] * v[tx]["FL"] for tx in (1, 2, 3))))
                    TP = float(sum(np.mean(v[tx]["P"] - r[tx] * v[tx]["FL"]) for tx in (1, 2, 3)))
                    out.append((j[3][1], n, Q, np.log10(max(TP, 1e-12))))
                return out
            T, V = feats(tr), feats(te)
            yT = np.array([1 if x[1] >= 2 else 0 for x in T]); QT = np.array([x[2] for x in T]); cands = np.unique(QT)
            q = max(((np.mean(QT[yT == 1] < c) + np.mean(QT[yT == 0] >= c)) / 2, c) for c in cands)[1]
            w = logistic_fit(np.column_stack([QT, [x[3] for x in T]]), yT)
            for x in V:
                rows["Q"].append((x[0], x[1], int(x[2] < q))); p_ = 1 / (1 + np.exp(-(w[0] + w[1] * x[2] + w[2] * x[3]))); rows["LR"].append((x[0], x[1], int(p_ >= 0.5)))
            print(f"  family {fam}, train {tr}: quiet-share cut q = {q:.3f}; logistic weights {np.round(w, 2).tolist()}")
        for nm, rr in rows.items():
            y = np.array([1 if x[1] >= 2 else 0 for x in rr]); p_ = np.array([x[2] for x in rr]); tp = int(((y == 1) & (p_ == 1)).sum()); fp = int(((y == 0) & (p_ == 1)).sum()); fn = int(((y == 1) & (p_ == 0)).sum())
            pr = tp / max(tp + fp, 1); rc = tp / max(tp + fn, 1); f1 = 2 * pr * rc / max(pr + rc, 1e-12); acc = float(np.mean(y == p_)); bal = (np.mean(p_[y == 1] == 1) + np.mean(p_[y == 0] == 0)) / 2
            print(f"  family {fam}, {'quiet-second share alone' if nm == 'Q' else 'quiet share + total motion power (logistic)'}: accuracy {acc:.2f}, balanced {bal:.2f}; 'two or more' precision {pr:.2f}, recall {rc:.2f}, F1 {f1:.2f} (n {len(y)}: {int((y == 0).sum())} one, {int((y == 1).sum())} two or more)")
            by = Counter(); hit = Counter()
            for k, n, d in rr: by[k] += 1; hit[k] += d
            print("     called 'two or more' per scene kind: " + "; ".join(f"{k} {hit[k]} of {by[k]}" for k in by))


# ------------------------------------------------------------------------------------------------ part: kofn (A2.5)
def jobL(w):
    return w, zvals(w["st"], w["a"], w["b"], zlib.crc32(f"{w['st']}{w['seg']}{w['off']}{w['L']}".encode()))


def part_kofn():
    out = {}
    for Lw in (10.0, 20.0):
        Wl = []
        for st in STAMPS:
            for g in a1.segments(st):
                start = 60.0 if (g["act"] == "empty" and g["dur"] >= 110) else 10.0
                if g["act"] == "empty" and g["dur"] < 110: continue
                k = 0; a = start
                while a + Lw <= g["dur"] + 1e-6:
                    Wl.append(dict(st=st, seg=g["id"], truth=g["truth"], act=g["act"], kind=g["kind"], a=g["t0"] + a, b=g["t0"] + a + Lw, off=a, L=Lw, k=k)); a += Lw; k += 1
        with get_context("fork").Pool(8) as pool: R = pool.map(jobL, Wl, chunksize=4)
        out[Lw] = [dict(w, links={str(t): v for t, v in z.items()}) for w, z in R if all(z.get(t) for t in (1, 2, 3))]
    A = json.load(open(sys.argv[3])); out[50.0] = [dict(w, k=int(round((w["off"] - (60 if w["act"] == "empty" else 10)) / 50)), L=50.0) for w in A["windows"] if all(w["links"].get(str(t)) for t in (1, 2, 3)) and not w["short_empty"]]
    W100 = json.load(open(sys.argv[4]))["w100"] if len(sys.argv) > 4 and os.path.exists(sys.argv[4]) else []
    out[100.0] = [dict(w, k=0 if w["off"] in (10.0, 60.0) else 1, L=100.0) for w in W100]
    print("=" * 110); print("A2.5 DECISIONS OVER CONSECUTIVE WINDOWS: J1b-z presence (fast or plain slow, z > 5) per window; a decision fires if k of n consecutive non-overlapping windows fire"); print("=" * 110)
    print("  configuration: reaction time = n x window; recall per posture over decisions (each block of n windows inside one step); false alarms per hour of nobody-home time")
    if len(sys.argv) > 5: json.dump({str(k): v for k, v in out.items()}, open(sys.argv[5], "w"))
    for part, keep in (("ALL FOUR SESSIONS", lambda w: True), ("2026-12-21 (where a configuration would be chosen)", lambda w: w["st"] == ST21), ("THE THREE 20 DECEMBER SESSIONS (held out; walking and nobody home only)", lambda w: w["st"] != ST21)):
      print(f"\n  {part}")
      for Lw, R0 in sorted(out.items()):
        R = [w for w in R0 if keep(w)]
        fire = lambda w: any(w["links"][str(t)]["zf"] > sns.J1_Z or w["links"][str(t)]["zs"] > sns.J1_Z for t in (1, 2, 3))
        by = {}
        for w in R: by.setdefault((w["st"], w["seg"]), []).append(w)
        for k_, n_ in ((1, 1), (2, 3), (3, 5)):
            res = Counter(); tot = Counter(); emp_s = 0.0
            for (st, seg), ws in by.items():
                ws = sorted(ws, key=lambda w: w["off"])
                for b0 in range(0, len(ws) - n_ + 1, n_):
                    blk = ws[b0:b0 + n_]; d = sum(fire(w) for w in blk) >= k_; act = blk[0]["act"]; tot[act] += 1; res[act] += d
                    if act == "empty": emp_s += n_ * Lw
            if not tot: continue
            fa_h = res["empty"] / (emp_s / 3600) if emp_s else np.nan
            print(f"    {Lw:5.0f} s windows, {k_} of {n_} (reaction {Lw * n_:5.0f} s): " + ", ".join(f"{a} {res[a]}/{tot[a]}" for a in ("walking", "standing", "sitting", "lying", "empty") if tot[a]) + f"; false alarms {fa_h:.1f} per hour")


# ------------------------------------------------------------------------------------------------ part: fixed (A2.6, A2.7)
G2 = None


def part_fixed():
    import rawwin
    Gd = rawwin.GOOD; LFd = rawwin.LTF[Gd]; FIELDS = {0: np.where(LFd == 0)[0], 1: np.where(LFd == 1)[0]}
    A = json.load(open(sys.argv[3])); W = [w for w in A["windows"] if all(w["links"].get(str(t)) for t in (1, 2, 3)) and not w["short_empty"]]
    # A2.6: per session, the pattern estimated on the OTHER sessions' nobody-home recordings (cache amplitudes, dB, per field, first component)
    rows = {st: {0: [], 1: []} for st in STAMPS}
    for st in STAMPS:
        for g in a1.segments(st):
            if g["act"] != "empty" or g["dur"] < 110: continue
            for tx in (1, 2, 3):
                t, seq, rssi, amp = arr(st, tx, g["t0"] + 30, g["t0"] + g["dur"] - 5); db = 20 * np.log10(np.maximum(amp, 1e-3))[::4]
                for f, idx in FIELDS.items():
                    X = db[:, idx] - db[:, idx].mean(0); rows[st][f].append(X - X.mean(1, keepdims=True))
    V = {}
    for st in STAMPS:
        V[st] = {}
        for f in (0, 1):
            X = np.vstack([x for o in STAMPS if o != st for x in rows[o][f]]); V[st][f] = np.linalg.svd(X - X.mean(0), full_matrices=False)[2][0]
    def remove(amp, Vs):
        db = 20 * np.log10(np.maximum(amp, 1e-3)); out = db.copy()
        for f, idx in FIELDS.items():
            X = db[:, idx] - db[:, idx].mean(0); out[:, idx] = db[:, idx] - np.outer(X @ Vs[f], Vs[f])
        A_ = 10 ** (out / 20)
        for f, idx in FIELDS.items(): A_[:, idx] /= np.maximum(A_[:, idx].mean(1, keepdims=True), 1e-9)
        return A_
    global G2
    G2 = V
    with get_context("fork").Pool(8) as pool: R = pool.map(job_fixed, W, chunksize=2)
    print("=" * 110); print("A2.6 THE RECEIVER'S FIXED PATTERN REMOVED (estimated on the other sessions' nobody-home recordings; A1's 50 s windows; registered J1b-z and walking cut)"); print("=" * 110)
    def fire(lk): return any(lk[t]["zf"] > sns.J1_Z or lk[t]["zs"] > sns.J1_Z for t in (1, 2, 3))
    def firep(lk): return fire(lk) or any(lk[t]["zp"] > sns.J1_Z for t in (1, 2, 3))
    def walk(lk): return fire(lk) and max(lk[t]["fast"] for t in (1, 2, 3)) > sns.WALK_FAST
    for nm, get in (("A1 (as registered)", lambda w, z: {t: w["links"][str(t)] | {"zp": w["links"][str(t)]["zp"] if w["links"][str(t)]["zp"] is not None else -9} for t in (1, 2, 3)}), ("pattern removed", lambda w, z: z)):
        line = []
        for act in ("walking", "standing", "sitting", "lying", "empty"):
            xs = [(w, z) for w, z in R if w["act"] == act and z]
            line.append(f"{act} present {sum(fire(get(w, z)) for w, z in xs)}/{len(xs)} (with the projection {sum(firep(get(w, z)) for w, z in xs)}), called walking {sum(walk(get(w, z)) for w, z in xs)}")
        print(f"  {nm}: " + "; ".join(line))



def job_fixed(w):
    rng = np.random.default_rng(zlib.crc32(f"{w['st']}{w['seg']}{w['off']}fixed".encode())); out = {}
    import rawwin
    Gd = rawwin.GOOD; LFd = rawwin.LTF[Gd]; FIELDS = {0: np.where(LFd == 0)[0], 1: np.where(LFd == 1)[0]}
    for tx in (1, 2, 3):
        t, seq, rssi, amp = arr(w["st"], tx, w["a"], w["b"])
        if len(t) < sns.FAST_PKTS: return w, None
        db = 20 * np.log10(np.maximum(amp, 1e-3)); o = db.copy()
        for f, idx in FIELDS.items():
            X = db[:, idx] - db[:, idx].mean(0); o[:, idx] = db[:, idx] - np.outer(X @ G2[w["st"]][f], G2[w["st"]][f])
        A_ = 10 ** (o / 20)
        for f, idx in FIELDS.items(): A_[:, idx] /= np.maximum(A_[:, idx].mean(1, keepdims=True), 1e-9)
        X = sns.blocks(t, A_, w["a"], w["b"]); zf, zs = sns.zlink_arrays(t, seq, A_, w["a"], w["b"], rng); zp = sns.zlink_arrays(t, seq, A_, w["a"], w["b"], rng, use_proj=True)[1]
        out[tx] = dict(fast=float(sns.fast_stat(A_, seq)), zf=float(zf), zs=float(zs), zp=float(zp))
    return w, out

if __name__ == "__main__":
    {"rest": part_rest, "count": part_count, "kofn": part_kofn, "fixed": part_fixed}[sys.argv[1]]()
