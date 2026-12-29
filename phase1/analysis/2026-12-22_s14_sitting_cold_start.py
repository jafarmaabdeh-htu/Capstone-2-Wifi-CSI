"""S14 (exploratory, per field): how long must a person sit before the no-baseline rule on the smooth projection sees
them? For windows of 30, 50, 70 and 90 s starting 30 s after a sitting (or lying) step's start (2026-12-21), and for
nobody-home windows of the same lengths (four sessions, from 30 s after each recording's start, non-overlapping), the
z of the projection's slow statistic against 500 block shuffles of the same window (median and robust spread), best of
3 links; present if z > 5 (the registered J1b-z level, here on the projection).

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_s14_sitting_cold_start.py PF_TRACE_DIR AMPCACHE_DIR
"""
import importlib.util, json, os, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import ampcache
spec = importlib.util.spec_from_file_location("mm", ROOT / "phase1/analysis/2026-12-22_m_noise_anatomy.py"); mm = importlib.util.module_from_spec(spec); sys.modules["mm"] = mm; spec.loader.exec_module(mm)
assert os.environ.get("CSI_PERFIELD") == "1"
T, CACHE = Path(sys.argv[1]), Path(sys.argv[2]); B3 = mm.cosine_basis(3)
STAMPS = ["2026-12-20_013941", "2026-12-20_020702", "2026-12-20_222340", "2026-12-21_223210"]; LENS = (30, 50, 70, 90)


def zproj(job):
    st, a, b, seed = job; c = ampcache.load(CACHE, st); rng = np.random.default_rng(seed); zs = []
    for k in range(3):
        t, _, _, amp = ampcache.window(c, k + 1, a, b)
        if len(t) < 300: continue
        Y = mm.blocks(t, amp, a, b) @ B3
        if len(Y) < 40: continue
        real = mm.lag1_mean(mm.highpass(Y)); sh = np.array([mm.lag1_mean(mm.highpass(Y[rng.permutation(len(Y))])) for _ in range(500)])
        m = np.median(sh); s = 1.4826 * np.median(np.abs(sh - m)); zs.append((real - m) / max(s, 1e-9))
    return max(zs) if zs else np.nan


if __name__ == "__main__":
    nt = mm.nt; st21 = "2026-12-21_223210"; d = nt.load(T / f"rawtrace_{st21}.npz"); _, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{st21}_session.json")
    jobs, keys = [], []
    for g in segs:
        if g["kind"] == "teach" and g["id"] not in rep and g["act"] in ("sitting", "lying") and g["place"] in ("Room A", "Room B", "Room C") and g["t_stop"] - g["t_start"] >= 119:
            for L in LENS:
                if 30 + L <= g["t_stop"] - g["t_start"]: jobs.append((st21, g["t_start"] + 30, g["t_start"] + 30 + L, len(jobs))); keys.append((g["act"], L))
    for st in STAMPS:
        side = json.loads((ROOT / f"phase1/data/{st}_session.json").read_text())
        for g in side["segments"]:
            if g.get("deleted") or g.get("t_start") is None: continue
            if g["kind"] == "baseline" or (g["kind"] == "test" and g.get("truth") == "Empty"):
                dur = g["t_stop"] - g["t_start"]
                for L in LENS:
                    for x in np.arange(30, dur - L + 1e-9, L):
                        jobs.append((st, g["t_start"] + x, g["t_start"] + x + L, len(jobs))); keys.append(("nobody home", L))
    with Pool(8) as pool:
        Z = pool.map(zproj, jobs)
    print("no-baseline rule on the smooth projection (z > 5 against the window's own 500 block shuffles, best of 3 links)")
    for L in LENS:
        line = []
        for lab in ("sitting", "lying", "nobody home"):
            z = np.array([zz for zz, k in zip(Z, keys) if k == (lab, L) and np.isfinite(zz)])
            line.append(f"{lab} {np.sum(z > 5)}/{len(z)} (max z {z.max():.1f})" if len(z) else f"{lab} -")
        print(f"  {L:3d} s from 30 s after the start: " + "; ".join(line))
    print("nobody-home windows above z 5 (session, start after the recording's start is not kept; the window's clock time):")
    from datetime import datetime
    for zz, k, j in zip(Z, keys, jobs):
        if k[0] == "nobody home" and np.isfinite(zz) and zz > 5:
            print(f"  {j[0][5:16]} {datetime.fromtimestamp(j[1]).strftime('%H:%M:%S')} length {k[1]} s: z {zz:.1f}")
    for st in STAMPS:
        z = np.array([zz for zz, k, j in zip(Z, keys, jobs) if k[0] == "nobody home" and j[0] == st and np.isfinite(zz)])
        print(f"  {st[5:16]}: {np.sum(z > 5)} of {len(z)} nobody-home windows above 5, median z {np.median(z):.1f}")
