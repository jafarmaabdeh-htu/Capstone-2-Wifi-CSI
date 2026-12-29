"""U1 (exploratory, per-field scaling): is a person one floor above seen?

During every nobody-home recording (baselines and Empty tests, four sessions, nine recordings) the user was upstairs, on
the floor directly above the test rooms, probably still walking there when the recording began (30 s start delay).
(a) Per recording and link, in 10 s steps: the fast statistic (median of the 2 s values over 10 s windows) and the slow
    statistic, plain and on the smooth projection (cosine orders 1-3 per field), over 20 s windows; is the first minute
    higher than the rest? Reference for "nobody moving on this floor": the six lying steps of 2026-12-21 (same windows,
    from 30 s after their start).
(c) Lying against nobody home per link (30-100 s windows; nobody-home chunks [30, 100] and [140, 210] s of the three
    5-minute recordings of 2026-12-21), and the sitting AUC against two quieter references: the quietest half of the
    nobody-home windows by the measure itself (circular, an upper bound) and the late chunks only (chosen by time).
(d) The first minute's excess over the lying reference against a walker on the same floor, per link, as
    10 log10(excess / (1 - value)) of the slow statistic (a signal-to-noise ratio in dB).

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_u1_upstairs.py PF_TRACE_DIR AMPCACHE_DIR
"""
import importlib.util, itertools, json, os, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import ampcache
spec = importlib.util.spec_from_file_location("mm", ROOT / "phase1/analysis/2026-12-22_m_noise_anatomy.py"); mm = importlib.util.module_from_spec(spec); spec.loader.exec_module(mm)
nt = mm.nt; assert os.environ.get("CSI_PERFIELD") == "1"
T, CACHE = Path(sys.argv[1]), Path(sys.argv[2]); B3 = mm.cosine_basis(3)
STAMPS = ["2026-12-20_013941", "2026-12-20_020702", "2026-12-20_222340", "2026-12-21_223210"]
NAMES = {0: "orange", 1: "white", 2: "yellow"}; OWN = {"Room C": 0, "Room B": 1, "Room A": 2}
D, C = {}, {}


def slow3(st, a, b, P=None):
    out = []
    for k in range(3):
        t, _, _, amp = ampcache.window(C[st], k + 1, a, b)
        if len(t) < 200: out.append(np.nan); continue
        X = mm.blocks(t, amp, a, b); out.append(mm.lag1_mean(mm.highpass(X if P is None else X @ P)))
    return np.array(out)


def fast3(st, a, b): return nt.fast_med(D[st], a, b)
def loss3(st, a, b):
    d = D[st]; sel = (d["t"] >= a) & (d["t"] < b); return d["loss"][sel].mean(0) if sel.any() else np.full(3, np.nan)
def auc(p, q): return float(np.mean([(x > y) + 0.5 * (x == y) for x in p for y in q]))
def perm_p(pos, neg):
    allv = np.concatenate([pos, neg]); n, m = len(allv), len(neg); obs = auc(pos, neg); ge = cnt = 0
    for comb in itertools.combinations(range(n), m):
        mask = np.zeros(n, bool); mask[list(comb)] = True; cnt += 1; ge += auc(allv[~mask], allv[mask]) >= obs - 1e-12
    return ge / cnt


recs = []
for st in STAMPS:
    D[st] = nt.load(T / f"rawtrace_{st}.npz"); C[st] = ampcache.load(CACHE, st)
    side = json.loads((ROOT / f"phase1/data/{st}_session.json").read_text())
    for g in side["segments"]:
        if g.get("deleted") or g.get("t_start") is None: continue
        if g["kind"] == "baseline" or (g["kind"] == "test" and g.get("truth") == "Empty"):
            recs.append(dict(st=st, id=g["id"], kind=g["kind"], t0=g["t_start"], dur=g["t_stop"] - g["t_start"], wall=g.get("start_wall")))
print(f"{len(recs)} nobody-home recordings: " + "; ".join(f"{r['st'][5:10]} {r['wall']} #{r['id']} {r['kind']} {r['dur']:.0f} s" for r in recs))

# the six lying steps and the walking steps of 2026-12-21 as references
st21 = "2026-12-21_223210"; _, _, _, segs21, rep21 = nt.truth_of(D[st21], ROOT / f"phase1/data/{st21}_session.json")
lying = [g for g in segs21 if g["kind"] == "teach" and g["id"] not in rep21 and g["act"] == "lying" and g["place"] in OWN]
sitting = [g for g in segs21 if g["kind"] == "teach" and g["id"] not in rep21 and g["act"] == "sitting" and g["place"] in OWN and g["t_stop"] - g["t_start"] >= 119]
walking = [g for g in segs21 if g["kind"] == "teach" and g["id"] not in rep21 and g["act"] == "walking"]
print(f"references (2026-12-21): {len(lying)} lying steps, {len(sitting)} sitting steps, {len(walking)} walking steps")


def series(st, t0, a, b):
    rows = []
    for x in np.arange(a, b - 20 + 1e-9, 10):
        rows.append(dict(x=x - t0, fast=fast3(st, x, x + 10), slow=slow3(st, x, x + 20), proj=slow3(st, x, x + 20, B3), loss=loss3(st, x, x + 20)))
    return rows


S = {(r["st"], r["id"]): series(r["st"], r["t0"], r["t0"], r["t0"] + r["dur"]) for r in recs}
LY = [w for g in lying for w in series(st21, g["t_start"], g["t_start"] + 30, g["t_stop"])]
ref = {m: np.array([w[m] for w in LY]) for m in ("fast", "slow", "proj")}
print("\nlying reference (20 s windows from 30 s after the start; per link orange / white / yellow):")
for m in ("fast", "slow", "proj"):
    print(f"  {m:4s}: median " + " / ".join(f"{v:+.3f}" for v in np.nanmedian(ref[m], 0)) + "; 95th percentile " + " / ".join(f"{v:+.3f}" for v in np.nanpercentile(ref[m], 95, axis=0)))

print("\n(a) per recording: values in the first minute (windows starting 0, 10, ... s) and the rest (median, highest and where); per link")
first, rest = {m: [] for m in ("fast", "slow", "proj")}, {m: [] for m in ("fast", "slow", "proj")}
for r in recs:
    rows = S[(r["st"], r["id"])]; print(f"  {r['st'][5:10]} {r['wall']} #{r['id']} ({r['kind']}, {r['dur']:.0f} s); loss in the first 60 s " + "/".join(f"{100 * v:.0f}%" for v in np.nanmean([w['loss'] for w in rows if w['x'] < 50], 0)))
    for m in ("fast", "slow", "proj"):
        A = np.array([w[m] for w in rows]); xs = np.array([w["x"] for w in rows]); f = xs < (50 if m == "fast" else 41); l = xs >= 60
        line = f"    {m:4s}"
        for k in range(3):
            fi = " ".join(f"{v:+.2f}" for v in A[f, k])
            if l.any():
                j = np.nanargmax(np.where(l, A[:, k], -np.inf)); line += f" | {NAMES[k]}: first {fi}; rest median {np.nanmedian(A[l, k]):+.2f}, max {A[j, k]:+.2f} at {xs[j]:.0f} s"
            else:
                line += f" | {NAMES[k]}: {fi}"
        print(line)
        if l.any():
            first[m].append(A[f]); rest[m].append(A[l])
print("\n(a) pooled over the six 5-minute recordings: AUC first minute against the rest (above 0.5 = first minute higher), and how many recordings have a higher first-minute mean")
for m in ("fast", "slow", "proj"):
    F = np.vstack(first[m]); R = np.vstack(rest[m])
    line = f"  {m:4s}: " + "; ".join(f"{NAMES[k]} AUC {auc(F[:, k][np.isfinite(F[:, k])], R[:, k][np.isfinite(R[:, k])]):.2f}, higher in {sum(np.nanmean(a[:, k]) > np.nanmean(b[:, k]) for a, b in zip(first[m], rest[m]))}/{len(first[m])}" for k in range(3))
    allrest = R; print(line)
    p95 = np.nanpercentile(ref[m], 95, axis=0)
    print(f"        share of windows above the lying 95th percentile: first minute " + " / ".join(f"{100 * np.nanmean(F[:, k] > p95[k]):.0f}%" for k in range(3)) + "; rest " + " / ".join(f"{100 * np.nanmean(R[:, k] > p95[k]):.0f}%" for k in range(3)))

# the 60 s Empty tests of 22:23 against the same session's baseline (after its first minute)
print("\n(a) 22:23's three 60 s Empty tests (each its own first minute) against that night's baseline after its first minute, per link (mean):")
bl = [w for w in S[("2026-12-20_222340", 1)] if w["x"] >= 60]
for m in ("fast", "slow", "proj"):
    bv = np.nanmean([w[m] for w in bl], 0)
    print(f"  {m:4s}: baseline rest " + "/".join(f"{v:+.3f}" for v in bv) + " | " + "; ".join(
        f"#{i} " + "/".join(f"{v:+.3f}" for v in np.nanmean([w[m] for w in S[('2026-12-20_222340', i)]], 0)) for i in (9, 10, 16)))

# (c) lying against nobody home per link, 30-100 s
print("\n(c) lying against nobody home, 30-100 s windows (2026-12-21), per link: AUC nobody home above lying (0.5 = same)")
NW = [(st21, r["t0"] + a, r["t0"] + b, a) for r in recs if r["st"] == st21 for a, b in ((30, 100), (140, 210))]
for name, P in (("plain", None), ("projection", B3)):
    E = np.array([slow3(st, a, b, P) for st, a, b, _ in NW]); Ly = np.array([slow3(st21, g["t_start"] + 30, g["t_start"] + 100, P) for g in lying])
    Si = np.array([slow3(st21, g["t_start"] + 30, g["t_start"] + 100, P) for g in sitting])
    print(f"  {name:10s}: " + "; ".join(f"{NAMES[k]} AUC {auc(E[:, k], Ly[:, k]):.2f} (nobody home median {np.median(E[:, k]):+.3f}, lying {np.median(Ly[:, k]):+.3f})" for k in range(3)))
    Eb, Sb = E.max(1), Si.max(1); late = np.array([a0 == 140 for *_, a0 in NW]); q = Eb <= np.median(Eb)
    print(f"     sitting, best of 3: against all {len(Eb)} nobody-home windows AUC {auc(Sb, Eb):.2f} (p {perm_p(Sb, Eb):.3f}); quietest half by the measure ({q.sum()}) AUC {auc(Sb, Eb[q]):.2f} (p {perm_p(Sb, Eb[q]):.3f}); "
          f"late chunks only ({late.sum()}) AUC {auc(Sb, Eb[late]):.2f} (p {perm_p(Sb, Eb[late]):.3f}); early chunks only AUC {auc(Sb, Eb[~late]):.2f}")
    print(f"     nobody-home windows early (30-100 s) " + ", ".join(f"{v:+.3f}" for v in Eb[~late]) + "; late (140-210 s) " + ", ".join(f"{v:+.3f}" for v in Eb[late]) + "; lying best of 3 " + ", ".join(f"{v:+.3f}" for v in Ly.max(1)))
    Ef = np.array([fast3(st, a, b) for st, a, b, _ in NW]); Lf = np.array([fast3(st21, g["t_start"] + 30, g["t_start"] + 100) for g in lying])
    if P is None:
        print(f"     fast statistic: " + "; ".join(f"{NAMES[k]} AUC {auc(Ef[:, k], Lf[:, k]):.2f} (nobody home {np.median(Ef[:, k]):+.3f}, lying {np.median(Lf[:, k]):+.3f})" for k in range(3)))

# (d) strength against a walker on the same floor
print("\n(d) signal-to-noise of the slow statistic, 10 log10(excess over the lying median / (1 - value)), per link")
WK = np.array([slow3(st21, g["t_start"] + 10, g["t_start"] + 30) for g in walking])
med_ly = np.nanmedian(ref["slow"], 0)
def snr(v, k): ex = v - med_ly[k]; return 10 * np.log10(ex / max(1 - v, 1e-3)) if ex > 0 else -np.inf
F = np.vstack(first["slow"])
for k in range(3):
    w = np.array([snr(v, k) for v in WK[:, k] if np.isfinite(v)]); f = np.array([snr(v, k) for v in F[:, k] if np.isfinite(v)])
    pos = f[np.isfinite(f)]
    print(f"  {NAMES[k]:6s}: walker (20 s windows, {len(w)}) median {np.median(w):+.1f} dB; first-minute nobody-home windows with an excess {len(pos)}/{len(f)}, their median {np.median(pos) if len(pos) else float('nan'):+.1f} dB, highest {pos.max() if len(pos) else float('nan'):+.1f} dB")
