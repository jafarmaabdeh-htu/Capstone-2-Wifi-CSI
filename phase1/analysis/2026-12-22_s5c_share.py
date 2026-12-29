"""S5c stage 2 (exploratory): the one-path plane share as a presence test of STRUCTURE (a fixed 0-1 scale, no baseline).

Per window, link and field, from the lag-1 covariance across subcarriers C (constant vector projected out):
  plane : the largest share of the top two eigenvalues' sum captured by a one-path plane (S5 model, hardware amplitude
          and phase from the static states leaving the link out, static-phase sign +1, delay scanned -30..100 ns);
  smooth: no delay scan: the top two eigenvectors' energy (weighted by their eigenvalues) inside cosine orders 1-3;
  top1  : size-free, the largest eigenvalue over the sum of the absolute eigenvalues.
Two time scales: (a) packet rate (3 s high-pass, lag one packet) and (b) slow (4 Hz blocks, 0.08 Hz high-pass, lag one
block). The two fields' values are averaged; best of 3 links. Controls: the same on time-shuffled copies; against packet
loss and against the share of packets in yellow's upper gain state. A fixed cut chosen on 20 December (walking against
nobody home) and scored on 21 December.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_s5c_share.py S5C_DIR S5_DIR
"""
import sys
from collections import defaultdict
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import rawwin
G = rawwin.GOOD; K = rawwin.K108; LT = rawwin.LTF
FIELDS = {f: G[LT[G] == f][np.argsort(K[G[LT[G] == f]])] for f in (0, 1)}
FREQ = {f: K[FIELDS[f]] * 312.5e3 for f in (0, 1)}; TAUS = np.arange(-30e-9, 100.5e-9, 1e-9)
NAME = {1: "orange", 2: "white", 3: "yellow"}
S5C, S5 = Path(sys.argv[1]), Path(sys.argv[2])
rows = [r for p in sorted(S5C.glob("s5c_*.npy")) for r in np.load(p, allow_pickle=True)]


def wline(kk, ph, w):
    sw = w.sum(); kx = (w * kk).sum() / sw; px = (w * ph).sum() / sw
    sl = (w * (kk - kx) * (ph - px)).sum() / max((w * (kk - kx) ** 2).sum(), 1e-12)
    return ph - px - sl * (kk - kx)


# hardware response from S5's static states (one per session and link), leaving the fitted link out
st5 = defaultdict(lambda: {0: [], 1: []})
for r in (r for p in sorted(S5.glob("s5_*.npy")) for r in np.load(p, allow_pickle=True)):
    if r["role"] == "empty":
        for f in (0, 1): st5[(r["st"], r["tx"])][f].append(r[f])
STATES = {}
for key, v in st5.items():
    STATES[key] = {}
    for f in (0, 1):
        s = np.mean([x["s"] for x in v[f]], 0); s /= s.mean(); z = np.mean([np.exp(1j * x["th"]) for x in v[f]], 0)
        STATES[key][f] = (s, wline(K[FIELDS[f]].astype(float), np.unwrap(np.angle(z)), np.ones(len(z))))
HW = {}
for f in (0, 1):
    for ex in (1, 2, 3):
        ks = [k for k in STATES if k[1] != ex]; g = np.mean([STATES[k][f][0] for k in ks], 0); g /= g.mean()
        z = np.mean([np.exp(1j * STATES[k][f][1]) for k in ks], 0); HW[(f, ex)] = (g, wline(K[FIELDS[f]].astype(float), np.unwrap(np.angle(z)), np.ones(len(z))))
SMOOTH = {}
for f in (0, 1):
    kk = K[FIELDS[f]].astype(float); x = (kk - kk.min()) / (kk.max() - kk.min()); n = len(kk)
    Bm = np.column_stack([np.ones(n)] + [np.cos(np.pi * o * x) for o in (1, 2, 3)]); Q, _ = np.linalg.qr(Bm); SMOOTH[f] = Q[:, 1:]   # orders 1-3, orthogonal to the constant


def measures(C, s, th, f, tx):
    n = len(s); P = np.eye(n) - np.ones((n, n)) / n; Cp = P @ C @ P; ev, V = np.linalg.eigh(Cp)
    l1, l2 = ev[-1], ev[-2]; den = l1 + l2
    top1 = float(l1 / max(np.abs(ev).sum(), 1e-30))
    Ps = SMOOTH[f]; e1 = np.sum((Ps.T @ V[:, -1]) ** 2); e2 = np.sum((Ps.T @ V[:, -2]) ** 2)
    smooth = float((l1 * e1 + max(l2, 0) * e2) / max(l1 + max(l2, 0), 1e-30)) if l1 > 0 else 0.0
    g, thw = HW[(f, tx)]; w = g / s; ph = 2 * np.pi * FREQ[f][:, None] * TAUS[None, :] + (th - thw)[:, None]
    U1 = P @ (w[:, None] * np.cos(ph)); U2 = P @ (w[:, None] * np.sin(ph)); q1 = U1 / np.linalg.norm(U1, axis=0)
    U2 = U2 - (q1 * U2).sum(0) * q1; q2 = U2 / np.maximum(np.linalg.norm(U2, axis=0), 1e-12)
    cap = (q1 * (Cp @ q1)).sum(0) + (q2 * (Cp @ q2)).sum(0)
    plane = float(np.max(cap) / den) if den > 0 else 0.0
    return plane, smooth, top1


M = ("plane", "smooth", "top1")
for r in rows:
    for sc in ("a", "b"):
        for sh in ("", "s"):
            v = np.array([measures(r[f]["C" + sc + sh], r[f]["s"], r[f]["th"], f, r["tx"]) for f in (0, 1)]).mean(0)
            for i, m in enumerate(M): r[(m, sc, sh)] = float(v[i])
# window level: best of 3 links
win = defaultdict(dict)
for r in rows:
    key = (r["stamp"], r["set"], r["label"], round(r["a"], 1)); win[key][r["tx"]] = r
WL = []
for key, d in win.items():
    if len(d) < 3: continue
    e = dict(stamp=key[0], set=key[1], label=key[2], links=d)
    for m in M:
        for sc in ("a", "b"):
            for sh in ("", "s"):
                e[(m, sc, sh)] = max(d[t][(m, sc, sh)] for t in d)
    WL.append(e)


def auc(p, q): return float(np.mean([(x > y) + 0.5 * (x == y) for x in p for y in q])) if len(p) and len(q) else np.nan
def q5(v): v = np.asarray(v); return "min {:.2f} | {:.2f} {:.2f} {:.2f} | max {:.2f}".format(v.min(), *np.percentile(v, [25, 50, 75]), v.max())


for st in ("j1", "70s"):
    L = [e for e in WL if e["set"] == st]
    print(f"\n==== windows: {'the cold-start study (50 s, four sessions)' if st == 'j1' else '2026-12-21, 30-100 s after the start'}; best of 3 links; " + ", ".join(f"{lab} {sum(e['label'] == lab for e in L)}" for lab in ("walking", "standing", "sitting", "lying", "empty")))
    for sc in ("a", "b"):
        print(f"  -- time scale ({sc}) {'packet rate, lag one packet' if sc == 'a' else 'slow, 4 Hz blocks, lag one block'}")
        for m in M:
            emp = [e[(m, sc, '')] for e in L if e["label"] == "empty"]; ly = [e[(m, sc, '')] for e in L if e["label"] == "lying"]
            print(f"     {m}:")
            for lab in ("walking", "standing", "sitting", "lying", "empty"):
                v = [e[(m, sc, '')] for e in L if e["label"] == lab]; vs = [e[(m, sc, 's')] for e in L if e["label"] == lab]
                if not v: continue
                extra = "" if lab == "empty" else f"; AUC against nobody home {auc(v, emp):.2f}" + ("" if lab == "lying" else f", against lying {auc(v, ly):.2f}")
                print(f"        {lab:8s} ({len(v):2d}): {q5(v)}{extra}; shuffled copies median {np.median(vs):.2f} (max {np.max(vs):.2f})")
            per = {tx: [e["links"][tx][(m, sc, '')] for e in L if e["label"] == "empty"] for tx in (1, 2, 3)}
            print(f"        nobody home per link median " + "/".join(f"{np.median(per[tx]):.2f}" for tx in (1, 2, 3)) + "; walking per link median " + "/".join(f"{np.median([e['links'][tx][(m, sc, '')] for e in L if e['label'] == 'walking']) if any(e['label'] == 'walking' for e in L) else float('nan'):.2f}" for tx in (1, 2, 3)))

# controls: against loss and yellow's gain-state mix (nobody-home link-windows)
print("\ncontrols on nobody-home link-windows (both sets): Spearman correlation of each measure with packet loss, and on yellow with the share of packets in the upper gain state")
def spear(x, y):
    rx = np.argsort(np.argsort(x)); ry = np.argsort(np.argsort(y)); return float(np.corrcoef(rx, ry)[0, 1])
E = [r for r in rows if r["label"] == "empty"]
for m in M:
    for sc in ("a", "b"):
        out = []
        for tx in (1, 2, 3):
            rr = [r for r in E if r["tx"] == tx]; out.append(f"{NAME[tx]} loss {spear([r[(m, sc, '')] for r in rr], [r['loss'] for r in rr]):+.2f}")
        yy = [r for r in E if r["tx"] == 3]
        print(f"  {m:6s} ({sc}): " + ", ".join(out) + f"; yellow upper-state share {spear([r[(m, sc, '')] for r in yy], [r['upper'] for r in yy]):+.2f} (upper share range {min(r['upper'] for r in yy):.2f}-{max(r['upper'] for r in yy):.2f})")

# fixed cut chosen on 20 December (walking against nobody home), scored on 21 December
print("\nfixed cut chosen on 2026-12-20 (cold-start windows: walking against nobody home, midpoint of the best-separating gap), scored on 2026-12-21:")
for sc in ("a", "b"):
    for m in M:
        dev = [e for e in WL if e["set"] == "j1" and e["stamp"].startswith("2026-12-20")]
        w20 = np.array([e[(m, sc, '')] for e in dev if e["label"] == "walking"]); e20 = np.array([e[(m, sc, '')] for e in dev if e["label"] == "empty"])
        cands = np.unique(np.concatenate([w20, e20])); best = None
        for c in cands:
            acc = (np.mean(w20 > c) + np.mean(e20 <= c)) / 2
            if best is None or acc > best[0] + 1e-12: best = (acc, c)
        lo = best[1]; hi = min([v for v in np.concatenate([w20, e20]) if v > lo], default=lo); cut = (lo + hi) / 2
        tst = [e for e in WL if e["set"] == "j1" and e["stamp"].startswith("2026-12-21")]
        line = "; ".join(f"{lab} {sum(e[(m, sc, '')] > cut for e in tst if e['label'] == lab)}/{sum(e['label'] == lab for e in tst)}" for lab in ("walking", "standing", "sitting", "lying", "empty"))
        allE = [e for e in WL if e["set"] == "j1" and e["label"] == "empty"]
        print(f"  ({sc}) {m:6s}: cut {cut:.2f} (20 Dec: walking {np.sum(w20 > cut)}/{len(w20)} above, nobody home {np.sum(e20 > cut)}/{len(e20)} above) -> 21 Dec above the cut: {line}; all 39 nobody-home windows above {sum(e[(m, sc, '')] > cut for e in allE)}/{len(allE)}")
