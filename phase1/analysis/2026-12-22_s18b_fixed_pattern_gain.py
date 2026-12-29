"""S18b (exploratory, a lead only; no registered measure changes): what projecting the receiver's fixed packet-level
pattern out of every packet (S18 (b)) would gain for the FAST statistic, the one that works on single packets.
The pattern is estimated ONCE, per field, on a recording of another night (2026-12-20 01:39, nobody home, orange), and
applied unchanged to 2026-12-21: 10 s windows from 10 s after the start of every standing and walking step, and 10 s
chunks of the three nobody-home recordings. Per window, the best-of-3 fast statistic with and without the pattern;
standing against nobody home (AUC, and found at the nobody-home windows' 99th percentile), walking against standing.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_s18b_fixed_pattern_gain.py
"""
import importlib.util, json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
import rawwin, corrections  # noqa: E402
_s = importlib.util.spec_from_file_location("sns", HERE / "score_next_session.py"); sns = importlib.util.module_from_spec(_s); sys.modules["sns"] = sns; _s.loader.exec_module(sns)
G = rawwin.GOOD; LF = rawwin.LTF[G]; FIELDS = {0: np.where(LF == 0)[0], 1: np.where(LF == 1)[0]}


def clean(t, seq, csi):
    o = np.argsort(np.asarray(seq), kind="stable"); t, seq, csi = np.asarray(t)[o], np.asarray(seq).astype(np.int64)[o], np.asarray(csi)[o]
    keep = np.concatenate([[True], np.diff(seq) > 0]); t, seq, csi = t[keep], seq[keep], csi[keep]
    ok = (np.abs(csi[:, G][:, LF == 0]).mean(1) > 0) & (np.abs(csi[:, G][:, LF == 1]).mean(1) > 0)
    return t[ok], seq[ok], sns.perfield(csi[ok])


def pattern():
    side = json.loads((ROOT / "phase1/data/2026-12-20_013941_session.json").read_text()); g = next(x for x in side["segments"] if x["id"] == 1)
    D = rawwin.load((ROOT / "phase1/data") / side["raw_file"], [("p", g["t_start"] + 30, g["t_stop"] - 5)])["p"]
    _, _, amp = clean(*D[1]); db = 20 * np.log10(np.maximum(amp, 1e-3)); V = {}
    for f, idx in FIELDS.items():
        X = db[:, idx] - db[:, idx].mean(0); X = X - X.mean(1, keepdims=True); V[f] = np.linalg.svd(X - X.mean(0), full_matrices=False)[2][0]
    return V


def remove(amp, V):
    db = 20 * np.log10(np.maximum(amp, 1e-3)); out = db.copy()
    for f, idx in FIELDS.items():
        X = db[:, idx] - db[:, idx].mean(0); c = X @ V[f]; out[:, idx] = db[:, idx] - np.outer(c, V[f])
    return 10 ** (out / 20)


def auc(pos, neg): return sns.auc(pos, neg)


def main():
    V = pattern(); st = "2026-12-21_223210"; sp = ROOT / f"phase1/data/{st}_session.json"; side = json.loads(sp.read_text())
    corr = corrections.load(sp); rep = corrections.replaced(corr); relab = {}
    for r in corr.get("relabel", []): relab.setdefault(r["segment"], {})[r["field"]] = r["corrected"]
    segs = [dict(g, **relab.get(g["id"], {})) for g in side["segments"] if not g.get("deleted") and g.get("t_start") is not None and g["id"] not in rep]
    wins = []
    for g in segs:
        if g["kind"] == "teach" and g.get("activity") in ("standing", "walking") and not g.get("mark"): wins.append((g["activity"], g["t_start"] + 10, g["t_start"] + 20))
        if g["kind"] in ("baseline", "test") and g.get("activity") in ("empty", None) and (g.get("truth") in ("Empty", None)):
            a = g["t_start"] + 30
            while a + 10 <= g["t_stop"] - 5: wins.append(("nobody", a, a + 10)); a += 10
    D = rawwin.load((ROOT / "phase1/data") / side["raw_file"], [(i, a, b) for i, (_, a, b) in enumerate(wins)])
    res = {"plain": {}, "pattern removed": {}}
    for i, (lab, a, b) in enumerate(wins):
        if i not in D: continue
        best = {"plain": -np.inf, "pattern removed": -np.inf}
        for tx, v in D[i].items():
            t, seq, amp = clean(*v)
            if len(t) < sns.FAST_PKTS: continue
            best["plain"] = max(best["plain"], sns.fast_stat(amp, seq)); best["pattern removed"] = max(best["pattern removed"], sns.fast_stat(remove(amp, V), seq))
        for k in best: res[k].setdefault(lab, []).append(best[k])
    print(f"2026-12-21, 10 s windows: standing {len(res['plain'].get('standing', []))}, walking {len(res['plain'].get('walking', []))}, nobody home {len(res['plain'].get('nobody', []))}")
    for k, r in res.items():
        thr = np.percentile(r["nobody"], 99)
        print(f"  {k:16s}: best-of-3 fast statistic medians: nobody {np.median(r['nobody']):+.4f}, standing {np.median(r['standing']):+.4f}, walking {np.median(r['walking']):+.4f}; "
              f"standing against nobody AUC {auc(r['standing'], r['nobody']):.3f}, found above the nobody-home 99th percentile ({thr:+.4f}) {sum(x > thr for x in r['standing'])} of {len(r['standing'])}; "
              f"walking against standing AUC {auc(r['walking'], r['standing']):.3f}; standing above the registered walking cut 0.05: {sum(x > 0.05 for x in r['standing'])} of {len(r['standing'])}")


if __name__ == "__main__":
    main()
