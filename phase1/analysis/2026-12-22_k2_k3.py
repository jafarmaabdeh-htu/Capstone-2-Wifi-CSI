"""Amendment 6: K2 (small natural movements against an empty house) and Study 2b (breathing by the autocorrelation peak
with maximal-ratio combining, after SMARS). Tonight's session, from the per-packet cache. Read-only. See the amendment in
docs/results/2026-12-21_studies_preregistration.md for the fixed definitions and pass marks.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_k2_k3.py TRACE_DIR CACHE_DIR
"""
import importlib.util
import itertools
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
import ampcache  # noqa: E402

spec = importlib.util.spec_from_file_location("nt", ROOT / "phase1/analysis/2026-12-22_night_tracker_rule.py")
nt = importlib.util.module_from_spec(spec); spec.loader.exec_module(nt)
STAMP = "2026-12-21_223210"
OWN = {"Room C": 0, "Room B": 1, "Room A": 2}


# ---------------- K2: 2 s windows ----------------
def lag2s(c, tx, a, b):
    """Per 2 s window every 1 s: (mean lag-1, mean squared lag-1, loss)."""
    t, seq, _, amp = ampcache.window(c, tx, a - 0.01, b + 0.01)
    st = np.arange(a, b - 2 + 1e-9, 1.0); out = np.full((len(st), 3), np.nan)
    i0 = np.searchsorted(t, st); i1 = np.searchsorted(t, st + 2)
    for k, (i, j) in enumerate(zip(i0, i1)):
        if j - i < 100:
            continue
        x = amp[i:j]; q = seq[i:j]; x = x - x.mean(0); tt = (q - q.mean()).astype(float); x -= np.outer(tt, (tt @ x) / max(tt @ tt, 1e-9))
        var = (x ** 2).mean(0); p = np.where(np.diff(q) == 1)[0]
        if len(p) < 30:
            continue
        r = (x[p] * x[p + 1]).mean(0) / np.maximum(var, 1e-12)
        out[k] = (r.mean(), (r ** 2).mean(), 1 - (j - i) / max(q[-1] - q[0] + 1, 1))
    return out


def auc(pos, neg):
    pos, neg = np.asarray(pos, float), np.asarray(neg, float)
    return float(np.mean([(p > n) + 0.5 * (p == n) for p in pos for n in neg]))


def perm_p(pos, neg):
    """One-sided exact permutation p of the AUC: all ways to choose the negatives from the pooled values."""
    allv = np.concatenate([pos, neg]); n, m = len(allv), len(neg)
    obs = auc(pos, neg)
    order = allv.argsort(kind="mergesort"); ranks = np.empty(n); ranks[order] = np.arange(1, n + 1)
    for v in np.unique(allv):                                   # average ranks for ties
        ranks[allv == v] = ranks[allv == v].mean()
    tot = ranks.sum(); npos = n - m; cnt = 0; ge = 0
    for comb in itertools.combinations(range(n), m):
        rp = tot - ranks[list(comb)].sum(); a = (rp - npos * (npos + 1) / 2) / (npos * m); cnt += 1; ge += a >= obs - 1e-12
    return ge / cnt


def main():
    tdir, cache = Path(sys.argv[1]), Path(sys.argv[2])
    d = nt.load(tdir / f"rawtrace_{STAMP}.npz"); c = ampcache.load(cache, STAMP)
    _, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{STAMP}_session.json")
    nob = [g for g in segs if g["kind"] in ("baseline", "test")]
    rest = [g for g in segs if g["kind"] == "teach" and g["id"] not in rep and g["act"] in ("sitting", "lying")]
    stand = [g for g in segs if g["kind"] == "teach" and g["id"] not in rep and g["act"] == "standing" and g["t_stop"] - g["t_start"] >= 119]
    print(f"positives: {len(rest)} sitting and lying steps; standing for comparison: {len(stand)} standing steps of 120 s")
    chunks_pos = [(g, g["t_start"] + 10, g["t_stop"]) for g in rest]
    chunks_neg = [(g, g["t_start"] + o, g["t_start"] + o + 110) for g in nob for o in (10, 120)]
    chunks_std = [(g, g["t_start"] + 10, g["t_stop"]) for g in stand]
    # reference per link: all of tonight's nobody-home 2 s windows
    ref = [np.concatenate([lag2s(c, k + 1, g["t_start"], g["t_stop"]) for g in nob]) for k in range(3)]
    med = np.array([[np.nanmedian(ref[k][:, j]) for k in range(3)] for j in range(2)])
    spr = np.array([[1.4826 * np.nanmedian(np.abs(ref[k][:, j] - med[j, k])) for k in range(3)] for j in range(2)])
    print("nobody-home reference (2 s lag-1): median " + "/".join(f"{v:+.4f}" for v in med[0]) + ", robust spread " + "/".join(f"{v:.4f}" for v in spr[0]))

    def zchunk(cc, a, b, j=0, maxloss=None, medj=None, sprj=None):
        medj = med[j] if medj is None else medj; sprj = spr[j] if sprj is None else sprj
        Z = []
        for k in range(3):
            v = lag2s(cc, k + 1, a, b); z = (v[:, j] - medj[k]) / sprj[k]
            if maxloss is not None:
                z[v[:, 2] >= maxloss] = np.nan
            Z.append(z)
        return np.column_stack(Z)                                # (windows, 3)

    Zp = [zchunk(c, a, b) for _, a, b in chunks_pos]; Zn = [zchunk(c, a, b) for _, a, b in chunks_neg]; Zs = [zchunk(c, a, b) for _, a, b in chunks_std]
    sp = np.array([np.nanmax(z) for z in Zp]); sn = np.array([np.nanmax(z) for z in Zn]); ss = np.array([np.nanmax(z) for z in Zs])
    A = auc(sp, sn); p = perm_p(sp, sn)
    print("\nK2 (pre-registered). Score: the highest z of the 110 s chunk (2 s windows, any of the three links)")
    for (g, _, _), v in zip(chunks_pos, sp):
        print(f"  #{g['id']:2d} {g['place']} {g['act']:7s}: {v:6.1f}")
    print("  nobody-home chunks: " + ", ".join(f"#{g['id']}+{int(a - g['t_start'])}: {v:.1f}" for (g, a, _), v in zip(chunks_neg, sn)))
    print(f"  AUC {A:.3f}, exact permutation p {p:.4f} -> {'PASS' if A >= 0.80 and p < 0.05 else 'FAIL'} (pass: AUC >= 0.80 and p < 0.05)")
    # secondary
    own_p = [np.nanmax(z[:, OWN[g['place']]]) for z, (g, _, _) in zip(Zp, chunks_pos)]
    own_pairs = [(v, np.nanmax(zn[:, OWN[g['place']]])) for v, (g, _, _) in zip(own_p, chunks_pos) for zn in Zn]
    print(f"  own board alone: AUC {np.mean([(x > y) + 0.5 * (x == y) for x, y in own_pairs]):.3f} (each step's own link against the same link in the empty chunks)")
    for act in ("sitting", "lying"):
        s_ = np.array([v for v, (g, _, _) in zip(sp, chunks_pos) if g["act"] == act])
        print(f"  {act} alone: AUC {auc(s_, sn):.3f}, exact p {perm_p(s_, sn):.4f} (n = {len(s_)} vs {len(sn)})")
    print(f"  standing (comparison): AUC {auc(ss, sn):.3f} (n = {len(ss)} vs {len(sn)})")

    def blips(Z, own=None):
        f = (Z > 5)
        f = f[:, own] if own is not None else f.any(1)
        ok = np.isfinite(Z).all(1) if own is None else np.isfinite(Z[:, own])
        idx = np.where(f & ok)[0]; n = 0; last = -10
        for i in idx:
            if i - last > 3:
                n += 1
            last = i
        return n, int(ok.sum()), int((~f & ok).sum())
    print("  blips (z > 5, merged under 3 s) and silent share P0:")
    for name, Zs_, items in (("nobody home", Zn, chunks_neg), ("lying", [z for z, (g, _, _) in zip(Zp, chunks_pos) if g["act"] == "lying"], [x for x in chunks_pos if x[0]["act"] == "lying"]),
                             ("sitting", [z for z, (g, _, _) in zip(Zp, chunks_pos) if g["act"] == "sitting"], [x for x in chunks_pos if x[0]["act"] == "sitting"]), ("standing", Zs, chunks_std)):
        b = [blips(z) for z in Zs_]; n = sum(x[0] for x in b); w = sum(x[1] for x in b); s0 = sum(x[2] for x in b)
        txt = f"    {name:12s} {len(Zs_):2d} chunks, {w / 60:5.1f} min: any board {n} blips ({n / (w / 60):.2f}/min), P0 {s0 / w:.3f}"
        if name != "nobody home":
            bo = [blips(z, OWN[g["place"]]) for z, (g, _, _) in zip(Zs_, items)]; no = sum(x[0] for x in bo); wo = sum(x[1] for x in bo); so = sum(x[2] for x in bo)
            txt += f"; own board {no} blips ({no / (wo / 60):.2f}/min), P0 {so / wo:.3f}"
        else:
            for k in range(3):
                bk = [blips(z, k) for z in Zs_]; txt += f"; TX{k + 1} P0 {sum(x[2] for x in bk) / sum(x[1] for x in bk):.3f}"
        print(txt)
    # variant 1: SMARS weighting (mean squared lag-1)
    Vp = [np.nanmax(zchunk(c, a, b, j=1)) for _, a, b in chunks_pos]; Vn = [np.nanmax(zchunk(c, a, b, j=1)) for _, a, b in chunks_neg]
    print(f"  variant 1 (mean squared lag-1, SMARS weighting): AUC {auc(Vp, Vn):.3f}, exact p {perm_p(np.array(Vp), np.array(Vn)):.4f}")
    # checks: lossy windows left out; 2026-12-20 baselines added as negatives
    Lp = [np.nanmax(zchunk(c, a, b, maxloss=0.05)) for _, a, b in chunks_pos]; Ln = [np.nanmax(zchunk(c, a, b, maxloss=0.05)) for _, a, b in chunks_neg]
    print(f"  check, windows with 5 %+ loss left out: AUC {auc(Lp, Ln):.3f}")
    extra = []
    for st in ("2026-12-20_013941", "2026-12-20_020702", "2026-12-20_222340"):
        od = nt.load(tdir / f"rawtrace_{st}.npz"); oc = ampcache.load(cache, st)
        onob = [g for g in od["meta"]["segments"] if not g.get("deleted") and (g["kind"] == "baseline" or (g["kind"] == "test" and g.get("truth") == "Empty"))]
        oref = [np.concatenate([lag2s(oc, k + 1, g["t_start"], g["t_stop"]) for g in onob]) for k in range(3)]
        om = np.array([np.nanmedian(oref[k][:, 0]) for k in range(3)]); osp = np.array([1.4826 * np.nanmedian(np.abs(oref[k][:, 0] - om[k])) for k in range(3)])
        base = next(g for g in onob if g["kind"] == "baseline")
        extra += [np.nanmax(zchunk(oc, base["t_start"] + o, base["t_start"] + o + 110, medj=om, sprj=osp)) for o in (10, 120)]
    print(f"  check, 2026-12-20 baselines added (6 more negatives, own-session reference): scores " + ", ".join(f"{v:.1f}" for v in extra)
          + f"; AUC {auc(sp, np.concatenate([sn, extra])):.3f}")

    # ---------------- Study 2b ----------------
    def acf_combined(cc, tx, a, b):
        t, _, _, amp = ampcache.window(cc, tx, a, b)
        if len(t) < 1000:
            return None
        pw = amp ** 2; nb = int(round((b - a) / 0.1)); bi = np.clip(((t - a) / 0.1).astype(int), 0, nb - 1)
        S = np.zeros((nb, pw.shape[1])); C = np.bincount(bi, minlength=nb).astype(float)
        for k in range(pw.shape[1]):
            S[:, k] = np.bincount(bi, weights=pw[:, k], minlength=nb)
        ok = C > 0; X = np.full_like(S, np.nan); X[ok] = S[ok] / C[ok, None]
        idx = np.arange(nb)
        for k in range(X.shape[1]):
            X[~ok, k] = np.interp(idx[~ok], idx[ok], X[ok, k])
        X = X - X.mean(0); tt = idx - idx.mean(); X -= np.outer(tt, (tt @ X) / (tt @ tt))
        den = (X ** 2).sum(0); R = np.array([(X[:nb - L] * X[L:]).sum(0) / np.maximum(den, 1e-12) for L in range(0, 101)])   # (101, f)
        w = R[1]; pos = w > 0
        if not pos.any():
            return None
        return (R[:, pos] * w[pos]).sum(1) / w[pos].sum()

    def peak(Cc):
        if Cc is None:
            return -1.0, None, -1.0
        for L in range(20, 76):
            if Cc[L] > Cc[L - 1] and Cc[L] >= Cc[L + 1]:
                return float(Cc[L]), L, float(Cc[L] - Cc[1:L + 1].min())
        return -1.0, None, -1.0

    def score2b(a, b):
        res = [peak(acf_combined(c, k + 1, a, b)) for k in range(3)]; k = int(np.argmax([r[0] for r in res]))
        return res[k][0], res[k][2], k, res

    print("\nStudy 2b (pre-registered). Score: height of the first peak of the combined autocorrelation in 2-7.5 s, best of 3 links")
    P2 = [score2b(a, b) for _, a, b in chunks_pos]; N2 = [score2b(a, b) for _, a, b in chunks_neg]
    for (g, _, _), r in zip(chunks_pos, P2):
        print(f"  #{g['id']:2d} {g['place']} {g['act']:7s}: peak {r[0]:+.3f} (TX{r[2] + 1}, lag " + (f"{r[3][r[2]][1] / 10:.1f} s" if r[3][r[2]][1] else "none") + f"), prominence {r[1]:+.3f}")
    print("  nobody-home chunks: " + ", ".join(f"{r[0]:+.3f}" for r in N2))
    a2 = auc([r[0] for r in P2], [r[0] for r in N2]); p2 = perm_p(np.array([r[0] for r in P2]), np.array([r[0] for r in N2]))
    print(f"  AUC {a2:.3f}, exact permutation p {p2:.4f} -> {'PASS' if a2 >= 0.80 and p2 < 0.05 else 'FAIL'} (pass: AUC >= 0.80 and p < 0.05)")
    print(f"  prominence (secondary): AUC {auc([r[1] for r in P2], [r[1] for r in N2]):.3f}")
    for act in ("sitting", "lying"):
        print(f"  {act} alone: AUC {auc([r[0] for r, (g, _, _) in zip(P2, chunks_pos) if g['act'] == act], [r[0] for r in N2]):.3f}")

    def halves(a, b, k):
        out = []
        for x, y in ((a, a + 55), (a + 55, b)):
            pk = peak(acf_combined(c, k + 1, x, y)); out.append(60 / (pk[1] / 10) if pk[1] else None)
        return out
    agree = lambda h: h[0] is not None and h[1] is not None and abs(h[0] - h[1]) <= 2
    hp = [halves(a, b, r[2]) for (_, a, b), r in zip(chunks_pos, P2)]; hn = [halves(a, b, r[2]) for (_, a, b), r in zip(chunks_neg, N2)]
    print(f"  sanity check, breathing rate of the two halves within 2 per minute: steps {sum(map(agree, hp))}/{len(hp)}, empty {sum(map(agree, hn))}/{len(hn)}")
    print("    rates (first, second half, per minute): steps " + "; ".join(f"{h[0] and round(h[0], 1)}/{h[1] and round(h[1], 1)}" for h in hp))
    print("    empty " + "; ".join(f"{h[0] and round(h[0], 1)}/{h[1] and round(h[1], 1)}" for h in hn))
    # variant 2: slow statistic with SMARS weighting on 110 s chunks
    def slow2(a, b):
        sel = (d["tb"] >= a) & (d["tb"] < b); X = d["B"][sel].astype(np.float64); out = []
        for k in range(3):
            x = X[:, k]; x = x[np.isfinite(x).all(1)]; x = x - x.mean(0)
            f = np.fft.rfftfreq(len(x), 0.25); F = np.fft.rfft(x, axis=0); F[f < 0.08] = 0; x = np.fft.irfft(F, n=len(x), axis=0)
            r = (x[:-1] * x[1:]).sum(0) / np.maximum((x ** 2).sum(0), 1e-12); out.append((r.mean(), (r ** 2).mean()))
        return np.array(out)
    S = {name: [slow2(a, b) for _, a, b in items] for name, items in (("empty", chunks_neg), ("lying", [x for x in chunks_pos if x[0]["act"] == "lying"]),
                                                                       ("sitting", [x for x in chunks_pos if x[0]["act"] == "sitting"]), ("standing", chunks_std))}
    print("\nvariant 2, slow statistic on 110 s chunks, best of 3 links: plain mean lag-1 vs SMARS weighting (mean squared lag-1); AUC against empty")
    for name in ("lying", "sitting", "standing"):
        pl = [np.nanmax(s[:, 0]) for s in S[name]]; sw = [np.nanmax(s[:, 1]) for s in S[name]]
        print(f"  {name:8s}: plain AUC {auc(pl, [np.nanmax(s[:, 0]) for s in S['empty']]):.3f}, weighted AUC {auc(sw, [np.nanmax(s[:, 1]) for s in S['empty']]):.3f}")


if __name__ == "__main__":
    main()
