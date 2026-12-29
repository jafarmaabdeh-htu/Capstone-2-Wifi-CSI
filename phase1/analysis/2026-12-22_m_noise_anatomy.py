"""Study M (exploratory): what the noise is made of, and detectors that use the subcarriers together. Read-only.

M0 (firmware, read): lltf_en, htltf_en, stbc_htltf2_en on; ltf_merge_en and channel_filter_en OFF; manu_scale off. The 108
values are the legacy LTF (52) and the HT-LTF (56) estimates of the same packet; no smoothing across subcarriers.
Two-floor model: relative floor^2 = e^2 + N / P (P from RSSI), fitted per link and pooled on still 10 s windows.
M1 anatomy per link: (a) white part = differences of consecutive packets of the normalised amplitude: eigenvalues of
the 107 x 107 covariance, shapes, floor after removing the top r; (b) legacy against HT value of the same subcarrier;
(c) slow part = 4 Hz blocks high-passed at 0.08 Hz: eigen-analysis, overlap with the white shapes, shared between links,
steady or episodic; (d) a body (standing, walking; own link): the lag-1 covariance's dimensions and overlap with (a), (c).
M2 detectors, each scored as z against the window's own time-shuffles (200), max over links: plain slow statistic;
A(d) smooth projection on cosines of order 1..d per training field; B(r) the window's own top r white shapes removed;
C whitened with the window's own white covariance (shrunk half-way to its diagonal). Development: round 1 steps and the
early nobody-home recordings (#1, #2); held-out: round 2 steps and the late one (#33). One detector is picked on
development (sitting and lying against nobody home, AUC) and scored once on held-out.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_m_noise_anatomy.py TRACE_DIR CACHE_DIR
"""
import importlib.util
import sys
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
import ampcache  # noqa: E402
import rawwin  # noqa: E402

spec = importlib.util.spec_from_file_location("nt", ROOT / "phase1/analysis/2026-12-22_night_tracker_rule.py")
nt = importlib.util.module_from_spec(spec); spec.loader.exec_module(nt)
STAMP = "2026-12-21_223210"; OWN = {"Room C": 0, "Room B": 1, "Room A": 2}
WIFI_OFF = [(datetime(2026, 12, 22, 0, 28).timestamp(), datetime(2026, 12, 22, 0, 51).timestamp()), (datetime(2026, 12, 22, 0, 59).timestamp(), 2e9)]
G = rawwin.GOOD; K = rawwin.K108[G]; L = rawwin.LTF[G]                    # per column: subcarrier k and training field
rng = np.random.default_rng(42)


def diffs(t, seq, amp):
    p = np.where(np.diff(seq) == 1)[0]
    return amp[p + 1] - amp[p]


def blocks(t, amp, a, b):
    bi = np.floor(t / 0.25).astype(np.int64); sel = (bi >= int(np.ceil(a / 0.25))) & (bi < int(np.floor(b / 0.25)))
    idx = bi[sel]; _, start = np.unique(idx, return_index=True)
    return np.add.reduceat(amp[sel], start, axis=0) / np.diff(np.append(start, len(idx)))[:, None]


def highpass(X):
    X = X - X.mean(0); f = np.fft.rfftfreq(len(X), 0.25); F = np.fft.rfft(X, axis=0); F[f < 0.08] = 0
    return np.fft.irfft(F, n=len(X), axis=0)


def lag1_mean(X):
    return float(np.mean((X[:-1] * X[1:]).sum(0) / np.maximum((X ** 2).sum(0), 1e-12)))


def cosine_basis(d):
    cols = []
    for blk in (0, 1):
        m = L == blk; kk = K[m]; x = (kk - kk.min()) / (kk.max() - kk.min())
        for o in range(1, d + 1):
            v = np.zeros(len(G)); v[m] = np.cos(np.pi * o * x); cols.append(v)
    Q, _ = np.linalg.qr(np.column_stack(cols))
    return Q


def describe(v):
    s = np.where(L == 0, 1.0, -1.0); s -= s.mean(); kk = K.astype(float)
    c = lambda a: abs(np.corrcoef(v, a)[0, 1])
    smooth = np.sum((cosine_basis(3).T @ v) ** 2) / np.sum(v ** 2)
    return f"field contrast {c(s):.2f}, tilt {c(kk):.2f}, curve {c(kk ** 2):.2f}, smooth (cosines <= 3 per field) {smooth:.2f}"


def subspace_cos(U, V):
    return np.linalg.svd(U.T @ V, compute_uv=False)


def main():
    tdir, cache = Path(sys.argv[1]), Path(sys.argv[2])
    d = nt.load(tdir / f"rawtrace_{STAMP}.npz"); c = ampcache.load(cache, STAMP)
    _, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{STAMP}_session.json")
    by = {g["id"]: g for g in segs}
    # ---------------- two-floor model ----------------
    print("two-floor model: relative floor^2 = e^2 + N / P, still 10 s windows of the whole night (Wi-Fi off and on)")
    pts = {k: [] for k in range(3)}
    for a in np.arange(d["t"][0], d["t"][-1] - 10, 10.0):
        sel = (d["t"] >= a) & (d["t"] < a + 10)
        if not sel.any():
            continue
        moving = (d["fast"][sel] > d["thr"]).any(0); off = any(x <= a < y for x, y in WIFI_OFF)
        for k in range(3):
            if moving[k]:
                continue
            t, seq, r, amp = ampcache.window(c, k + 1, a, a + 10)
            if len(t) < 500:
                continue
            D = diffs(t, seq, amp)
            pts[k].append((np.median(r), (D ** 2).mean() / 2, off))
    allx, ally = [], []
    for k, name in enumerate(("orange", "white", "yellow")):
        P = np.array(pts[k]); x = 10 ** (-P[:, 0] / 10); y = P[:, 1]; allx += list(x); ally += list(y)
        for lab, m in (("all", np.ones(len(P), bool)), ("Wi-Fi off", P[:, 2] == 1)):
            A = np.column_stack([np.ones(m.sum()), x[m]]); (e2, N), *_ = np.linalg.lstsq(A, y[m], rcond=None)
            cross = 10 * np.log10(N / e2) if N > 0 and e2 > 0 else np.nan
            print(f"  {name:6s} {lab:9s} n={m.sum():4d}: e = {10 * np.log10(max(e2, 1e-12)):.1f} dB (proportional part), "
                  + (f"N/P equal to it at RSSI {cross:.1f} dBm" if np.isfinite(cross) else f"receiver-noise term not supported (N {'<' if N <= 0 else '>'} 0)")
                  + f"; RSSI {np.percentile(P[m, 0], 5):.0f} to {np.percentile(P[m, 0], 95):.0f} dBm")
    A = np.column_stack([np.ones(len(allx)), allx]); (e2, N), *_ = np.linalg.lstsq(A, np.array(ally), rcond=None)
    print(f"  pooled: e = {10 * np.log10(max(e2, 1e-12)):.1f} dB, crossover " + (f"{10 * np.log10(N / e2):.1f} dBm" if N > 0 else "none (N <= 0)"))
    # ---------------- M1 ----------------
    groups = {"Wi-Fi on (#1, #2)": [by[1], by[2]], "Wi-Fi off (#33)": [by[33]]}
    Uw, Us, tc = {}, {}, {}
    print("\nM1a. white part (consecutive-packet differences), nobody home: variance share of the top 1/2/3/5/10 shapes; floor after removing r")
    for gname, gs in groups.items():
        for k in range(3):
            D = np.vstack([diffs(*ampcache.window(c, k + 1, g["t_start"], g["t_stop"])[:2], ampcache.window(c, k + 1, g["t_start"], g["t_stop"])[3]) for g in gs])
            C = D.T @ D / len(D) / 2; w, U = np.linalg.eigh(C); w, U = w[::-1], U[:, ::-1]; sh = np.cumsum(w) / w.sum()
            Uw[(gname, k)] = U[:, :5]
            fl = [10 * np.log10(w[r:].sum() / len(w)) for r in (0, 1, 2, 3, 5, 10)]
            print(f"  TX{k + 1} {gname:17s}: shares {sh[0]:.2f}/{sh[1]:.2f}/{sh[2]:.2f}/{sh[4]:.2f}/{sh[9]:.2f}; floor per subcarrier {fl[0]:.1f} dB, after removing 1/2/3/5/10: "
                  + "/".join(f"{v:.1f}" for v in fl[1:]) + " dB (int8 rounding about -36)")
            if gname.startswith("Wi-Fi off"):
                for j in range(3):
                    print(f"      shape {j + 1}: {describe(U[:, j])}")
            # M1b: legacy against HT for the same subcarrier
            if gname.startswith("Wi-Fi off"):
                pairs = [(np.where((L == 0) & (K == kk))[0], np.where((L == 1) & (K == kk))[0]) for kk in range(-26, 27) if kk not in (0,)]
                pairs = [(a[0], b[0]) for a, b in pairs if len(a) and len(b)]
                r = [np.corrcoef(D[:, a], D[:, b])[0, 1] for a, b in pairs]
                print(f"      M1b: legacy against HT value of the same subcarrier, white part: correlation median {np.median(r):+.2f} ({len(pairs)} subcarriers; 0 = two independent looks)")
    print("\nM1c. slow part (4 Hz blocks, high-pass 0.08 Hz), nobody home")
    for gname, gs in groups.items():
        Xs = {}
        for k in range(3):
            X = np.vstack([highpass(blocks(*ampcache.window(c, k + 1, g["t_start"], g["t_stop"])[::3], g["t_start"], g["t_stop"])) for g in gs])
            Xs[k] = X; C = X.T @ X / len(X); w, U = np.linalg.eigh(C); w, U = w[::-1], U[:, ::-1]; sh = np.cumsum(w) / w.sum(); Us[(gname, k)] = U[:, :5]
            z = X @ U[:, 0]; kurt = np.mean((z - z.mean()) ** 4) / np.var(z) ** 2; top = np.sort(z ** 2)[::-1]; ep = top[:max(1, len(top) // 10)].sum() / top.sum()
            cos = subspace_cos(Uw[(gname, k)][:, :3], U[:, :3])
            print(f"  TX{k + 1} {gname:17s}: shares {sh[0]:.2f}/{sh[1]:.2f}/{sh[2]:.2f}/{sh[4]:.2f}/{sh[9]:.2f}; top shape: {describe(U[:, 0])}; "
                  f"overlap with the white top 3 (cosines) {'/'.join(f'{v:.2f}' for v in cos)}; first component kurtosis {kurt:.1f}, top 10 % of time holds {100 * ep:.0f} % of its variance")
            tc[(gname, k)] = X @ U[:, :3]
        n = min(len(tc[(gname, k)]) for k in range(3))
        for a_, b_ in ((0, 1), (0, 2), (1, 2)):
            M = np.corrcoef(np.column_stack([tc[(gname, a_)][:n], tc[(gname, b_)][:n]]).T)[:3, 3:]
            print(f"    shared between TX{a_ + 1} and TX{b_ + 1} at the same moment: largest |correlation| of their top-3 time courses {np.abs(M).max():.2f}")
    print("\nM1d. a body on its own link: dimensions of the lag-1 covariance of the slow part (90 % of its positive part); overlap with noise shapes")
    for act in ("standing", "walking"):
        dims, cw, cs, sm = [], [], [], []
        for g in segs:
            if g["kind"] == "teach" and g["id"] not in rep and g["act"] == act and g["place"] in OWN:
                k = OWN[g["place"]]; t, _, _, amp = ampcache.window(c, k + 1, g["t_start"] + 10, g["t_stop"])
                X = highpass(blocks(t, amp, g["t_start"] + 10, g["t_stop"])); C1 = (X[:-1].T @ X[1:]) / len(X); C1 = (C1 + C1.T) / 2
                w, U = np.linalg.eigh(C1); w, U = w[::-1], U[:, ::-1]; wp = np.clip(w, 0, None); dims.append(int(np.searchsorted(np.cumsum(wp) / wp.sum(), 0.9) + 1))
                gname = "Wi-Fi off (#33)" if any(x <= g["t_start"] < y for x, y in WIFI_OFF) else "Wi-Fi on (#1, #2)"
                cw.append(subspace_cos(Uw[(gname, k)][:, :3], U[:, :3])[0]); cs.append(subspace_cos(Us[(gname, k)][:, :3], U[:, :3])[0])
                sm.append(np.sum((cosine_basis(3).T @ U[:, 0]) ** 2))
        print(f"  {act:8s} ({len(dims)} steps): dimensions for 90 % median {np.median(dims):.0f} (range {min(dims)}-{max(dims)}); top shape smooth {np.median(sm):.2f}; "
              f"largest cosine with the white top 3 {np.median(cw):.2f}, with the slow-noise top 3 {np.median(cs):.2f}")
    # ---------------- M2 ----------------
    round1 = {3, 4, 5, 6, 7, 8, 10, 11, 12, 14, 15, 29, 30}; round2 = {16, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 31, 32}
    def wins(L_):
        out = []
        for g in segs:
            if g["kind"] in ("baseline", "test"):
                part = "dev" if g["id"] in (1, 2) else "held"
                n = int((g["t_stop"] - g["t_start"] - 10) // L_)
                out += [("empty", part, g["t_start"] + 10 + L_ * i, g["t_start"] + 10 + L_ * (i + 1)) for i in range(n)]
            elif g["kind"] == "teach" and g["id"] not in rep and g["act"] in ("sitting", "lying", "standing") and not g.get("mark"):
                part = "dev" if g["id"] in round1 else ("held" if g["id"] in round2 else None)
                if part:
                    n = int((g["t_stop"] - g["t_start"] - 10) // L_)
                    out += [(g["act"], part, g["t_start"] + 10 + L_ * i, g["t_start"] + 10 + L_ * (i + 1)) for i in range(n)]
        return out
    bases = {f"A{dd}": cosine_basis(dd) for dd in (2, 4, 6)}
    names = ["plain"] + list(bases) + ["B1", "B2", "B3", "C"]
    def scores(a, b):
        out = {n: [] for n in names}
        for k in range(3):
            t, seq, _, amp = ampcache.window(c, k + 1, a, b); X = blocks(t, amp, a, b); D = diffs(t, seq, amp)
            W = D.T @ D / len(D); w, U = np.linalg.eigh(W); U = U[:, ::-1]
            Ws = 0.5 * W + 0.5 * np.diag(np.diag(W)); ew, EV = np.linalg.eigh(Ws); Wm = EV @ np.diag(ew ** -0.5) @ EV.T
            proj = {"plain": np.eye(len(G))}
            proj.update(bases)
            for r in (1, 2, 3):
                proj[f"B{r}"] = np.eye(len(G)) - U[:, :r] @ U[:, :r].T
            proj["C"] = Wm
            for n_ in names:
                Y = X @ proj[n_]; real = lag1_mean(highpass(Y))
                sh = [lag1_mean(highpass(Y[rng.permutation(len(Y))])) for _ in range(200)]
                m = np.median(sh); s = 1.4826 * np.median(np.abs(np.array(sh) - m)); out[n_].append((real - m) / max(s, 1e-9))
        return {n_: max(v) for n_, v in out.items()}
    def auc(p, q):
        return float(np.mean([(x > y) + 0.5 * (x == y) for x in p for y in q])) if len(p) and len(q) else np.nan
    print("\nM2. detectors (z against the window's own 200 shuffles, max over links); AUC sitting+lying vs nobody home, standing vs nobody home; count z > 5")
    res = {}
    for L_ in (50, 110):
        W_ = wins(L_); S = [(lab, part, scores(a, b)) for lab, part, a, b in W_]; res[L_] = S
        for part in ("dev", "held"):
            rest_ = [s for lab, p_, s in S if p_ == part and lab in ("sitting", "lying")]; emp = [s for lab, p_, s in S if p_ == part and lab == "empty"]
            std = [s for lab, p_, s in S if p_ == part and lab == "standing"]
            print(f"  {L_} s windows, {part}: {len(rest_)} sitting/lying, {len(std)} standing, {len(emp)} nobody-home windows")
            for n_ in names:
                print(f"    {n_:6s}: sit+lie AUC {auc([s[n_] for s in rest_], [s[n_] for s in emp]):.2f}, standing AUC {auc([s[n_] for s in std], [s[n_] for s in emp]):.2f}; "
                      f"z > 5: sit+lie {sum(s[n_] > 5 for s in rest_)}/{len(rest_)}, standing {sum(s[n_] > 5 for s in std)}/{len(std)}, nobody home {sum(s[n_] > 5 for s in emp)}/{len(emp)}")
    # pick ONE on development (both window lengths averaged), score once on held-out
    best = max(((np.mean([auc([s[n_] for lab, p_, s in res[L_] if p_ == "dev" and lab in ("sitting", "lying")], [s[n_] for lab, p_, s in res[L_] if p_ == "dev" and lab == "empty"]) for L_ in (50, 110)]), n_) for n_ in names))
    n_ = best[1]
    print(f"\npicked on development: {n_} (mean development AUC {best[0]:.2f}); HELD-OUT, scored once: " + "; ".join(
        f"{L_} s: sit+lie AUC {auc([s[n_] for lab, p_, s in res[L_] if p_ == 'held' and lab in ('sitting', 'lying')], [s[n_] for lab, p_, s in res[L_] if p_ == 'held' and lab == 'empty']):.2f}"
        for L_ in (50, 110)) + " (plain on the same held-out windows: " + "; ".join(
        f"{L_} s {auc([s['plain'] for lab, p_, s in res[L_] if p_ == 'held' and lab in ('sitting', 'lying')], [s['plain'] for lab, p_, s in res[L_] if p_ == 'held' and lab == 'empty']):.2f}" for L_ in (50, 110)) + ")")


if __name__ == "__main__":
    main()
