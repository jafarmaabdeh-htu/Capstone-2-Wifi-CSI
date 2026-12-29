"""Equivalence test for the frozen analysis (score_next_session.py): its frozen copies of the statistics against the
verified implementations they were copied from, on the same input, and its per-field scaling against the page's own
parse_record (phase1/session/session.py).

References: the page's parse_record (scaling); 2026-12-22_j1_cold_start.py (fast_stat, blocks, slow_stat, rob: the
cold-start study, whose per-field statistic equals the page's link_acf, 2026-12-22_pipeline_check.py);
2026-12-22_m_noise_anatomy.py (blocks, highpass, lag1_mean, cosine_basis: the projection); 2026-12-22_s5c_extract.py
(field) with 2026-12-22_s5c_share.py (measures): the plane share (b), run here with the same frozen hardware response.
Windows (2026-12-21): nobody home #33 60-110 s, walking #6 10-60 s, standing #4 10-60 s, sitting #7 30-100 s; every link.
Tolerances: code equality 1e-9 (the same arithmetic in the same order gives identical numbers; 1e-9 leaves room for
summation order only); scaling against the page 1e-6 relative (the page works in float32).

    ~/.venvs/csi-wifi/bin/python phase1/analysis/test_score_next_session.py [S5_DIR]
"""
import ast, base64, importlib.util, json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
import rawwin
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m); return m
sns = load("sns", HERE / "score_next_session.py"); j1 = load("j1", HERE / "2026-12-22_j1_cold_start.py"); mm = load("mm", HERE / "2026-12-22_m_noise_anatomy.py")
page = load("session", ROOT / "phase1/session/session.py")
def funcs(path, names, glb):
    tree = ast.parse(Path(path).read_text()); src = [ast.get_source_segment(Path(path).read_text(), n) for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
    for s in src: exec(s, glb)
FAIL = []
def check(name, a, b, tol):
    a, b = np.asarray(a, float), np.asarray(b, float); d = float(np.nanmax(np.abs(a - b))) if a.size else 0.0
    both_nan = bool(np.all(np.isnan(a) == np.isnan(b))); ok = (d <= tol or (np.isnan(d) and both_nan)) and both_nan
    print(f"  {'ok  ' if ok else 'FAIL'} {name:58s} max |difference| {d:.2e} (tolerance {tol:.0e})"); (None if ok else FAIL.append(name))

STAMP = "2026-12-21_223210"; side = json.loads((ROOT / f"phase1/data/{STAMP}_session.json").read_text()); segs = {g["id"]: g for g in side["segments"]}
WINS = [("nobody home #33", 33, 60, 110), ("walking #6", 6, 10, 60), ("standing #4", 4, 10, 60), ("sitting #7", 7, 30, 100)]
raw = ROOT / f"phase1/data/{STAMP}_session.csi.txt"
D = rawwin.load(raw, [(n, segs[i]["t_start"] + a, segs[i]["t_start"] + b) for n, i, a, b in WINS])

print("1. per-field scaling: the frozen perfield against the page's parse_record, first 3000 packets of the raw file")
fz, pg = [], []
with open(raw) as fh:
    for line in fh:
        sp = line.find(" ")
        if line[sp + 1:sp + 3] != "C,": continue
        text = line[sp + 1:].strip().split("*")[0]; r = page.parse_record(text)
        if r is None: continue
        p = text.split(",", 7); y = np.frombuffer(base64.b64decode(p[7]), dtype=np.int8).reshape(108, 2).astype(np.float32)
        csi = (y[:, 1] + 1j * y[:, 0]).astype(np.complex64)[None, :]
        fz.append(sns.perfield(csi)[0]); pg.append(r[3])
        if len(fz) >= 3000: break
fz, pg = np.array(fz), np.array(pg, float)
check("per-field amplitude, relative to the page's value", (fz - pg) / np.maximum(pg, 1e-9), np.zeros_like(fz), 1e-6)

print("2. statistics on the same input, per window and link")
glb5 = {"np": np, "FIELDS": None}
s5x_src = (HERE / "2026-12-22_s5c_extract.py").read_text(); s5s_src = (HERE / "2026-12-22_s5c_share.py").read_text()
G2, LT, K = rawwin.GOOD, rawwin.LTF, rawwin.K108; FIELDS = {f: G2[LT[G2] == f][np.argsort(K[G2[LT[G2] == f]])] for f in (0, 1)}
glb = {"np": np, "FIELDS": FIELDS, "K": K, "TAUS": sns.TAUS, "FREQ": {f: K[FIELDS[f]] * 312.5e3 for f in (0, 1)}}
funcs(HERE / "2026-12-22_s5c_extract.py", {"moving_mean", "wline", "highpass", "lag1", "field"}, glb)
HWj = json.loads(sns.HW_FILE.read_text()); glb["HW"] = {(f, tx): (np.array(HWj["hw"][f"{f}_{tx}"]["g"]), np.array(HWj["hw"][f"{f}_{tx}"]["th_hw"])) for f in (0, 1) for tx in (1, 2, 3)}
SM = {}
for f in (0, 1):
    kk = K[FIELDS[f]].astype(float); x = (kk - kk.min()) / (kk.max() - kk.min()); n = len(kk); Q, _ = np.linalg.qr(np.column_stack([np.ones(n)] + [np.cos(np.pi * o * x) for o in (1, 2, 3)])); SM[f] = Q[:, 1:]
glb["SMOOTH"] = SM
funcs(HERE / "2026-12-22_s5c_share.py", {"measures"}, glb)
check("cosine basis (projection), frozen against mm.cosine_basis(3)", sns.B3, mm.cosine_basis(3), 1e-12)
for name, sid, a0, b0 in WINS:
    for tx, (t, seq, csi) in sorted(D[name].items()):
        seq = np.asarray(seq).astype(np.int64); o = np.argsort(seq, kind="stable"); t, seq, csi = np.asarray(t)[o], seq[o], csi[o]
        keep = np.concatenate([[True], np.diff(seq) > 0]); t, seq, csi = t[keep], seq[keep], csi[keep]
        amp = sns.perfield(csi); A, B = segs[sid]["t_start"] + a0, segs[sid]["t_start"] + b0
        tag = f"{name}, TX{tx}"
        check(f"fast, {tag}", sns.fast_stat(amp, seq), j1.fast_stat(amp, seq), 1e-9)
        Xf = sns.blocks(t, amp, A, B); Xr = j1.blocks(t, amp, A, B); Xm = mm.blocks(t, amp, A, B)
        check(f"4 Hz blocks, {tag} (j1 and mm)", Xf, Xr, 1e-12); check(f"4 Hz blocks, {tag} (mm)", Xf, Xm, 1e-12)
        check(f"plain slow, {tag}", sns.lag1_mean(sns.highpass(Xf)), j1.slow_stat(Xr), 1e-9)
        check(f"projection, {tag}", sns.lag1_mean(sns.highpass(Xf @ sns.B3)), mm.lag1_mean(mm.highpass(Xm @ mm.cosine_basis(3))), 1e-9)
        ref = []
        for f in (0, 1):
            r = glb["field"](t, seq, csi, FIELDS[f], A, B, np.random.default_rng(0)); ref.append(glb["measures"](r["Cb"], r["s"], r["th"], f, tx)[0])
        check(f"plane share (b), {tag}", sns.plane_share_window(t, csi, A, B, tx), float(np.mean(ref)), 1e-9)
        # J1b-z with a fixed seed: the reference replays the cold-start study's loop with the registered 500 slow shuffles
        rng = np.random.default_rng(42); f0 = j1.fast_stat(amp, seq); fsh = [j1.fast_stat(amp[rng.permutation(len(amp))], seq) for _ in range(sns.J1_NF)]
        Xr2 = j1.blocks(t, amp, A, B); s0 = j1.slow_stat(Xr2); ssh = [j1.slow_stat(Xr2[rng.permutation(len(Xr2))]) for _ in range(sns.J1_NS)]
        (fm, fs), (sm, ss) = j1.rob(fsh), j1.rob(ssh)
        zf, zs = sns.zlink_arrays(t, seq, amp, A, B, np.random.default_rng(42))
        check(f"J1b-z fast and slow (seed 42), {tag}", [zf, zs], [(f0 - fm) / max(fs, 1e-9), (s0 - sm) / max(ss, 1e-9)], 1e-9)
print("3. V1 thresholds: the frozen function against the cold-start study's formula, on the same values")
vals_f = np.random.default_rng(1).normal(0, 0.01, 99); vals_s = np.random.default_rng(2).normal(-0.03, 0.02, 99)
(fm, fs), (sm, ss) = j1.rob(vals_f), j1.rob(vals_s)
check("V1 thresholds (fast, slow)", sns.v1_thresholds(vals_f, vals_s), [fm + 5 * fs, sm + 5 * ss], 1e-12)
if len(sys.argv) > 1:
    print("4. the frozen hardware response against a fresh computation from the static states (S5 extracts)")
    from collections import defaultdict
    st5 = defaultdict(lambda: {0: [], 1: []})
    for r in (r for p in sorted(Path(sys.argv[1]).glob("s5_*.npy")) for r in np.load(p, allow_pickle=True)):
        if r["role"] == "empty":
            for f in (0, 1): st5[(r["st"], r["tx"])][f].append(r[f])
    def wline1(kk, ph, w):
        sw = w.sum(); kx = (w * kk).sum() / sw; px = (w * ph).sum() / sw; sl = (w * (kk - kx) * (ph - px)).sum() / max((w * (kk - kx) ** 2).sum(), 1e-12); return ph - px - sl * (kk - kx)
    for f in (0, 1):
        kk = K[FIELDS[f]].astype(float)
        for ex in (1, 2, 3):
            ks = [k for k in st5 if k[1] != ex]; g = np.mean([np.mean([x["s"] for x in st5[k][f]], 0) for k in ks], 0); g /= g.mean()
            z = np.mean([np.exp(1j * wline1(kk, np.unwrap(np.angle(np.mean([np.exp(1j * x["th"]) for x in st5[k][f]], 0))), np.ones(len(kk)))) for k in ks], 0)
            check(f"hardware response, field {f}, leaving out TX{ex}", np.r_[g, wline1(kk, np.unwrap(np.angle(z)), np.ones(len(kk)))], np.r_[HWj["hw"][f"{f}_{ex}"]["g"], HWj["hw"][f"{f}_{ex}"]["th_hw"]], 1e-12)
print(f"\n{'ALL CHECKS PASSED' if not FAIL else 'FAILED: ' + ', '.join(FAIL)}")
sys.exit(1 if FAIL else 0)
