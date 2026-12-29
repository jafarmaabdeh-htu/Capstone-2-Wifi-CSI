"""A1 (exploratory, a re-analysis; plan docs/results/2026-12-22_a1_plan.md, committed before any outcome): the registered
flow as it stands on every 50 s window of the four sessions, and the five questions with their metrics. Per window and
board it also stores the values A2 builds on (fast, plain slow, projection, their J1b-z z, RSSI), in a JSON beside the
output.

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-22_a1_before_table.py AMPCACHE OUT_JSON
"""
import importlib.util, json, os, sys, zlib
from collections import Counter
from multiprocessing import get_context
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import ampcache, corrections  # noqa: E402
_s = importlib.util.spec_from_file_location("sns", HERE / "score_next_session.py"); sns = importlib.util.module_from_spec(_s); sys.modules["sns"] = sns; _s.loader.exec_module(sns)
assert os.environ.get("CSI_PERFIELD") == "1"
STAMPS = ["2026-12-20_013941", "2026-12-20_020702", "2026-12-20_222340", "2026-12-21_223210"]
ROOMS = ("Room A", "Room B", "Room C"); NAME = {1: "orange", 2: "white", 3: "yellow"}
WIN, PERSON_FROM, EMPTY_FROM = 50.0, 10.0, 60.0
_C = {}


def segments(st):
    sp = ROOT / f"phase1/data/{st}_session.json"; side = json.loads(sp.read_text()); corr = corrections.load(sp); rep = corrections.replaced(corr); relab = {}
    for r in corr.get("relabel", []): relab.setdefault(r["segment"], {})[r["field"]] = r["corrected"]
    out = []
    for g in side["segments"]:
        if g.get("deleted") or g.get("t_start") is None or g.get("t_stop") is None or g["id"] in rep: continue
        g = dict(g, **relab.get(g["id"], {})); dur = g["t_stop"] - g["t_start"]
        if g["kind"] == "baseline": out.append(dict(id=g["id"], truth="Empty", act="empty", kind="baseline", t0=g["t_start"], dur=dur, predicted=None))
        elif g["kind"] == "test":
            tr = g.get("truth")
            if tr is None: continue
            out.append(dict(id=g["id"], truth=tr, act="empty" if tr == "Empty" else "walking", kind="test", t0=g["t_start"], dur=dur, predicted=g.get("predicted")))
        elif g["kind"] == "teach" and g.get("activity") in ("walking", "standing", "sitting", "lying") and g.get("place") in ROOMS + ("Hallway",):
            out.append(dict(id=g["id"], truth=g["place"], act=g["activity"], kind="teach", t0=g["t_start"], dur=dur, predicted=None))
    return out


def windows(st):
    out = []
    for g in segments(st):
        if g["act"] == "empty":
            start = EMPTY_FROM if g["dur"] >= EMPTY_FROM + WIN - 1e-6 else PERSON_FROM; short = start == PERSON_FROM
        else: start, short = PERSON_FROM, False
        a = start
        while a + WIN <= g["dur"] + 1e-6:
            out.append(dict(st=st, seg=g["id"], truth=g["truth"], act=g["act"], kind=g["kind"], a=g["t0"] + a, b=g["t0"] + a + WIN, off=a, short_empty=short, predicted=g["predicted"])); a += WIN
    return out


def arr(st, tx, a, b):
    if st not in _C: _C[st] = ampcache.load(sys.argv[1], st)
    t, seq, rssi, amp = ampcache.window(_C[st], tx, a, b); o = np.argsort(np.asarray(seq), kind="stable")
    return np.asarray(t)[o], np.asarray(seq).astype(np.int64)[o], np.asarray(rssi, float)[o], np.asarray(amp, float)[o]


def work(w):
    rng = np.random.default_rng(zlib.crc32(f"{w['st']}{w['seg']}{w['off']}".encode())); out = {}
    for tx in (1, 2, 3):
        t, seq, rssi, amp = arr(w["st"], tx, w["a"], w["b"])
        if len(t) < sns.FAST_PKTS: out[str(tx)] = None; continue
        X = sns.blocks(t, amp, w["a"], w["b"]); zf, zs = sns.zlink_arrays(t, seq, amp, w["a"], w["b"], rng); zp = sns.zlink_arrays(t, seq, amp, w["a"], w["b"], rng, use_proj=True)[1]
        out[str(tx)] = dict(fast=float(sns.fast_stat(amp, seq)), slow=float(sns.lag1_mean(sns.highpass(X))) if len(X) >= 20 else None,
                            proj=float(sns.lag1_mean(sns.highpass(X @ sns.B3))) if len(X) >= 20 else None, zf=float(zf), zs=float(zs), zp=float(zp) if np.isfinite(zp) else None,
                            rssi=float(np.median(rssi)), n=int(len(t)))
    return dict(w, links=out)


def v1_thr(st):
    g = next(s for s in segments(st) if s["kind"] == "baseline"); F, S = [], []
    for a in np.arange(EMPTY_FROM, g["dur"] - WIN + 1e-6, 5.0):
        f, s = [], []
        for tx in (1, 2, 3):
            t, seq, rssi, amp = arr(st, tx, g["t0"] + a, g["t0"] + a + WIN)
            if len(t) < sns.FAST_PKTS: continue
            X = sns.blocks(t, amp, g["t0"] + a, g["t0"] + a + WIN); f.append(sns.fast_stat(amp, seq)); s.append(sns.lag1_mean(sns.highpass(X)))
        if len(f) == 3: F.append(max(f)); S.append(max(s))
    tf, ts = sns.v1_thresholds(F, S); return dict(fast=float(tf), slow=float(ts), base=g["id"])


def main():
    W = [w for st in STAMPS for w in windows(st)]
    with get_context("fork").Pool(8) as pool: R = pool.map(work, W, chunksize=2)
    thr = {st: v1_thr(st) for st in STAMPS}
    json.dump(dict(windows=R, v1=thr), open(sys.argv[2], "w"))
    report(R, thr)


# ------------------------------------------------------------------------------------------------ metrics
def wilson(k, n, z=1.96):
    if n == 0: return (np.nan, np.nan)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return (c - h, c + h)


def prf(y, p, classes):
    out = {}
    for c in classes:
        tp = sum((a == c) and (b == c) for a, b in zip(y, p)); fp = sum((a != c) and (b == c) for a, b in zip(y, p)); fn = sum((a == c) and (b != c) for a, b in zip(y, p))
        pr = tp / (tp + fp) if tp + fp else np.nan; rc = tp / (tp + fn) if tp + fn else np.nan; f1 = 2 * pr * rc / (pr + rc) if pr + rc and np.isfinite(pr) and np.isfinite(rc) else np.nan
        out[c] = (pr, rc, f1, tp + fn)
    return out


def boot(y, p, groups, fn, n=2000, seed=1):
    """resample whole steps (groups) with replacement; fn(y, p) -> number"""
    rng = np.random.default_rng(seed); g = np.array(groups); ug = np.unique(g); idx = {u: np.where(g == u)[0] for u in ug}; vals = []
    y = np.array(y, dtype=object); p = np.array(p, dtype=object)
    for _ in range(n):
        pick = rng.choice(ug, len(ug)); ii = np.concatenate([idx[u] for u in pick]); v = fn(list(y[ii]), list(p[ii]))
        if np.isfinite(v): vals.append(v)
    return (float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))) if vals else (np.nan, np.nan)


def bal(y, p):
    cl = sorted(set(y)); return float(np.mean([np.mean([b == c for a, b in zip(y, p) if a == c]) for c in cl])) if cl else np.nan


def acc(y, p): return float(np.mean([a == b for a, b in zip(y, p)])) if y else np.nan


def table(title, y, p, groups, classes, mark):
    print(f"\n  {title}   [{mark}]")
    cm = Counter(zip(y, p)); preds = sorted(set(p) | set(classes), key=lambda c: (classes + sorted(set(p) - set(classes))).index(c))
    print("    truth \\ answer      " + "".join(f"{c[:12]:>13s}" for c in preds))
    for c in classes:
        if any(a == c for a in y): print(f"    {c[:20]:20s}" + "".join(f"{cm.get((c, d), 0):13d}" for d in preds))
    a_, b_ = acc(y, p), bal(y, p); ia, ib = boot(y, p, groups, acc), boot(y, p, groups, bal)
    print(f"    n {len(y)} windows ({len(set(groups))} steps); accuracy {a_:.3f} [{ia[0]:.3f}, {ia[1]:.3f}]; balanced accuracy {b_:.3f} [{ib[0]:.3f}, {ib[1]:.3f}]")
    for c, (pr, rc, f1, n) in prf(y, p, classes).items():
        if n: print(f"    {c:20s}: precision {pr:.3f}, recall {rc:.3f} (Wilson {wilson(round(rc * n), n)[0]:.2f}-{wilson(round(rc * n), n)[1]:.2f}), F1 {f1:.3f}  (n {n})")


def report(R, thr):
    R = [r for r in R if all(r["links"].get(str(tx)) for tx in (1, 2, 3))]
    def best(r, k): return max(r["links"][str(tx)][k] for tx in (1, 2, 3) if r["links"][str(tx)][k] is not None)
    def pres_J(r): return any(r["links"][str(tx)]["zf"] > sns.J1_Z or r["links"][str(tx)]["zs"] > sns.J1_Z for tx in (1, 2, 3))
    def pres_Jp(r): return pres_J(r) or any((r["links"][str(tx)]["zp"] or -9) > sns.J1_Z for tx in (1, 2, 3))
    def pres_V(r): t = thr[r["st"]]; return best(r, "fast") > t["fast"] or best(r, "slow") > t["slow"]
    def room(r): return sns.BOARD_ROOM[max((1, 2, 3), key=lambda tx: r["links"][str(tx)]["fast"])]
    near = sum(abs(r["links"][str(tx)][k] - sns.J1_Z) < 0.05 for r in R for tx in (1, 2, 3) for k in ("zf", "zs") if r["links"][str(tx)][k] is not None)
    print("=" * 118); print("A1: the registered flow as it stands, four sessions, 50 s windows (RE-ANALYSIS: the rules were set after these sessions were looked at)"); print("=" * 118)
    print("windows by session and truth: " + "; ".join(f"{st[5:16]}: " + ", ".join(f"{k} {v}" for k, v in sorted(Counter((r['act'] if r['act'] != 'empty' else ('empty, 60 s test' if r['short_empty'] else 'empty')) for r in R if r['st'] == st).items())) for st in STAMPS))
    print(f"V1 thresholds (fast / plain slow, best of three) per session: " + "; ".join(f"{st[5:16]} {t['fast']:+.3f} / {t['slow']:+.3f} (baseline #{t['base']})" for st, t in thr.items()))
    print(f"J1b-z values within 0.05 of the cut: {near} of {sum(1 for r in R for tx in (1, 2, 3) for k in ('zf', 'zs'))} (float16 cache: these may differ from the raw-file scorer)")
    groups = lambda rs: [f"{r['st']}#{r['seg']}" for r in rs]
    main = [r for r in R if not r["short_empty"]]; emp = [r for r in main if r["act"] == "empty"]; hours = len(emp) * WIN / 3600
    # 1. empty or not
    print("\n1. EMPTY OR NOT (the whole house)")
    for nm, fn in (("J1b-z, fast or plain slow (block C, no baseline)", pres_J), ("J1b-z with the projection added (block A's sitter rule)", pres_Jp)):
        y = ["empty" if r["act"] == "empty" else "someone" for r in main]; p = ["someone" if fn(r) else "empty" for r in main]
        table(nm, y, p, groups(main), ["empty", "someone"], "re-analysis")
        fa = sum(fn(r) for r in emp); print(f"    false alarms: {fa} of {len(emp)} nobody-home windows = {fa / hours:.2f} per hour of nobody-home time ({hours * 60:.0f} min; Wilson {wilson(fa, len(emp))[0]:.3f}-{wilson(fa, len(emp))[1]:.3f} of windows)")
        for act in ("walking", "standing", "sitting", "lying"):
            xs = [r for r in main if r["act"] == act]; k = sum(fn(r) for r in xs); print(f"      found present: {act:8s} {k} of {len(xs)} ({k / len(xs):.2f})")
    vm = [r for r in main if not (r["act"] == "empty" and r["kind"] == "baseline")]; y = ["empty" if r["act"] == "empty" else "someone" for r in vm]; p = ["someone" if pres_V(r) else "empty" for r in vm]
    table("V1, the session's own baseline (its windows left out)", y, p, groups(vm), ["empty", "someone"], "re-analysis")
    ve = [r for r in vm if r["act"] == "empty"]; fa = sum(pres_V(r) for r in ve); print(f"    false alarms: {fa} of {len(ve)} = {fa / (len(ve) * WIN / 3600):.2f} per hour")
    for act in ("walking", "standing", "sitting", "lying"):
        xs = [r for r in vm if r["act"] == act]; k = sum(pres_V(r) for r in xs); print(f"      found present: {act:8s} {k} of {len(xs)} ({k / len(xs):.2f})")
    sh = [r for r in R if r["short_empty"]]
    if sh: print(f"  the 60 s Empty tests of 22:23 (10-60 s, the user may still have been leaving): J1b-z fires in {sum(pres_J(r) for r in sh)} of {len(sh)}")
    print("  per room: a person in one room raises boards at other doors (S21), so 'Room X is empty' is not measured; it follows only from 'the house is empty', or from naming the person's room (2)")
    # 2. which room
    print("\n2. WHICH ROOM (the registered room rule: the board with the highest fast statistic), by activity")
    for act in ("walking", "standing", "sitting", "lying", "all"):
        xs = [r for r in main if r["act"] != "empty" and (act == "all" or r["act"] == act)]
        y = [r["truth"] for r in xs]; p = [room(r) for r in xs]
        table(f"{act} (person windows, whatever the presence call)", y, p, groups(xs), list(ROOMS) + ["Hallway"], "re-analysis")
    bt = [r for r in R if r["kind"] == "test" and r["predicted"] is not None]
    seen = {}
    for r in bt: seen[(r["st"], r["seg"])] = (r["truth"], r["predicted"])
    if seen:
        y = [v[0] for v in seen.values()]; p = [v[1] for v in seen.values()]
        print(f"\n  the page's live answers in the blind tests (its installed model; one answer per test)   [BLIND TEST]")
        cm = Counter(zip(y, p)); cl = sorted(set(y) | set(p))
        for c in sorted(set(y)): print(f"    {c:10s}: " + ", ".join(f"{d} {cm.get((c, d), 0)}" for d in cl if cm.get((c, d), 0)))
        print(f"    right {sum(a == b for a, b in zip(y, p))} of {len(y)}")
    # 3. walking or not
    print("\n3. WALKING OR NOT (present by J1b-z and the best fast statistic above 0.05)")
    y = ["walking" if r["act"] == "walking" else "not walking" for r in main]; p = ["walking" if (pres_J(r) and best(r, "fast") > sns.WALK_FAST) else "not walking" for r in main]
    table("all windows", y, p, groups(main), ["walking", "not walking"], "re-analysis")
    for act in ("standing", "sitting", "lying", "empty"):
        xs = [r for r in main if r["act"] == act]; k = sum(pres_J(r) and best(r, "fast") > sns.WALK_FAST for r in xs); print(f"      called walking: {act:8s} {k} of {len(xs)}")
    # 4. posture
    print("\n4. POSTURE: the registered flow answers walking / still / not present")
    y = [r["act"] for r in main]; p = [("walking" if best(r, "fast") > sns.WALK_FAST else "still") if pres_J(r) else "not present" for r in main]
    table("all windows", y, p, groups(main), ["walking", "standing", "sitting", "lying", "empty"], "re-analysis")
    print("  among standing, sitting and lying the registered flow gives the same answer ('still') or none: it does not separate them")
    def auc_of(act, key):
        a_ = [best(r, key) for r in main if r["act"] == act]; e_ = [best(r, key) for r in main if r["act"] == "empty"]; return sns.auc(a_, e_)
    for act in ("standing", "sitting", "lying"):
        print(f"  {act} against nobody home (best of three, threshold-free): AUC fast {auc_of(act, 'fast'):.2f}, plain slow {auc_of(act, 'slow'):.2f}, projection {auc_of(act, 'proj'):.2f}")
    print("\n5. ONE PERSON OR MORE: no recording has two people. Built scenes (FORECAST): the quiet-second share, two walkers in one room against one, AUC 0.83-0.89 (S34),")
    print("   any two against one 0.74, three against two 0.75 (S35); no per-window rule is registered, so no accuracy")


if __name__ == "__main__":
    main()
