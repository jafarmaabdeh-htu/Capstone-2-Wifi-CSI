"""S18c (exploratory; nothing registered changes): what the receiver's fixed packet-level pattern (S18 (b)) is worth
downstream. The pattern is estimated on the 20 December nobody-home recordings ONLY (all three sessions, every link,
pooled, per field), projected out of every packet of 2026-12-21, and every measure below is computed on 21 December's
windows, which the estimate never saw, before and after:
 - the fast statistic (best of 3 links) for nobody home, standing and walking: 50 s windows from 10 s (steps), and 50 s
   chunks from 30 s (nobody-home recordings), as block C scores them;
 - walking against standing: the registered cut 0.05 as it is, and the best cut on these windows (so that a shift of the
   whole scale is not taken for a gain), with the AUC;
 - the time to notice a standing person: windows of 2-30 s starting 10, 30 and 50 s into each standing step, present if
   the fast or the slow statistic (best of 3) is above the 99th percentile of nobody-home windows of the same length;
 - natural sitting at 30-100 s: the plain slow and the projection statistics (best of 3) and their AUC against 70 s
   nobody-home chunks, to confirm that the slow measures do not move;
 - and one line: do the pattern's subcarriers line up with the pilot positions of a 20 MHz channel (k = -21, -7, +7, +21)?
Part 1 steps without floor marks; replaced originals left out.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_s18c_fixed_pattern_downstream.py
"""
import importlib.util, json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
import rawwin, corrections  # noqa: E402
_s = importlib.util.spec_from_file_location("sns", HERE / "score_next_session.py"); sns = importlib.util.module_from_spec(_s); sys.modules["sns"] = sns; _s.loader.exec_module(sns)
G = rawwin.GOOD; LF = rawwin.LTF[G]; K = rawwin.K108[G]; FIELDS = {0: np.where(LF == 0)[0], 1: np.where(LF == 1)[0]}
DEC20 = ["2026-12-20_013941", "2026-12-20_020702", "2026-12-20_222340"]; DEC21 = "2026-12-21_223210"


def clean(t, seq, csi):
    o = np.argsort(np.asarray(seq), kind="stable"); t, seq, csi = np.asarray(t)[o], np.asarray(seq).astype(np.int64)[o], np.asarray(csi)[o]
    keep = np.concatenate([[True], np.diff(seq) > 0]); t, seq, csi = t[keep], seq[keep], csi[keep]
    ok = (np.abs(csi[:, G][:, LF == 0]).mean(1) > 0) & (np.abs(csi[:, G][:, LF == 1]).mean(1) > 0)
    return t[ok], seq[ok], sns.perfield(csi[ok])


def segments(st):
    sp = ROOT / f"phase1/data/{st}_session.json"; side = json.loads(sp.read_text()); corr = corrections.load(sp); rep = corrections.replaced(corr); relab = {}
    for r in corr.get("relabel", []): relab.setdefault(r["segment"], {})[r["field"]] = r["corrected"]
    return side, [dict(g, **relab.get(g["id"], {})) for g in side["segments"] if not g.get("deleted") and g.get("t_start") is not None and g["id"] not in rep]


def nobody(g): return g["kind"] == "baseline" or (g["kind"] == "test" and g.get("truth") == "Empty")


def estimate():
    rows = {0: [], 1: []}
    for st in DEC20:
        side, segs = segments(st); ws = [(g["id"], g["t_start"] + 30, g["t_stop"] - 5) for g in segs if nobody(g)]
        D = rawwin.load((ROOT / "phase1/data") / side["raw_file"], ws)
        for key in D:
            for tx, v in D[key].items():
                _, _, amp = clean(*v); db = 20 * np.log10(np.maximum(amp, 1e-3))[::4]
                for f, idx in FIELDS.items():
                    X = db[:, idx] - db[:, idx].mean(0); rows[f].append(X - X.mean(1, keepdims=True))
    V = {}
    for f in (0, 1):
        X = np.vstack(rows[f]); V[f] = np.linalg.svd(X - X.mean(0), full_matrices=False)[2][0]
        print(f"pattern ({'legacy' if f == 0 else 'HT'}): estimated on {len(X)} packets of the 20 December nobody-home recordings; first component {100 * 0:.0f}" if False else "", end="")
    return V


def remove(amp, V):
    db = 20 * np.log10(np.maximum(amp, 1e-3)); out = db.copy()
    for f, idx in FIELDS.items():
        X = db[:, idx] - db[:, idx].mean(0); out[:, idx] = db[:, idx] - np.outer(X @ V[f], V[f])
    return 10 ** (out / 20)


def window_stats(data, a, b, which):
    best = {"fast": -np.inf, "slow": -np.inf, "proj": -np.inf}
    for tx, (t, seq, amp) in data.items():
        i, j = np.searchsorted(t, [a, b]); tt, sq, am = t[i:j], seq[i:j], amp[i:j]
        if len(tt) < sns.FAST_PKTS: continue
        best["fast"] = max(best["fast"], sns.fast_stat(am, sq))
        X = sns.blocks(tt, am, a, b)
        if len(X) >= 20:
            best["slow"] = max(best["slow"], sns.lag1_mean(sns.highpass(X))); best["proj"] = max(best["proj"], sns.lag1_mean(sns.highpass(X @ sns.B3)))
    return {k: (v if np.isfinite(v) else np.nan) for k, v in best.items()}


def main():
    V = estimate()
    side, segs = segments(DEC21)
    want = [g for g in segs if not g.get("mark") and ((g["kind"] == "teach" and g.get("activity") in ("standing", "walking", "sitting", "lying")) or nobody(g))]
    D = rawwin.load((ROOT / "phase1/data") / side["raw_file"], [(g["id"], g["t_start"], g["t_stop"]) for g in want])
    data = {"before": {}, "after": {}}
    for g in want:
        if g["id"] not in D: continue
        cl = {tx: clean(*v) for tx, v in D[g["id"]].items()}
        data["before"][g["id"]] = cl; data["after"][g["id"]] = {tx: (t, s, remove(a, V)) for tx, (t, s, a) in cl.items()}
    lab = {g["id"]: ("nobody" if nobody(g) else g["activity"]) for g in want}; gg = {g["id"]: g for g in want}
    T = {}
    for when in ("before", "after"):
        r = {"fast": {}, "sitting": {}, "nobody70": {}}
        for sid, d in data[when].items():
            g = gg[sid]; dur = g["t_stop"] - g["t_start"]
            if lab[sid] == "nobody":
                for a in np.arange(30, dur - 50 + 1e-6, 50): r["fast"].setdefault("nobody", []).append(window_stats(d, g["t_start"] + a, g["t_start"] + a + 50, "fast")["fast"])
                for a in np.arange(30, dur - 70 + 1e-6, 70): r["nobody70"].setdefault("x", []).append(window_stats(d, g["t_start"] + a, g["t_start"] + a + 70, "slow"))
            elif lab[sid] in ("standing", "walking"):
                r["fast"].setdefault(lab[sid], []).append(window_stats(d, g["t_start"] + 10, g["t_start"] + 60, "fast")["fast"])
            elif lab[sid] == "sitting":
                r["sitting"].setdefault("x", []).append(window_stats(d, g["t_start"] + 30, g["t_start"] + 100, "slow"))
        # time to notice a standing person
        ttd = {}
        for L in (2, 6, 10, 20, 30):
            nob = [window_stats(d, gg[s]["t_start"] + a, gg[s]["t_start"] + a + L, "x") for s, d in data[when].items() if lab[s] == "nobody"
                   for a in np.arange(30, gg[s]["t_stop"] - gg[s]["t_start"] - L + 1e-6, max(L, 5))]
            tf = np.nanpercentile([x["fast"] for x in nob], 99); ts = np.nanpercentile([x["slow"] for x in nob], 99) if L >= 5 else np.inf
            hits = []
            for s, d in data[when].items():
                if lab[s] != "standing": continue
                for st0 in (10, 30, 50):
                    w = window_stats(d, gg[s]["t_start"] + st0, gg[s]["t_start"] + st0 + L, "x"); hits.append((w["fast"] > tf) or (np.isfinite(w["slow"]) and w["slow"] > ts))
            fa = np.mean([(x["fast"] > tf) or (np.isfinite(x["slow"]) and x["slow"] > ts) for x in nob])
            ttd[L] = (sum(hits), len(hits), fa)
        T[when] = (r, ttd)
    print("2026-12-21, before and after projecting out the receiver's fixed pattern (estimated on 20 December only)\n")
    print("| Measure | Before | After |\n|---|---|---|")
    for k in ("nobody", "standing", "walking"):
        print(f"| fast statistic, best of 3, median [range]: {k} ({len(T['before'][0]['fast'][k])} windows) | " + " | ".join(
            f"{np.median(T[w][0]['fast'][k]):+.4f} [{np.min(T[w][0]['fast'][k]):+.4f}, {np.max(T[w][0]['fast'][k]):+.4f}]" for w in ("before", "after")) + " |")
    for w in ("before", "after"):
        f = T[w][0]["fast"]; wk, sd = np.array(f["walking"]), np.array(f["standing"])
        cuts = np.unique(np.r_[wk, sd]); best = max(cuts, key=lambda c: (np.mean(wk >= c) + np.mean(sd < c)) / 2)
        T[w] = T[w] + (dict(reg=(int(np.sum(wk > 0.05)), int(np.sum(sd <= 0.05))), best=(best, (np.mean(wk >= best) + np.mean(sd < best)) / 2), auc=sns.auc(wk, sd)),)
    for name, fn in (("walking called walking / standing called still, the registered cut 0.05", lambda x: f"{x['reg'][0]} of {len(T['before'][0]['fast']['walking'])} / {x['reg'][1]} of {len(T['before'][0]['fast']['standing'])}"),
                     ("the best cut on these windows (balanced accuracy)", lambda x: f"{x['best'][0]:+.4f} ({100 * x['best'][1]:.0f} %)"),
                     ("walking against standing, AUC", lambda x: f"{x['auc']:.3f}")):
        print(f"| {name} | {fn(T['before'][2])} | {fn(T['after'][2])} |")
    for L in (2, 6, 10, 20, 30):
        print(f"| a standing person noticed within {L} s (fast or slow above the nobody-home 99th percentile; false alarm per window) | " + " | ".join(
            f"{T[w][1][L][0]} of {T[w][1][L][1]} ({100 * T[w][1][L][2]:.1f} %)" for w in ("before", "after")) + " |")
    for k, nm in (("slow", "plain slow"), ("proj", "projection")):
        print(f"| natural sitting 30-100 s, {nm}: values; AUC against 70 s nobody-home chunks | " + " | ".join(
            ", ".join(f"{x[k]:+.3f}" for x in T[w][0]["sitting"]["x"]) + f"; AUC {sns.auc([x[k] for x in T[w][0]['sitting']['x']], [x[k] for x in T[w][0]['nobody70']['x']]):.3f}" for w in ("before", "after")) + " |")
    piv = {-21, -7, 7, 21}
    for f in (0, 1):
        idx = FIELDS[f]; kk = K[idx]; w = np.abs(V[f]); med = np.median(w); top = set(kk[np.argsort(-w)[:20]].tolist())
        print(f"\npilots ({'legacy' if f == 0 else 'HT'}): |weight| at k = -21, -7, +7, +21: " + ", ".join(f"{k:+d} {w[list(kk).index(k)] / med:.1f}x the median" for k in sorted(piv))
              + f"; pilots among the 20 largest weights: {len(piv & top)} of 4 (by chance {4 * 20 / len(idx):.1f}); the 20 largest: {sorted(top)}")


if __name__ == "__main__":
    main()
