"""S23 (exploratory; plan committed before any outcome of the candidates: docs/results/2026-12-22_s23_plan.md): a person
already inside, no empty recording. On our four sessions, 3DO and Wallhack1.8k:
 1. the walking half: the fast cut alone (best link's fast statistic above 0.05, no shuffles) on every window;
 2. why the slow branch fires on their empty recordings: the block series' power by time scale, its straight-line
    trend share and its single-step share, for empty windows and for people;
 3. five candidates for a sturdier no-baseline rule for a resting person, each on the plain slow statistic and on the
    smooth projection, against the registered J1b-z on the same windows.
The frozen functions are imported from score_next_session.py and never changed.

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-22_s23_no_baseline.py AMPCACHE 3DO_CACHE WALLHACK_CACHE OUT.json [--count]
"""
import importlib.util, json, os, sys, zlib
from multiprocessing import Pool
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import ampcache, corrections, extdata  # noqa: E402
_s = importlib.util.spec_from_file_location("sns", HERE / "score_next_session.py"); sns = importlib.util.module_from_spec(_s); sys.modules["sns"] = sns; _s.loader.exec_module(sns)
STAMPS = ["2026-12-20_013941", "2026-12-20_020702", "2026-12-20_222340", "2026-12-21_223210"]
ROOMS = ("Room A", "Room B", "Room C")
D3 = ROOT / "data/external/3DO/unzipped/3DO"; WH = ROOT / "data/external/wallhack1.8k/unzipped/wallhack1.8k"
SEG_BLOCKS = int(round(5.0 / sns.BLOCK_S))          # candidate (e): 5 s segments of 4 Hz blocks
BANDS = ((0.0, 0.05), (0.05, 0.2), (0.2, 2.0))       # part 2


# ------------------------------------------------------------------------------------------------ windows
def ours():
    out = []
    for st in STAMPS:
        sp = ROOT / f"phase1/data/{st}_session.json"; side = json.loads(sp.read_text()); corr = corrections.load(sp); rep = corrections.replaced(corr); relab = {}
        for r in corr.get("relabel", []): relab.setdefault(r["segment"], {})[r["field"]] = r["corrected"]
        for g in side["segments"]:
            if g.get("deleted") or g.get("t_start") is None or g["id"] in rep: continue
            g = dict(g, **relab.get(g["id"], {})); t0, dur = g["t_start"], g["t_stop"] - g["t_start"]; rec = f"{st} #{g['id']}"
            if g["kind"] == "teach" and g.get("place") in ROOMS:
                act = g.get("activity")
                if act == "walking" and not g.get("mark"): out.append(dict(ds="ours", rec=rec, lab="walking", a=t0 + 10, b=t0 + 60, src=st))
                elif act == "standing": out.append(dict(ds="ours", rec=rec, lab="standing", a=t0 + 10, b=t0 + 60, src=st))
                elif act in ("sitting", "lying") and dur >= 100: out.append(dict(ds="ours", rec=rec, lab=act, a=t0 + 30, b=t0 + 100, src=st))
            elif g["kind"] == "test" and g.get("truth") in ROOMS:
                out.append(dict(ds="ours", rec=rec, lab="walking", a=t0 + 10, b=t0 + 60, src=st))
            elif g["kind"] == "baseline" or (g["kind"] == "test" and g.get("truth") == "Empty"):
                for x in np.arange(sns.DROP_S, dur - 50 + 1e-6, 50): out.append(dict(ds="ours", rec=rec, lab="empty", a=t0 + x, b=t0 + x + 50, src=st))
    return out


def three_do(cache):
    out = []
    for p in sorted(D3.glob("d*/*/csiposreg.csv")):
        rec = f"{p.parent.parent.name}/{p.parent.name}"; kind = {"b": "empty", "w": "walking", "s": "sitting", "l": "lying"}[p.parent.name[0]]
        d = extdata.cached(p, cache); t, cls = d["t"], d["cls"]; cut = np.where(cls[1:] != cls[:-1])[0] + 1
        for i0, i1 in zip(np.concatenate([[0], cut]), np.concatenate([cut, [len(cls)]])):
            lab = {0: "empty", 1: "walking", 2: "sitting", 3: "lying"}[int(cls[i0])]; t0, t1 = t[i0], t[i1 - 1]
            if lab != kind: continue
            if lab == "empty":
                a = t0 + sns.DROP_S
                while a + 50 <= t1 + 1e-9: out.append(dict(ds="3DO", rec=rec, lab=lab, a=a, b=a + 50, src=str(p))); a += 50
            else:                                   # walking, sitting, lying: every 50 s window from 10 s inside the bout
                a = t0 + 10
                while a + 50 <= t1 + 1e-9: out.append(dict(ds="3DO", rec=rec, lab=lab, a=a, b=a + 50, src=str(p))); a += 50
    return out


def wallhack(cache):
    out = []
    for sc in ("LOS", "NLOS"):
        for sy in ("BQ", "PIFA"):
            for f in ["b1"] + [f"w{i}" for i in range(1, 6)] + [f"ww{i}" for i in range(1, 6)]:
                p = WH / sc / sy / f"{f}.csv"; d = extdata.cached(p, cache); t1 = d["t"][-1]; rec = f"{sc}/{sy}/{f}"
                if f == "b1":
                    a = sns.DROP_S
                    while a + 50 <= t1 + 1e-9: out.append(dict(ds="Wallhack", rec=rec, lab="empty", a=a, b=a + 50, src=str(p))); a += 50
                else:
                    for a in (10.0, 60.0): out.append(dict(ds="Wallhack", rec=rec, lab="walking", a=a, b=a + 50, src=str(p)))
    return out


# ------------------------------------------------------------------------------------------------ statistics
def hp(X, fc):
    X = X - X.mean(0); f = np.fft.rfftfreq(len(X), sns.BLOCK_S); F = np.fft.rfft(X, axis=0); F[f < fc] = 0
    return np.fft.irfft(F, n=len(X), axis=0)


def detrend(X):
    n = len(X); x = np.arange(n) - (n - 1) / 2; Xc = X - X.mean(0); return Xc - np.outer(x, (x @ Xc) / (x @ x))


def seg_perm(n, rng):
    segs = [np.arange(i, min(i + SEG_BLOCKS, n)) for i in range(0, n, SEG_BLOCKS)]; return np.concatenate([segs[k] for k in rng.permutation(len(segs))])


def zrob(v, null):
    m, sd = sns.rob(null); return float((v - m) / max(sd, 1e-9))


def slow_family(X, rng):
    """registered value and z, and candidates (a) detrend, (b) high-pass 0.1 Hz, (c) 0.2 Hz, (e) 5 s segment shuffle"""
    n = len(X); P = [rng.permutation(n) for _ in range(sns.J1_NS)]; S = [seg_perm(n, rng) for _ in range(sns.J1_NS)]; D = detrend(X)
    reg = sns.lag1_mean(sns.highpass(X)); out = dict(reg=(reg, zrob(reg, [sns.lag1_mean(sns.highpass(X[p])) for p in P])))
    va = sns.lag1_mean(sns.highpass(D)); out["a"] = (va, zrob(va, [sns.lag1_mean(sns.highpass(D[p])) for p in P]))
    for key, fc in (("b", 0.1), ("c", 0.2)):
        v = sns.lag1_mean(hp(X, fc)); out[key] = (v, zrob(v, [sns.lag1_mean(hp(X[p], fc)) for p in P]))
    out["e"] = (reg, zrob(reg, [sns.lag1_mean(sns.highpass(X[s])) for s in S]))
    return out


def shape(X):
    """part 2: power per Hz in each band relative to 1-2 Hz (the white floor's band), the share of the variance a straight
    line explains, and the share the best single step explains (one split point common to all columns)"""
    Xc = X - X.mean(0); n = len(Xc); f = np.fft.rfftfreq(n, sns.BLOCK_S); Pw = (np.abs(np.fft.rfft(Xc, axis=0)) ** 2).sum(1)
    floor = Pw[(f >= 1.0) & (f <= 2.0)].mean(); dens = {f"{lo:g}-{hi:g}": float(Pw[(f > lo) & (f <= hi) & (f > 0)].mean() / max(floor, 1e-30)) for lo, hi in BANDS}
    tot = (Xc ** 2).sum(); trend = 1 - (detrend(X) ** 2).sum() / max(tot, 1e-30)
    cs = np.cumsum(Xc, axis=0); k = np.arange(1, n); gain = ((cs[:-1] ** 2).sum(1) / k + (cs[:-1] ** 2).sum(1) / (n - k))   # between-segment sum of squares for a split after block k
    return dict(dens=dens, trend=float(trend), step=float(gain.max() / max(tot, 1e-30)))


# ------------------------------------------------------------------------------------------------ worker
def links_of(w, cache_o):
    if w["ds"] == "ours":
        c = ampcache.load(Path(cache_o), w["src"]); out = {}
        for tx in (1, 2, 3):
            t, seq, _, amp = ampcache.window(c, tx, w["a"], w["b"]); seq = np.asarray(seq).astype(np.int64); o = np.argsort(seq, kind="stable")
            out[tx] = (np.asarray(t)[o], seq[o], np.asarray(amp)[o])
        return out
    d = extdata.cached(w["src"], w["cache"]); i, j = np.searchsorted(d["t"], [w["a"], w["b"]]); csi = d["csi"][i:j]
    return {0: (d["t"][i:j], d["seq"][i:j], sns.perfield(csi))}


def one(args):
    w, cache_o = args; res = {}
    for tx, (t, seq, amp) in links_of(w, cache_o).items():
        if len(t) < sns.FAST_PKTS: continue
        rng = np.random.default_rng(zlib.crc32(f"{w['ds']}|{w['rec']}|{w['a']:.3f}|{tx}".encode()))
        X = sns.blocks(t, amp, w["a"], w["b"])
        if len(X) < 40: continue
        f = sns.fast_stat(amp, seq); zf = zrob(f, [sns.fast_stat(amp[rng.permutation(len(amp))], seq) for _ in range(sns.J1_NF)])
        res[str(tx)] = dict(fast=float(f), zf=zf, plain=slow_family(X, rng), proj=slow_family(X @ sns.B3, rng), shape=shape(X), shape_proj=shape(X @ sns.B3))
    return dict(w={k: v for k, v in w.items() if k != "cache"}, links=res)


def main():
    cache_o, c3, cw, out = sys.argv[1:5]; assert os.environ.get("CSI_PERFIELD") == "1"
    W = ours() + [dict(x, cache=c3) for x in three_do(c3)] + [dict(x, cache=cw) for x in wallhack(cw)]
    for ds in ("ours", "3DO", "Wallhack"):
        sel = [w for w in W if w["ds"] == ds]; labs = sorted({w["lab"] for w in sel})
        print(f"{ds}: " + ", ".join(f"{lab} {sum(w['lab'] == lab for w in sel)} windows in {len({w['rec'] for w in sel if w['lab'] == lab})} recordings" for lab in labs))
    if "--count" in sys.argv: return
    with Pool(8) as pool: R = pool.map(one, [(w, cache_o) for w in W])
    Path(out).write_text(json.dumps(R)); print(f"{len(R)} windows written to {out}")


if __name__ == "__main__":
    main()
