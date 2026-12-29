"""S2b (exploratory, POST HOC: written after S2's result that the cold-start rule fires in 20 of 90 of 3DO's nobody
windows, and S4's that it fires in all 40 of Wallhack1.8k's; no registered measure changes). Why? The fast part of J1b-z compares a window's lag-1 value with 100 shuffles
of the same window's packets: that null assumes that, with nobody there, the packet-to-packet noise is white in time, so
that windows of an empty recording differ from each other no more than shuffles do. Per nobody recording, 50 s windows
from 60 s: the spread of the fast statistic across windows against the shuffles' spread within a window, the lag-1 to
lag-5 autocorrelations, and the resulting z; the same for the slow statistic against its 500 block shuffles; on 3DO's
nine and Wallhack1.8k's four nobody recordings and, with the same code, on our own (2026-12-20 01:39 #1 and 2026-12-21
#33, three links each).

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-22_s2b_null_width.py <3DO cache> <Wallhack cache>
"""
import importlib.util, json, sys, zlib
from multiprocessing import Pool
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import extdata, rawwin  # noqa: E402
_s = importlib.util.spec_from_file_location("sns", HERE / "score_next_session.py"); sns = importlib.util.module_from_spec(_s); sys.modules["sns"] = sns; _s.loader.exec_module(sns)
D3 = ROOT / "data/external/3DO/unzipped/3DO"; WH = ROOT / "data/external/wallhack1.8k/unzipped/wallhack1.8k"; OURS = [("2026-12-20_013941", 1), ("2026-12-21_223210", 33)]


def lagk(amp, seq, k, L=sns.FAST_PKTS, step=sns.FAST_STEP):
    """the fast statistic with lag k instead of 1 (pairs k sequence numbers apart), median over the 200-packet windows"""
    n = len(seq); st = np.arange(0, n - L + 1, step); idx = st[:, None] + np.arange(L)[None, :]
    X = amp[idx]; q = seq[idx].astype(np.float64); X = X - X.mean(1, keepdims=True); tt = q - q.mean(1, keepdims=True)
    X = X - tt[:, :, None] * (np.einsum("sl,slk->sk", tt, X) / np.maximum((tt ** 2).sum(1), 1e-9)[:, None])[:, None, :]
    var = (X ** 2).mean(1); pair = ((seq[idx][:, k:] - seq[idx][:, :-k]) == k).astype(np.float64)
    prod = np.einsum("sl,slk->sk", pair, X[:, :-k] * X[:, k:]) / np.maximum(pair.sum(1), 1)[:, None]
    return float(np.nanmedian((prod / np.maximum(var, 1e-12)).mean(1)))


def windows(name, t, seq, amp):
    out = []; a = t[0] + sns.DROP_S
    while a + 50.0 <= t[-1] + 1e-9:
        i, j = np.searchsorted(t, [a, a + 50.0]); aw, sw = amp[i:j], seq[i:j]; rng = np.random.default_rng(zlib.crc32(f"{name}|{a:.3f}".encode()))
        f = sns.fast_stat(aw, sw); sh = [sns.fast_stat(aw[rng.permutation(len(aw))], sw) for _ in range(sns.J1_NF)]; m, sd = sns.rob(sh)
        X = sns.blocks(t[i:j], aw, a, a + 50.0); v = sns.lag1_mean(sns.highpass(X)); ssh = [sns.lag1_mean(sns.highpass(X[rng.permutation(len(X))])) for _ in range(sns.J1_NS)]; ms, sds = sns.rob(ssh)
        out.append(dict(f=f, m=m, sd=sd, z=(f - m) / max(sd, 1e-9), lags=[lagk(aw, sw, k) for k in (1, 2, 3, 5)], s=v, ms=ms, sds=sds, zs=(v - ms) / max(sds, 1e-9))); a += 50.0
    return name, out


def job(args):
    kind, x, cache = args
    if kind == "3do":
        d = extdata.cached(D3 / x / "csiposreg.csv", cache[0]); return windows(f"3DO {x}", d["t"], d["seq"], sns.perfield(d["csi"]))
    if kind == "wh":
        d = extdata.cached(WH / x / "b1.csv", cache[1]); return windows(f"Wallhack {x}", d["t"], d["seq"], sns.perfield(d["csi"]))
    stamp, sid, tx = x; side = json.loads((ROOT / f"phase1/data/{stamp}_session.json").read_text()); g = next(s for s in side["segments"] if s["id"] == sid)
    D = rawwin.load((ROOT / "phase1/data") / side["raw_file"], [("p", g["t_start"], g["t_stop"])])["p"]; t, seq, csi = D[tx]
    o = np.argsort(np.asarray(seq), kind="stable"); t, seq, csi = np.asarray(t)[o], np.asarray(seq).astype(np.int64)[o], np.asarray(csi)[o]
    keep = np.concatenate([[True], np.diff(seq) > 0]); t, seq, csi = t[keep], seq[keep], csi[keep]
    return windows(f"ours {stamp[:10]} #{sid} {('orange', 'white', 'yellow')[tx - 1]}", t - t[0] + 0.0, seq, sns.perfield(csi))


def main():
    cache = (sys.argv[1], sys.argv[2])
    jobs = ([("3do", f"d{d}/b{b}", cache) for d in (1, 2, 3) for b in (1, 2, 3)] + [("wh", f"{sc}/{sy}", cache) for sc in ("LOS", "NLOS") for sy in ("BQ", "PIFA")]
            + [("ours", (st, sid, tx), cache) for st, sid in OURS for tx in (1, 2, 3)])
    with Pool(8) as pool: res = pool.map(job, jobs)
    print("S2b (post hoc): the fast shuffle test's null against the spread of empty windows; 50 s windows from 60 s\n")
    for name, W in res:
        f = np.array([w["f"] for w in W]); sd = np.median([w["sd"] for w in W]); z = np.array([w["z"] for w in W]); lg = np.median([w["lags"] for w in W], axis=0)
        print(f"  {name:28s} {len(W):2d} windows: fast median {np.median(f):+.4f}, spread across windows (SD) {np.std(f, ddof=1):.4f} against the shuffles' {sd:.4f} "
              f"(ratio {np.std(f, ddof=1) / sd:4.1f}); z {np.min(z):+5.1f} to {np.max(z):+5.1f}, above 5 in {int((z > 5).sum())}; lag 1/2/3/5 medians " + "/".join(f"{v:+.4f}" for v in lg))
        sv = np.array([w["s"] for w in W]); sds = np.median([w["sds"] for w in W]); zs = np.array([w["zs"] for w in W])
        print(f"  {'':28s}    slow: median {np.median(sv):+.4f}, spread across windows {np.std(sv, ddof=1):.4f} against the shuffles' {sds:.4f} (ratio {np.std(sv, ddof=1) / sds:4.1f}); "
              f"shuffles' median {np.median([w['ms'] for w in W]):+.4f}; z {np.min(zs):+5.1f} to {np.max(zs):+5.1f}, above 5 in {int((zs > 5).sum())}")


if __name__ == "__main__":
    main()
