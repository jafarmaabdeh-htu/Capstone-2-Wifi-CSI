"""The sitting result's last checks (exploratory, per-field scaling), rules fixed before looking:
(a) settling: every step and nobody-home chunk loses its first 20 s and last 5 s of the analysis window (steps: 10 s
    after the start to the stop -> 30 s after the start to 5 s before the stop, 85 s; nobody-home chunks [10, 120] and
    [120, 230] s -> [30, 115] and [140, 225] s); one window each; plain slow statistic and the smooth projection (cosine
    orders 1-3 per training field), best of 3 links and own board; AUC, exact permutation p, steps above the highest
    nobody-home value. For each sitting step, the three strongest 10 s stretches (slow-band power of the own board's
    smooth components) and where they sit in the step;
(b) packet loss per window (share of 0.5 s ticks with 5 %+ loss on any link) next to the statistic;
(c) the cold-start rule on the smooth projection: z against the window's own 500 block shuffles, all J1 windows;
(d) the margin between the highest nobody-home value and the median sitting value, for both measures."""
import importlib.util, itertools, json, os, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import ampcache
spec = importlib.util.spec_from_file_location("mm", ROOT / "phase1/analysis/2026-12-22_m_noise_anatomy.py"); mm = importlib.util.module_from_spec(spec); spec.loader.exec_module(mm)
nt = mm.nt; assert os.environ.get("CSI_PERFIELD") == "1"
STAMP = "2026-12-21_223210"; OWN = {"Room C": 0, "Room B": 1, "Room A": 2}; B3 = mm.cosine_basis(3); rng = np.random.default_rng(7)
T = Path(sys.argv[1]); cache = Path(sys.argv[2]); J = json.loads(Path(sys.argv[3]).read_text())
LATE = float(sys.argv[sys.argv.index("--late") + 1]) if "--late" in sys.argv else None   # e.g. --late 100: windows end 100 s after the start
def step_end(g): return g["t_start"] + LATE if LATE else g["t_stop"] - 5
CHUNKS = ((30, 100), (140, 210)) if LATE else ((30, 115), (140, 225))
d = nt.load(T / f"rawtrace_{STAMP}.npz"); c = ampcache.load(cache, STAMP)
_, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{STAMP}_session.json")
def stat(cc, a, b, P=None):
    out = []
    for k in range(3):
        t, _, _, amp = ampcache.window(cc, k + 1, a, b); X = mm.blocks(t, amp, a, b)
        out.append(mm.lag1_mean(mm.highpass(X if P is None else X @ P)))
    return np.array(out)
def auc(p, q): return float(np.mean([(x > y) + 0.5 * (x == y) for x in p for y in q]))
def perm_p(pos, neg):
    allv = np.concatenate([pos, neg]); n, m = len(allv), len(neg); obs = auc(pos, neg); ge = cnt = 0
    for comb in itertools.combinations(range(n), m):
        mask = np.zeros(n, bool); mask[list(comb)] = True; cnt += 1; ge += auc(allv[~mask], allv[mask]) >= obs - 1e-12
    return ge / cnt
def loss_share(a, b):
    sel = (d["t"] >= a) & (d["t"] < b); return float(np.mean((d["loss"][sel] >= 0.05).any(1))) if sel.any() else np.nan
nob = [g for g in segs if g["kind"] in ("baseline", "test")]
NW = [(g, g["t_start"] + x, g["t_start"] + y) for g in nob for x, y in CHUNKS]
steps = {a: [g for g in segs if g["kind"] == "teach" and g["id"] not in rep and g["act"] == a and g["place"] in OWN and g["t_stop"] - g["t_start"] >= 119] for a in ("sitting", "lying", "standing")}
res = {}
for name, P in (("plain", None), ("smooth projection", B3)):
    E = np.array([stat(c, a, b, P) for _, a, b in NW]); Eb = E.max(1)
    print(f"\n(a) {name}, 85 s windows (30 s after the start to 5 s before the stop); nobody home: best of 3 links {', '.join(f'{v:+.3f}' for v in Eb)} (highest {Eb.max():+.3f})")
    for act, gs in steps.items():
        V = np.array([stat(c, g["t_start"] + 30, step_end(g), P) for g in gs]); vb = V.max(1); vo = np.array([V[i, OWN[g["place"]]] for i, g in enumerate(gs)])
        eo = [E[:, OWN[g["place"]]].max() for g in gs]
        line = f"  {act:8s}: best of 3 AUC {auc(vb, Eb):.2f} (exact p {perm_p(vb, Eb):.3f}), above the highest nobody-home value {sum(v > Eb.max() for v in vb)}/{len(vb)}; own board above that link's highest {sum(v > e for v, e in zip(vo, eo))}/{len(vo)}"
        print(line)
        res[(name, act)] = (vb, Eb)
        if act in ("sitting", "lying"):
            print("     per step (best of 3, own board, loss share): " + "; ".join(f"#{g['id']} {g['place'][-1]} {vb[i]:+.3f}/{vo[i]:+.3f} loss {100 * loss_share(g['t_start'] + 30, step_end(g)):.0f}%" for i, g in enumerate(gs)))
    print("     nobody-home windows' loss share (Wi-Fi on #1, #2; off #33): " + "; ".join(f"#{g['id']} {Eb[i]:+.3f} loss {100 * loss_share(a, b):.0f}%" for i, (g, a, b) in enumerate(NW)))
# where in the step the sitting excess sits
print("\n(a2) sitting steps: the three strongest 10 s stretches (slow-band power of the own board's smooth components, 0.08-2 Hz), seconds after the step's start")
for g in steps["sitting"]:
    k = OWN[g["place"]]; t, _, _, amp = ampcache.window(c, k + 1, g["t_start"], g["t_stop"]); X = mm.blocks(t, amp, g["t_start"], g["t_stop"]) @ B3
    X = X - X.mean(0); f = np.fft.rfftfreq(len(X), 0.25); F = np.fft.rfft(X, axis=0); F[(f < 0.08) | (f > 2.0)] = 0; Y = np.fft.irfft(F, n=len(X), axis=0)
    pw = (Y ** 2).sum(1); per = [pw[i * 40:(i + 1) * 40].mean() for i in range(len(pw) // 40)]; top = np.argsort(per)[::-1][:3]
    print(f"  #{g['id']} {g['place']}: strongest stretches start at {', '.join(f'{10 * i} s' for i in top)}; their power over the step's median stretch " + ", ".join(f"x{per[i] / np.median(per):.1f}" for i in top))
print("\n(a3) Room B marks per field (orange's response; slow 50 s per link)")
for g in sorted([g for g in segs if g["kind"] == "teach" and g.get("mark") and g["place"] == "Room B" and g["act"] == "standing"], key=lambda g: g["mark"]):
    print(f"  {g['mark']} #{g['id']}: slow " + "/".join(f"{v:+.2f}" for v in nt.slow_lag1(d, g["t_start"] + 10, g["t_start"] + 60)))
# (c) cold start on the projection
print("\n(c) cold-start rule on the smooth projection: z against the window's own 500 block shuffles, max over links")
caches = {}
Z = {}
for w in J["windows"]:
    st = w["stamp"]; caches.setdefault(st, ampcache.load(cache, st)); cc = caches[st]; zs = []
    for k in range(3):
        t, _, _, amp = ampcache.window(cc, k + 1, w["a"], w["b"])
        if len(t) < 400: continue
        Y = mm.blocks(t, amp, w["a"], w["b"]) @ B3; real = mm.lag1_mean(mm.highpass(Y))
        sh = np.array([mm.lag1_mean(mm.highpass(Y[rng.permutation(len(Y))])) for _ in range(500)])
        m = np.median(sh); s = 1.4826 * np.median(np.abs(sh - m)); zs.append((real - m) / max(s, 1e-9))
    Z.setdefault(w["label"], []).append(max(zs) if zs else np.nan)
for lab in ("walking", "standing", "sitting", "lying", "empty"):
    v = np.array(Z[lab]); print(f"  {lab:8s} n={len(v):2d}: z > 5 {np.sum(v > 5)}, median {np.nanmedian(v):+.1f}, max {np.nanmax(v):+.1f}")
# (d) margins
print("\n(d) margin, median sitting value minus the highest nobody-home value (85 s, best of 3 links), in units of the nobody-home spread")
for name in ("plain", "smooth projection"):
    vb, Eb = res[(name, "sitting")]; spr = np.std(Eb)
    print(f"  {name:18s}: median sitting {np.median(vb):+.3f}, highest nobody home {Eb.max():+.3f}, margin {np.median(vb) - Eb.max():+.3f} = {(np.median(vb) - Eb.max()) / spr:+.1f} nobody-home SDs")
