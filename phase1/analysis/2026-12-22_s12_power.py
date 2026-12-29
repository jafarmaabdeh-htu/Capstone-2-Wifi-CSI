"""S12 (exploratory): will the next session's registered tests pass if tonight's effects are real? Power by resampling.

1. Block A as registered: 3 sitting against 4 nobody-home recordings, four 2-minute chunks each; pass = the observed
   labelling has the highest chunk AUC of all 35 (p = 1/35) and that AUC is at least 0.80. Simulated recordings: a
   recording-level value drawn from tonight's per-recording values (sitting: the six natural-sitting steps; nobody home:
   the 5-minute nobody-home recordings of four sessions, each its mean; or, since next time the person is out of the
   building, the six lying steps as the nobody-home level), plus chunk noise with tonight's within-recording SD
   (nobody-home recordings' 70 s windows; also twice that). Measures: the smooth projection (primary) and the plain slow
   statistic, best of 3 links, 70 s windows (the 2-minute chunks will be somewhat less noisy: this is conservative).
2. The same with 4 sitting against 4 nobody-home recordings (70 labellings; pass = rank 1-3, p <= 3/70, and AUC >= 0.80).
3. Block C: each pass mark's probability from tonight's per-recording rates (Laplace (k+1)/(n+2)), for V1 and J1b-z,
   and all together (independence).
4. Block H: H2 against H1 on yellow's plain slow statistic, n 70 s windows each, pass = AUC >= 0.80 and exact p < 0.05;
   H2's recording level drawn from the old nobody-home recordings (person upstairs), H1's from the lying steps; within-
   recording noise as above; n = 5, 7, 9, 12.

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_s12_power.py PF_TRACE_DIR AMPCACHE_DIR PF_J1_JSON
"""
import importlib.util, itertools, json, os, sys
from math import comb
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import ampcache
spec = importlib.util.spec_from_file_location("mm", ROOT / "phase1/analysis/2026-12-22_m_noise_anatomy.py"); mm = importlib.util.module_from_spec(spec); spec.loader.exec_module(mm)
nt = mm.nt; assert os.environ.get("CSI_PERFIELD") == "1"
T, CACHE = Path(sys.argv[1]), Path(sys.argv[2]); B3 = mm.cosine_basis(3); rng = np.random.default_rng(2026)
OWN = {"Room C": 0, "Room B": 1, "Room A": 2}
C = {st: ampcache.load(CACHE, st) for st in ("2026-12-20_013941", "2026-12-20_020702", "2026-12-20_222340", "2026-12-21_223210")}


def stat3(st, a, b):
    out = np.zeros((3, 2))
    for k in range(3):
        t, _, _, amp = ampcache.window(C[st], k + 1, a, b); X = mm.blocks(t, amp, a, b)
        out[k] = [mm.lag1_mean(mm.highpass(X)), mm.lag1_mean(mm.highpass(X @ B3))]
    return out          # (link, [plain, projection])


st21 = "2026-12-21_223210"; d = nt.load(T / f"rawtrace_{st21}.npz"); _, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{st21}_session.json")
steps = {act: [g for g in segs if g["kind"] == "teach" and g["id"] not in rep and g["act"] == act and g["place"] in OWN and g["t_stop"] - g["t_start"] >= 119] for act in ("sitting", "lying")}
V = {act: np.array([stat3(st21, g["t_start"] + 30, g["t_start"] + 100) for g in gs]) for act, gs in steps.items()}
NOB = []      # per 5-minute nobody-home recording: its 70 s windows (30-100, 100-170, 170-240 s)
for st in C:
    side = json.loads((ROOT / f"phase1/data/{st}_session.json").read_text())
    for g in side["segments"]:
        if g.get("deleted") or g.get("t_start") is None: continue
        if (g["kind"] == "baseline" or (g["kind"] == "test" and g.get("truth") == "Empty")) and g["t_stop"] - g["t_start"] >= 200:
            NOB.append((st, g["id"], np.array([stat3(st, g["t_start"] + x, g["t_start"] + x + 70) for x in (30, 100, 170)])))
print(f"inputs: {len(steps['sitting'])} sitting and {len(steps['lying'])} lying steps (30-100 s), {len(NOB)} five-minute nobody-home recordings x 3 windows of 70 s")


def labellings(n, k):
    L = np.zeros((comb(n, k), n), bool)
    for i, c in enumerate(itertools.combinations(range(n), k)): L[i, list(c)] = True
    return L


def sim_A(sit_levels, nob_levels, sd_w, n_sit, n_nob=4, n_chunk=4, draws=10000):
    L = labellings(n_sit + n_nob, n_sit); true = np.zeros(n_sit + n_nob, bool); true[:n_sit] = True
    ti = int(np.where((L == true).all(1))[0][0]); npos, nneg = n_sit * n_chunk, n_nob * n_chunk; passes = 0; aucs = []
    for _ in range(draws):
        lev = np.concatenate([rng.choice(sit_levels, n_sit), rng.choice(nob_levels, n_nob)])
        x = lev[:, None] + sd_w * rng.standard_normal((n_sit + n_nob, n_chunk))
        r = np.argsort(np.argsort(x.ravel())).reshape(x.shape) + 1.0; rs = r.sum(1)
        R = L.astype(float) @ rs; auc = (R - npos * (npos + 1) / 2) / (npos * nneg)
        p = np.mean(auc >= auc[ti] - 1e-12); aucs.append(auc[ti]); passes += (p < 0.05) and (auc[ti] >= 0.80)
    return passes / draws, float(np.median(aucs))


print("\n1-2. Block A, probability that the registered test passes (10,000 draws each)")
for j, name in ((1, "projection (primary)"), (0, "plain slow")):
    sit = V["sitting"][:, :, j].max(1); ly = V["lying"][:, :, j].max(1)
    nobw = np.array([w[:, :, j].max(1) for _, _, w in NOB]); nob_lv = nobw.mean(1); sd_w = float(np.sqrt(np.mean(nobw.var(1, ddof=1))))
    print(f"  {name}: sitting levels {', '.join(f'{v:+.3f}' for v in sit)}; nobody-home recording means {', '.join(f'{v:+.3f}' for v in nob_lv)}; lying {', '.join(f'{v:+.3f}' for v in ly)}; within-recording SD {sd_w:.3f}")
    for ref_name, ref in (("nobody home as tonight", nob_lv), ("nobody home at the lying level", ly)):
        for mult in (1, 2):
            p3, a3 = sim_A(sit, ref, mult * sd_w, 3); p4, a4 = sim_A(sit, ref, mult * sd_w, 4)
            print(f"     {ref_name:32s} chunk noise x{mult}: 3 vs 4 passes {100 * p3:.0f} % (median AUC {a3:.2f}); 4 vs 4 passes {100 * p4:.0f} % (median AUC {a4:.2f})")

print("\n3. Block C, probability of each pass mark from tonight's rates (Laplace), with the registered magnitude split (walking if fast > 0.05), and all together")
def binom_ge(p, n, k): return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))
J1 = json.loads(Path(sys.argv[3]).read_text()); v1 = J1["v1"]; OWN_ROOM = {0: "Room C", 1: "Room B", 2: "Room A"}
JW = [w for w in J1["windows"] if not w["label"].startswith("replaced")]
def present(w, rule):
    if rule == "V1": ft, stt = v1[w["stamp"]]; return w["v1_f"] > ft or w["v1_s"] > stt
    return max(max((x["f"] - x["fm"]) / max(x["fs"], 1e-9), (x["s"] - x["sm"]) / max(x["ss"], 1e-9)) for x in w["links"]) > 5
fastb = lambda w: max(x["f"] for x in w["links"])
for name in ("V1", "J1b-z"):
    wk = [w for w in JW if w["label"] == "walking"]; st = [w for w in JW if w["label"] == "standing"]; em = [w for w in JW if w["label"] == "empty"]
    kw = sum(present(w, name) and fastb(w) > 0.05 for w in wk); cW = sum(present(w, name) and fastb(w) > 0.05 for w in st); cS = sum(present(w, name) and fastb(w) <= 0.05 for w in st)
    ke = sum(not present(w, name) for w in em); rw = [w for w in wk if w["room"] in ("Room A", "Room B", "Room C")]
    kr = sum(OWN_ROOM[int(np.argmax([x["f"] for x in w["links"]]))] == w["room"] for w in rw)
    pw = (kw + 1) / (len(wk) + 2); pe = (ke + 1) / (len(em) + 2); pr = (kr + 1) / (len(rw) + 2); q = np.array([cW + 1, cS + 1, len(st) - cW - cS + 1]) / (len(st) + 3)
    ps = sum(comb(6, a) * comb(6 - a, b) * q[0] ** a * q[1] ** b * q[2] ** (6 - a - b) for a in range(7) for b in range(7 - a) if a + b >= 5 and b >= 4)
    w6, e3, r6 = binom_ge(pw, 6, 5), pe ** 3, binom_ge(pr, 6, 5)
    print(f"  {name:6s}: walks called walking >= 5 of 6: {100 * w6:.0f} % ({kw}/{len(wk)}); standing present >= 5 and named standing >= 4 of 6: {100 * ps:.0f} % (walking/standing/missed {cW}/{cS}/{len(st) - cW - cS} of {len(st)}); "
          f"Empty tests 3 of 3: {100 * e3:.0f} % ({ke}/{len(em)}); room >= 5 of 6: {100 * r6:.0f} % ({kr}/{len(rw)}); all together {100 * w6 * ps * e3 * r6:.0f} %")

print("\n4. Block H, H2 (walking upstairs) against H1 (out of the building) on yellow's plain slow statistic, 70 s windows as units")
ynob = np.array([w[:, 2, 0] for _, _, w in NOB]); lv_up = ynob.mean(1); sd_y = float(np.sqrt(np.mean(ynob.var(1, ddof=1)))); ly_y = V["lying"][:, 2, 0]
print(f"  yellow: upstairs-recording means {', '.join(f'{v:+.3f}' for v in lv_up)}; lying {', '.join(f'{v:+.3f}' for v in ly_y)}; within-recording SD {sd_y:.3f}")
def ranksum_null(N, m):
    """counts of m-subsets of the ranks 1..N by their sum (no ties)."""
    D = np.zeros((m + 1, N * (N + 1) // 2 + 1)); D[0, 0] = 1
    for r in range(1, N + 1):
        D[1:, r:] = D[1:, r:] + D[:-1, :-r] if r > 0 else D[1:]
    return D[m]
for k in (1, 2, 3):
    for n in (5, 9):
        m = k * n; N = 2 * m; null = ranksum_null(N, m); tail = np.cumsum(null[::-1])[::-1] / null.sum(); ok = 0
        for _ in range(4000):
            x = np.concatenate([np.concatenate([rng.choice(lv_up) + sd_y * rng.standard_normal(n) for _ in range(k)]),
                                np.concatenate([rng.choice(ly_y) + sd_y * rng.standard_normal(n) for _ in range(k)])])
            r = np.argsort(np.argsort(x)) + 1; R = int(r[:m].sum()); auc = (R - m * (m + 1) / 2) / (m * m)
            ok += (tail[R] < 0.05) and auc >= 0.80
        print(f"  {k} recording(s) per condition, {n} windows each ({1 + n * 70 / 60:.0f} min per recording): passes {100 * ok / 4000:.0f} %")
