"""RB-3 (plan docs/results/2026-12-27_rb_plan.md, 0dee99b; exploratory, after the test): very close against close.
24 December's Room A distance steps (10-55 s) and today's walking trials (30-100 s), yellow alone. Prints only.

    .venv-ml/bin/python -I phase1/analysis/2026-12-27_rb3.py > phase1/analysis/2026-12-27_rb3_output.txt
"""
import binascii, contextlib, importlib.util, io, json, sys
from pathlib import Path
import numpy as np
from scipy.signal import welch

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m
    with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(m)
    return m


ra = _load("ra", HERE / "2026-12-27_ra.py"); rs, bs, ts, sns = ra.rs, ra.bs, ra.ts, ra.sns
TX = 3
TODAY = "2026-12-27_084520"; S24 = "2026-12-24_205425"
CANDS = ["K1", "K2", "K5", "K10", "K25", "SPREAD", "LEVEL", "FADE", "DOPPLER"]


def fast_k(amp, seq, k, L=200, step=50, min_pairs=30):
    """sns.fast_stat with lag k: per sub-window the mean and trend removed, the lag-k correlation over pairs whose counters
    differ by exactly k, averaged over subcarriers; the median over sub-windows"""
    n = len(seq)
    if n < L: return np.nan
    st = np.arange(0, n - L + 1, step); idx = st[:, None] + np.arange(L)[None, :]
    X = amp[idx]; q = seq[idx].astype(np.float64)
    X = X - X.mean(1, keepdims=True); tt = q - q.mean(1, keepdims=True); den = np.maximum((tt ** 2).sum(1), 1e-9)
    X = X - tt[:, :, None] * (np.einsum("sl,slk->sk", tt, X) / den[:, None])[:, None, :]
    var = (X ** 2).mean(1); s = seq[idx]
    pair = ((s[:, k:] - s[:, :-k]) == k).astype(np.float64); npair = pair.sum(1)
    prod = np.einsum("sl,slk->sk", pair, X[:, :-k] * X[:, k:]) / np.maximum(npair, 1)[:, None]
    r = (prod / np.maximum(var, 1e-12)).mean(1); r[npair < min_pairs] = np.nan
    return float(np.nanmedian(r)) if np.isfinite(r).any() else np.nan


def rawpk(stamp, wins):
    """yellow's checksum-valid packet lines per window: arrays of counter, receiver clock (us) and RSSI"""
    side = json.loads((ROOT / f"phase1/data/{stamp}_session.json").read_text()); raw = ROOT / "phase1/data" / side["raw_file"]
    acc = {k: [] for k in wins}; tmax = max(b for _, b in wins.values())
    with open(raw, "rb") as fh:
        for line in fh:
            sp = line.find(b" ")
            if sp < 0 or line[sp + 1:sp + 3] != b"C,": continue
            try: t = float(line[:sp])
            except ValueError: continue
            if t > tmax: break
            body = line[sp + 1:].rstrip(b"\r\n"); txt, star, crc = body.rpartition(b"*")
            try:
                if not star or len(crc) != 4 or int(crc, 16) != binascii.crc_hqx(txt, 0xFFFF): continue
                p = txt.split(b",", 6)
                if len(p) != 7 or p[1] != b"3": continue
                row = (int(p[2]), int(p[3]), int(p[4]))
            except ValueError:
                continue
            for k, (a, b) in wins.items():
                if a <= t <= b: acc[k].append(row)
    return {k: np.array(v) for k, v in acc.items()}


def doppler(amp):
    X = amp @ sns.B3; k = np.ones(100) / 100.0
    Xh = X - np.column_stack([np.convolve(X[:, j], k, mode="same") for j in range(X.shape[1])])
    f, P = welch(Xh, fs=100.0, nperseg=256, axis=0); P = P.sum(1); band = (f >= 0.5) & (f <= 50.0)
    c = np.cumsum(P[band]); return float(f[band][np.searchsorted(c, 0.9 * c[-1])])


def features(d, A, B, pk, empty_rssi):
    t, seq, amp, _ = ts.sel(d, A, B)
    out = {f"K{k}": fast_k(amp, seq, k) for k in (1, 2, 5, 10, 25)}
    rssi = pk[:, 2].astype(float)
    out.update(SPREAD=float(np.std(rssi)), LEVEL=float(np.mean(rssi) - empty_rssi), FADE=float(np.percentile(rssi, 5) - np.median(rssi)),
               DOPPLER=doppler(amp))
    us = pk[:, 1].astype(np.int64); dd = np.diff(us); dd[dd < 0] += 2 ** 32; seq_ = pk[:, 0]
    out.update(dt_sd=float(np.std(dd / 1000.0)), loss=100.0 * (1 - len(np.unique(seq_)) / (seq_.max() - seq_.min() + 1)))
    return out


def fit_test(tr, te):
    """tr, te: [(value, is_A1)]; the side from the training means, the cut by best balanced accuracy"""
    v = np.array([x for x, _ in tr]); y = np.array([a for _, a in tr])
    s = 1.0 if v[y].mean() >= v[~y].mean() else -1.0
    cut = ra.best_cut(s * v, y)
    rtr = int(np.sum(((s * v) > cut) == y))
    vt = np.array([x for x, _ in te]); yt = np.array([a for _, a in te]); rte = int(np.sum(((s * vt) > cut) == yt))
    return rtr, rte, s, cut


def main():
    print("RB-3, after the test (plan 0dee99b). Very close (A1) against close (A2), yellow alone.\n")
    # today
    side = json.loads((ROOT / f"phase1/data/{TODAY}_session.json").read_text())
    L = {e["trial"]: e for e in json.loads(ra.LIST.read_text())["trials"]}
    seg = {g["plan_step"]: g for g in side["segments"] if not g.get("deleted")}
    wk = [(n, L[n]["mark"]) for n in range(1, 29) if L[n]["kind"] == "walk"]
    ids = [seg[f"BT_{n:02d}"]["id"] for n, _ in wk] + [seg["main 2"]["id"]]
    s27, d27, _ = ts.load(ROOT / f"phase1/data/{TODAY}_session.json", ids)
    w27 = {n: (s27[seg[f"BT_{n:02d}"]["id"]]["t_start"] + 30, s27[seg[f"BT_{n:02d}"]["id"]]["t_start"] + 100) for n, _ in wk}
    gm = s27[seg["main 2"]["id"]]; w27["empty"] = (gm["t_start"] + 30, gm["t_stop"])
    pk27 = rawpk(TODAY, w27); e27 = float(np.median(pk27["empty"][:, 2]))
    # 24 December
    M = json.loads(bs.T24_MAP.read_text()); steps = M["steps"]
    dm = [(s, s.split("_")[1][1]) for s in steps if s.startswith("DM") and s[2].isdigit() and s.split("_")[1][0] == "A"]
    ids24 = [steps[s] for s, _ in dm] + [M["baseline"]]
    s24, d24, _ = ts.load(ROOT / M["session"], ids24)
    w24 = {s: (s24[steps[s]]["t_start"] + 10, s24[steps[s]]["t_start"] + 55) for s, _ in dm}
    gb = s24[M["baseline"]]; w24["empty"] = (gb["t_start"] + 30, gb["t_stop"])
    pk24 = rawpk(S24, w24); e24 = float(np.median(pk24["empty"][:, 2]))
    print(f"  empty-house RSSI median: 24 Dec {e24:.0f} dBm, today {e27:.0f} dBm")
    F = {"24 Dec": {}, "27 Dec": {}}
    for s, m in dm: F["24 Dec"][s] = (int(m), features(d24[steps[s]][TX], *w24[s], pk24[s], e24))
    for n, m in wk: F["27 Dec"][f"#{n}"] = (int(m), features(d27[seg[f'BT_{n:02d}']['id']][TX], *w27[n], pk27[n], e27))
    print("\n=== Per mark (median of four): " + " | ".join(CANDS) + " | packet spacing spread ms | loss %")
    for night in F:
        for mk in (1, 2, 3):
            rows = [f for m, f in F[night].values() if m == mk]
            print(f"  {night} A{mk}: " + "  ".join(f"{c} {np.median([r[c] for r in rows]):+.3f}" for c in CANDS)
                  + f"  | {np.median([r['dt_sd'] for r in rows]):.2f} | {np.median([r['loss'] for r in rows]):.2f}")
    print("\n=== Per walk (K1, K2, K5, K10, K25):")
    for night in F:
        for key, (m, f) in sorted(F[night].items(), key=lambda x: (x[1][0], x[0])):
            print(f"  {night} A{m} {key:8s} " + " ".join(f"{f[c]:+.3f}" for c in ("K1", "K2", "K5", "K10", "K25")) + f"  spread {f['SPREAD']:.2f} level {f['LEVEL']:+.1f} fade {f['FADE']:+.1f} doppler {f['DOPPLER']:.1f}")
    print("\n=== Fitted on one night (A1 against A2, 4 against 4), tested on the other night's 8 walks")
    print("  candidate | 24 Dec -> 27 Dec: train right / test right (side, cut) | 27 Dec -> 24 Dec: train right / test right (side, cut)")
    for c in CANDS:
        a = [(f[c], m == 1) for m, f in F["24 Dec"].values() if m in (1, 2)]; b = [(f[c], m == 1) for m, f in F["27 Dec"].values() if m in (1, 2)]
        r1 = fit_test(a, b); r2 = fit_test(b, a)
        print(f"  {c:8s} | {r1[0]}/8 / {r1[1]}/8 (A1 {'above' if r1[2] > 0 else 'below'}, {r1[2] * r1[3]:+.3f}) | {r2[0]}/8 / {r2[1]}/8 (A1 {'above' if r2[2] > 0 else 'below'}, {r2[2] * r2[3]:+.3f})")


if __name__ == "__main__":
    main()
