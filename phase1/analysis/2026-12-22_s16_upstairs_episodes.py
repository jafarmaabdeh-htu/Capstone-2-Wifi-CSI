"""S16 (exploratory, per field): what is in the nobody-home stretches where the smooth projection shows structure
(20 December 01:43-01:46 and about 02:30, the 20-40 s stretch of 22:23's 1-minute Empty tests #9 and #16, and any other
nobody-home 50 s window with a projection z above 4), and what does it look like next to a walker, a standing person, a
sitter and a lying person on the test floor?

Scan: every nobody-home recording of the four sessions, 50 s windows every 10 s (from the start for 60 s tests, from
30 s otherwise), projection z per link (500 block shuffles); windows above z 4 on any link are merged into stretches.
For each stretch and each reference class (21 December: room walks 10-60 s, standing 10-60 s, sitting and lying 30-100 s),
per link: projection value and z, plain slow value and z, fast statistic, plane share at packet rate (a) and at 4 Hz
(b) (frozen hardware response), the half-decay lag of R(k)/R(1) at packet rate as a path speed (single path
lambda / (6 tau); rich scattering 1.9 lambda / (2 pi tau)), RSSI, packet loss, upper gain-state share.

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_s16_upstairs_episodes.py PF_TRACE_DIR AMPCACHE_DIR
"""
import importlib.util, json, os, sys
from datetime import datetime
from multiprocessing import Pool
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import ampcache, rawwin, corrections
spec = importlib.util.spec_from_file_location("mm", ROOT / "phase1/analysis/2026-12-22_m_noise_anatomy.py"); mm = importlib.util.module_from_spec(spec); sys.modules["mm"] = mm; spec.loader.exec_module(mm)
spec2 = importlib.util.spec_from_file_location("sns", ROOT / "phase1/analysis/score_next_session.py"); sns = importlib.util.module_from_spec(spec2); sys.modules["sns"] = sns; spec2.loader.exec_module(sns)
assert os.environ.get("CSI_PERFIELD") == "1"
T, CACHE = Path(sys.argv[1]) if len(sys.argv) > 1 else None, Path(sys.argv[2]) if len(sys.argv) > 2 else None
B3 = mm.cosine_basis(3); LAM = 3e8 / 2.437e9; NAME = {1: "orange", 2: "white", 3: "yellow"}
STAMPS = ["2026-12-20_013941", "2026-12-20_020702", "2026-12-20_222340", "2026-12-21_223210"]
HW = json.loads(sns.HW_FILE.read_text())
G2 = rawwin.GOOD; LT = rawwin.LTF; K = rawwin.K108; FC = {f: G2[LT[G2] == f][np.argsort(K[G2[LT[G2] == f]])] for f in (0, 1)}


def zproj(job):
    st, a, b, seed = job; c = ampcache.load(CACHE, st); rng = np.random.default_rng(seed); out = []
    for k in range(3):
        t, _, _, amp = ampcache.window(c, k + 1, a, b)
        if len(t) < 300: out.append(np.nan); continue
        Y = mm.blocks(t, amp, a, b) @ B3
        if len(Y) < 40: out.append(np.nan); continue
        r = mm.lag1_mean(mm.highpass(Y)); sh = np.array([mm.lag1_mean(mm.highpass(Y[rng.permutation(len(Y))])) for _ in range(500)])
        m = np.median(sh); s = 1.4826 * np.median(np.abs(sh - m)); out.append((r - m) / max(s, 1e-9))
    return out


def wl(kk, ph, w):
    sw = w.sum(-1, keepdims=True); kx = (w * kk).sum(-1, keepdims=True) / sw; px = (w * ph).sum(-1, keepdims=True) / sw
    sl = (w * (kk - kx) * (ph - px)).sum(-1, keepdims=True) / np.maximum((w * (kk - kx) ** 2).sum(-1, keepdims=True), 1e-12); return ph - px - sl * (kk - kx)


def moving_mean(x, w=301):
    c = np.cumsum(np.vstack([np.zeros((1, x.shape[1])), x]), 0); n = len(x); h = w // 2
    lo = np.clip(np.arange(n) - h, 0, n); hi = np.clip(np.arange(n) + h + 1, 0, n); return (c[hi] - c[lo]) / (hi - lo)[:, None]


def plane(C, s, th, f, tx):
    n = len(s); P = np.eye(n) - np.ones((n, n)) / n; Cp = P @ C @ P; ev = np.linalg.eigvalsh(Cp); den = ev[-1] + ev[-2]
    hw = HW["hw"][f"{f}_{tx}"]; g = np.array(hw["g"]); thw = np.array(hw["th_hw"]); kk = K[FC[f]].astype(float); w = g / s
    ph = 2 * np.pi * (kk * 312.5e3)[:, None] * sns.TAUS[None, :] + (th - thw)[:, None]
    U1 = P @ (w[:, None] * np.cos(ph)); U2 = P @ (w[:, None] * np.sin(ph)); q1 = U1 / np.linalg.norm(U1, axis=0); U2 = U2 - (q1 * U2).sum(0) * q1; q2 = U2 / np.maximum(np.linalg.norm(U2, axis=0), 1e-12)
    cap = (q1 * (Cp @ q1)).sum(0) + (q2 * (Cp @ q2)).sum(0); return float(cap.max() / den) if den > 0 else 0.0


def full_stats(t, seq, csi, a, b, tx, rssi, rng):
    o = np.argsort(seq, kind="stable"); t, seq, csi = t[o], seq[o], csi[o]; keep = np.concatenate([[True], np.diff(seq) > 0]); t, seq, csi = t[keep], seq[keep], csi[keep]
    amp = sns.perfield(csi); X = mm.blocks(t, amp, a, b)
    out = dict(fast=sns.fast_stat(amp, seq), slow=mm.lag1_mean(mm.highpass(X)), proj=mm.lag1_mean(mm.highpass(X @ B3)))
    for key, Y in (("slow", X), ("proj", X @ B3)):
        sh = np.array([mm.lag1_mean(mm.highpass(Y[rng.permutation(len(Y))])) for _ in range(500)]); m = np.median(sh); s_ = 1.4826 * np.median(np.abs(sh - m)); out[f"z_{key}"] = (out[key] - m) / max(s_, 1e-9)
    pa, pb, halves = [], [], []
    for f in (0, 1):
        H = csi[:, FC[f]].astype(np.complex128); am = np.abs(H); A = am / am.mean(1, keepdims=True); sh_ = A.mean(0); sh_ = sh_ / sh_.mean(); kk = K[FC[f]].astype(float)
        res = wl(kk[None, :], np.unwrap(np.angle(H), axis=1), am ** 2); mc = (am * np.exp(1j * res)).mean(0); th = wl(kk, np.unwrap(np.angle(mc)), np.abs(mc) ** 2)
        y = (A - moving_mean(A)) / sh_; p = np.where(np.diff(seq) == 1)[0]; Ca = (y[p].T @ y[p + 1]) / max(len(p), 1); Ca = (Ca + Ca.T) / 2; pa.append(plane(Ca, sh_, th, f, tx))
        Xb = mm.blocks(t, A, a, b) / sh_; Yb = mm.highpass(Xb); Cb = (Yb[:-1].T @ Yb[1:]) / max(len(Yb) - 1, 1); Cb = (Cb + Cb.T) / 2; pb.append(plane(Cb, sh_, th, f, tx))
        q = (seq - seq[0]).astype(np.int64); n = int(q[-1]) + 1; Yg = np.zeros((n, y.shape[1])); M = np.zeros(n, bool); Yg[q] = y; M[q] = True; R = []
        for k in range(61):
            mk = M[:n - k] & M[k:]; R.append((Yg[:n - k][mk] * Yg[k:][mk]).sum() / max(mk.sum(), 1))
        rr = np.array(R[1:]) / max(R[1], 1e-12); j = np.where(rr < 0.5)[0]
        halves.append(j[0] + (rr[j[0] - 1] - 0.5) / (rr[j[0] - 1] - rr[j[0]]) if len(j) and j[0] > 0 else np.nan)
    out.update(plane_a=float(np.mean(pa)), plane_b=float(np.mean(pb)))
    lag = np.nanmean(halves) * 0.01
    out.update(speed_single=LAM / (6 * lag) if np.isfinite(lag) and lag > 0 else np.nan, speed_rich=1.895 * LAM / (2 * np.pi * lag) if np.isfinite(lag) and lag > 0 else np.nan)
    ratio = np.abs(csi[:, FC[0]]).mean(1) / np.maximum(np.abs(csi[:, FC[1]]).mean(1), 1e-9)
    out.update(rssi=float(np.median(rssi)) if len(rssi) else np.nan, loss=float(1 - len(seq) / max(seq[-1] - seq[0] + 1, 1)), upper=float(np.mean(ratio > 0.78)))
    return out


def describe(st, label, wins):
    """wins: list of (a, b); full stats per link per window, medians over windows."""
    data = rawwin.load(ROOT / f"phase1/data/{st}_session.csi.txt", [(str(i), a, b) for i, (a, b) in enumerate(wins)]); c = ampcache.load(CACHE, st); rng = np.random.default_rng(5)
    per = {tx: [] for tx in (1, 2, 3)}
    for i, (a, b) in enumerate(wins):
        for tx, (t, seq, csi) in data.get(str(i), {}).items():
            if len(t) < 1000: continue
            tt, _, rs, _ = c[tx]; ii, jj = np.searchsorted(np.asarray(tt), [a, b])
            per[tx].append(full_stats(np.asarray(t), np.asarray(seq).astype(np.int64), csi, a, b, tx, np.asarray(rs[ii:jj], float), rng))
    return label, {tx: {k: float(np.nanmedian([d[k] for d in v])) for k in v[0]} for tx, v in per.items() if v}


def run_describe(job): return describe(*job)


if __name__ == "__main__":
    # 1. scan
    jobs, keys = [], []
    for st in STAMPS:
        side = json.loads((ROOT / f"phase1/data/{st}_session.json").read_text())
        for g in side["segments"]:
            if g.get("deleted") or g.get("t_start") is None: continue
            if g["kind"] == "baseline" or (g["kind"] == "test" and g.get("truth") == "Empty"):
                dur = g["t_stop"] - g["t_start"]; s0 = 0.0 if dur < 200 else 30.0
                for x in np.arange(s0, dur - 50 + 1e-6, 10.0):
                    jobs.append((st, g["t_start"] + x, g["t_start"] + x + 50, len(jobs))); keys.append((st, g["id"], g["t_start"]))
    with Pool(8) as pool:
        Z = pool.map(zproj, jobs)
    flagged = [(j, k, z) for j, k, z in zip(jobs, keys, Z) if np.nanmax(z) > 4]
    print(f"scan: {len(jobs)} nobody-home windows of 50 s (every 10 s); projection z above 4 on any link: {len(flagged)}")
    stretches = []
    for j, k, z in flagged:
        if stretches and stretches[-1]["st"] == j[0] and j[1] <= stretches[-1]["b"]: stretches[-1]["b"] = j[2]; stretches[-1]["z"].append(z)
        else: stretches.append(dict(st=j[0], sid=k[1], a=j[1], b=j[2], z=[z]))
    for s in stretches:
        zz = np.array(s["z"]); lead = int(np.nanargmax(np.nanmax(zz, 0))) + 1
        s["lead"] = lead; s["links"] = [NAME[i + 1] for i in range(3) if np.nanmax(zz[:, i]) > 4]
        print(f"  {s['st'][5:16]} #{s['sid']} {datetime.fromtimestamp(s['a']).strftime('%H:%M:%S')}-{datetime.fromtimestamp(s['b']).strftime('%H:%M:%S')}: "
              f"links above 4: {', '.join(s['links'])}; leading {NAME[lead]} (max z {np.nanmax(zz):.1f}); per link max z " + "/".join(f"{np.nanmax(zz[:, i]):.1f}" for i in range(3)))
    # 2. describe the stretches, the two 1-minute tests' 10-50 s, and the reference classes
    djobs = [(s["st"], f"{s['st'][5:16]} {datetime.fromtimestamp(s['a']).strftime('%H:%M')}-{datetime.fromtimestamp(s['b']).strftime('%H:%M')} (#{s['sid']})", [(s["a"], s["b"])]) for s in stretches]
    side = json.loads((ROOT / "phase1/data/2026-12-20_222340_session.json").read_text()); segs = {g["id"]: g for g in side["segments"]}
    djobs += [("2026-12-20_222340", f"12-20 22:23 test #{i} 10-50 s", [(segs[i]["t_start"] + 10, segs[i]["t_start"] + 50)]) for i in (9, 16)]
    st21 = "2026-12-21_223210"; s21 = json.loads((ROOT / f"phase1/data/{st21}_session.json").read_text()); corr = corrections.load(ROOT / f"phase1/data/{st21}_session.json"); rep = corrections.replaced(corr)
    teach = [g for g in s21["segments"] if g["kind"] == "teach" and not g.get("deleted") and g["id"] not in rep and not g.get("mark") and g.get("place") in ("Room A", "Room B", "Room C")]
    for act, (x, y) in (("walking", (10, 60)), ("standing", (10, 60)), ("sitting", (30, 100)), ("lying", (30, 100))):
        djobs.append((st21, f"reference: {act} (21 Dec, {len([g for g in teach if g['activity'] == act])} steps)", [(g["t_start"] + x, g["t_start"] + y) for g in teach if g["activity"] == act]))
    nob21 = [g for g in s21["segments"] if g["kind"] in ("baseline", "test") and not g.get("deleted")]
    djobs.append((st21, "reference: nobody home 21 Dec (quiet, 30-80 s)", [(g["t_start"] + 30, g["t_start"] + 80) for g in nob21]))
    with Pool(4) as pool:
        D = pool.map(run_describe, djobs)
    cols = ("proj", "z_proj", "slow", "z_slow", "fast", "plane_a", "plane_b", "speed_rich", "rssi", "loss", "upper")
    print("\nper link (orange / white / yellow): " + ", ".join(cols))
    for label, d in D:
        print(f"  {label}")
        for c_ in cols:
            print(f"     {c_:10s}: " + " / ".join(f"{d[tx][c_]:+.3f}" if tx in d and np.isfinite(d[tx][c_]) else "   nan" for tx in (1, 2, 3)))
