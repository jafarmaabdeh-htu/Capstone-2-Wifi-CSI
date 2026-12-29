"""B5 (exploratory; plan docs/results/2026-12-23_b5_plan.md, committed before any outcome): size-free feature families on
20 s windows of every building with postures (our house, 3DO, Intel; "Exposing the CSI" S6 when downloaded), saved per
window for the transfer tests (b5_transfer).

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-23_b5_features.py BUILDING OUT_JSON AMPCACHE EXTCACHE
BUILDING: house | 3do | intel
"""
import csv, importlib.util, json, os, sys
from multiprocessing import get_context
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
_b = importlib.util.spec_from_file_location("bf", HERE / "2026-12-23_b_features.py"); bf = importlib.util.module_from_spec(_b); sys.modules["bf"] = bf; _b.loader.exec_module(bf)
sns, hs = bf.sns, bf.hs
WIN = 20.0
_D = {}


def feats(t, seq, amp, A, B, B3):
    """the families of the plan on one link's window [A, B)"""
    i, j = np.searchsorted(t, [A, B]); tw, sw, aw = t[i:j], seq[i:j], amp[i:j]
    if len(tw) < sns.FAST_PKTS: return None
    X = sns.blocks(tw, aw, A, B)
    if len(X) < 40: return None
    Y = sns.highpass(X); Yp = Y @ B3; n = len(Yp)
    w = np.hanning(n); P = (np.abs(np.fft.rfft(Yp * w[:, None], axis=0)) ** 2).sum(1); f = np.fft.rfftfreq(n, sns.BLOCK_S)
    band = (f > 0.08) & (f <= 2.0); tot = P[band].sum() + 1e-30
    sh = [P[(f > a) & (f <= b)].sum() / tot for a, b in ((0.08, 0.3), (0.3, 0.8), (0.8, 2.0))]
    lf, lp = np.log10(f[band]), np.log10(P[band] + 1e-30); slope = float(np.polyfit(lf, lp, 1)[0]) if band.sum() > 3 else np.nan
    pk = f[band][np.argmax(P[band])]; prom = float(P[band].max() / max(np.median(P[band]), 1e-30))
    ac = []
    for lag in range(1, 21):
        num = (Yp[:-lag] * Yp[lag:]).sum(0); den = (Yp ** 2).sum(0) + 1e-30; ac.append(float(np.mean(num / den)))
    dec = next((k * sns.BLOCK_S for k, v in enumerate(ac, 1) if v < 0.5), 20 * sns.BLOCK_S)
    nq = int(round((B - A) / hs.E_GRID)); nq -= nq % 100; Pq, FL, BP, FP = bf.quiet_parts(tw, aw, A, nq); r = Pq / max(FL, 1e-30)
    med = np.median(r); burst = r > 2 * med; edges = np.diff(np.concatenate([[0], burst.astype(int), [0]]))
    starts, ends = np.where(edges == 1)[0], np.where(edges == -1)[0]; lens = ends - starts
    gaps = (starts[1:] - ends[:-1]) if len(starts) > 1 else np.array([len(r)])
    lr = np.log(r + 1e-30); kurt = float(((lr - lr.mean()) ** 4).mean() / max(lr.var() ** 2, 1e-30))
    fast = float(sns.fast_stat(aw, sw)); slow = float(sns.lag1_mean(Y)); proj = float(sns.lag1_mean(Yp))
    pw, pwp = float((Y ** 2).sum()), float((Yp ** 2).sum()); v = (Y ** 2).mean(0); pr = float(v.sum() ** 2 / (len(v) * (v ** 2).sum() + 1e-30))
    return dict(i_share_low=sh[0], i_share_mid=sh[1], i_share_high=sh[2], i_slope=slope, i_peak=float(pk), i_prom=prom, i_acf_time=float(dec),
                i_burst_rate=float(len(starts) / ((B - A) / 60)), i_burst_len=float(lens.mean()) if len(lens) else 0.0, i_gap_len=float(gaps.mean()), i_kurt=kurt,
                ii_fast_minus_slow=fast - slow, ii_proj_minus_plain=proj - slow, ii_smooth_share=pwp / max(pw, 1e-30),
                v_participation=pr, iv_fast=fast, iv_slow=slow, iv_proj=proj, _power=pwp, _P=[float(x) for x in Pq], _FL=float(FL), _ratio=float(BP / FP) if FP > 0 else None)


# ------------------------------------------------------------------------------------------------ buildings
def jobs_house():
    import ampcache
    _a = importlib.util.spec_from_file_location("a1", HERE / "2026-12-22_a1_before_table.py"); a1 = importlib.util.module_from_spec(_a); sys.modules["a1"] = a1
    argv = sys.argv; sys.argv = [argv[0], argv[3], ""]; _a.loader.exec_module(a1); sys.argv = argv
    out = []
    for st in a1.STAMPS:
        for g in a1.segments(st):
            start = 60.0 if g["act"] == "empty" else 10.0
            if g["act"] == "empty" and g["dur"] < 110: continue
            a = start
            while a + WIN <= g["dur"] + 1e-6:
                out.append(dict(building="Our house", rec=f"{st}#{g['id']}", label={"empty": "empty"}.get(g["act"], g["act"]), room=g["truth"], st=st, A=g["t0"] + a, B=g["t0"] + a + WIN, off=a)); a += WIN
    return out


def work_house(j):
    import ampcache
    if j["st"] not in _D: _D[j["st"]] = ampcache.load(sys.argv[3], j["st"])
    best = None
    for tx in (1, 2, 3):
        t, seq, rssi, amp = ampcache.window(_D[j["st"]], tx, j["A"] - 1, j["B"] + 1); o = np.argsort(np.asarray(seq), kind="stable")
        t, seq, amp = np.asarray(t)[o], np.asarray(seq).astype(np.int64)[o], np.asarray(amp, float)[o]
        f = feats(t, seq, amp, j["A"], j["B"], sns.B3)
        if f is not None:
            f["level"] = float(np.median(np.asarray(rssi, float))); f["link"] = tx
            if best is None or f["_power"] > best["_power"]: best = f
    return dict(j, **(best or {}), ok=best is not None)


def jobs_3do():
    _m = importlib.util.spec_from_file_location("s2", HERE / "2026-12-22_s2_3do.py"); s2 = importlib.util.module_from_spec(_m); sys.modules["s2"] = s2; _m.loader.exec_module(s2)
    import extdata
    out = []
    for r in s2.recordings():
        d = extdata.cached(r["path"], sys.argv[4]); csi = d["csi"]; ok = (np.abs(csi[:, :52]).mean(1) > 0) & (np.abs(csi[:, 52:]).mean(1) > 0); t, cls = d["t"][ok], d["cls"][ok]
        for i0, i1, c in s2.bouts(cls):
            lab = {0: "empty", 1: "walking", 2: "sitting", 3: "lying"}[c]
            if {"nobody": "empty"}.get(r["kind"], r["kind"]) != lab: continue
            a = t[i0] + (60.0 if lab == "empty" else 10.0)
            while a + WIN <= t[i1 - 1] + 1e-6:
                out.append(dict(building=f"3DO {r['day']}", rec=f"{r['day']}/{r['rec']}", label=lab, room=None, path=r["path"], A=a, B=a + WIN)); a += WIN
    return out


def work_3do(j):
    import extdata
    d = extdata.cached(j["path"], sys.argv[4]); csi = d["csi"]; ok = (np.abs(csi[:, :52]).mean(1) > 0) & (np.abs(csi[:, 52:]).mean(1) > 0)
    f = feats(d["t"][ok], d["seq"][ok], sns.perfield(csi[ok]), j["A"], j["B"], sns.B3)
    if f is not None: f["level"] = float(np.median(d["rssi"][ok][np.searchsorted(d["t"][ok], j["A"]):np.searchsorted(d["t"][ok], j["B"])]))
    return dict(j, **(f or {}), ok=f is not None)


def jobs_intel():
    out = []
    for j in bf.rows_intel(None):
        if j["label"] == "sitting + walking": continue
        out.append(dict(building="Intel", rec=j["rec"], label={"nobody": "empty"}.get(j["label"], j["label"]), room=None, path=j["path"], A=j["A"], B=j["B"]))
    return out


def work_intel(j):
    rows = [r for r in csv.reader(open(j["path"]))][1:]; rows = [r for r in rows if r and r[0]]
    ts = np.array([float(r[0]) for r in rows]); M = np.array([[float(x) for x in r[2:]] for r in rows]); H = M[:, 0::2] + 1j * M[:, 1::2]
    f = feats(ts - ts[0], np.arange(len(ts)), bf.scale1(np.abs(H)), j["A"], j["B"], bf.basis(H.shape[1]))
    return dict(j, **(f or {}), ok=f is not None)


B = {"house": (jobs_house, work_house), "3do": (jobs_3do, work_3do), "intel": (jobs_intel, work_intel)}


def main():
    jf, wf = B[sys.argv[1]]; jobs = jf()
    with get_context("fork").Pool(8) as pool: R = pool.map(wf, jobs, chunksize=4)
    R = [r for r in R if r.get("ok")]; json.dump(R, open(sys.argv[2], "w")); print(f"{sys.argv[1]}: {len(R)} windows of {len(jobs)}")


if __name__ == "__main__":
    main()
