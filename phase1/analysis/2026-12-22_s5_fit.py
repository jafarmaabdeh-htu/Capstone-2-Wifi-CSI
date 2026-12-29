"""S5 stage 2 (exploratory, physics, no teaching): the excess path of the moving reflector from the shape of the
relative amplitude change across the band, with the hardware response estimated from the static states.

Model (relative change y = dA/A of one field, small moving path of excess delay dtau):
    y(f) = (g(f) / s(f)) [cos(2 pi f dtau + th(f)) cos psi - sin(2 pi f dtau + th(f)) sin psi] + const
with s the measured static shape, g the hardware amplitude response, th = sigma (th_meas - th_hw) the static channel's
non-linear phase without the hardware's (sigma = +1 or -1: the chip's phase convention, both scanned). The per-field
scaling adds a constant, so the constant vector is projected out of the model and of the lag-1 covariance. For each
dtau the share of the lag-1 covariance (denominator: its two largest eigenvalues) captured by the model plane.
g and th_hw: averages over the static states (nobody-home windows, one state per session and link), leaving out the
link being fitted. Variants: full; no hardware phase; no g; th = 0; hardware from all links (own link included).
Order first (far mark against the near ones, Hallway against rooms, legacy against HT, first against second half),
metres second. Also the half-decay lag of R(k)/R(1) per walking step (a path-speed reading).

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_s5_fit.py S5_DIR
"""
import sys
from collections import defaultdict
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import rawwin
G = rawwin.GOOD; K = rawwin.K108; LT = rawwin.LTF
FIELDS = {f: G[LT[G] == f][np.argsort(K[G[LT[G] == f]])] for f in (0, 1)}
FREQ = {f: K[FIELDS[f]] * 312.5e3 for f in (0, 1)}
C0 = 3e8; LAM = C0 / 2.437e9; TAUS = np.arange(-30e-9, 100.5e-9, 1e-9)
OWN = {"Room C": 1, "Room B": 2, "Room A": 3}; NAME = {1: "orange", 2: "white", 3: "yellow"}
S5 = Path(sys.argv[1])
rows = [r for p in sorted(S5.glob("s5_*.npy")) for r in np.load(p, allow_pickle=True)]
print(f"{len(rows)} link-windows: " + ", ".join(f"{k} {v}" for k, v in sorted(defaultdict(int, {(r['role']): 0 for r in rows}).items())))
cnt = defaultdict(int)
for r in rows: cnt[r["role"]] += 1
print("  by role: " + ", ".join(f"{k} {v}" for k, v in sorted(cnt.items())))


def wline(kk, ph, w):
    sw = w.sum(); kx = (w * kk).sum() / sw; px = (w * ph).sum() / sw
    sl = (w * (kk - kx) * (ph - px)).sum() / max((w * (kk - kx) ** 2).sum(), 1e-12)
    return ph - px - sl * (kk - kx)


# ---- static states: one per session and link (its nobody-home windows averaged)
states = defaultdict(lambda: {0: [], 1: []})
for r in rows:
    if r["role"] == "empty":
        for f in (0, 1): states[(r["st"], r["tx"])][f].append(r[f])
ST = {}
for key, v in states.items():
    ST[key] = {}
    for f in (0, 1):
        s = np.mean([x["s"] for x in v[f]], 0); s /= s.mean(); z = np.mean([np.exp(1j * x["th"]) for x in v[f]], 0)
        ST[key][f] = (s, wline(K[FIELDS[f]].astype(float), np.unwrap(np.angle(z)), np.ones(len(z))))
print(f"\nstatic states: {len(ST)} (session x link)")
for f in (0, 1):
    keys = sorted(ST); S = np.array([ST[k][f][0] for k in keys]); P = np.array([ST[k][f][1] for k in keys])
    cs = np.corrcoef(S); cp = np.corrcoef(P)
    same = [(i, j) for i in range(len(keys)) for j in range(i + 1, len(keys)) if keys[i][1] == keys[j][1]]
    diff = [(i, j) for i in range(len(keys)) for j in range(i + 1, len(keys)) if keys[i][1] != keys[j][1]]
    print(f"  {'legacy' if f == 0 else 'HT'}: shape correlation between sessions, same link median {np.median([cs[i, j] for i, j in same]):+.2f}, "
          f"different links {np.median([cs[i, j] for i, j in diff]):+.2f}; static phase correlation same link {np.median([cp[i, j] for i, j in same]):+.2f}, "
          f"different links {np.median([cp[i, j] for i, j in diff]):+.2f}")
    for tx in (1, 2, 3):
        sk = [i for i, k in enumerate(keys) if k[1] == tx]
        print(f"     {NAME[tx]}: shape SD across f {np.std(S[sk].mean(0)):.3f}, edge roll-off (outer 4 subcarriers each side against the middle) "
              f"{np.mean(np.r_[S[sk].mean(0)[:4], S[sk].mean(0)[-4:]]) / np.mean(S[sk].mean(0)[len(S[0]) // 2 - 6:len(S[0]) // 2 + 6]):.2f}; phase SD {np.std(P[sk].mean(0)):.2f} rad")
    gl = {tx: S[[i for i, k in enumerate(keys) if k[1] == tx]].mean(0) for tx in (1, 2, 3)}
    pl = {tx: P[[i for i, k in enumerate(keys) if k[1] == tx]].mean(0) for tx in (1, 2, 3)}
    print(f"     per-link means against each other: shape r " + ", ".join(f"{NAME[a]}-{NAME[b]} {np.corrcoef(gl[a], gl[b])[0, 1]:+.2f}" for a, b in ((1, 2), (1, 3), (2, 3)))
          + "; phase r " + ", ".join(f"{NAME[a]}-{NAME[b]} {np.corrcoef(pl[a], pl[b])[0, 1]:+.2f}" for a, b in ((1, 2), (1, 3), (2, 3))))


def hardware(f, exclude=None):
    ks = [k for k in ST if k[1] != exclude]
    g = np.mean([ST[k][f][0] for k in ks], 0); g /= g.mean()
    z = np.mean([np.exp(1j * ST[k][f][1]) for k in ks], 0)
    return g, wline(K[FIELDS[f]].astype(float), np.unwrap(np.angle(z)), np.ones(len(z)))


HW = {(f, ex): hardware(f, ex) for f in (0, 1) for ex in (None, 1, 2, 3)}


def scan(C, s, th_meas, f, tx, variant):
    n = len(s); P = np.eye(n) - np.ones((n, n)) / n; Cp = P @ C @ P
    ev = np.linalg.eigvalsh(Cp); den = ev[-1] + ev[-2]
    if variant == "all-links":
        g, thw = HW[(f, None)]
    else:
        g, thw = HW[(f, tx)]
    w = {"full": g / s, "all-links": g / s, "no-hw-phase": g / s, "no-g": 1 / s, "th0": g / s}[variant]
    th = {"no-hw-phase": th_meas, "th0": 0 * th_meas}.get(variant, th_meas - thw)
    out = {}
    for sg in (1, -1):
        ph = 2 * np.pi * FREQ[f][:, None] * TAUS[None, :] + sg * th[:, None]
        U1 = P @ (w[:, None] * np.cos(ph)); U2 = P @ (w[:, None] * np.sin(ph))
        q1 = U1 / np.linalg.norm(U1, axis=0); U2 = U2 - (q1 * U2).sum(0) * q1; q2 = U2 / np.maximum(np.linalg.norm(U2, axis=0), 1e-12)
        cap = (q1 * (Cp @ q1)).sum(0) + (q2 * (Cp @ q2)).sum(0)
        share = cap / den if den > 0 else np.full(len(TAUS), np.nan)
        j = int(np.nanargmax(share)) if np.isfinite(share).any() else 0
        out[sg] = (TAUS[j] * C0, float(share[j]))
    return out, float(den), float(ev[-1] / max(den, 1e-12))


VARIANTS = ("full", "no-hw-phase", "no-g", "th0", "all-links")
res = []
for r in rows:
    if r["role"] == "empty": continue
    e = dict(st=r["st"], id=r["id"], role=r["role"], place=r["place"], mark=r["mark"], dist=r["mark_dist"], tx=r["tx"])
    for f in (0, 1):
        for v in VARIANTS:
            e[(f, v)] = scan(r[f]["C"], r[f]["s"], r[f]["th"], f, r["tx"], v)
        for h in ("Ca", "Cb"):
            e[(f, h)] = scan(r[f][h], r[f]["s"], r[f]["th"], f, r["tx"], "full")
        Rk = r[f]["R"]; rr = Rk[1:] / max(Rk[1], 1e-12); j = np.where(rr < 0.5)[0]
        if len(j) and j[0] > 0:
            k0 = j[0]; lag = k0 + (rr[k0 - 1] - 0.5) / (rr[k0 - 1] - rr[k0]) if rr[k0 - 1] != rr[k0] else k0 + 1.0
        else:
            lag = np.nan
        e[(f, "half")] = lag      # the lag (in packets) where R(k)/R(1) falls to 0.5
        e[(f, "R10")] = float(Rk[10])
    res.append(e)

# ---- sign check: which sign of the static phase gives positive delays (walking windows, full variant, HT)
print("\nsign check (walking windows and person tests, full variant): median excess path and share for each sign of the static phase, per field")
for f in (0, 1):
    for sg in (1, -1):
        ex = np.array([e[(f, "full")][0][sg][0] for e in res if e["role"] in ("walking", "test")]); sh = np.array([e[(f, "full")][0][sg][1] for e in res if e["role"] in ("walking", "test")])
        by = {st: np.median([e[(f, "full")][0][sg][0] for e in res if e["role"] in ("walking", "test") and e["st"] == st]) for st in sorted({e["st"] for e in res})}
        print(f"  {'legacy' if f == 0 else 'HT':6s} sign {sg:+d}: excess path median {np.median(ex):+.1f} m (positive in {100 * np.mean(ex > 0):.0f} %), share median {np.median(sh):.2f}; per session " + ", ".join(f"{k[5:16]} {v:+.1f}" for k, v in by.items()))


def best(e, f, v="full"):
    o = e[(f, v)][0]; sg = max(o, key=lambda s: o[s][1]); return o[sg][0], o[sg][1], sg


SIGN = None
pos = {sg: np.mean([e[(1, "full")][0][sg][0] > 0 for e in res if e["role"] in ("walking", "test")]) for sg in (1, -1)}
SIGN = max(pos, key=pos.get)
print(f"  -> the sign used below: {SIGN:+d} (the one giving more positive delays on HT)")
def xp(e, f, v="full"): return e[(f, v)][0][SIGN]

# ---- order checks
print("\n(c) small circles, own board: excess path (m) per mark distance, HT and legacy; full variant")
for v in VARIANTS:
    lines = []; far_ok = 0; nroom = 0
    for room in ("Room A", "Room B", "Room C"):
        cc = sorted([e for e in res if e["role"] == "walking" and e["mark"] and e["place"] == room and e["tx"] == OWN[room] and e["st"].startswith("2026-12-21")], key=lambda e: e["dist"])
        if len(cc) < 3: continue
        nroom += 1; vh = [xp(e, 1, v)[0] for e in cc]; vl = [xp(e, 0, v)[0] for e in cc]
        far_ok += (vh[-1] > max(vh[:-1])) + (vl[-1] > max(vl[:-1]))
        lines.append(f"{room[-1]}: HT " + "/".join(f"{x:+.1f}" for x in vh) + " legacy " + "/".join(f"{x:+.1f}" for x in vl))
    print(f"  {v:11s}: " + "; ".join(lines) + f" | far mark the largest in {far_ok} of {2 * nroom} (room x field; chance 1/3 each)")

print("\nHallway against room walks (all links; walking steps of 21 Dec and the person tests of 22:23), median excess path in m, HT / legacy:")
for v in ("full", "no-hw-phase", "th0"):
    hw = [e for e in res if e["role"] in ("walking", "test") and e["place"] == "Hallway"]; rm = [e for e in res if e["role"] in ("walking", "test") and e["place"] in OWN and not e["mark"]]
    def med(L, f): return np.median([xp(e, f, v)[0] for e in L])
    def auc(p, q): return float(np.mean([(a > b) + 0.5 * (a == b) for a in p for b in q]))
    print(f"  {v:11s}: Hallway ({len(hw)}) {med(hw, 1):+.1f} / {med(hw, 0):+.1f}; rooms ({len(rm)}) {med(rm, 1):+.1f} / {med(rm, 0):+.1f}; "
          f"AUC rooms above Hallway HT {auc([xp(e, 1, v)[0] for e in rm], [xp(e, 1, v)[0] for e in hw]):.2f}, legacy {auc([xp(e, 0, v)[0] for e in rm], [xp(e, 0, v)[0] for e in hw]):.2f}")
    rmo = [e for e in rm if e["tx"] == OWN.get(e["place"])]
    print(f"               rooms, own board only ({len(rmo)}): HT {med(rmo, 1):+.1f}, legacy {med(rmo, 0):+.1f}")

print("\nagreement checks (walking windows and person tests, full variant):")
W = [e for e in res if e["role"] in ("walking", "test")]
lh = np.array([[xp(e, 0)[0], xp(e, 1)[0]] for e in W]); hh = np.array([[e[(1, "Ca")][0][SIGN][0], e[(1, "Cb")][0][SIGN][0]] for e in W])
print(f"  legacy against HT: r {np.corrcoef(lh.T)[0, 1]:+.2f}, within 2 m {100 * np.mean(np.abs(lh[:, 0] - lh[:, 1]) < 2):.0f} %, median |difference| {np.median(np.abs(lh[:, 0] - lh[:, 1])):.1f} m")
print(f"  first against second half (HT): r {np.corrcoef(hh.T)[0, 1]:+.2f}, within 2 m {100 * np.mean(np.abs(hh[:, 0] - hh[:, 1]) < 2):.0f} %, median |difference| {np.median(np.abs(hh[:, 0] - hh[:, 1])):.1f} m")
for role in ("walking", "test", "standing"):
    L = [e for e in res if e["role"] == role]
    if not L: continue
    print(f"  {role:8s} ({len(L)}): share captured median HT {np.median([xp(e, 1)[1] for e in L]):.2f}, legacy {np.median([xp(e, 0)[1] for e in L]):.2f}; "
          f"largest eigenvalue's share of the top two {np.median([e[(1, 'full')][2] for e in L]):.2f}; excess path median HT {np.median([xp(e, 1)[0] for e in L]):+.1f} m")

print("\ncontrol: the same fit on the nobody-home windows (no person) and the sharpness of the peak (HT, full variant)")
for role in ("empty", "standing", "walking", "test"):
    ex, sh, wd = [], [], []
    for r in rows:
        if r["role"] != role: continue
        n = len(r[1]["s"]); P = np.eye(n) - np.ones((n, n)) / n; Cp = P @ r[1]["C"] @ P; ev = np.linalg.eigvalsh(Cp); den = ev[-1] + ev[-2]
        g, thw = HW[(1, r["tx"])]; w = g / r[1]["s"]; ph = 2 * np.pi * FREQ[1][:, None] * TAUS[None, :] + SIGN * (r[1]["th"] - thw)[:, None]
        U1 = P @ (w[:, None] * np.cos(ph)); U2 = P @ (w[:, None] * np.sin(ph)); q1 = U1 / np.linalg.norm(U1, axis=0)
        U2 = U2 - (q1 * U2).sum(0) * q1; q2 = U2 / np.maximum(np.linalg.norm(U2, axis=0), 1e-12); c = ((q1 * (Cp @ q1)).sum(0) + (q2 * (Cp @ q2)).sum(0)) / den
        j = int(np.nanargmax(c)); ex.append(TAUS[j] * C0); sh.append(c[j]); wd.append(np.sum(c > 0.95 * c[j]) * 1e-9 * C0)
    print(f"  {role:8s} ({len(ex)}): excess path median {np.median(ex):+.1f} m (quartiles {np.percentile(ex, 25):+.1f} to {np.percentile(ex, 75):+.1f}), "
          f"share median {np.median(sh):.2f}, range of excess path within 5 % of the best share: median {np.median(wd):.0f} m")

print("\nhalf-decay lag of R(k)/R(1) (HT), walking steps, own board for rooms and all links for the Hallway; path speed from it")
for e in sorted([e for e in res if e["role"] == "walking"], key=lambda e: (e["st"], e["place"] or "", e["mark"] or "")):
    if e["place"] in OWN and e["tx"] != OWN[e["place"]]: continue
    lag = e[(1, "half")]
    if not np.isfinite(lag): continue
    tau = lag * 0.01
    print(f"  {e['st'][5:16]} #{e['id']:2d} {e['place']:8s} {e['mark'] or '':3s} {NAME[e['tx']]:6s}: R(10) {e[(1, 'R10')]:.2f}, R/R(1) half at {1000 * tau:4.0f} ms -> "
          f"single path {LAM / (6 * tau):.2f} m/s, rich scattering {1.895 * LAM / (2 * np.pi * tau):.2f} m/s")
