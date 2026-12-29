"""Tonight's new blocks, plan "T" (23 December; plan docs/results/2026-12-23_tonight_blocks_plan.md, committed with this
script before any recording): W0, DM (with F_p and F_s), DH, DW, PM and P3. Block D and option D2 (= HL) are registered
blocks, scored by score_next_session.py. Exploratory throughout; the one pass mark is DM's (a).

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-23_t_tonight.py T_MAP.json
    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-23_t_tonight.py --before        (21 December re-read; writes the frozen file)
    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-23_t_tonight.py --dry-run-old-data   (stand-ins from 21 December, labelled DRY RUN)
T_MAP.json: {"session": sidecar path, "steps": {step: segment id, ...}, "baseline": main step 2's segment id,
             "lost": {step: reason}, "block_A_sittings": [segment ids] (optional, for P3's comparison)}
"""
import importlib.util, json, math, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
import corrections, rawwin  # noqa: E402
_h = importlib.util.spec_from_file_location("hs", HERE / "score_helper_and_second_place.py"); hs = importlib.util.module_from_spec(_h); sys.modules["hs"] = hs; _h.loader.exec_module(hs)
sns = hs.sns
SEED = 20261223
BEFORE = HERE / "frozen/t_before_2026-12-21.json"; OLD = ROOT / "phase1/data/2026-12-21_223210_session.json"
OWN = {"Room A": 3, "Room B": 2, "Room C": 1}
MARK_D = {"1": 0.5, "2": 1.75, "3": 3.70}; CLASS = {"1": "very close", "2": "close", "3": "far"}
ORDERS = {1: ["A1", "A3", "C3", "C1", "A2", "C2", "B2", "B3", "B1"], 2: ["A3", "C1", "A2", "C3", "A1", "C2", "B2", "B1", "B3"],
          3: ["C3", "A3", "C1", "A1", "C2", "A2"], 4: ["C1", "A2", "C3", "C2", "A1", "A3"]}           # seed 20261223 (the plan)
MOVE, STILL = (10.0, 55.0), (70.0, 115.0)
DW_CUES = [(10.0, "out"), (30.0, "back"), (50.0, "out"), (70.0, "back"), (90.0, "out"), (110.0, "back")]
DW_LEN = {"long": 3.20, "short": 1.25}
PM_CUES = [30.0 + 20.0 * k for k in range(18)]
PM_TYPES = {"sitting": ["hand to head", "look at the watch", "shift weight", "cross legs", "reach to the side", "scratch face"],
            "lying": ["turn head", "hand to chest", "bend a knee", "shift shoulders", "half turn", "scratch face"]}
FP_WIN, FP_STEP, FS_WIN = 2.0, 1.0, 5.0
RSSI_TOL = 3.0


def build_plan():
    P, order = {}, []
    def add(s, **kw): P[s] = kw; order.append(s)
    for r in (1, 2, 3, 4):
        for m in ORDERS[r]:
            add(f"DM{r}_{m}", kind="teach", place=f"Room {m[0]}", act="walking", length=120 if r == 4 else 60, mark=m, block="DM", round=r)
        if r == 2: add("DM_E1", kind="test", truth="Empty", length=120, block="DM", note="DM")
        if r == 4: add("DM_E2", kind="test", truth="Empty", length=120, block="DM", note="DM")
    for room in ("A", "C"):
        for lab, m in (("long", "3"), ("short", "2")): add(f"DW_{room}_{lab}", kind="teach", place=f"Room {room}", act="walking", length=120, mark=f"{room}{m}", block="DW", note="DW")
    add("PM_sit", kind="teach", place="Room B", places=["Room B", "Room C"], act="sitting", length=420, block="PM", note="PM")
    add("PM_lie", kind="teach", place="Room B", places=["Room B", "Room C"], act="lying", length=420, block="PM", note="PM")
    add("PM_E", kind="test", truth="Empty", length=300, block="PM", note="PM")
    add("P3_E1", kind="test", truth="Empty", length=300, block="P3", note="P3"); add("P3_sitA", kind="teach", place="Room A", act="sitting", length=300, block="P3", note="P3")
    add("P3_sitC", kind="teach", place="Room C", act="sitting", length=300, block="P3", note="P3"); add("P3_E2", kind="test", truth="Empty", length=300, block="P3", note="P3")
    # D-x, a line across Room B's bed (amendment of 2026-12-24, written before any recording; joins only with the user's yes in
    # their own words): its steps, tagged "DX", read by 2026-12-24_dx_block.py; this script's own readings do not use them
    add("DX_baseline", kind="baseline", length=600, block="DX", note="DX")
    for k in (1, 2): add(f"DX_probe{k}", kind="teach", place="Room B", act="standing", length=120, block="DX", note="DX")
    add("DX_sit", kind="teach", place="Room B", act="sitting", length=300, block="DX", note="DX")
    add("DX_lie", kind="teach", place="Room B", act="lying", length=300, block="DX", note="DX")
    add("DX_empty", kind="test", truth="Empty", length=300, block="DX", note="DX")
    return P, order


PLAN, ORDER = build_plan()


def stop(msg): print(f"\nSTOP: {msg}\nNothing is scored."); sys.exit(2)


# ------------------------------------------------------------------ loading
def read_rssi(raw_path, windows):
    """median RSSI per link inside each window: {key: {tx: dBm}} (the raw C-line's fifth field)"""
    vals = defaultdict(lambda: defaultdict(list)); w = sorted(windows, key=lambda x: x[1])
    with open(raw_path, "rb") as fh:
        for line in fh:
            sp = line.find(b" ")
            if sp < 0 or line[sp + 1:sp + 3] != b"C,": continue
            try: t = float(line[:sp]); p = line[sp + 1:].split(b",", 6); tx, rssi = int(p[1]), int(p[4])
            except Exception: continue
            for key, a, b in w:
                if a <= t < b: vals[key][tx].append(rssi)
    return {k: {tx: float(np.median(v)) for tx, v in d.items()} for k, d in vals.items()}


def load(side_path, ids):
    side_path = Path(side_path); side = json.loads(side_path.read_text())
    corr = corrections.load(side_path); relab = {}
    for r in corr.get("relabel", []): relab.setdefault(r["segment"], {})[r["field"]] = r["corrected"]
    segs = {g["id"]: dict(g, **relab.get(g["id"], {})) for g in side["segments"]}
    raw = side_path.with_name(side["raw_file"])
    D = rawwin.load(raw, [(i, segs[i]["t_start"], segs[i]["t_stop"]) for i in ids])
    data = {i: {tx: hs.prep(*v, keep_complex=True) for tx, v in D.get(i, {}).items()} for i in ids}
    return segs, data, raw


# ------------------------------------------------------------------ measures
def sel(d, A, B):
    t, seq, amp, csi = d; i, j = np.searchsorted(t, [A, B]); return t[i:j], seq[i:j], amp[i:j], csi[i:j]


def fast_level(d, A, B):
    t, seq, amp, _ = sel(d, A, B); return sns.fast_stat(amp, seq) if len(t) >= sns.FAST_PKTS else np.nan


def chunk10(d, A, B):
    """the lag-1 quantity over each whole 10 s chunk (1,000 packets, mean and trend removed), median over the chunks: the
    definition of the 13:36 figures (posture_distance.md, "lag-1 per 10 s chunk")"""
    t, seq, amp, _ = sel(d, A, B); v = []
    for a in np.arange(A, B - 9.999, 10.0):
        m = (t >= a) & (t < a + 10.0)
        if m.sum() >= 0.8 * 1000: v.append(sns.fast_stat(amp[m], seq[m], L=int(m.sum()), step=int(m.sum())))
    v = [x for x in v if np.isfinite(x)]
    return float(np.median(v)) if v else np.nan


def slow_proj(d, A, B):
    t, seq, amp, _ = sel(d, A, B)
    if len(t) < sns.FAST_PKTS: return np.nan, np.nan
    X = sns.blocks(t, amp, A, B)
    if len(X) < 20: return np.nan, np.nan
    return float(sns.lag1_mean(sns.highpass(X))), float(sns.lag1_mean(sns.highpass(X @ sns.B3)))


def pairs_adjacent():
    """adjacent subcarrier pairs inside each training field (columns of the 107 good subcarriers); the DC gap and the
    unreliable legacy k = +1 (left out of GOOD) are never bridged"""
    out = []
    for f in (0, 1):
        cols = np.where(sns.LF == f)[0]; ks = sns.KC[cols]; o = np.argsort(ks); cols, ks = cols[o], ks[o]
        out += [(int(cols[i]), int(cols[i + 1])) for i in range(len(cols) - 1) if ks[i + 1] - ks[i] == 1]
    return np.array(out)


PAIRS = pairs_adjacent()


def hampel(X, half=3, k=3.0):
    from numpy.lib.stride_tricks import sliding_window_view
    n = len(X)
    if n < 2 * half + 1: return X
    W = sliding_window_view(np.pad(X, ((half, half), (0, 0)), mode="edge"), 2 * half + 1, axis=0)
    med = np.median(W, axis=-1); mad = 1.4826 * np.median(np.abs(W - med[..., None]), axis=-1)
    Y = X.copy(); bad = np.abs(X - med) > k * np.maximum(mad, 1e-12); Y[bad] = med[bad]; return Y


def fp_series(d, A, B):
    """F_p (Hu et al. 2024, eq. 4, fixed per the plan): per-packet field-normalised power response, Hampel-filtered, Pearson
    correlation over time between adjacent subcarriers in 2 s windows stepping 1 s; returns [(window centre, F_p)]"""
    t, seq, amp, csi = sel(d, A, B)
    if len(t) < sns.FAST_PKTS: return []
    G = np.abs(csi[:, sns.GOOD]).astype(np.float64) ** 2
    for f in (0, 1):
        m = sns.LF == f; G[:, m] = G[:, m] / np.maximum(G[:, m].mean(1, keepdims=True), 1e-12)
    G = hampel(G); out = []
    for a in np.arange(A, B - FP_WIN + 1e-9, FP_STEP):
        s = (t >= a) & (t < a + FP_WIN)
        if s.sum() < 0.8 * 100 * FP_WIN: continue
        Z = G[s] - G[s].mean(0); Z = Z / np.maximum(np.sqrt((Z ** 2).mean(0)), 1e-12)
        out.append((a + FP_WIN / 2, float(np.mean((Z[:, PAIRS[:, 0]] * Z[:, PAIRS[:, 1]]).mean(0)))))
    return out


def fp_level(d, A, B):
    s = fp_series(d, A, B); return float(np.median([v for _, v in s])) if s else np.nan


def slope(xy):
    if len(xy) < 3: return np.nan
    x = np.array([a for a, _ in xy]); y = np.array([b for _, b in xy]); return float(np.polyfit(x - x.mean(), y, 1)[0])


def half_decay(seq, amp, K=20):
    """S5's half-decay lag of R(k)/R(1) on the HT field (packets exactly k apart), in packets; nan if not found"""
    x = amp[:, sns.LF == 1]; x = x - x.mean(0); pos = {int(s): j for j, s in enumerate(seq)}; R = np.zeros(K + 1)
    for k in range(1, K + 1):
        idx = [(pos[s], pos[s + k]) for s in pos if s + k in pos]
        if len(idx) < 30: return np.nan
        a = np.array(idx); R[k] = np.mean(x[a[:, 0]] * x[a[:, 1]])
    if R[1] <= 0: return np.nan
    rr = R[1:] / R[1]; j = np.where(rr < 0.5)[0]
    if not len(j) or j[0] == 0: return np.nan
    k0 = j[0]; return float(k0 + (rr[k0 - 1] - 0.5) / (rr[k0 - 1] - rr[k0]))


def rob(v):
    v = np.asarray([x for x in v if np.isfinite(x)], float); m = np.median(v); return float(m), float(1.4826 * np.median(np.abs(v - m)))


def ranks(x):
    o = np.argsort(x, kind="stable"); r = np.empty(len(x)); r[o] = np.arange(len(x)); x = np.asarray(x)
    for v in np.unique(x): m = x == v; r[m] = r[m].mean()
    return r


def spearman(x, y):
    rx, ry = ranks(np.asarray(x, float)), ranks(np.asarray(y, float)); rx, ry = rx - rx.mean(), ry - ry.mean()
    den = math.sqrt((rx ** 2).sum() * (ry ** 2).sum()); return float((rx * ry).sum() / den) if den > 0 else np.nan


def perm_p(dist, val, rng, n=10000):
    r = spearman(dist, val); k = sum(spearman(rng.permutation(dist), val) <= r for _ in range(n)); return r, (1 + k) / (n + 1)


def binom_p(k, n, p):
    return float(sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1)))


def fisher_greater(a, b, c, d):
    """one-sided Fisher exact p that the first row's share (a of a+b) exceeds the second's (c of c+d)"""
    n1, n2, k = a + b, c + d, a + c; tot = math.comb(n1 + n2, k)
    return float(sum(math.comb(n1, i) * math.comb(n2, k - i) for i in range(a, min(n1, k) + 1)) / tot)


def auc(pos, neg):
    pos, neg = [x for x in pos if np.isfinite(x)], [x for x in neg if np.isfinite(x)]
    if not pos or not neg: return np.nan
    return float(np.mean([(p > q) + 0.5 * (p == q) for p in pos for q in neg]))


def nearest_class(cal, v):
    """cal: {mark digit: level}; the class whose calibration level is nearest"""
    ok = {m: x for m, x in cal.items() if np.isfinite(x)}
    return min(ok, key=lambda m: abs(ok[m] - v)) if ok and np.isfinite(v) else None


# ------------------------------------------------------------------ readings
def w0(rssi, steps_present):
    print("\nW0. EACH LINK'S RSSI (median, dBm): the baseline (main step 2, from 60 s) against DM's Empty tests")
    base = rssi.get("baseline", {}); ok = {"DM_E1": None, "DM_E2": None}
    for k in ("DM_E1", "DM_E2"):
        if k not in steps_present or k not in rssi: print(f"  {k}: not recorded"); continue
        diffs = {tx: rssi[k].get(tx, np.nan) - base.get(tx, np.nan) for tx in (1, 2, 3)}
        ok[k] = bool(np.isfinite(diffs[2]) and abs(diffs[2]) <= RSSI_TOL)
        print(f"  {k}: " + ", ".join(f"TX{tx} {rssi[k].get(tx, np.nan):.0f} ({diffs[tx]:+.1f} dB)" for tx in (1, 2, 3)) + f" | white within {RSSI_TOL:.0f} dB: {ok[k]}")
    print("  baseline: " + ", ".join(f"TX{tx} {base.get(tx, np.nan):.0f}" for tx in (1, 2, 3)))
    return ok


def dm(segs, data, steps, before, b_ok, rng, dry):
    print("\nDM. DISTANCE WHILE MOVING: own board's fast level over 10-55 s (10 s chunk median and F_p beside)")
    rows = []
    for s in [x for x in ORDER if x.startswith("DM") and x[2].isdigit()]:
        if s not in steps: continue
        p = PLAN[s]; g = segs[steps[s]]; tx = OWN[p["place"]]; d = data[steps[s]].get(tx)
        if d is None: print(f"  {s}: own board missing: not testable"); continue
        A, B = g["t_start"] + MOVE[0], g["t_start"] + MOVE[1]
        rows.append(dict(step=s, room=p["place"][-1], mark=p["mark"][1], round=p["round"], dist=MARK_D[p["mark"][1]], fast=fast_level(d, A, B),
                         chunk=chunk10(d, A, B), fp=fp_level(d, A, B), seg=g))
    for r in rows: print(f"  {r['step']:8s} {r['room']}{r['mark']} ({r['dist']:.2f} m): fast {r['fast']:+.3f}, 10 s chunk median {r['chunk']:+.3f}, F_p {r['fp']:+.3f}" + (f"  [note: {r['seg'].get('note')!r}]" if (r["seg"].get("note") or "").strip() else ""))
    ex = [r["step"] for r in rows if (r["seg"].get("note") or "").strip()]
    print(f"  every DM step is side steps (amendment); steps with a note, possible exceptions: {', '.join(ex) if ex else 'none'}")
    use = [r for r in rows if r["room"] in "AC" or (r["room"] == "B" and b_ok)]
    out = {}
    for key, name in (("fast", "fast level"), ("fp", "F_p")):
        print(f"\n  readings on the {name}:")
        for room in ("A", "C", "B"):
            R = [r for r in use if r["room"] == room and np.isfinite(r[key])]
            if room == "B" and not b_ok: print("    Room B: not testable (W0: white moved or no Empty test)"); continue
            nr = len({r["round"] for r in R})
            if len(R) < 3: print(f"    Room {room}: {len(R)} steps: not testable"); continue
            rho, p = perm_p([r["dist"] for r in R], [r[key] for r in R], rng)
            out[(key, room)] = (rho, p, nr); print(f"    (a) Room {room}: Spearman {rho:+.2f}, permutation p {p:.4f} ({len(R)} steps, {nr} rounds)")
        # (b) leave one round out; (c) across nights
        kb = nb = kc = nc = 0; conf = defaultdict(int)
        for room in ("A", "C", "B"):
            if room == "B" and not b_ok: continue
            R = [r for r in use if r["room"] == room and np.isfinite(r[key])]
            for rd in sorted({r["round"] for r in R}):
                cal = {m: float(np.mean([r[key] for r in R if r["round"] != rd and r["mark"] == m] or [np.nan])) for m in "123"}
                if sum(np.isfinite(v) for v in cal.values()) < 3: continue
                for r in R:
                    if r["round"] == rd: g = nearest_class(cal, r[key]); kb += g == r["mark"]; nb += 1; conf[(room, r["mark"], g)] += 1
            c21 = before["circles"].get(room, {})
            for r in R:
                cal = {m: c21.get(m, {}).get(key, np.nan) for m in "123"}; g = nearest_class(cal, r[key])
                if g is not None: kc += g == r["mark"]; nc += 1
        print(f"    (b) three classes, leave one round out: {kb} of {nb} right" + (f" ({kb / nb:.2f}; binomial p {binom_p(kb, nb, 1 / 3):.4f}; chance 0.33)" if nb else " (not testable: fewer than 2 rounds)"))
        if conf: print("        true mark -> named mark: " + ", ".join(f"{rm}{t}->{g}: {n}" for (rm, t, g), n in sorted(conf.items(), key=lambda x: str(x[0]))))
        print(f"    (c) DESCRIPTIVE (amendments: 21 December's circles as the calibration; tonight's steps are side steps without turning): {kc} of {nc} right" + (f" ({kc / nc:.2f}; binomial p {binom_p(kc, nc, 1 / 3):.4f})" if nc else ""))
    both = [r for r in rows if np.isfinite(r["fast"]) and np.isfinite(r["fp"])]
    if len(both) >= 3: print(f"\n  (d) F_p against the fast level over all DM steps: Spearman {spearman([r['fast'] for r in both], [r['fp'] for r in both]):+.2f} ({len(both)} steps)")
    pa, pc = out.get(("fast", "A")), out.get(("fast", "C"))
    enough = pa and pc and pa[2] >= 3 and pc[2] >= 3
    verdict = ("NOT TESTABLE (fewer than 3 complete rounds in Room A or Room C)" if not enough else
               ("PASSES" if pa[0] < 0 and pa[1] < 0.05 and pc[0] < 0 and pc[1] < 0.05 else "DOES NOT PASS"))
    print(f"\n  DM's pass mark, (a) on the fast level with p < 0.05 in both Room A and Room C: {verdict}" + (" [DRY RUN]" if dry else ""))
    return rows


def dh(segs, data, steps, rows, before, v1, rng):
    print("\nDH. MOVE, THEN STOP (round 4: side steps without turning 0-60 s; still on the mark 60-120 s)")
    R4 = [r for r in rows if r["round"] == 4]
    if not R4: print("  not recorded"); return
    stand21 = before.get("standing", {}); k_pres = k_v1 = k_cls = n_cls = 0
    for r in R4:
        g = r["seg"]; A, B = g["t_start"] + STILL[0], g["t_start"] + STILL[1]; links = data[steps[r["step"]]]
        z = []; v1_hit = False; tx_own = OWN[f"Room {r['room']}"]
        for tx, d in links.items():
            t, seq, amp, _ = sel(d, A, B)
            if len(t) < sns.FAST_PKTS: continue
            zf, zs = sns.zlink_arrays(t, seq, amp, A, B, rng); zp = sns.zlink_arrays(t, seq, amp, A, B, rng, use_proj=True)[1]; z += [zf, zs, zp]
            f = fast_level(d, A, B); s, _ = slow_proj(d, A, B)
            if v1 and ((np.isfinite(f) and f > v1[0]) or (np.isfinite(s) and s > v1[1])): v1_hit = True
        pres = any(np.isfinite(x) and x > sns.J1_Z for x in z); k_pres += pres; k_v1 += v1_hit
        s_own, _ = slow_proj(links[tx_own], A, B)
        cal = {m: float(np.mean(stand21.get(r["room"], {}).get(m, [np.nan]))) for m in "123"}; gcls = nearest_class(cal, s_own)
        if gcls is not None: k_cls += gcls == r["mark"]; n_cls += 1
        fp_m, fp_s = r["fp"], fp_level(links[tx_own], A, B)
        print(f"  {r['step']:8s} {r['room']}{r['mark']}: moving fast {r['fast']:+.3f} | still: present J1b-z {pres}, V1 {v1_hit}, own slow {s_own:+.3f} -> class {gcls} (true {r['mark']}) | F_p moving {fp_m:+.3f}, still {fp_s:+.3f}")
    print(f"  still part present: J1b-z {k_pres} of {len(R4)}, V1 {k_v1} of {len(R4)}; still part's own class right {k_cls} of {n_cls} (chance 1/3)")


def dw(segs, data, steps):
    print("\nDW. MARK-TO-MARK WALKS (descriptive): duration, half-decay lag, walked distance, direction")
    walks = []
    for s in [x for x in ORDER if x.startswith("DW_")]:
        if s not in steps: continue
        p = PLAN[s]; g = segs[steps[s]]; room = p["place"][-1]; lab = s.split("_")[2]; d = data[steps[s]].get(OWN[p["place"]])
        if d is None: continue
        t, seq, amp, _ = d; t0 = g["t_start"]
        # the stand sub-windows: the last 5 s before each cue
        sub = lambda a, b: [(c, sns.fast_stat(amp[(t >= c) & (t < c + 0.5)], seq[(t >= c) & (t < c + 0.5)], L=50, step=50)) for c in np.arange(a, b - 0.5 + 1e-9, 0.1)]
        stand = [v for c0, _ in DW_CUES for _, v in sub(t0 + c0 - 5.0, t0 + c0) if np.isfinite(v)]
        if len(stand) < 10: continue
        m, sp = rob(stand); thr = m + 5 * sp
        for c0, way in DW_CUES:
            ser = sub(t0 + c0 - 1.0, t0 + c0 + 9.0); on = [c for c, v in ser if np.isfinite(v) and v > thr]
            runs, best, cur = [], [], []
            for c, v in ser:
                if np.isfinite(v) and v > thr: cur.append(c)
                else:
                    if len(cur) >= 3: runs.append(cur)
                    cur = []
            if len(cur) >= 3: runs.append(cur)
            if runs: a, b = runs[0][0], runs[-1][-1] + 0.5; dur = b - a
            else: a = b = np.nan; dur = np.nan
            tau = np.nan
            if np.isfinite(dur) and dur >= 1.0:
                s_ = (t >= a) & (t < b); tau = half_decay(seq[s_], amp[s_])
            fs = slope(fp_series(d, t0 + c0, t0 + c0 + 6.0)); tr = slope([(c, v) for c, v in sub(t0 + c0, t0 + c0 + 6.0) if np.isfinite(v)])
            walks.append(dict(step=s, room=room, len=DW_LEN[lab], lab=lab, way=way, dur=dur, tau=tau, fs=fs, trend=tr))
    if not walks: print("  not recorded"); return
    for w in walks: print(f"  {w['step']:10s} {w['way']:4s}: duration {w['dur']:.1f} s, half-decay {10 * w['tau']:.0f} ms, F_s {w['fs']:+.4f}, fast trend {w['trend']:+.4f}")
    L = [w for w in walks if w["lab"] == "long"]; S = [w for w in walks if w["lab"] == "short"]
    print(f"  long against short by duration alone: AUC {auc([w['dur'] for w in L], [w['dur'] for w in S]):.2f}")
    est = {}
    for fit, test in (("A", "C"), ("C", "A")):
        F = [w for w in walks if w["room"] == fit and np.isfinite(w["dur"]) and np.isfinite(w["tau"]) and w["dur"] > 0]
        if len(F) < 3: print(f"  constant from Room {fit}: too few walks"); continue
        C = float(np.median([w["len"] * w["tau"] / w["dur"] for w in F]))
        for w in walks:
            if w["room"] == test and np.isfinite(w["dur"]) and np.isfinite(w["tau"]): est[id(w)] = C * w["dur"] / w["tau"]
        print(f"  constant fitted on Room {fit}: {C:.3f} (m x packets / s)")
    ok = [w for w in walks if id(w) in est]
    if ok:
        err = [abs(est[id(w)] - w["len"]) for w in ok]; rel = [abs(est[id(w)] - w["len"]) / w["len"] for w in ok]
        print(f"  walked distance, constant from the other room: median error {np.median(err):.2f} m ({100 * np.median(rel):.0f} %), {len(ok)} walks; "
              f"long against short by it: AUC {auc([est[id(w)] for w in ok if w['lab'] == 'long'], [est[id(w)] for w in ok if w['lab'] == 'short']):.2f}")
    for key, name in (("trend", "own board's fast-level trend"), ("fs", "F_s")):
        R = [w for w in walks if np.isfinite(w[key])]; k = sum((w[key] > 0) == (w["way"] == "back") for w in R)
        print(f"  direction from the {name}: {k} of {len(R)} right (binomial p {binom_p(k, len(R), 0.5):.4f})" if R else f"  direction from the {name}: no walk")
    # descriptive tracker: start very close (0.5 m); new position = old +/- walked distance (sign from the trend)
    pos_k = pos_n = 0
    for s in sorted({w["step"] for w in walks}):
        x = 0.5
        for w in [v for v in walks if v["step"] == s]:
            if id(w) not in est or not np.isfinite(w["trend"]): continue
            x = x + (-1 if w["trend"] > 0 else 1) * est[id(w)]; true = w["len"] + 0.5 if w["way"] == "out" else 0.5
            cls = lambda y: "1" if y < 1 else ("2" if y <= 2.5 else "3"); pos_k += cls(x) == cls(true); pos_n += 1
    if pos_n: print(f"  tracker (descriptive): class right at {pos_k} of {pos_n} stops")


def pm(segs, data, steps, empties):
    print("\nPM. NATURAL MOVEMENTS ON CUE (cue window -2..+6 s; control +10..+18 s; threshold: 99th percentile of 8 s empty windows)")
    thr = {}
    for tx in (1, 2, 3):
        F, S = [], []
        for i in empties:
            g = segs[i]; d = data[i].get(tx)
            if d is None: continue
            for a in np.arange(g["t_start"] + 60.0, g["t_stop"] - 8.0, 8.0):
                F.append(fast_level(d, a, a + 8.0)); S.append(slow_proj(d, a, a + 8.0)[0])
        F, S = [x for x in F if np.isfinite(x)], [x for x in S if np.isfinite(x)]
        if len(F) >= 20 and len(S) >= 20: thr[tx] = (float(np.percentile(F, 99)), float(np.percentile(S, 99)), F, S)
    if not thr: print("  no empty windows: not testable"); return
    any_rate = np.mean([any((thr[tx][2][j] > thr[tx][0]) or (thr[tx][3][j] > thr[tx][1]) for tx in thr if j < min(len(thr[tx][2]), len(thr[tx][3])))
                        for j in range(min(min(len(v[2]), len(v[3])) for v in thr.values()))])
    print(f"  empty 8 s windows above the threshold on any link: {any_rate:.3f} ({any_rate * 450:.1f} alarms per hour)")
    for s, posture in (("PM_sit", "sitting"), ("PM_lie", "lying")):
        if s not in steps: print(f"  {posture}: not recorded"); continue
        g = segs[steps[s]]; own = OWN.get(g.get("place"), 2); types = PM_TYPES[posture] * 3
        def shows(tx, a, b):
            d = data[steps[s]].get(tx)
            if d is None or tx not in thr: return False
            f = fast_level(d, a, b); sl = slow_proj(d, a, b)[0]
            return (np.isfinite(f) and f > thr[tx][0]) or (np.isfinite(sl) and sl > thr[tx][1])
        hit = defaultdict(lambda: defaultdict(int)); cue_own = cue_any = ctl_own = ctl_any = n = 0
        for c, typ in zip(PM_CUES, types):
            A = g["t_start"] + c
            if A + 18.0 > g["t_stop"]: continue
            n += 1; per = {tx: shows(tx, A - 2.0, A + 6.0) for tx in (1, 2, 3)}; ctl = {tx: shows(tx, A + 10.0, A + 18.0) for tx in (1, 2, 3)}
            for tx in (1, 2, 3): hit[typ][tx] += per[tx]
            cue_own += per.get(own, False); cue_any += any(per.values()); ctl_own += ctl.get(own, False); ctl_any += any(ctl.values())
        print(f"  {posture} ({g.get('place')}; own board TX{own}): {n} cues")
        for typ in PM_TYPES[posture]: print(f"    {typ:20s} shown on TX1/TX2/TX3: {hit[typ][1]}/{hit[typ][2]}/{hit[typ][3]} of 3")
        for lab, a, b in (("own board", cue_own, ctl_own), ("any link", cue_any, ctl_any)):
            sh = a / max(n, 1); wt = (20 * math.ceil(math.log(0.05) / math.log(1 - sh))) if 0 < sh < 1 else (20 if sh >= 1 else float("inf"))
            print(f"    pooled, {lab}: cues shown {a} of {n} ({sh:.2f}) against controls {b} of {n} ({b / max(n, 1):.2f}); Fisher p {fisher_greater(a, n - a, b, n - b):.4f}; "
                  f"watch time for 95 % at one movement per 20 s: {wt} s")


def p3(segs, data, steps, rssi, sittings):
    print("\nP3. PINK ABOUT 3.3 m BACK (own board's projection and slow statistic, 2-minute chunks 60-180 and 180-300 s)")
    if not all(k in steps for k in ("P3_E1", "P3_E2")): print("  not recorded (or no Empty tests)"); return
    for k in ("P3_E1", "P3_sitA", "P3_sitC", "P3_E2"):
        if k in rssi: print(f"  {k} RSSI: " + ", ".join(f"TX{tx} {rssi[k].get(tx, np.nan):.0f} ({rssi[k].get(tx, np.nan) - rssi.get('baseline', {}).get(tx, np.nan):+.1f} dB on step 2)" for tx in (1, 2, 3)))
    def chunks(i, tx): g = segs[i]; d = data[i].get(tx); return [slow_proj(d, g["t_start"] + a, g["t_start"] + a + 120.0) for a in (60.0, 180.0)] if d is not None else []
    for k, room in (("P3_sitA", "Room A"), ("P3_sitC", "Room C")):
        if k not in steps: continue
        tx = OWN[room]; E = chunks(steps["P3_E1"], tx) + chunks(steps["P3_E2"], tx); S = chunks(steps[k], tx)
        for j, name in ((1, "projection"), (0, "slow")):
            e = [c[j] for c in E if np.isfinite(c[j])]; s = [c[j] for c in S if np.isfinite(c[j])]
            if not e or not s: continue
            seen = all(x > max(e) for x in s); m, sp = rob(e); z = (np.median(s) - m) / max(sp, 1e-6)
            print(f"  {room} sitting, {name}: chunks {', '.join(f'{x:+.3f}' for x in s)} against empty max {max(e):+.3f}: seen {seen}; sitting median above the empty median by {z:+.1f} robust spreads")
    if sittings: print("  tonight's block A sittings are listed for the comparison in the result (same readings, main layout)")


def v1_from_baseline(segs, data, bid):
    g = segs[bid]; F, S = [], []
    for a in np.arange(g["t_start"] + 60.0, g["t_stop"] - 50.0 + 1e-9, 50.0):
        f = [fast_level(d, a, a + 50.0) for d in data[bid].values()]; s = [slow_proj(d, a, a + 50.0)[0] for d in data[bid].values()]
        f, s = [x for x in f if np.isfinite(x)], [x for x in s if np.isfinite(x)]
        if f and s: F.append(max(f)); S.append(max(s))
    return sns.v1_thresholds(F, S) if len(F) >= 3 else None


# ------------------------------------------------------------------ the 21 December "before"
def before_run():
    side = json.loads(OLD.read_text()); corr = corrections.load(OLD); rep = corrections.replaced(corr)
    segs = [g for g in side["segments"] if not g.get("deleted") and g.get("mark") and g["id"] not in rep and g.get("place") in OWN]
    S, data, _ = load(OLD, [g["id"] for g in segs])
    circles = defaultdict(dict); standing = defaultdict(lambda: defaultdict(list)); rows = []
    for g in sorted(segs, key=lambda x: x["t_start"]):
        g = S[g["id"]]; room = g["place"][-1]; m = g["mark"][1]; d = data[g["id"]].get(OWN[g["place"]])
        if d is None: continue
        A, B = g["t_start"] + MOVE[0], g["t_start"] + MOVE[1]
        if g.get("activity") == "walking":
            v = dict(fast=fast_level(d, A, B), chunk=chunk10(d, A, B), fp=fp_level(d, A, B)); circles[room][m] = v
            rows.append((room, m, v))
        elif g.get("activity") == "standing":
            standing[room][m].append(slow_proj(d, A, B)[0])
    print("21 DECEMBER, RE-READ WITH TONIGHT'S FROZEN CODE (the 'before' of DM and DH)")
    for room in ("A", "B", "C"):
        c = circles.get(room, {})
        print(f"  Room {room} circles (0.5 / 1.75 / 3.70 m): fast " + " / ".join(f"{c.get(m, {}).get('fast', np.nan):+.3f}" for m in "123")
              + " | 10 s chunk median " + " / ".join(f"{c.get(m, {}).get('chunk', np.nan):+.3f}" for m in "123")
              + " | F_p " + " / ".join(f"{c.get(m, {}).get('fp', np.nan):+.3f}" for m in "123"))
        print(f"  Room {room} standing, own slow (two rounds): " + " / ".join(",".join(f"{x:+.3f}" for x in standing[room].get(m, [])) for m in "123"))
        for key in ("fast", "fp"):
            v = [c.get(m, {}).get(key, np.nan) for m in "123"]
            if all(np.isfinite(v)): print(f"    {key}: Spearman with distance {spearman([0.5, 1.75, 3.7], v):+.2f}; ordered {v[0] > v[1] > v[2]}")
    both = [v for _, _, v in rows if np.isfinite(v["fast"]) and np.isfinite(v["fp"])]
    if len(both) >= 3: print(f"  F_p against the fast level over the 9 circles: Spearman {spearman([v['fast'] for v in both], [v['fp'] for v in both]):+.2f}")
    BEFORE.parent.mkdir(exist_ok=True)
    BEFORE.write_text(json.dumps({"made_by": "2026-12-23_t_tonight.py --before", "session": str(OLD.name), "circles": circles,
                                  "standing": {r: dict(v) for r, v in standing.items()}}, indent=1, default=float))
    print(f"  written: {BEFORE.relative_to(ROOT)}")


# ------------------------------------------------------------------ main
def main():
    if "--before" in sys.argv: before_run(); return
    dry = "--dry-run-old-data" in sys.argv
    if dry:
        side = json.loads(OLD.read_text()); corr = corrections.load(OLD); rep = corrections.replaced(corr); relab = {}
        for r in corr.get("relabel", []): relab.setdefault(r["segment"], {})[r["field"]] = r["corrected"]
        segs0 = [dict(g, **relab.get(g["id"], {})) for g in side["segments"] if not g.get("deleted") and g["id"] not in rep and g.get("t_start")]
        by = lambda **kw: sorted([g for g in segs0 if all(g.get(k) == v for k, v in kw.items())], key=lambda g: g["t_start"])
        circ = [g for g in by(activity="walking") if g.get("mark")]; tests = by(kind="test")
        walk = lambda room: [g for g in by(kind="teach", activity="walking", place=room) if not g.get("mark") and g["t_stop"] - g["t_start"] > 100]
        M = {"session": str(OLD), "baseline": by(kind="baseline")[0]["id"], "steps": {}, "lost": {}}
        for g in circ: M["steps"].setdefault(f"DM1_{g['mark']}", g["id"])
        if len(tests) >= 2: M["steps"]["DM_E1"], M["steps"]["DM_E2"] = tests[0]["id"], tests[1]["id"]
        if walk("Room A") and walk("Room C"):        # stand-ins that exercise DH, DW and the code paths (no still part, no cues: not a result)
            M["steps"]["DM4_A2"], M["steps"]["DM4_C1"] = walk("Room A")[0]["id"], walk("Room C")[0]["id"]
            M["steps"]["DW_A_long"], M["steps"]["DW_C_long"] = walk("Room A")[-1]["id"], walk("Room C")[-1]["id"]
        sit, lie = by(kind="teach", activity="sitting"), by(kind="teach", activity="lying")
        if sit and lie and tests:
            M["steps"]["PM_sit"], M["steps"]["PM_lie"], M["steps"]["PM_E"] = [g for g in sit if g["place"] == "Room B"][0]["id"], [g for g in lie if g["place"] == "Room B"][0]["id"], tests[0]["id"]
            M["steps"]["P3_E1"], M["steps"]["P3_E2"] = tests[0]["id"], tests[-1]["id"]
            M["steps"]["P3_sitA"], M["steps"]["P3_sitC"] = [g for g in sit if g["place"] == "Room A"][0]["id"], [g for g in sit if g["place"] == "Room C"][0]["id"]
        print("DRY RUN on 21 December's recordings (stand-ins only: the circle round as DM round 1, blind tests as Empty tests, 2-minute walks for DH and DW, "
              "a sitting and a lying step for PM and P3; no still parts, no cues, wrong lengths). Not a result: it only exercises the code.")
    else:
        if len(sys.argv) < 2: stop("give the confirmed T map")
        M = json.loads(Path(sys.argv[1]).read_text())
        if "_draft" in M: stop("the map is still a draft (confirm it first: docs/after_the_session.md)")
    if not BEFORE.exists(): stop(f"{BEFORE} is missing: run --before first (it is committed with this script)")
    before = json.loads(BEFORE.read_text())
    steps = {s: i for s, i in M["steps"].items() if s in PLAN}
    unknown = [s for s in M["steps"] if s not in PLAN]
    if unknown: stop(f"steps not in plan T: {unknown}")
    ids = sorted(set(steps.values()) | {M["baseline"]} | set(M.get("block_A_sittings", [])))
    segs, data, raw = load(M["session"], ids)
    rates = sns.rates_or_stop({s: {tx: v[:3] for tx, v in data[i].items()} for s, i in steps.items()})
    for s, i in steps.items():
        p = PLAN[s]; g = segs[i]; dur = g["t_stop"] - g["t_start"]
        if not (0.5 * p["length"] <= dur <= p["length"] + 60): print(f"  note: {s} lasted {dur:.0f} s (planned {p['length']} s)")
    rssi = read_rssi(raw, [("baseline", segs[M["baseline"]]["t_start"] + 60.0, segs[M["baseline"]]["t_stop"])] +
                     [(s, segs[i]["t_start"], segs[i]["t_stop"]) for s, i in steps.items() if PLAN[s]["kind"] == "test"])
    rng = np.random.default_rng(SEED)
    ok = w0(rssi, steps); b_ok = bool(ok.get("DM_E1"))
    rows = dm(segs, data, steps, before, b_ok, rng, dry)
    v1 = v1_from_baseline(segs, data, M["baseline"])
    dh(segs, data, steps, rows, before, v1, rng)
    dw(segs, data, steps)
    empties = [steps[k] for k in ("PM_E",) if k in steps] + [M["baseline"]]
    pm(segs, data, steps, empties)
    p3(segs, data, steps, rssi, M.get("block_A_sittings", []))
    if M.get("lost"): print("\nLOST STEPS: " + "; ".join(f"{s}: {r}" for s, r in M["lost"].items()))
    print("\nRates per step (median packets per 10 s / 10): " + "; ".join(f"{s} " + "/".join(f"{rates[s].get(tx, 0):.0f}" for tx in (1, 2, 3)) for s in list(rates)[:6]) + (" ..." if len(rates) > 6 else ""))


if __name__ == "__main__":
    main()
