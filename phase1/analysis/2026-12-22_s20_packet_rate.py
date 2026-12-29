"""S20 (exploratory, read-only; nothing registered changes): what does the packet rate buy? The 2026-12-21 recording
(about 98 packets a second per link) is thinned to 1/2, 1/3, 1/4 and 1/10 of its packets (about 50, 33, 25 and 10 a
second) by keeping the packets whose sequence number is phase mod n, for every phase (n copies), and renumbered
(new sequence = (sequence - phase) / n), so that each copy is what a transmitter sending every n-th packet would have
given (its losses kept). Every rule's constants stay as they are; where one is tied to the rate:
 - the fast statistic works on 200 consecutive packets (2 s at 100 a second), moved by 50, with at least 30 pairs of
   consecutive packets, and its lag-1 is one packet apart: way A keeps the packet counts (windows of 200 packets, so
   2n s; lag one packet, so 10n ms); way B keeps the time (2 s windows of 200/n packets, moved by 50/n, at least 30/n
   pairs, at least 20 packets and 5 pairs; lag one packet, so 10n ms as well). Both are shown.
 - the slow statistics use 4 Hz blocks (0.25 s), a time constant: carried over unchanged; a block then averages
   25/n packets instead of 25.
 - J1b-z shuffles packets (fast part, 100 shuffles) and blocks (slow part, 500 shuffles), as registered.
Measures, per rate (median over phases [lowest, highest]): 1. the fast statistic (best of 3) for nobody home, standing and
walking (block C's 50 s windows), walking against standing at 0.05 and at the best cut, AUC; 2. the plain slow statistic
and the projection (best of 3) for sitting at 30-100 s against 70 s nobody-home windows (AUC) and for standing at 10-60 s
against 50 s nobody-home windows, with the S/N m = r / (1 - r) of the slow measure (median, dB); 3. J1b-z: walking and
standing noticed, false alarms in 50 s nobody-home windows; 4. the room of a walker by the strongest board; 5. the time to
notice a walker and a standing person (windows of 2-30 s at 10, 30 and 50 s into each step; fast or slow above the 99th
percentile of nobody-home windows of the same length and rate).
Part 1 steps without floor marks; replaced originals left out; nobody-home recordings #1, #2, #33.

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_s20_packet_rate.py AMPCACHE_DIR OUT.json
"""
import importlib.util, json, os, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
import ampcache, corrections  # noqa: E402
_s = importlib.util.spec_from_file_location("sns", HERE / "score_next_session.py"); sns = importlib.util.module_from_spec(_s); sys.modules["sns"] = sns; _s.loader.exec_module(sns)
assert os.environ.get("CSI_PERFIELD") == "1"
CACHE = Path(sys.argv[1]); STAMP = "2026-12-21_223210"; NS = (1, 2, 3, 4, 10); TS = (2, 6, 10, 20, 30); BOARD_ROOM = {0: "Room C", 1: "Room B", 2: "Room A"}


def fast_cfg(amp, seq, L, step, minpairs):
    """score_next_session.fast_stat with its packet constants as arguments (equal to it with 200, 50, 30)"""
    n = len(seq)
    if n < L: return np.nan
    st = np.arange(0, n - L + 1, step); idx = st[:, None] + np.arange(L)[None, :]
    X = amp[idx]; q = seq[idx].astype(np.float64)
    X = X - X.mean(1, keepdims=True); tt = q - q.mean(1, keepdims=True); den = np.maximum((tt ** 2).sum(1), 1e-9)
    X = X - tt[:, :, None] * (np.einsum("sl,slk->sk", tt, X) / den[:, None])[:, None, :]
    var = (X ** 2).mean(1); pair = (np.diff(seq[idx], axis=1) == 1).astype(np.float64); npair = pair.sum(1)
    prod = np.einsum("sl,slk->sk", pair, X[:, :-1] * X[:, 1:]) / np.maximum(npair, 1)[:, None]
    r = (prod / np.maximum(var, 1e-12)).mean(1); r[npair < minpairs] = np.nan
    return float(np.nanmedian(r)) if np.isfinite(r).any() else np.nan


def ways(n):
    return {"A": (200, 50, 30), "B": (max(200 // n, 20), max(50 // n, 5), max(30 // n, 5))}


def segs():
    sp = ROOT / f"phase1/data/{STAMP}_session.json"; side = json.loads(sp.read_text()); corr = corrections.load(sp); rep = corrections.replaced(corr); relab = {}
    for r in corr.get("relabel", []): relab.setdefault(r["segment"], {})[r["field"]] = r["corrected"]
    out = []
    for g in side["segments"]:
        if g.get("deleted") or g.get("t_start") is None or g["id"] in rep: continue
        g = dict(g, **relab.get(g["id"], {}))
        if g.get("mark"): continue
        if g["kind"] == "teach" and g.get("activity") in ("walking", "standing", "sitting", "lying") and g.get("place") in ("Room A", "Room B", "Room C"): out.append((g["activity"], g))
        elif g["kind"] == "baseline" or (g["kind"] == "test" and g.get("truth") == "Empty"): out.append(("nobody", g))
    return out


def job(args):
    n, phase = args; c = ampcache.load(CACHE, STAMP); rng = np.random.default_rng(1000 * n + phase); W = ways(n)
    def link(tx, a, b):
        t, seq, _, amp = ampcache.window(c, tx, a, b); seq = np.asarray(seq).astype(np.int64); keep = (seq % n) == phase
        o = np.argsort(seq[keep], kind="stable"); s2 = (seq[keep][o] - phase) // n
        return np.asarray(t)[keep][o], s2, np.asarray(amp)[keep][o]
    def stats(a, b, z=False):
        out = {"fast": {}, "slow": -np.inf, "proj": -np.inf, "zf": {}, "zs": -np.inf, "room": {}}
        bestf = {w: (-np.inf, None) for w in W}
        for tx in (1, 2, 3):
            t, s2, amp = link(tx, a, b)
            for w, (L, step, mp) in W.items():
                f = fast_cfg(amp, s2, L, step, mp)
                if np.isfinite(f) and f > bestf[w][0]: bestf[w] = (f, tx)
                if z and np.isfinite(f):
                    sh = [fast_cfg(amp[rng.permutation(len(amp))], s2, L, step, mp) for _ in range(sns.J1_NF)]; m, sd = sns.rob(sh); out["zf"][w] = max(out["zf"].get(w, -np.inf), (f - m) / max(sd, 1e-9))
            X = sns.blocks(t, amp, a, b)
            if len(X) >= 20:
                out["slow"] = max(out["slow"], sns.lag1_mean(sns.highpass(X))); out["proj"] = max(out["proj"], sns.lag1_mean(sns.highpass(X @ sns.B3)))
                if z:
                    v = sns.lag1_mean(sns.highpass(X)); sh = [sns.lag1_mean(sns.highpass(X[rng.permutation(len(X))])) for _ in range(sns.J1_NS)]; m, sd = sns.rob(sh); out["zs"] = max(out["zs"], (v - m) / max(sd, 1e-9))
        for w in W: out["fast"][w] = bestf[w][0] if np.isfinite(bestf[w][0]) else np.nan; out["room"][w] = BOARD_ROOM[bestf[w][1] - 1] if bestf[w][1] else None
        for k in ("slow", "proj", "zs"):
            if not np.isfinite(out[k]): out[k] = np.nan
        return out
    res = {"n": n, "phase": phase, "w": [], "ttd": {}}
    for lab, g in segs():
        t0, dur = g["t_start"], g["t_stop"] - g["t_start"]
        if lab in ("walking", "standing"):
            res["w"].append(dict(lab=lab, place=g["place"], kind="step50", **stats(t0 + 10, t0 + 60, z=True)))
        elif lab == "sitting":
            res["w"].append(dict(lab=lab, place=g["place"], kind="sit70", **stats(t0 + 30, t0 + 100)))
        elif lab == "nobody":
            for a in np.arange(30, dur - 50 + 1e-6, 50): res["w"].append(dict(lab=lab, place=None, kind="step50", **stats(t0 + a, t0 + a + 50, z=True)))
            for a in np.arange(30, dur - 70 + 1e-6, 70): res["w"].append(dict(lab=lab, place=None, kind="sit70", **stats(t0 + a, t0 + a + 70)))
    for T in TS:
        nob, hit = [], {"walking": [], "standing": []}
        for lab, g in segs():
            t0, dur = g["t_start"], g["t_stop"] - g["t_start"]
            if lab == "nobody":
                for a in np.arange(30, dur - T + 1e-6, max(T, 5)): nob.append(stats(t0 + a, t0 + a + T))
            elif lab in hit:
                for s0 in (10, 30, 50): hit[lab].append(stats(t0 + s0, t0 + s0 + T))
        res["ttd"][T] = {}
        for w in W:
            tf = np.nanpercentile([x["fast"][w] for x in nob], 99) if np.isfinite([x["fast"][w] for x in nob]).any() else np.inf
            ts = np.nanpercentile([x["slow"] for x in nob], 99) if np.isfinite([x["slow"] for x in nob]).any() else np.inf
            det = lambda x: (np.isfinite(x["fast"][w]) and x["fast"][w] > tf) or (np.isfinite(x["slow"]) and x["slow"] > ts)
            res["ttd"][T][w] = {lab: [int(sum(det(x) for x in v)), len(v)] for lab, v in hit.items()} | {"fa": float(np.mean([det(x) for x in nob]))}
    return res


def main():
    jobs = [(n, p) for n in NS for p in range(n)]
    with Pool(8) as pool: R = pool.map(job, jobs)
    Path(sys.argv[2]).write_text(json.dumps(R, default=lambda o: None if (isinstance(o, float) and not np.isfinite(o)) else (o.tolist() if hasattr(o, "tolist") else str(o))))
    print(f"{len(R)} thinned copies written to {sys.argv[2]}")


if __name__ == "__main__":
    main()
