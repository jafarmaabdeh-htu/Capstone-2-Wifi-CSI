"""ML stage 1 (exploratory, per field): one feature table for every recorded window of the four sessions, for the
relations study and the model comparison (2026-12-22_ml_models.py).

Windows: inside every step (teach steps from 10 s after the start; nobody-home recordings from 30 s, 60 s Empty tests
from 0 s; 2026-12-20 22:23's blind tests with a person, labelled walking as in the cold-start study) non-overlapping
windows of 20 s and of 50 s. Labels: activity (walking, standing, sitting, lying, empty), room or place, floor mark and
its distance, the step (group) and the session; 2026-12-21's label corrections applied, replaced steps left out.
Features per link (orange, white, yellow), per-field scaling: fast (2 s lag-1 median), slow (lag-1 at 4 Hz, 0.08 Hz
high-pass), proj (the same on cosine orders 1-3 per field), top1 (largest eigenvalue of the 4 Hz lag-1 covariance over
the sum of the absolute ones), low (share of the projection's high-passed power below 0.5 Hz), lvar (log10 of the
high-passed 4 Hz variance, summed over subcarriers), lwhite (log10 of the packet-to-packet difference variance), rssi and
rssi_sd, loss, upper (share of packets in the upper gain state). Across links: the correlation of the three links'
4 Hz movement envelopes (pairs), and the maximum over links of fast, slow, proj, top1.

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_ml_features.py PF_TRACE_DIR AMPCACHE_DIR OUT_NPZ
"""
import importlib.util, json, os, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import ampcache, corrections
spec = importlib.util.spec_from_file_location("mm", ROOT / "phase1/analysis/2026-12-22_m_noise_anatomy.py"); mm = importlib.util.module_from_spec(spec); sys.modules["mm"] = mm; spec.loader.exec_module(mm)
assert os.environ.get("CSI_PERFIELD") == "1"
T, CACHE, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]); B3 = mm.cosine_basis(3); LF = ampcache.LF
STAMPS = ["2026-12-20_013941", "2026-12-20_020702", "2026-12-20_222340", "2026-12-21_223210"]
ROOMS = ("Room A", "Room B", "Room C")
PER = ("fast", "slow", "proj", "top1", "low", "lvar", "lwhite", "rssi", "rssi_sd", "loss", "upper")
NAMES = [f"{n}_{l}" for l in ("o", "w", "y") for n in PER] + ["env_ow", "env_oy", "env_wy", "max_fast", "max_slow", "max_proj", "max_top1"]


def steps_of(st):
    side_p = ROOT / f"phase1/data/{st}_session.json"; side = json.loads(side_p.read_text())
    corr = corrections.load(side_p); rep = corrections.replaced(corr); relab = {r["segment"]: r["corrected"] for r in corr.get("relabel", []) if r.get("field") == "activity"}
    out = []
    for g in side["segments"]:
        if g.get("deleted") or g.get("t_start") is None or g["id"] in rep: continue
        t0, t1 = g["t_start"], g["t_stop"]; dur = t1 - t0
        if g["kind"] == "baseline" or (g["kind"] == "test" and g.get("truth") == "Empty"):
            out.append(dict(st=st, sid=g["id"], act="empty", room=None, mark=None, dist=None, a=t0 + (30 if dur >= 200 else 0), b=t1))
        elif g["kind"] == "test" and g.get("truth") in ROOMS + ("Hallway",):
            out.append(dict(st=st, sid=g["id"], act="walking", room=g.get("truth"), mark=None, dist=None, a=t0 + 5, b=t1))
        elif g["kind"] == "teach":
            act = relab.get(g["id"], g.get("activity"))
            if act in ("walking", "standing", "sitting", "lying"):
                md = list(g["mark_dist"].values())[0] if g.get("mark_dist") else None
                out.append(dict(st=st, sid=g["id"], act=act, room=g.get("place"), mark=g.get("mark"), dist=md, a=t0 + 10, b=t1 - 2))
    return out


def link_feats(c, tx, a, b, d):
    t, seq, rssi, amp = ampcache.window(c, tx, a, b)
    if len(t) < 300: return None
    tt, sq, rs, aj = c[tx]; i, j = np.searchsorted(tt, [a, b]); A = np.asarray(aj[i:j], dtype=np.float64)
    ratio = A[:, LF == 0].mean(1) / np.maximum(A[:, LF == 1].mean(1), 1e-9)
    X = mm.blocks(t, amp, a, b); Xh = mm.highpass(X); P = mm.highpass(X @ B3)
    n = Xh.shape[1]; C = (Xh[:-1].T @ Xh[1:]) / max(len(Xh) - 1, 1); C = (C + C.T) / 2; ev = np.linalg.eigvalsh(C)
    f = np.fft.rfftfreq(len(P), 0.25); F = (np.abs(np.fft.rfft(P, axis=0)) ** 2).sum(1); band = (f >= 0.08)
    low = float(F[band & (f < 0.5)].sum() / max(F[band].sum(), 1e-30))
    dif = mm.diffs(t, seq, amp); env = (P ** 2).sum(1)
    k = tx - 1
    v = dict(fast=float(nt.fast_med(d, a, b)[k]), slow=mm.lag1_mean(Xh), proj=mm.lag1_mean(P), top1=float(ev[-1] / max(np.abs(ev).sum(), 1e-30)), low=low,
             lvar=float(np.log10(max((Xh ** 2).mean(0).sum(), 1e-30))), lwhite=float(np.log10(max((dif ** 2).mean(0).sum() / 2, 1e-30))) if len(dif) else np.nan,
             rssi=float(np.median(rssi)), rssi_sd=float(np.std(rssi)), loss=float(1 - len(seq) / max(seq[-1] - seq[0] + 1, 1)), upper=float(np.mean(ratio > 0.78)))
    return v, env


def run(st):
    global nt
    spec2 = importlib.util.spec_from_file_location("nt", ROOT / "phase1/analysis/2026-12-22_night_tracker_rule.py"); nt = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(nt)
    c = ampcache.load(CACHE, st); d = nt.load(T / f"rawtrace_{st}.npz"); rows = []
    for s in steps_of(st):
        for L in (20, 50):
            for a in np.arange(s["a"], s["b"] - L + 1e-9, L):
                fe = [link_feats(c, tx, a, a + L, d) for tx in (1, 2, 3)]
                if any(x is None for x in fe): continue
                vals = []
                for v, _ in fe: vals += [v[n] for n in PER]
                envs = [e for _, e in fe]; m = min(len(e) for e in envs); E = [e[:m] - e[:m].mean() for e in envs]
                cc = lambda p, q: float(np.corrcoef(p, q)[0, 1]) if np.std(p) > 0 and np.std(q) > 0 else 0.0
                vals += [cc(E[0], E[1]), cc(E[0], E[2]), cc(E[1], E[2])]
                vals += [max(v[n] for v, _ in fe) for n in ("fast", "slow", "proj", "top1")]
                rows.append(dict(s, L=L, a=float(a), x=np.array(vals, float)))
    return rows


if __name__ == "__main__":
    with Pool(4) as pool:
        allrows = [r for rr in pool.map(run, STAMPS) for r in rr]
    X = np.array([r["x"] for r in allrows]); meta = [{k: v for k, v in r.items() if k != "x"} for r in allrows]
    np.savez(OUT, X=X, names=np.array(NAMES), meta=json.dumps(meta, default=str))
    from collections import Counter
    for L in (20, 50):
        print(f"{L} s windows: " + str(dict(Counter((m["st"][5:10], m["act"]) for m in meta if m["L"] == L))))
    print("features:", len(NAMES), "rows:", len(X))
