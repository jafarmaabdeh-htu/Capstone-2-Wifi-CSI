"""S24, version (iii) "quiet stretches pooled" (exploratory, POST HOC: defined after (i) and (ii)
were seen; written into the S24 plan before it was computed, d00095e). Q = the quietest contiguous 5 minutes (as (i));
V1's thresholds from Q; every recording cut into consecutive 5-minute stretches (51 windows; shorter recordings and
remainders not used); a stretch is quiet-looking if 25 or fewer of its 51 windows are present by Q's thresholds; final
thresholds = V1 over the union of Q and every quiet-looking stretch. Scored like (i) and (ii) (functions imported from
the S24 script), with the marks of the S24 plan.

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-22_s24b_quiet_pooled.py AMPCACHE 3DO_CACHE WALLHACK_CACHE S23_WINDOWS.json
"""
import importlib.util, json, os, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
_m = importlib.util.spec_from_file_location("s24", HERE / "2026-12-22_s24_self_calibration.py"); s24 = importlib.util.module_from_spec(_m); sys.modules["s24"] = s24; _m.loader.exec_module(s24)
sns = s24.sns; PER = int(round(300 / s24.STEP)); CLASSES = {"ours": ("empty", "walking", "standing", "sitting", "lying"), "3DO": ("empty", "walking", "sitting", "lying"), "Wallhack": ("empty", "walking")}


def aligned_stretches(r):
    by = {int(round((w["a"] - r["t0"]) / s24.STEP)): w for w in r["windows"]}; out = []; j = 0
    while all(PER * j + i in by for i in range(s24.RUN)):
        out.append([by[PER * j + i] for i in range(s24.RUN)]); j += 1
    return out


def version_iii(recs):
    c = s24.choose(recs, "i")
    if c is None: return None
    thr_q, src_q, ch_q = c; pooled = {}; src = list(src_q); kinds = []
    for w in ch_q: pooled[(src_q[0][0], round(w["a"], 3))] = w
    for r in recs:
        for st in aligned_stretches(r):
            npres = sum((w["f"] > thr_q[0]) or (w["s"] > thr_q[1]) for w in st)
            if npres <= (s24.RUN - 1) // 2:
                for w in st: pooled[(s24.src_key(r), round(w["a"], 3))] = w
                src.append((s24.src_key(r), st[0]["a"], st[-1]["b"]))
                labs = [w["lab"] for w in st]; kinds.append(max(set(labs), key=labs.count))
    ws = list(pooled.values()); thr = sns.v1_thresholds([w["f"] for w in ws], [w["s"] for w in ws])
    return thr, src, kinds, thr_q, len(ws)


def calls(sc, thr, src):
    """per scored window: None if more than half inside the source, else (found?)"""
    out = []
    for w in sc:
        if src is not None and s24.overlap(w["key"], w["a"], w["b"], src) > 0.5 * (w["b"] - w["a"]): out.append(None); continue
        pres = (w["bf"] > thr[0]) or (w["bs"] > thr[1]); walk = pres and w["bf"] > sns.WALK_FAST
        out.append(walk if w["lab"] == "walking" else pres)
    return out


def labelled(recs, ds):
    if ds == "ours": base = next((r for r in recs if r.get("baseline") and r["lab"] == "empty"), None)
    else: base = next(r for r in recs if r["rec"].endswith("/b1"))
    bw = [w for w in base["windows"] if w["a"] >= base["t0"] + sns.DROP_S - 1e-9] if base else []
    if ds == "Wallhack": bw = [w for w in bw if w["b"] <= 330.0 + 1e-9]
    return sns.v1_thresholds([w["f"] for w in bw], [w["s"] for w in bw]), [(s24.src_key(base), bw[0]["a"], bw[-1]["b"])]


def main():
    caches = sys.argv[1:4]; assert os.environ.get("CSI_PERFIELD") == "1"
    S = [r for r in json.loads(Path(sys.argv[4]).read_text()) if r["links"]]; scored = []
    for r in S:
        w = r["w"]; key = w["rec"].split(" #")[0] if w["ds"] == "ours" else w["rec"]
        pk = (w["ds"], key if w["ds"] == "ours" else (w["rec"].split("/")[0] if w["ds"] == "3DO" else "/".join(w["rec"].split("/")[:2])))
        scored.append(dict(ds=w["ds"], pool=pk, key=key, a=w["a"], b=w["b"], lab=w["lab"], bf=max(l["fast"] for l in r["links"].values()), bs=max(l["plain"]["reg"][0] for l in r["links"].values())))
    pools = s24.build_pools(caches)
    print("S24 version (iii), quiet stretches pooled (exploratory, post hoc; definition d00095e)\n")
    verdict = {}
    for k in s24.KS:
        print(f"=== empty time kept in the pool: {'all' if k is None else f'{k} min'}")
        for ds in ("ours", "3DO", "Wallhack"):
            acc, accl, miss, inside, notes = {}, {}, {}, {}, []
            for (d, key), recs in sorted(pools.items()):
                if d != ds: continue
                sc = [w for w in scored if w["pool"] == (d, key)]; thr_l, src_l = labelled(recs, ds); cl = calls(sc, thr_l, src_l)
                v = version_iii(s24.limit_empty(recs, k))
                if v is None: notes.append(f"{key}: no 5-minute stretch"); continue
                thr, src, kinds, thr_q, nwin = v; ci = calls(sc, thr, src); cn = calls(sc, thr, None)
                for w, a, b, c in zip(sc, cl, ci, cn):
                    if b is not None: x = acc.get(w["lab"], (0, 0)); acc[w["lab"]] = (x[0] + int(b), x[1] + 1)
                    if a is not None and b is not None and a and not b and w["lab"] != "empty": miss[w["lab"]] = miss.get(w["lab"], 0) + 1
                    if a is not None and b is not None: x = accl.get(w["lab"], (0, 0)); accl[w["lab"]] = (x[0] + int(a), x[1] + 1)
                    if b is None and w["lab"] in ("standing", "sitting", "lying"): x = inside.get(w["lab"], (0, 0)); inside[w["lab"]] = (x[0] + int(c), x[1] + 1)
                comp = {lab: kinds.count(lab) for lab in sorted(set(kinds))}
                notes.append(f"{key}: Q fast {thr_q[0]:+.3f} slow {thr_q[1]:+.3f}; pooled {len(kinds)} stretches " + str(comp) + f", {nwin} windows; final fast {thr[0]:+.3f} slow {thr[1]:+.3f}")
            verdict[(k, ds)] = (acc, miss)
            print(f"  {ds}: (iii) " + "; ".join(f"{lab} {s24.kn(*acc.get(lab, (0, 0)))}" for lab in CLASSES[ds]))
            print(f"       V1 labelled on the windows scored by both: " + "; ".join(f"{lab} {accl.get(lab, (0, 0))[0]} of {accl.get(lab, (0, 0))[1]}" for lab in CLASSES[ds])
                  + f"; people V1 finds and (iii) misses: {miss if miss else 'none'}")
            if inside: print("       resting windows inside pooled stretches (left out above), still called present: " + "; ".join(f"{lab} {x[0]} of {x[1]}" for lab, x in inside.items()))
            print("       " + " | ".join(notes))
    print("\n=== 3DO: day 1's (iii) thresholds on days 2 and 3 (full pools)")
    thr, src, kinds, thr_q, nwin = version_iii(pools[("3DO", "d1")]); acc = {}
    for w in [w for w in scored if w["pool"][0] == "3DO" and w["pool"][1] in ("d2", "d3")]:
        pres = (w["bf"] > thr[0]) or (w["bs"] > thr[1]); hit = (pres and w["bf"] > sns.WALK_FAST) if w["lab"] == "walking" else pres
        x = acc.get(w["lab"], (0, 0)); acc[w["lab"]] = (x[0] + int(hit), x[1] + 1)
    print("  " + "; ".join(f"{lab} {s24.kn(*acc.get(lab, (0, 0)))}" for lab in CLASSES["3DO"]))
    print("\n=== MARKS: at home at most 1 empty window present; 3DO and Wallhack at most 5 %; no person V1 finds is missed")
    for k in s24.KS:
        res = []
        for ds in ("ours", "3DO", "Wallhack"):
            acc, miss = verdict[(k, ds)]; e = acc.get("empty", (0, 0))
            ok = (e[0] <= 1 if ds == "ours" else e[0] <= 0.05 * e[1]) and not miss and sum(n for lab, (kk, n) in acc.items() if lab != "empty") > 0
            res.append(("yes" if ok else "NO") + f" (empty {e[0]} of {e[1]}, missed {sum(miss.values())})")
        print(f"  {'all' if k is None else f'{k} min'}: ours {res[0]}; 3DO {res[1]}; Wallhack {res[2]}")


if __name__ == "__main__":
    main()
