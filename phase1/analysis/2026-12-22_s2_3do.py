"""S2 (exploratory; plan committed before any outcome: 9585ec5, docs/results/2026-12-22_external_datasets_plan.md):
our frozen rules, unchanged, on the public 3DO dataset (Strohmayer and Kampel, TU Wien; one person behind plasterboard
walls, ESP32-S3 boards with directional antennas, three days; Zenodo 10925351).

Windows, measures and what counts as carrying over are the plan's; this script only carries them out.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-22_s2_3do.py <cache folder> [<results json>]
"""
import importlib.util, json, sys, zlib
from multiprocessing import Pool
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import extdata  # noqa: E402
_h = importlib.util.spec_from_file_location("hs", HERE / "score_helper_and_second_place.py"); hs = importlib.util.module_from_spec(_h); sys.modules["hs"] = hs; _h.loader.exec_module(hs)
sns = sys.modules["sns"]
DATA = ROOT / "data/external/3DO/unzipped/3DO"
SHORT, SHORT_FROM = 50.0, 10.0          # the activity rule's window: 50 s from 10 s after the start (block C)
CHUNK, CHUNK_FROM = sns.CHUNK_S, sns.DROP_S   # blocks A/B: 120 s chunks after the first 60 s
NOB_FROM = sns.DROP_S                    # nobody recordings from 60 s
CLASS = {0: "nobody", 1: "walking", 2: "sitting", 3: "lying"}


def recordings():
    out = []
    for p in sorted(DATA.glob("d*/*/csiposreg.csv")):
        day, rec = p.parent.parent.name, p.parent.name; out.append(dict(day=day, rec=rec, kind={"b": "nobody", "w": "walking", "s": "sitting", "l": "lying"}[rec[0]], path=str(p)))
    return out


def bouts(cls):
    cut = np.where(cls[1:] != cls[:-1])[0] + 1; st = np.concatenate([[0], cut]); en = np.concatenate([cut, [len(cls)]])
    return [(int(a), int(b), int(cls[a])) for a, b in zip(st, en)]


def windows_of(r, t, cls):
    """[(label, kind of window, A, B)] in seconds from the recording's first packet, each inside one bout"""
    out = []
    for i0, i1, c in bouts(cls):
        lab = CLASS[c]; t0, t1 = t[i0], t[i1 - 1]
        if r["kind"] == "nobody" and lab == "nobody":
            a = t0 + NOB_FROM
            while a + SHORT <= t1 + 1e-9: out.append((lab, "short", a, a + SHORT)); a += SHORT
            a = t0 + NOB_FROM
            while a + CHUNK <= t1 + 1e-9: out.append((lab, "chunk", a, a + CHUNK)); a += CHUNK
        elif r["kind"] == "walking" and lab == "walking":
            a = t0 + SHORT_FROM
            while a + SHORT <= t1 + 1e-9: out.append((lab, "short", a, a + SHORT)); a += SHORT
        elif r["kind"] == "sitting" and lab == "sitting":
            if t0 + SHORT_FROM + SHORT <= t1 + 1e-9: out.append((lab, "short", t0 + SHORT_FROM, t0 + SHORT_FROM + SHORT))
            else: out.append((lab, "too short", t0, t1))
        elif r["kind"] == "lying" and lab == "lying":
            if t0 + SHORT_FROM + SHORT <= t1 + 1e-9: out.append((lab, "short", t0 + SHORT_FROM, t0 + SHORT_FROM + SHORT))
            a = t0 + CHUNK_FROM
            while a + CHUNK <= t1 + 1e-9: out.append((lab, "chunk", a, a + CHUNK)); a += CHUNK
    return out


def fast_windows(amp, seq, L=sns.FAST_PKTS, step=sns.FAST_STEP):
    """the fast statistic's per-window values, the same lines as sns.fast_stat before its median"""
    n = len(seq)
    if n < L: return np.zeros(0), np.zeros((0,), dtype=np.int64)
    st = np.arange(0, n - L + 1, step); idx = st[:, None] + np.arange(L)[None, :]
    X = amp[idx]; q = seq[idx].astype(np.float64)
    X = X - X.mean(1, keepdims=True); tt = q - q.mean(1, keepdims=True); den = np.maximum((tt ** 2).sum(1), 1e-9)
    X = X - tt[:, :, None] * (np.einsum("sl,slk->sk", tt, X) / den[:, None])[:, None, :]
    var = (X ** 2).mean(1); pair = (np.diff(seq[idx], axis=1) == 1).astype(np.float64); npair = pair.sum(1)
    prod = np.einsum("sl,slk->sk", pair, X[:, :-1] * X[:, 1:]) / np.maximum(npair, 1)[:, None]
    r = (prod / np.maximum(var, 1e-12)).mean(1); r[npair < sns.FAST_MIN_PAIRS] = np.nan
    return r, st


def load(r, cache):
    d = extdata.cached(r["path"], cache); csi = d["csi"]
    ok = (np.abs(csi[:, :52]).mean(1) > 0) & (np.abs(csi[:, 52:]).mean(1) > 0)
    return d["t"][ok], d["seq"][ok], sns.perfield(csi[ok]), d["cls"][ok], d["pos"][ok], int((~ok).sum()), d["repaired"]


def one(args):
    r, cache = args; t, seq, amp, cls, pos, dropped, repaired = load(r, cache); res = []
    for lab, wk, A, B in windows_of(r, t, cls):
        row = dict(day=r["day"], rec=r["rec"], kind=r["kind"], label=lab, win=wk, a=float(A), b=float(B))
        if wk == "too short": res.append(row); continue
        i, j = np.searchsorted(t, [A, B]); tw, sw, aw = t[i:j], seq[i:j], amp[i:j]
        X = sns.blocks(tw, aw, A, B)
        row.update(n=int(j - i), fast=sns.fast_stat(aw, sw), slow=sns.lag1_mean(sns.highpass(X)) if len(X) >= 20 else np.nan,
                   proj=sns.lag1_mean(sns.highpass(X @ sns.B3)) if len(X) >= 20 else np.nan,
                   loss=float(1 - len(sw) / max(sw[-1] - sw[0] + 1, 1)) if len(sw) > 1 else np.nan)
        rng = np.random.default_rng(zlib.crc32(f"{r['day']}/{r['rec']}|{A:.3f}|{B:.3f}".encode()))
        row["zf"], row["zs"] = sns.zlink_arrays(tw, sw, aw, A, B, rng)
        row["zp"] = sns.zlink_arrays(tw, sw, aw, A, B, rng, use_proj=True)[1]
        res.append(row)
    v1 = []
    if r["kind"] == "nobody":       # V1 baseline values: 50 s windows every 5 s from 60 s (fast, slow; one link)
        a = t[0] + sns.DROP_S
        while a + sns.V1_WIN <= t[-1] + 1e-9:
            i, j = np.searchsorted(t, [a, a + sns.V1_WIN]); X = sns.blocks(t[i:j], amp[i:j], a, a + sns.V1_WIN)
            v1.append((sns.fast_stat(amp[i:j], seq[i:j]), sns.lag1_mean(sns.highpass(X)) if len(X) >= 20 else np.nan)); a += sns.V1_STEP
    dist = []
    if r["kind"] == "walking":      # distance (exploratory, under assumption A1): per 200-packet window from 10 s
        i0 = np.searchsorted(t, t[0] + SHORT_FROM); rr, st = fast_windows(amp[i0:], seq[i0:])
        P = pos[i0:]
        for v, s0 in zip(rr, st):
            if np.isfinite(v): dist.append((float(v), float(np.nanmean(np.abs(P[s0:s0 + sns.FAST_PKTS, 1]))), float(np.nanmean(P[s0:s0 + sns.FAST_PKTS, 0]))))
        chk = sns.fast_stat(amp[i0:], seq[i0:]); assert abs(np.nanmedian(rr) - chk) < 1e-12, "per-window values differ from the frozen fast statistic"
    return dict(rec=f"{r['day']}/{r['rec']}", windows=res, v1=v1, dist=dist, dropped=dropped, repaired=repaired, packets=len(t))


def kn(k, n):
    if n == 0: return "0 of 0"
    lo, hi = hs.clopper_pearson(k, n); return f"{k} of {n} ({100 * k / n:.0f} %, 95 % interval {100 * lo:.0f}-{100 * hi:.0f} %)"


def ranks(x):
    o = np.argsort(x, kind="mergesort"); r = np.empty(len(x)); r[o] = np.arange(1, len(x) + 1); xs = x[o]
    i = 0
    while i < len(xs):                                   # midranks for ties
        j = i
        while j + 1 < len(xs) and xs[j + 1] == xs[i]: j += 1
        if j > i: r[o[i:j + 1]] = (i + j + 2) / 2
        i = j + 1
    return r


def auc_fast(v, pos):
    rk = ranks(v); n1 = pos.sum(); n0 = len(v) - n1; return (rk[pos].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def perm(values, groups, pos_groups, seed=7):
    """AUC of the windows of pos_groups against the rest, permutation over whole recordings: every labelling when there
    are at most 100,000, else 10,000 random ones (the observed one counted once)"""
    from math import comb
    values = np.asarray(values, float); groups = np.asarray(groups); ug = sorted(set(groups)); k = len(pos_groups)
    if comb(len(ug), k) <= 100_000:
        obs, p, n, rank = sns.perm_test(values, groups, pos_groups); return obs, p, f"{n} labellings" + (", smallest possible p not below 0.05" if 1 / n >= sns.A_ALPHA else "")
    obs = auc_fast(values, np.isin(groups, list(pos_groups))); assert abs(obs - sns.auc(values[np.isin(groups, list(pos_groups))], values[~np.isin(groups, list(pos_groups))])) < 1e-9
    rng = np.random.default_rng(seed); ge = 0
    for _ in range(10_000):
        pg = rng.choice(ug, size=k, replace=False); ge += auc_fast(values, np.isin(groups, pg)) >= obs - 1e-12
    return obs, (1 + ge) / 10_001, "10,000 random labellings"


def main():
    cache = Path(sys.argv[1]); out_json = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    R = recordings()
    with Pool(8) as pool: res = pool.map(one, [(r, str(cache)) for r in R])
    W = [w for x in res for w in x["windows"]]
    if out_json: out_json.write_text(json.dumps(dict(results=res), default=float))
    days = ("d1", "d2", "d3")
    print("S2, 3DO with our frozen rules (exploratory; plan 9585ec5)\n")
    print(f"recordings {len(R)}; packets {sum(x['packets'] for x in res):,}; packets with an empty field dropped {sum(x['dropped'] for x in res)}; "
          f"timestamps repaired {sum(x['repaired'] for x in res)}")
    short = [w for w in W if w["win"] == "short"]; chunk = [w for w in W if w["win"] == "chunk"]
    left = [w for w in W if w["win"] == "too short"]
    print(f"windows: 50 s {len(short)} (walking {sum(w['label'] == 'walking' for w in short)}, sitting {sum(w['label'] == 'sitting' for w in short)}, "
          f"lying {sum(w['label'] == 'lying' for w in short)}, nobody {sum(w['label'] == 'nobody' for w in short)}); 120 s chunks {len(chunk)} "
          f"(lying {sum(w['label'] == 'lying' for w in chunk)}, nobody {sum(w['label'] == 'nobody' for w in chunk)}); sitting bouts under 60 s left out: {len(left)} "
          f"({', '.join(f'{w['day']}/{w['rec']} {w['b'] - w['a']:.0f} s' for w in left)})")
    print(f"loss in scored windows: median {100 * np.nanmedian([w['loss'] for w in short + chunk]):.1f} %, largest {100 * np.nanmax([w['loss'] for w in short + chunk]):.1f} %")

    def present(w): return (w["zf"] > sns.J1_Z) or (w["zs"] > sns.J1_Z)
    def call(w): return "not present" if not present(w) else ("walking" if w["fast"] > sns.WALK_FAST else "still")
    # V1 thresholds per day from b1; and day 1's b1 for every day
    thr = {}
    for x in res:
        if x["rec"].endswith("/b1"):
            F = [v[0] for v in x["v1"]]; S = [v[1] for v in x["v1"]]; thr[x["rec"][:2]] = sns.v1_thresholds(F, S) + (len(F),)
    print("\nV1 thresholds from b1 (50 s windows every 5 s from 60 s): " + "; ".join(f"{d} fast {thr[d][0]:+.4f}, slow {thr[d][1]:+.4f} ({thr[d][2]} windows)" for d in days))
    def v1call(w, d):
        tf, ts, _ = thr[d]; pres = (w["fast"] > tf) or (w["slow"] > ts); return "not present" if not pres else ("walking" if w["fast"] > sns.WALK_FAST else "still")

    print("\n== Walking (the activity rule, 50 s windows from 10 s)")
    for dd in days + ("all",):
        ws = [w for w in short if w["label"] == "walking" and (dd == "all" or w["day"] == dd)]
        print(f"  {dd}: called walking with J1b-z {kn(sum(call(w) == 'walking' for w in ws), len(ws))}; present {kn(sum(present(w) for w in ws), len(ws))}; "
              f"with V1 (same day's b1) {kn(sum(v1call(w, w['day']) == 'walking' for w in ws), len(ws))}; with V1 (day 1's b1) {kn(sum(v1call(w, 'd1') == 'walking' for w in ws), len(ws))}; "
              f"fast statistic median {np.nanmedian([w['fast'] for w in ws]):+.3f}, lowest {np.nanmin([w['fast'] for w in ws]):+.3f}")
    ws = [w for w in short if w["label"] == "walking"]; k = sum(call(w) == "walking" for w in ws)
    print(f"  PLAN: carries over if at least five sixths are called walking, pooled: {k} of {len(ws)} -> {'CARRIES OVER' if k >= 5 * len(ws) / 6 else 'DOES NOT CARRY OVER'}")

    print("\n== False alarms in the nobody recordings")
    for dd in days + ("all",):
        ns = [w for w in short if w["label"] == "nobody" and (dd == "all" or w["day"] == dd)]; nc = [w for w in chunk if w["label"] == "nobody" and (dd == "all" or w["day"] == dd)]
        n23 = [w for w in ns if not w["rec"].endswith("b1")]; nd1 = [w for w in ns if not (w["day"] == "d1" and w["rec"].endswith("b1"))]
        hours = len(ns) * SHORT / 3600
        print(f"  {dd}: J1b-z plain fires in {kn(sum(present(w) for w in ns), len(ns))} of the 50 s windows ({sum(present(w) for w in ns) / hours:.1f} an hour); "
              f"projection's J1b-z in {kn(sum(w['zp'] > sns.J1_Z for w in nc), len(nc))} of the 120 s chunks; V1 (same day's b1) on b2, b3 {kn(sum(v1call(w, w['day']) != 'not present' for w in n23), len(n23))}; "
              f"V1 (day 1's b1) on every nobody window but day 1's b1 {kn(sum(v1call(w, 'd1') != 'not present' for w in nd1), len(nd1))}")
    ns = [w for w in short if w["label"] == "nobody"]; k = sum(present(w) for w in ns)
    print(f"  PLAN: carries over if at most 5 % of the 50 s windows fire, pooled: {k} of {len(ns)} -> {'CARRIES OVER' if k <= 0.05 * len(ns) else 'DOES NOT CARRY OVER'}")
    fired = [w for w in short + chunk if w["label"] == "nobody" and (present(w) if w["win"] == "short" else w["zp"] > sns.J1_Z)]
    print("  every alarm: " + ("; ".join(f"{w['day']}/{w['rec']} {w['win']} {w['a']:.0f}-{w['b']:.0f} s (z fast {w['zf']:.1f}, slow {w['zs']:.1f}, projection {w['zp']:.1f})" for w in fired) or "none"))

    def against_nobody(label, wk, key):
        rows = [w for w in (short if wk == "short" else chunk) if w["label"] in (label, "nobody") and np.isfinite(w[key])]
        out = []
        for dd in days + ("all",):
            rr = [w for w in rows if dd == "all" or w["day"] == dd]; vals = [w[key] for w in rr]; grp = [f"{w['day']}/{w['rec']}" for w in rr]
            posg = sorted({g for g, w in zip(grp, rr) if w["label"] == label})
            obs, p, how = perm(vals, grp, posg); verdict = "NOT TESTABLE" if "not below" in how else ("PASS" if (obs >= sns.A_AUC and p < sns.A_ALPHA) else "fail")
            out.append((dd, obs, p, how, verdict, sum(w["label"] == label for w in rr), sum(w["label"] == "nobody" for w in rr)))
        return out

    for label, wk in (("sitting", "short"), ("lying", "chunk"), ("lying", "short")):
        print(f"\n== {label.capitalize()} against nobody ({'50 s windows' if wk == 'short' else '120 s chunks'}{', secondary' if label == 'lying' and wk == 'short' else ''})")
        for key, name in (("proj", "projection (primary)"), ("slow", "plain slow statistic")):
            for dd, obs, p, how, verdict, n1, n0 in against_nobody(label, wk, key):
                print(f"  {name}, {dd}: AUC {obs:.3f}, p {p:.4f} ({how}; {n1} {label} against {n0} nobody windows): {verdict}")
        ls = [w for w in (short if wk == "short" else chunk) if w["label"] == label]
        for dd in days + ("all",):
            lx = [w for w in ls if dd == "all" or w["day"] == dd]
            print(f"  cold start, {dd}: projection's J1b-z {kn(sum(w['zp'] > sns.J1_Z for w in lx), len(lx))}; plain J1b-z {kn(sum(present(w) for w in lx), len(lx))}; "
                  f"the activity rule: still {sum(call(w) == 'still' for w in lx)}, walking {sum(call(w) == 'walking' for w in lx)}, not present {sum(call(w) == 'not present' for w in lx)}"
                  + (f"; V1 (same day) present {kn(sum(v1call(w, w['day']) != 'not present' for w in lx), len(lx))}" if wk == "short" else ""))
        rows = against_nobody(label, wk, "proj"); obs, p, verdict = rows[-1][1], rows[-1][2], rows[-1][4]
        if label == "sitting":
            print(f"  PLAN: carries over if the pooled projection passes: AUC {obs:.3f}, p {p:.4f} -> {'CARRIES OVER' if verdict == 'PASS' else 'DOES NOT CARRY OVER'}")
        elif wk == "chunk":
            print(f"  PLAN: our finding (lying not seen) carries over if the AUC is below 0.80: {obs:.3f} -> {'CARRIES OVER (not seen there either)' if obs < 0.80 else 'DOES NOT CARRY OVER (seen there)'}")
        med = {lab: np.nanmedian([w["proj"] for w in (short if wk == "short" else chunk) if w["label"] == lab]) for lab in (label, "nobody")}
        print(f"  medians, projection: {label} {med[label]:+.4f}, nobody {med['nobody']:+.4f}")

    print("\n== Distance (exploratory, under assumption A1: the link along x at y = 0; |y| = distance from the link line)")
    rho = []
    for x in res:
        if not x["dist"]: continue
        D = np.array(x["dist"]); r1, r2 = ranks(D[:, 0]), ranks(D[:, 1]); r3 = ranks(D[:, 2])
        rho.append((x["rec"], float(np.corrcoef(r1, r2)[0, 1]), float(np.corrcoef(r1, r3)[0, 1]), len(D), float(np.median(D[:, 1]))))
    for rec, a, b, n, my in rho: print(f"  {rec}: Spearman of the 2 s lag-1 value with |y| {a:+.2f}, with x {b:+.2f} ({n} windows; median |y| {my:.2f} m)")
    neg = sum(a < 0 for _, a, _, _, _ in rho)
    print(f"  negative with |y| in {neg} of {len(rho)} recordings (median {np.median([a for _, a, _, _, _ in rho]):+.2f}); with x: median {np.median([b for _, _, b, _, _ in rho]):+.2f}")
    print(f"  PLAN (under A1): carries over if at least 11 of the 14 recordings correlate negatively: {'CARRIES OVER' if neg >= 11 else 'DOES NOT CARRY OVER'}")


if __name__ == "__main__":
    main()
