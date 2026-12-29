"""S22 (exploratory, quick): does the random seed decide anything? The cold-start rule J1b-z compares each window with its
own shuffles (100 for the fast statistic, 500 for the plain slow statistic and the projection); the frozen scorers fix
their seed, so their results repeat, but near z = 5 another seed could flip a decision. On 2026-12-21, per field, for
every registered kind of decision (walks present, standing present, natural sitting at 30-100 s by the plain statistic
and by the projection, nobody-home windows that fire), with 20 seeds: the count per seed, its spread, and how many
decisions change with the seed; then the same with 2,000 slow shuffles instead of 500 (the fast part, far from the cut
in every near-tie seen so far, keeps its 100). Also the number of decisions within 0.5 of the cut.

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_s22_seed.py AMPCACHE_DIR OUT.json
"""
import importlib.util, json, os, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
import ampcache, corrections  # noqa: E402
_s = importlib.util.spec_from_file_location("sns", HERE / "score_next_session.py"); sns = importlib.util.module_from_spec(_s); sys.modules["sns"] = sns; _s.loader.exec_module(sns)
assert os.environ.get("CSI_PERFIELD") == "1"
CACHE = Path(sys.argv[1]); STAMP = "2026-12-21_223210"; SEEDS = 20; NF, NS_A, NS_B = sns.J1_NF, sns.J1_NS, 2000


def windows():
    sp = ROOT / f"phase1/data/{STAMP}_session.json"; side = json.loads(sp.read_text()); corr = corrections.load(sp); rep = corrections.replaced(corr); relab = {}
    for r in corr.get("relabel", []): relab.setdefault(r["segment"], {})[r["field"]] = r["corrected"]
    out = []
    for g in side["segments"]:
        if g.get("deleted") or g.get("t_start") is None or g["id"] in rep: continue
        g = dict(g, **relab.get(g["id"], {})); t0, dur = g["t_start"], g["t_stop"] - g["t_start"]
        if g["kind"] == "teach" and g.get("place") in ("Room A", "Room B", "Room C"):
            if g.get("activity") == "walking" and not g.get("mark"): out.append(dict(id=g["id"], lab="walking", a=t0 + 10, b=t0 + 60))
            elif g.get("activity") == "standing": out.append(dict(id=g["id"], lab="standing", a=t0 + 10, b=t0 + 60))
            elif g.get("activity") == "sitting": out.append(dict(id=g["id"], lab="sitting", a=t0 + 30, b=t0 + 100))
        elif g["kind"] == "baseline" or (g["kind"] == "test" and g.get("truth") == "Empty"):
            for x in np.arange(30, dur - 50 + 1e-6, 50): out.append(dict(id=g["id"], lab="nobody", a=t0 + x, b=t0 + x + 50))
    return out


def rz(real, sh):
    m, sd = sns.rob(sh); return (real - m) / max(sd, 1e-9)


def one(w):
    c = ampcache.load(CACHE, STAMP); res = {}
    for tx in (1, 2, 3):
        t, seq, _, amp = ampcache.window(c, tx, w["a"], w["b"]); seq = np.asarray(seq).astype(np.int64); o = np.argsort(seq, kind="stable")
        t, seq, amp = np.asarray(t)[o], seq[o], np.asarray(amp)[o]
        if len(t) < sns.FAST_PKTS: res[tx] = None; continue
        X = sns.blocks(t, amp, w["a"], w["b"]); P = X @ sns.B3
        f0, s0, p0 = sns.fast_stat(amp, seq), sns.lag1_mean(sns.highpass(X)), sns.lag1_mean(sns.highpass(P))
        rng = np.random.default_rng(12345 + tx + int(w["a"]) % 100000)
        fsh = np.array([sns.fast_stat(amp[rng.permutation(len(amp))], seq) for _ in range(SEEDS * NF)])
        perms = [rng.permutation(len(X)) for _ in range(SEEDS * NS_B)]
        ssh = np.array([sns.lag1_mean(sns.highpass(X[p])) for p in perms]); psh = np.array([sns.lag1_mean(sns.highpass(P[p])) for p in perms])
        out = {"A": [], "B": []}
        for k in range(SEEDS):
            zf = rz(f0, fsh[k * NF:(k + 1) * NF])
            out["A"].append((zf, rz(s0, ssh[k * NS_A:(k + 1) * NS_A]), rz(p0, psh[k * NS_A:(k + 1) * NS_A])))
            out["B"].append((zf, rz(s0, ssh[k * NS_B:(k + 1) * NS_B]), rz(p0, psh[k * NS_B:(k + 1) * NS_B])))
        res[tx] = out
    return dict(w=w, links=res)


def main():
    W = windows()
    with Pool(8) as pool: R = pool.map(one, W)
    Path(sys.argv[2]).write_text(json.dumps(R, default=lambda o: o.tolist() if hasattr(o, "tolist") else float(o)))
    print(f"{len(R)} windows: " + ", ".join(f"{k} {sum(r['w']['lab'] == k for r in R)}" for k in ("walking", "standing", "sitting", "nobody")))


if __name__ == "__main__":
    main()
