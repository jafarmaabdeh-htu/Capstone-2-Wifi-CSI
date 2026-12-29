"""Study 2 of the pre-registration (docs/results/2026-12-21_studies_preregistration.md, with Amendment 1): breathing-band
presence. Can a still person (lying, sitting, standing) be told from a house with nobody home by the channel's energy
in the breathing band? Read-only: reads the sidecar, its corrections and the raw recording; writes only the figures
docs/results/img/2026-12-21_s2_*.svg (+ .png).

    caffeinate -i ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_study2_breathing.py phase1/data/2026-12-21_223210_session.json

Chunks of 50 s. Still: Part 1 teach steps lying / sitting / standing without a mark (replaced originals 9, 13, 17, 18
out): 18; Part 2 standing on a mark (46 and 47 relabelled walking: out): 22; each from Start + 10 s to Start + 60 s.
Nobody home: the baseline (#1) and both Empty tests (#2, #33), each cut into six consecutive 50 s chunks: 18.

PRIMARY (Amendment 1): cross-subcarrier CSI ratio (SA-WiSense, arXiv:2507.17623). Per link and packet
R = H[m1] / H[m2] for pairs inside one training field with m2 - m1 in {1, 2, 4, 8, 16}; on a 10 Hz grid (complex
mean); two signals per pair, |R| and angle(R) unwrapped along time. Q = energy in 0.167-0.5 Hz / energy in 0.5-5 Hz
(FFT of the linearly detrended, Hann-windowed signal). The (pair, signal) with the highest Q on the first 25 s is
chosen; the link's score is its Q on the last 25 s. Chunk score = the highest of the three links; also the room's own
board. Rate = peak frequency in 0.167-0.5 Hz of the chosen (pair, signal) over the whole 50 s, x 60.
SECONDARY (the original text): per link, amplitude per subcarrier (107) on a 10 Hz grid, mean and linear trend
removed, band-pass 0.1-0.6 Hz (FFT mask), first principal component, Hann periodogram; score = highest power in
0.15-0.5 Hz / median power in 0.1-0.6 Hz; the same for phase (per packet unwrapped across the subcarriers of each
training field, minus its straight-line fit in k). Chunk score = the highest of the three links.
Metrics: ROC AUC still vs nobody home (ties 0.5) with a permutation test (10,000 label shuffles); per posture and per
room against all 18 empty chunks; how often the room's own board scores highest; rates of the still chunks above the
empty chunks' 95th percentile. Artifact checks: the empty chunks' peak frequencies (a fixed instrument line?), score
against packet loss, Wi-Fi on against off. Pass (pre-registered): AUC >= 0.8, p < 0.01, detected rates 10-25 per min.

Implementation choices (fixed before the first run; the pre-registration leaves them open):
 1. m1, m2 are positions in the 108-entry layout (LLTF 0-51, HT-LTF 52-107), so the pair 25 / 27 (k -1 / +2, across
    DC) has m2 - m1 = 2; pairs touching index 26 are left out: 219 LLTF + 249 HT-LTF = 468 pairs, 936 signals a link.
 2. A packet with |H[m2]| = 0 leaves that pair's bin only; empty bins are filled by linear interpolation of the real
    and imaginary parts (as rawwin.grid). angle(R) is unwrapped over the whole 50 s, then cut into the two halves.
 3. Spectra: least-squares line removed, periodic Hann window, |rfft|^2, bins f = k * 10 Hz / N. Q: low band
    0.167 <= f <= 0.5, high band 0.5 < f <= 5 (25 s: 0.20-0.48 Hz, 8 bins, against 0.52-5.0 Hz, 113 bins). Rate: the
    highest bin with 0.167 <= f <= 0.5 of the 50 s spectrum (0.18-0.50 Hz in 0.02 Hz steps), no interpolation.
 4. The primary chunk's rate comes from the link that gave the chunk score. Own board: Room A tx 3, Room B tx 2,
    Room C tx 1, Entrance the highest link. Own-board AUC per room (still chunks' own board against the empty chunks'
    same board) is descriptive, not pre-registered.
 5. Permutation tests are one-sided (a shuffle counts when its AUC >= the observed one), 10,000 shuffles, each test
    with its own generator seeded 20261222; p = (hits + 1) / (n + 1).
 6. Detected = score strictly above np.percentile(the 18 empty scores, 95) (linear interpolation). The rate part of
    the pass rule holds only if at least one still chunk is detected and every detected rate is in [10, 25] per min.
 7. Packet loss of a link in a chunk = missing sequence numbers / (received + missing), from forward gaps (repeats
    and restarts ignored); a chunk's loss = the mean of its three links. Correlation: Spearman (average ranks), with
    a two-sided permutation p (10,000 shuffles).
 8. Wi-Fi state: "off" if a chunk lies wholly inside 00:28:18-00:51:08 or 00:59:13-02:04:00 (2026-12-22, UTC+3), "on"
    if wholly outside both, otherwise mixed (left out of both). Off: still chunks off against Empty test #33's chunks;
    on: still chunks on against #1's and #2's chunks.
 9. Secondary: raw |H| (no per-packet normalisation: the text says amplitude); band-pass keeps 0.1 <= f <= 0.6; PC1
    from the SVD of the 500 x 107 band-passed matrix (covariance, columns not scaled); its Hann periodogram is not
    detrended again; peak over 0.15 <= f <= 0.5, median over 0.1 <= f <= 0.6. Phase: packets with an exact zero on
    any usable subcarrier are left out; the line is fitted in k, LLTF (51 subcarriers) and HT-LTF (56) separately.
    Secondary rate = its peak frequency x 60. The pass rule is judged on the primary only.
"""
import json
import math
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
import corrections  # noqa: E402
import rawwin  # noqa: E402
import svgplot  # noqa: E402

IMG = ROOT / "docs/results/img"
LINKS = (1, 2, 3)
LINK_NAME = {1: "TX1 orange", 2: "TX2 white", 3: "TX3 yellow"}
OWN = {"Room A": 3, "Room B": 2, "Room C": 1}                 # the board at each room's door
HZ, CHUNK, HALF = 10.0, 50.0, 25.0
LOW, HIGH = (0.167, 0.5), (0.5, 5.0)                          # breathing band (10-30 per min), the rest up to Nyquist
DIFFS = (1, 2, 4, 8, 16)
SEC_PASS, SEC_PEAK = (0.1, 0.6), (0.15, 0.5)
RATE_OK = (10.0, 25.0)
UTC3 = timezone(timedelta(hours=3))
WIFI_OFF = (("2026-12-22 00:28:18", "2026-12-22 00:51:08"), ("2026-12-22 00:59:13", "2026-12-22 02:04:00"))
SEED, NPERM, EPS = 20261222, 10000, 1e-9
LL, HT = rawwin.GOOD[rawwin.GOOD < 52], rawwin.GOOD[rawwin.GOOD >= 52]
GROUPS = ("lying", "sitting", "standing (Part 1)", "standing on marks", "nobody home")


def ratio_pairs():
    """(m1, m2): positions in the 108-entry layout, same training field, m2 - m1 in DIFFS, index 26 never used."""
    return np.array([(m1, m1 + d) for lo, hi in ((0, 52), (52, 108)) for d in DIFFS
                     for m1 in range(lo, hi - d) if 26 not in (m1, m1 + d)])


PAIRS = ratio_pairs()


def pair_name(j):
    m1, m2 = PAIRS[j % len(PAIRS)]
    return f"{'LLTF' if m1 < 52 else 'HT'} k{rawwin.K108[m1]:+d}/k{rawwin.K108[m2]:+d} {'|R|' if j < len(PAIRS) else 'ang'}"


# ---- spectra
def freqs(n, hz=HZ):
    return np.arange(n // 2 + 1) * hz / n


def inband(f, lo, hi, lo_open=False):
    return ((f > lo + EPS) if lo_open else (f >= lo - EPS)) & (f <= hi + EPS)


def detrend(x):
    """Each column minus its least-squares straight line."""
    tt = np.arange(x.shape[0]) - (x.shape[0] - 1) / 2.0
    x = x - x.mean(0)
    return x - np.outer(tt, tt @ x / (tt @ tt))


def hann(n):
    return 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(n) / n)  # periodic Hann


def power(x):
    """|FFT|^2 of the detrended, Hann-windowed columns of x (n, P)."""
    return np.abs(np.fft.rfft(detrend(x) * hann(x.shape[0])[:, None], axis=0)) ** 2


def q_ratio(x):
    """Q per column: energy in the breathing band over energy in 0.5-5 Hz."""
    f, P = freqs(x.shape[0]), power(x)
    with np.errstate(divide="ignore", invalid="ignore"):
        return P[inband(f, *LOW)].sum(0) / P[inband(f, *HIGH, lo_open=True)].sum(0)


def grid_masked(t, z, ok, t0, t1, hz=HZ):
    """Mean per 1/hz bin of each column of z over the packets where ok; empty bins filled by linear interpolation
    (real and imaginary parts separately), as rawwin.grid. Returns (grid, share of bins with at least one packet)."""
    n = int(round((t1 - t0) * hz))
    idx = np.floor((t - t0) * hz).astype(int)
    inside = (idx >= 0) & (idx < n)
    s = np.zeros((n, z.shape[1]), z.dtype); c = np.zeros((n, z.shape[1]))
    np.add.at(s, idx[inside], np.where(ok[inside], z[inside], 0)); np.add.at(c, idx[inside], ok[inside])
    have = c > 0
    g = np.full(s.shape, np.nan, s.dtype); g[have] = s[have] / c[have]
    xs = np.arange(n)
    for j in np.where(~have.all(0))[0]:
        h = have[:, j]
        if h.sum() >= 2:
            fill = np.interp(xs[~h], xs[h], g[h, j].real)
            if np.iscomplexobj(g):
                fill = fill + 1j * np.interp(xs[~h], xs[h], g[h, j].imag)
            g[~h, j] = fill
    return g, float(have.any(1).mean())


# ---- the two methods, one link and one chunk
def primary_link(t, csi, t0):
    h1 = csi[:, PAIRS[:, 0]].astype(np.complex128); h2 = csi[:, PAIRS[:, 1]].astype(np.complex128)
    ok = h2 != 0
    R = np.where(ok, h1 / np.where(ok, h2, 1.0), 0.0)
    g, cov = grid_masked(t, R, ok, t0, t0 + CHUNK)
    sig = np.concatenate([np.abs(g), np.unwrap(np.angle(g), axis=0)], axis=1)    # (500, 936): |R| then angle R
    h = int(round(HALF * HZ))
    q1, q2 = q_ratio(sig[:h]), q_ratio(sig[h:])
    j = int(np.argmax(np.where(np.isfinite(q1), q1, -np.inf)))
    f, P = freqs(len(sig)), power(sig[:, j:j + 1])[:, 0]
    b = inband(f, *LOW)
    return {"score": float(q2[j]), "q1": float(q1[j]), "j": j, "rate": float(60.0 * f[b][np.argmax(P[b])]),
            "sig": sig[:, j].copy(), "cov": cov}


def pc1_score(t, x, t0):
    g, _ = rawwin.grid(t, x, t0, t0 + CHUNK, HZ)
    n = len(g); f = freqs(n)
    X = np.fft.rfft(detrend(g), axis=0); X[~inband(f, *SEC_PASS)] = 0
    y = np.fft.irfft(X, n=n, axis=0)
    u, s, _ = np.linalg.svd(y, full_matrices=False)
    P = np.abs(np.fft.rfft(u[:, 0] * s[0] * hann(n))) ** 2
    pk, md = inband(f, *SEC_PEAK), inband(f, *SEC_PASS)
    k = int(np.argmax(P[pk]))
    return float(P[pk][k] / np.median(P[md])), float(60.0 * f[pk][k])


def phase_residual(csi):
    """Per packet and training field: phase unwrapped across subcarriers (k order) minus its least-squares line in k."""
    out = []
    for cols in (LL, HT):
        ph = np.unwrap(np.angle(csi[:, cols].astype(np.complex128)), axis=1)
        kc = rawwin.K108[cols].astype(float); kc = kc - kc.mean()
        ph = ph - ph.mean(1, keepdims=True)
        out.append(ph - np.outer(ph @ kc / (kc @ kc), kc))
    return np.concatenate(out, axis=1)


def secondary_link(t, csi, t0):
    amp = np.abs(csi[:, rawwin.GOOD]).astype(np.float64)
    keep = (amp > 0).all(1)
    return {"amp": pc1_score(t, amp, t0), "phase": pc1_score(t[keep], phase_residual(csi[keep]), t0)}


def loss(seq):
    d = np.diff(seq); d = d[d > 0]
    lost = int((d - 1).sum())
    return lost / (len(seq) + lost)


# ---- statistics
def midranks(x):
    x = np.asarray(x, float); order = np.argsort(x, kind="mergesort"); xs = x[order]; r = np.empty(len(x)); i = 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and xs[j + 1] == xs[i]:
            j += 1
        r[order[i:j + 1]] = (i + j) / 2.0 + 1.0
        i = j + 1
    return r


def auc(pos, neg):
    pos, neg = np.asarray(pos, float), np.asarray(neg, float)
    return float(((pos[:, None] > neg[None]) + 0.5 * (pos[:, None] == neg[None])).mean())


def auc_perm(pos, neg, n=NPERM):
    """AUC (ties 0.5) and one-sided permutation p over n label shuffles (rank form, same AUC)."""
    pos, neg = np.asarray(pos, float), np.asarray(neg, float)
    r = midranks(np.concatenate([pos, neg])); a, b = len(pos), len(neg)
    stat = lambda s: (s - a * (a + 1) / 2.0) / (a * b)
    obs = stat(r[:a].sum())
    assert abs(obs - auc(pos, neg)) < 1e-9
    rng = np.random.default_rng(SEED)
    sims = stat(r[np.argsort(rng.random((n, a + b)), axis=1)[:, :a]].sum(1))
    return float(obs), (int((sims >= obs - 1e-12).sum()) + 1) / (n + 1)


def spearman(x, y, n=NPERM):
    rx, ry = midranks(x), midranks(y); rx, ry = rx - rx.mean(), ry - ry.mean()
    den = math.sqrt((rx @ rx) * (ry @ ry))
    if den == 0:
        return float("nan"), float("nan")
    obs = float(rx @ ry / den)
    rng = np.random.default_rng(SEED)
    sims = rx[np.argsort(rng.random((n, len(rx))), axis=1)] @ ry / den
    return obs, (int((np.abs(sims) >= abs(obs) - 1e-12).sum()) + 1) / (n + 1)


def binom_ge(k, n, p0):
    return sum(math.comb(n, i) * p0 ** i * (1 - p0) ** (n - i) for i in range(k, n + 1))


def roc(pos, neg):
    th = np.unique(np.concatenate([pos, neg]))[::-1]
    return [0.0] + [float((np.asarray(neg) >= v).mean()) for v in th], [0.0] + [float((np.asarray(pos) >= v).mean()) for v in th]


def to_png(svg):
    try:
        subprocess.run(["qlmanage", "-t", "-s", "1400", "-o", str(svg.parent), str(svg)], capture_output=True, timeout=60)
        out = svg.with_name(svg.name + ".png")
        if out.exists():
            out.rename(svg.with_suffix(".png")); return svg.with_suffix(".png")
    except Exception:
        pass
    return None


# ---- chunks
def build_chunks(side_path, side):
    corr = corrections.load(side_path)
    segs = [dict(g) for g in side["segments"] if not g.get("deleted")]
    relab = corrections.apply(segs, corr); gone = corrections.replaced(corr)
    off = [tuple(datetime.strptime(v, "%Y-%m-%d %H:%M:%S").replace(tzinfo=UTC3).timestamp() for v in w) for w in WIFI_OFF]
    def wifi(t0, t1):
        if any(a <= t0 and t1 <= b for a, b in off):
            return "off"
        return "on" if all(t1 <= a or t0 >= b for a, b in off) else "mixed"
    chunks = []
    for g in sorted(segs, key=lambda g: g["t_start"]):
        if g["kind"] == "teach" and g["id"] not in gone and g["activity"] in ("lying", "sitting", "standing"):
            grp = "standing on marks" if g.get("mark") else ("standing (Part 1)" if g["activity"] == "standing" else g["activity"])
            t0 = g["t_start"] + 10.0
            chunks.append({"key": ("s", g["id"]), "id": g["id"], "still": True, "group": grp, "room": g["place"],
                           "mark": g.get("mark"), "t0": t0, "t1": t0 + CHUNK,
                           "label": f"#{g['id']} {g['place']} {g.get('mark') or g['activity']}"})
        elif g["kind"] in ("baseline", "test") and g.get("activity") == "empty":
            for i in range(int((g["t_stop"] - g["t_start"] + 0.5) // CHUNK)):
                t0 = g["t_start"] + i * CHUNK
                chunks.append({"key": ("e", g["id"], i), "id": g["id"], "still": False, "group": "nobody home",
                               "room": None, "mark": None, "t0": t0, "t1": t0 + CHUNK,
                               "label": f"#{g['id']} {g['kind']} {int(i * CHUNK)}-{int((i + 1) * CHUNK)} s"})
    for c in chunks:
        c["wifi"] = wifi(c["t0"], c["t1"])
    return chunks, relab, gone


def hms(t):
    return datetime.fromtimestamp(t, UTC3).strftime("%H:%M:%S")


def main():
    t_run = time.time()
    side_path = Path(sys.argv[1]); side = json.loads(side_path.read_text())
    chunks, relab, gone = build_chunks(side_path, side)
    st, em = [c for c in chunks if c["still"]], [c for c in chunks if not c["still"]]
    cnt = Counter(c["group"] for c in chunks)
    print(f"Study 2: breathing-band presence. Session {side_path.name}; corrections: relabelled {sorted(relab)}, "
          f"replaced originals {sorted(gone)} out")
    print("chunks: " + ", ".join(f"{g} {cnt[g]}" for g in GROUPS) + f"; empty from #{sorted({c['id'] for c in em})}")
    print("Wi-Fi: " + ", ".join(f"{k} {v}" for k, v in sorted(Counter((c['still'], c['wifi']) for c in chunks).items())))
    assert (cnt["lying"] + cnt["sitting"] + cnt["standing (Part 1)"], cnt["standing on marks"], len(em)) == (18, 22, 18), cnt
    print(f"pairs a link: {len(PAIRS)} ({int((PAIRS[:, 0] < 52).sum())} LLTF, {int((PAIRS[:, 0] >= 52).sum())} HT-LTF), "
          f"{2 * len(PAIRS)} candidate signals")

    t_load = time.time()
    data = rawwin.load(side_path.parent / side["raw_file"], [(c["key"], c["t0"], c["t1"]) for c in chunks])
    print(f"raw windows loaded in {time.time() - t_load:.0f} s")
    for c in chunks:
        d = data[c["key"]]
        assert all(tx in d for tx in LINKS), c["label"]
        c["n"] = {tx: len(d[tx][0]) for tx in LINKS}
        c["loss"] = {tx: loss(d[tx][1]) for tx in LINKS}
        c["P"] = {tx: primary_link(d[tx][0], d[tx][2], c["t0"]) for tx in LINKS}
        c["S"] = {tx: secondary_link(d[tx][0], d[tx][2], c["t0"]) for tx in LINKS}
        c["best"] = max(LINKS, key=lambda tx: c["P"][tx]["score"])
        c["score"] = c["P"][c["best"]]["score"]; c["rate"] = c["P"][c["best"]]["rate"]
        c["own_tx"] = OWN.get(c["room"], c["best"]); c["own"] = c["P"][c["own_tx"]]["score"]
        c["amp"] = max(c["S"][tx]["amp"][0] for tx in LINKS); c["pha"] = max(c["S"][tx]["phase"][0] for tx in LINKS)
        c["amp_rate"] = max((c["S"][tx]["amp"] for tx in LINKS), key=lambda v: v[0])[1]
        c["mloss"] = float(np.mean(list(c["loss"].values())))
        data[c["key"]] = None
    print(f"computed in {time.time() - t_load:.0f} s")

    # ---- per chunk
    print("\nPer chunk: primary Q (last 25 s) per link TX1 / TX2 / TX3, the max link's chosen pair (Q on the first 25 s)"
          " and rate; secondary amplitude / phase (max link); packets lost (mean of links); grid coverage (min link)")
    for c in chunks:
        b = c["P"][c["best"]]
        print(f"  {c['label']:28s} {hms(c['t0'])} {c['group']:18s} wifi {c['wifi']:3s} | "
              + " ".join(f"{c['P'][tx]['score']:7.3f}" for tx in LINKS)
              + f" | TX{c['best']} {pair_name(b['j']):24s} Q1 {b['q1']:6.3f} rate {b['rate']:5.1f}/min | "
              f"sec {c['amp']:6.1f} {c['pha']:6.1f} | loss {100 * c['mloss']:4.1f} % | cov {min(c['P'][tx]['cov'] for tx in LINKS):.3f}")

    # ---- AUCs
    E = np.array([c["score"] for c in em])
    def row(name, sel, emp=em):
        out = []
        for key in ("score", "amp", "pha"):
            a, p = auc_perm([c[key] for c in sel], [c[key] for c in emp])
            out.append((a, p))
        print(f"  {name:34s} n {len(sel):2d} vs {len(emp):2d} | primary AUC {out[0][0]:.3f} p {out[0][1]:.4f} | "
              f"secondary amplitude {out[1][0]:.3f} p {out[1][1]:.4f} | phase {out[2][0]:.3f} p {out[2][1]:.4f}")
        return out
    print("\nROC AUC still vs nobody home (one-sided permutation p, 10,000 shuffles)")
    main_res = row("ALL still (primary result)", st)
    print(" per posture")
    for g in GROUPS[:4]:
        row(g, [c for c in st if c["group"] == g])
    print(" per room (Part 1 and Part 2 together)")
    for r in ("Room A", "Room B", "Room C", "Entrance"):
        row(r, [c for c in st if c["room"] == r])
    print(" Wi-Fi state (artifact check)")
    row("Wi-Fi off: still off vs #33", [c for c in st if c["wifi"] == "off"], [c for c in em if c["id"] == 33])
    row("Wi-Fi on: still on vs #1, #2", [c for c in st if c["wifi"] == "on"], [c for c in em if c["id"] in (1, 2)])
    row("all still vs Wi-Fi-off empties (#33)", st, [c for c in em if c["id"] == 33])

    # ---- own board
    print("\nOwn board (descriptive): primary score on the room's own board")
    for r, tx in OWN.items():
        a, p = auc_perm([c["P"][tx]["score"] for c in st if c["room"] == r], [c["P"][tx]["score"] for c in em])
        print(f"  {r} (TX{tx}) own-board score vs the empty chunks' TX{tx}: AUC {a:.3f} p {p:.4f}")
    rs = [c for c in st if c["room"] in OWN]
    k = sum(c["best"] == OWN[c["room"]] for c in rs)
    print(f"  room steps where the own board has the highest score: {k} of {len(rs)} ({100 * k / len(rs):.0f} %; chance 1/3, "
          f"binomial p(>= {k}) = {binom_ge(k, len(rs), 1 / 3):.4f})")
    for r in OWN:
        sub = [c for c in rs if c["room"] == r]
        print(f"    {r}: own board highest {sum(c['best'] == OWN[r] for c in sub)} of {len(sub)}; winning board "
              + ", ".join(f"TX{tx} {n}" for tx, n in sorted(Counter(c['best'] for c in sub).items())))
    print("    nobody home: winning board " + ", ".join(f"TX{tx} {n}" for tx, n in sorted(Counter(c['best'] for c in em).items())))

    # ---- detected rates
    thr = float(np.percentile(E, 95))
    det = [c for c in st if c["score"] > thr]
    inside = [c for c in det if RATE_OK[0] <= c["rate"] <= RATE_OK[1]]
    print(f"\nDetected still chunks (primary score > the empty chunks' 95th percentile {thr:.3f}): {len(det)} of {len(st)}")
    for c in sorted(det, key=lambda c: -c["score"]):
        print(f"  {c['label']:28s} {c['group']:18s} score {c['score']:.3f} (TX{c['best']}, {pair_name(c['P'][c['best']]['j'])}) "
              f"rate {c['rate']:.1f} per min")
    rates = [c["rate"] for c in det]
    if rates:
        print(f"  rates: {', '.join(f'{v:.1f}' for v in sorted(rates))}; median {np.median(rates):.1f}; "
              f"inside {RATE_OK[0]:g}-{RATE_OK[1]:g}: {len(inside)} of {len(det)}")
    sthr = float(np.percentile([c["amp"] for c in em], 95)); sdet = [c for c in st if c["amp"] > sthr]
    print(f"  secondary amplitude, for reference: {len(sdet)} of {len(st)} above its empty 95th percentile {sthr:.1f}; rates "
          + ", ".join(f"{c['amp_rate']:.1f}" for c in sorted(sdet, key=lambda c: c['amp_rate'])))

    # ---- artifact checks
    print("\nArtifact check 1: the chosen pair's peak frequency over 50 s (per min), nobody home")
    for c in em:
        print(f"  {c['label']:28s} wifi {c['wifi']:3s} max link TX{c['best']} {c['rate']:5.1f}  | per link: "
              + "  ".join(f"TX{tx} {pair_name(c['P'][tx]['j'])} {c['P'][tx]['rate']:5.1f}" for tx in LINKS))
    f50 = 60 * freqs(int(CHUNK * HZ))[inband(freqs(int(CHUNK * HZ)), *LOW)]
    for name, sel in (("nobody home", em), ("still", st)):
        h_max = Counter(round(c["rate"], 1) for c in sel); h_all = Counter(round(c["P"][tx]["rate"], 1) for c in sel for tx in LINKS)
        print(f"  histogram, {name} (rate per min: max link / all three links): "
              + " ".join(f"{v:.1f}:{h_max.get(round(v, 1), 0)}/{h_all.get(round(v, 1), 0)}" for v in f50 if h_all.get(round(v, 1), 0)))
    for name, sel in (("nobody home", em), ("still", st)):
        js = Counter(pair_name(c["P"][tx]["j"]) for c in sel for tx in LINKS)
        sig = Counter(pair_name(c["P"][tx]["j"]).split()[-1] for c in sel for tx in LINKS)
        print(f"  chosen signals, {name} (all links): {dict(sig)}; most repeated pairs: "
              + ", ".join(f"{k} x{n}" for k, n in js.most_common(4)))
    print("\nArtifact check 2: score against packet loss (Spearman, two-sided permutation p)")
    for name, sel in (("all 58 chunks", chunks), ("still", st), ("nobody home", em)):
        r, p = spearman([c["score"] for c in sel], [c["mloss"] for c in sel])
        print(f"  primary score vs mean loss, {name}: rho {r:+.3f} p {p:.4f}")
    r, p = spearman([c["P"][tx]["score"] for c in chunks for tx in LINKS], [c["loss"][tx] for c in chunks for tx in LINKS])
    print(f"  per link (58 x 3): link score vs the link's own loss: rho {r:+.3f} p {p:.4f}")
    for name, sel in (("still", st), ("nobody home", em)):
        L = np.array([c["mloss"] for c in sel]) * 100
        print(f"  loss, {name}: median {np.median(L):.2f} %, max {L.max():.2f} %; Wi-Fi on "
              f"{np.median([100 * c['mloss'] for c in sel if c['wifi'] == 'on'] or [np.nan]):.2f} % / off "
              f"{np.median([100 * c['mloss'] for c in sel if c['wifi'] == 'off'] or [np.nan]):.2f} % (medians)")
    print("Artifact check 3: Wi-Fi on vs off: see the AUC rows above.")

    # ---- pass rule
    a, p = main_res[0]
    ok_auc, ok_p, ok_rate = a >= 0.8, p < 0.01, bool(det) and len(inside) == len(det)
    print(f"\nPRE-REGISTERED PASS (primary): AUC {a:.3f} >= 0.8: {'yes' if ok_auc else 'no'}; p {p:.4f} < 0.01: "
          f"{'yes' if ok_p else 'no'}; detected rates inside 10-25 per min: {'yes' if ok_rate else 'no'} "
          f"({len(inside)} of {len(det)} detected) -> {'PASS' if ok_auc and ok_p and ok_rate else 'FAIL'}")
    for name, (sa, sp) in (("secondary amplitude", main_res[1]), ("secondary phase", main_res[2])):
        print(f"  {name}, for reference: AUC {sa:.3f} p {sp:.4f}")

    # ---- figures (default 760 px wide: qlmanage renders a 760 px viewport, wider SVGs lose their legend in the PNG)
    IMG.mkdir(parents=True, exist_ok=True)
    fig = svgplot.Fig(title="Study 2: still person vs nobody home (ROC)", xlim=(0, 1), ylim=(0, 1),
                      xlabel="false positive rate (share of the 18 empty chunks)",
                      ylabel="true positive rate (share of the 40 still chunks)")
    fig.line([0, 1], [0, 1], color="#AAAAAA", width=1, dash="4,4", label="chance")
    for key, col, name, (aa, pp) in (("score", "#009E73", "primary", main_res[0]), ("amp", "#0072B2", "amplitude PCA", main_res[1]),
                                     ("pha", "#D55E00", "phase PCA", main_res[2])):
        fx, ty = roc(np.array([c[key] for c in st]), np.array([c[key] for c in em]))
        fig.line(fx, ty, color=col, width=2.5, label=f"{name} ({aa:.2f})")
    for y, s in ((0.20, f"primary: CSI ratio, max link: AUC {main_res[0][0]:.3f}, p {main_res[0][1]:.4f}"),
                 (0.14, f"secondary (original text), max link: amplitude {main_res[1][0]:.3f}, phase {main_res[2][0]:.3f}"),
                 (0.08, "pre-registered pass: AUC >= 0.8, p < 0.01, rates 10-25 per min")):
        fig.text(0.98, y, s, size=10, anchor="end")
    p1 = IMG / "2026-12-21_s2_roc.svg"; fig.save(p1); to_png(p1)

    allv = [c["score"] for c in chunks]
    lo, hi = min(allv) / 1.6, max(allv) * 1.6
    fig = svgplot.Fig(title="Study 2, primary: breathing-band score per 50 s chunk", xlabel="group (still chunks coloured by room)",
                      ylabel="Q on the last 25 s, max of the three links (log)", xlim=(0.5, 5.5), ylim=(lo, hi), logy=True)
    rng = np.random.default_rng(SEED)
    for i, g in enumerate(GROUPS, start=1):
        sel = [c for c in chunks if c["group"] == g]
        for room in ("Room A", "Room B", "Room C", "Entrance", None):
            ss = [c for c in sel if c["room"] == room]
            if ss:
                fig.points(i + rng.uniform(-0.18, 0.18, len(ss)), [c["score"] for c in ss],
                           color=svgplot.PALETTE[room] if room else svgplot.PALETTE["empty"], r=4.5)
        m = float(np.median([c["score"] for c in sel]))
        fig.line([i - 0.3, i + 0.3], [m, m], color="#333333", width=2)
        fig.text(i, lo * (hi / lo) ** 0.03, g, size=10, anchor="middle")
    fig.line([0.5, 5.5], [thr, thr], color="#555555", width=1.5, dash="6,4")
    for room in ("Room A", "Room B", "Room C", "Entrance"):
        fig.legend.append((room, svgplot.PALETTE[room], "pt"))
    fig.legend += [("nobody home", svgplot.PALETTE["empty"], "pt"), ("group median", "#333333", "line"),
                   (f"empty P95 ({thr:.2f})", "#555555", "line")]
    p2 = IMG / "2026-12-21_s2_scores.svg"; fig.save(p2); to_png(p2)

    cs, ce = max(st, key=lambda c: c["score"]), max(em, key=lambda c: c["score"])
    h = int(round(HALF * HZ)); f25 = freqs(h); hb = inband(f25, *HIGH, lo_open=True)
    curves = []
    for c, col in ((cs, svgplot.PALETTE["still"]), (ce, svgplot.PALETTE["empty"])):
        b = c["P"][c["best"]]; x = b["sig"][:, None]
        for part, dash in ((x[h:], None), (x[:h], "5,4")):
            P = power(part)[:, 0]; curves.append((c, b, f25[1:], P[1:] / P[hb].sum(), col, dash))
    vals = np.concatenate([cv[3] for cv in curves]); vals = vals[vals > 0]
    ylo, yhi = float(np.percentile(vals, 1)) / 2, float(vals.max()) * 2
    fig = svgplot.Fig(title="Study 2: chosen pair's spectrum, top still vs top empty chunk",
                      xlabel="frequency (Hz, log scale)", ylabel="power / energy in 0.5-5 Hz (log scale)",
                      xlim=(0.04, 5.0), ylim=(ylo, yhi), logx=True, logy=True)
    fig.band(LOW[0], LOW[1], ylo, yhi, "#EAF4EA", label="0.167-0.5 Hz")
    for c, b, ff, P, col, dash in curves:
        fig.line(ff, np.maximum(P, ylo), color=col, width=1.5 if dash else 2.2, dash=dash,
                 label=f"#{c['id']} first 25 s, dashed" if dash else f"#{c['id']} {'still' if c['still'] else 'empty'}, last 25 s")
    frac = 0.95
    for c in (cs, ce):
        b = c["P"][c["best"]]
        for s in (f"{c['label']}: TX{c['best']} {pair_name(b['j'])}",
                  f"   Q {b['score']:.2f} (first 25 s {b['q1']:.2f}), rate {b['rate']:.1f} per min"):
            fig.text(0.62, ylo * (yhi / ylo) ** frac, s, size=10); frac -= 0.055
        frac -= 0.03
    p3 = IMG / "2026-12-21_s2_example_spectra.svg"; fig.save(p3); to_png(p3)
    for p in (p1, p2, p3):
        print(f"figure: {p.relative_to(ROOT)}" + (" (+ .png)" if p.with_suffix('.png').exists() else " (no PNG)"))
    print(f"runtime {time.time() - t_run:.0f} s")


if __name__ == "__main__":
    main()
