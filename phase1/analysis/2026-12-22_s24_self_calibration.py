"""S24 (exploratory; plan committed before any outcome: docs/results/2026-12-22_s24_plan.md): can a place calibrate
itself without a labelled empty recording? V1's thresholds (median + 5 robust spreads of the best link's fast and slow
statistics, 50 s windows every 5 s) from (i) the quietest contiguous 5 minutes or (ii) the lowest 10 % of windows of
everything the system has seen at that place, no label used; scored on S23's windows next to V1 with its labelled
baseline; and a stress test with less and less empty time in the pool. The frozen functions are imported, never changed.

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-22_s24_self_calibration.py AMPCACHE 3DO_CACHE WALLHACK_CACHE S23_WINDOWS.json
"""
import importlib.util, json, math, os, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import ampcache, corrections, extdata  # noqa: E402
_h = importlib.util.spec_from_file_location("hs", HERE / "score_helper_and_second_place.py"); hs = importlib.util.module_from_spec(_h); sys.modules["hs"] = hs; _h.loader.exec_module(hs)
sns = sys.modules["sns"]
STAMPS = ["2026-12-20_013941", "2026-12-20_020702", "2026-12-20_222340", "2026-12-21_223210"]
ROOMS = ("Room A", "Room B", "Room C")
D3 = ROOT / "data/external/3DO/unzipped/3DO"; WH = ROOT / "data/external/wallhack1.8k/unzipped/wallhack1.8k"
W, STEP, RUN = sns.V1_WIN, sns.V1_STEP, 51                           # 51 starts on the 5 s grid cover 300 s; pools from each recording's start
KS = (None, 5, 2, 1, 0)                                                # the stress test: minutes of empty time kept


# ------------------------------------------------------------------------------------------------ pools
def our_segments(st):
    sp = ROOT / f"phase1/data/{st}_session.json"; side = json.loads(sp.read_text()); corr = corrections.load(sp); rep = corrections.replaced(corr); relab = {}
    for r in corr.get("relabel", []): relab.setdefault(r["segment"], {})[r["field"]] = r["corrected"]
    out = []
    for g in side["segments"]:
        if g.get("deleted") or g.get("t_start") is None or g.get("t_stop") is None or g["id"] in rep: continue
        g = dict(g, **relab.get(g["id"], {}))
        if g["kind"] == "baseline" or (g["kind"] == "test" and g.get("truth") == "Empty"): lab = "empty"
        elif g["kind"] == "test" and g.get("truth") in ROOMS: lab = "walking"
        elif g["kind"] == "teach": lab = g.get("activity") or "other"
        else: lab = "other"
        out.append(dict(rec=f"{st} #{g['id']}", key=st, t0=g["t_start"], t1=g["t_stop"], lab=lab, baseline=g["kind"] == "baseline"))
    return sorted(out, key=lambda s: s["t0"])


def stats_grid(t, seq, amps, t0, t1):
    """50 s windows every 5 s from t0: the best link's fast and slow statistics"""
    out = []; a = t0
    while a + W <= t1 + 1e-9:
        f, s = [], []
        for (tt, sq, am) in zip(t, seq, amps):
            i, j = np.searchsorted(tt, [a, a + W])
            if j - i < sns.FAST_PKTS: continue
            X = sns.blocks(tt[i:j], am[i:j], a, a + W); f.append(sns.fast_stat(am[i:j], sq[i:j])); s.append(sns.lag1_mean(sns.highpass(X)) if len(X) >= 20 else np.nan)
        if f: out.append((a, a + W, float(np.nanmax(f)), float(np.nanmax(s))))
        a += STEP
    return out


def job(args):
    kind, x, caches = args
    if kind == "ours":
        st, seg = x; c = ampcache.load(Path(caches[0]), st); T, Q, A = [], [], []
        for tx in (1, 2, 3):
            t, seq, _, amp = ampcache.window(c, tx, seg["t0"], seg["t1"]); seq = np.asarray(seq).astype(np.int64); o = np.argsort(seq, kind="stable")
            T.append(np.asarray(t)[o]); Q.append(seq[o]); A.append(np.asarray(amp)[o])
        return dict(seg, windows=[dict(a=a, b=b, f=f, s=s, lab=seg["lab"]) for a, b, f, s in stats_grid(T, Q, A, seg["t0"], seg["t1"])])
    path, rec, key, lab, cache = x; d = extdata.cached(path, cache); t, seq, amp = d["t"], d["seq"], sns.perfield(d["csi"]); cls = d["cls"]
    out = []
    for a, b, f, s in stats_grid([t], [seq], [amp], t[0], t[-1]):
        i, j = np.searchsorted(t, [a, b]); cc = cls[i:j]
        wl = {0: "empty", 1: "walking", 2: "sitting", 3: "lying"}.get(int(np.bincount(cc[cc >= 0]).argmax()), lab) if kind == "3do" and (cc >= 0).any() else lab
        out.append(dict(a=a, b=b, f=f, s=s, lab=wl))
    return dict(rec=rec, key=key, t0=float(t[0]), t1=float(t[-1]), lab=lab, baseline=(lab == "empty"), windows=out)


def build_pools(caches):
    jobs = [("ours", (st, seg), caches) for st in STAMPS for seg in our_segments(st)]
    for day in ("d1", "d2", "d3"):
        for p in sorted((D3 / day).glob("*/csiposreg.csv")):
            lab = {"b": "empty", "w": "walking", "s": "sitting", "l": "lying"}[p.parent.name[0]]
            jobs.append(("3do", (str(p), f"{day}/{p.parent.name}", day, lab, caches[1]), caches))
    for sc in ("LOS", "NLOS"):
        for sy in ("BQ", "PIFA"):
            for f in ["b1"] + [f"w{i}" for i in range(1, 6)] + [f"ww{i}" for i in range(1, 6)]:
                jobs.append(("wh", (str(WH / sc / sy / f"{f}.csv"), f"{sc}/{sy}/{f}", f"{sc}/{sy}", "empty" if f == "b1" else "walking", caches[2]), caches))
    with Pool(8) as pool: recs = pool.map(job, jobs)
    pools = {}
    for (kind, _, _), r in zip(jobs, recs):
        ds = {"ours": "ours", "3do": "3DO", "wh": "Wallhack"}[kind]; pools.setdefault((ds, r["key"]), []).append(r)
    return pools


# ------------------------------------------------------------------------------------------------ choosing and scoring
def limit_empty(recs, k):
    """keep all person time and only the first k minutes of empty time, in recording order"""
    if k is None: return recs
    out, left = [], k * 60.0
    for r in recs:
        if r["lab"] != "empty": out.append(r); continue
        if left <= 0 or not r["windows"]: out.append(dict(r, windows=[])); continue
        s0 = r["windows"][0]["a"]; keep = [w for w in r["windows"] if w["b"] <= s0 + left + 1e-9]
        out.append(dict(r, windows=keep)); left -= (keep[-1]["b"] - s0) if keep else left
    return out


def choose(recs, version):
    """-> (thresholds, source intervals [(rec_key, a, b)], the chosen windows) or None"""
    if version == "i":
        best = None
        for r in recs:
            ws = r["windows"]
            if len(ws) < RUN: continue
            s = np.array([w["s"] for w in ws]); m = np.convolve(s, np.ones(RUN) / RUN, mode="valid"); k = int(np.nanargmin(m))
            if best is None or m[k] < best[0]: best = (m[k], r, ws[k:k + RUN])
        if best is None: return None
        _, r, ch = best
    else:
        allw = [(w, r) for r in recs for w in r["windows"] if np.isfinite(w["s"])]
        if len(allw) < 10: return None
        allw.sort(key=lambda x: x[0]["s"]); n = max(10, math.ceil(0.1 * len(allw))); sel = allw[:n]; ch = [w for w, _ in sel]
    thr = sns.v1_thresholds([w["f"] for w in ch], [w["s"] for w in ch])
    if version == "i": src = [(src_key(r), ch[0]["a"], ch[-1]["b"])]
    else: src = [(src_key(rr), w["a"], w["b"]) for w, rr in sel]
    return thr, src, ch


def src_key(r): return r["key"] if r["rec"].startswith("20") else r["rec"]        # ours: the session (absolute times); theirs: the recording


def overlap(key, a, b, src):
    iv = sorted((x, y) for k, x, y in src if k == key); tot, cur = 0.0, None
    for x, y in iv:                                                    # union of the source intervals, clipped to [a, b)
        x, y = max(x, a), min(y, b)
        if y <= x: continue
        if cur and x <= cur[1]: cur = (cur[0], max(cur[1], y))
        else:
            if cur: tot += cur[1] - cur[0]
            cur = (x, y)
    if cur: tot += cur[1] - cur[0]
    return tot


def score(scored, thr, src):
    out = {}
    for w in scored:
        if overlap(w["key"], w["a"], w["b"], src) > 0.5 * (w["b"] - w["a"]): continue
        pres = (w["bf"] > thr[0]) or (w["bs"] > thr[1]); call = "walking" if pres and w["bf"] > sns.WALK_FAST else ("present" if pres else "not present")
        hit = (call != "not present") if w["lab"] in ("empty", "standing", "sitting", "lying") else (call == "walking")
        k, n = out.get(w["lab"], (0, 0)); out[w["lab"]] = (k + int(hit), n + 1)
    return out


def kn(k, n):
    if n == 0: return "0 of 0"
    lo, hi = hs.clopper_pearson(k, n); return f"{k} of {n} ({100 * k / n:.0f} %, {100 * lo:.0f}-{100 * hi:.0f})"


def add(acc, res):
    for lab, (k, n) in res.items(): a = acc.get(lab, (0, 0)); acc[lab] = (a[0] + k, a[1] + n)


def main():
    caches = sys.argv[1:4]; assert os.environ.get("CSI_PERFIELD") == "1"
    S = [r for r in json.loads(Path(sys.argv[4]).read_text()) if r["links"]]
    scored = []
    for r in S:
        w = r["w"]; key = w["rec"].split(" #")[0] if w["ds"] == "ours" else w["rec"]
        pk = (w["ds"], key if w["ds"] == "ours" else (w["rec"].split("/")[0] if w["ds"] == "3DO" else "/".join(w["rec"].split("/")[:2])))
        scored.append(dict(ds=w["ds"], pool=pk, key=key, a=w["a"], b=w["b"], lab=w["lab"], bf=max(l["fast"] for l in r["links"].values()),
                           bs=max(l["plain"]["reg"][0] for l in r["links"].values())))
    pools = build_pools(caches)
    print("S24 (exploratory; plan da0c35b)\n")
    for (ds, key), recs in sorted(pools.items()):
        nw = sum(len(r["windows"]) for r in recs); ne = sum(len(r["windows"]) for r in recs if r["lab"] == "empty")
        print(f"  pool {ds} {key}: {len(recs)} recordings, {nw} windows ({nw * STEP / 60:.0f} min of starts), of them empty {ne} ({100 * ne / max(nw, 1):.0f} %)")
    classes = {"ours": ("empty", "walking", "standing", "sitting", "lying"), "3DO": ("empty", "walking", "sitting", "lying"), "Wallhack": ("empty", "walking")}
    results = {}
    for k in KS:
        print(f"\n=== empty time kept in the pool: {'all' if k is None else f'{k} min'}")
        for ds in ("ours", "3DO", "Wallhack"):
            acc = {"labelled": {}, "i": {}, "ii": {}}; notes = {"i": [], "ii": []}
            for (d, key), recs in sorted(pools.items()):
                if d != ds: continue
                sc = [w for w in scored if w["pool"] == (d, key)]
                if k is None:                                             # V1 with its labelled baseline
                    if ds == "ours": base = next((r for r in recs if r.get("baseline") and r["lab"] == "empty"), None)
                    else: base = next(r for r in recs if r["rec"].endswith("/b1"))
                    bw = [w for w in base["windows"] if w["a"] >= base["t0"] + sns.DROP_S - 1e-9] if base else []          # as registered: from 60 s
                    if ds == "Wallhack": bw = [w for w in bw if w["b"] <= 330.0 + 1e-9]
                    if bw:
                        thr = sns.v1_thresholds([w["f"] for w in bw], [w["s"] for w in bw]); add(acc["labelled"], score(sc, thr, [(src_key(base), bw[0]["a"], bw[-1]["b"])]))
                pr = limit_empty(recs, k)
                for v in ("i", "ii"):
                    c = choose(pr, v)
                    if c is None: notes[v].append(f"{key}: no stretch"); continue
                    thr, src, ch = c; add(acc[v], score(sc, thr, src))
                    notes[v].append(f"{key}: {100 * np.mean([w['lab'] == 'empty' for w in ch]):.0f} % empty (" + ", ".join(f"{lab} {sum(w['lab'] == lab for w in ch)}" for lab in sorted({w['lab'] for w in ch})) + f"); thresholds fast {thr[0]:+.3f}, slow {thr[1]:+.3f}")
            results[(k, ds)] = acc
            print(f"  {ds}:")
            if k is None: print("    V1, labelled baseline: " + "; ".join(f"{lab} {kn(*acc['labelled'].get(lab, (0, 0)))}" for lab in classes[ds]))
            for v, name in (("i", "(i) quietest 5 min"), ("ii", "(ii) lowest 10 %")):
                print(f"    {name}: " + "; ".join(f"{lab} {kn(*acc[v].get(lab, (0, 0)))}" for lab in classes[ds]))
                print("        chosen: " + " | ".join(notes[v]))
    # day 1's self-chosen thresholds on days 2 and 3 (3DO, full pools)
    print("\n=== 3DO: day 1's self-chosen thresholds on days 2 and 3 (full pools)")
    for v in ("i", "ii"):
        thr, src, ch = choose(pools[("3DO", "d1")], v); acc = {}
        for day in ("d2", "d3"): add(acc, score([w for w in scored if w["pool"] == ("3DO", day)], thr, []))
        print(f"  ({v}): " + "; ".join(f"{lab} {kn(*acc.get(lab, (0, 0)))}" for lab in classes["3DO"]))
    # verdict
    print("\n=== VERDICT (plan): matches the labelled baseline if false alarms <= max(5 %, labelled's) and every resting class >= labelled's minus a tenth of its windows (at least 1), walking >= labelled's minus 1")
    def matches(acc_v, acc_l, ds):
        k, n = acc_v.get("empty", (0, 0)); kl, nl = acc_l.get("empty", (0, 0))
        ok = (n == 0) or (k / n <= max(0.05, kl / nl if nl else 0) + 1e-12)
        for lab in [c for c in classes[ds] if c in ("standing", "sitting", "lying")]:
            kv, nv = acc_v.get(lab, (0, 0)); kL, nL = acc_l.get(lab, (0, 0)); ok &= kv >= kL - max(1, nv // 10)
        kv, _ = acc_v.get("walking", (0, 0)); kL, _ = acc_l.get("walking", (0, 0)); ok &= kv >= kL - 1
        return ok
    for v in ("i", "ii"):
        line = []
        for k in KS:
            m = [matches(results[(k, ds)][v], results[(None, ds)]["labelled"], ds) for ds in ("ours", "3DO", "Wallhack")]
            line.append(f"{'all' if k is None else f'{k} min'}: " + "/".join("yes" if x else "NO" for x in m))
        full = all(matches(results[(None, ds)][v], results[(None, ds)]["labelled"], ds) for ds in ("ours", "3DO", "Wallhack"))
        five = all(matches(results[(5, ds)][v], results[(None, ds)]["labelled"], ds) for ds in ("ours", "3DO", "Wallhack"))
        print(f"  ({v}) matches (ours/3DO/Wallhack) by empty time kept: " + "; ".join(line) + f" -> {'CLEARLY WORKS' if full and five else 'does not clearly work'}")


if __name__ == "__main__":
    main()
