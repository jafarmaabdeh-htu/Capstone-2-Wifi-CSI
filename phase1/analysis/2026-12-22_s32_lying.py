"""S32 (exploratory; plan docs/results/2026-12-22_s32_plan.md, committed 478766a before any outcome): is lying within
reach, and with what? 2026-12-21's six lying steps against two nulls (N1: the six 5-minute nobody-home recordings of four
sessions, the user upstairs; N2: per link, the lying steps in the two other rooms), per link and best of three, for the
plain slow statistic, the smooth projection and the breathing measure beta (plain and projected); the upper bound of a
lying person's signal; the dB missing to J1b-z and V1 at one half and 80 %; the levers; 3DO's lying recordings as a
descriptive check of the breathing peak.

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-22_s32_lying.py AMPCACHE EXTCACHE
"""
import importlib.util, json, os, sys, zlib
from math import erf, sqrt
from multiprocessing import get_context
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import ampcache, corrections, extdata  # noqa: E402
_s = importlib.util.spec_from_file_location("sns", HERE / "score_next_session.py"); sns = importlib.util.module_from_spec(_s); sys.modules["sns"] = sns; _s.loader.exec_module(sns)
assert os.environ.get("CSI_PERFIELD") == "1", "run with CSI_PERFIELD=1 (per-field scaling, D-044)"
NAME = {1: "orange", 2: "white", 3: "yellow"}; OWN = {"Room A": 3, "Room B": 2, "Room C": 1}; ROOM_OF = {v: k for k, v in OWN.items()}
ST21 = "2026-12-21_223210"; LYING = {5: "Room B", 8: "Room C", 12: "Room A", 16: "Room B", 21: "Room A", 25: "Room C"}
N1 = [("2026-12-20_013941", 1), ("2026-12-20_020702", 2), ("2026-12-20_222340", 1), (ST21, 1), (ST21, 2), (ST21, 33)]
STAND = {4: "Room C", 20: "Room C", 24: "Room B", 29: "Room A", 30: "Room B", 31: "Room A"}      # 2026-12-21 standing, 120 s, not replaced
NSH = 500; BAND = (0.15, 0.40); NORM = (0.08, 2.0); Z = sns.J1_Z
STATS = ("slow", "proj", "beta_plain", "beta_proj"); LAG1 = ("slow", "proj")
LEVER = dict(height={"1.5 m": (10.8, 3.0), "2.0 m": (14.7, 3.0)}, back={"Room A": (4.6, 3.0), "Room B": (6.9, 3.0), "Room C": (8.2, 3.0)}, rate=(0.6, 0.9))
_C = {}


def seg_times(st):
    side = json.loads((ROOT / f"phase1/data/{st}_session.json").read_text()); rep = corrections.replaced(corrections.load(ROOT / f"phase1/data/{st}_session.json"))
    return {g["id"]: (g["t_start"], g["t_stop"]) for g in side["segments"] if not g.get("deleted") and g["id"] not in rep and g.get("t_start") is not None}


def beta(Y):
    n = len(Y)
    if n < 20: return np.nan
    w = np.hanning(n); P = np.abs(np.fft.rfft(Y * w[:, None], axis=0)) ** 2; f = np.fft.rfftfreq(n, sns.BLOCK_S)
    nm = P[(f > NORM[0]) & (f <= NORM[1])].mean(0); ok = nm > 0
    if not ok.any(): return np.nan
    avg = (P[:, ok] / nm[ok]).mean(1); band = (f >= BAND[0]) & (f <= BAND[1])
    return float(avg[band].max())


def measures(X):
    Hp = sns.highpass(X); Hq = sns.highpass(X @ sns.B3)
    return dict(slow=sns.lag1_mean(Hp), proj=sns.lag1_mean(Hq), beta_plain=beta(Hp), beta_proj=beta(Hq))


def rob(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    if not len(v): return np.nan, np.nan
    m = np.median(v); return float(m), float(1.4826 * np.median(np.abs(v - m)))


def work(job):
    """job: (key, stamp, tx, a, b, shuffles) -> (key, tx, values, shuffle median and spread per statistic)"""
    key, st, tx, a, b, nsh = job
    if st not in _C: _C[st] = ampcache.load(sys.argv[1], st)
    t, seq, rssi, amp = ampcache.window(_C[st], tx, a, b); X = sns.blocks(t, amp, a, b)
    if len(X) < 20: return key, tx, None, None
    v = measures(X); sh = None
    if nsh:
        rng = np.random.default_rng(zlib.crc32(repr((key, tx)).encode())); S = {k: [] for k in STATS}
        for _ in range(nsh):
            m = measures(X[rng.permutation(len(X))])
            for k in STATS: S[k].append(m[k])
        sh = {k: rob(S[k]) for k in STATS}
    return key, tx, v, sh


def mfun(r): return r / (1 - r)


def mp(stat, s0, d):
    """the person's part in signal-to-noise units: m additive for the lag-1 statistics, the excess itself for beta"""
    return mfun(s0 + d) - mfun(s0) if stat in LAG1 else d


def db(x): return 10 * np.log10(x) if np.isfinite(x) and x > 0 else np.nan


def fmt(x, w=6, p=1): return f"{x:+{w}.{p}f}" if np.isfinite(x) else " " * (w - 3) + "n/a"


LABEL = {100: "2 min", 240: "5 min (240 s)", 600: "10 min", 1200: "20 min", 1800: "30 min"}


def fa_rate(cut, s0, sp):
    """the empty house's chance to cross a cut, normal approximation with the null's median and robust spread"""
    if not (np.isfinite(cut) and np.isfinite(s0) and np.isfinite(sp) and sp > 0): return np.nan
    return 0.5 * (1 - erf((cut - s0) / sp / sqrt(2)))


def smallest(gs):
    """the smallest gap among candidates; a tuple (beta at 5-10 minutes: incoherent, coherent) is ranked by its coherent end"""
    key = lambda g: g[1] if isinstance(g, tuple) else g
    ok = [g for g in gs if np.isfinite(key(g))]
    return min(ok, key=key) if ok else np.nan


def main():
    T21 = seg_times(ST21); jobs = []
    for sid, room in LYING.items():
        t0 = T21[sid][0]
        for tx in (1, 2, 3):
            jobs.append((("ly100", sid), ST21, tx, t0 + 20, t0 + 120, NSH))
            for h, (a, b) in enumerate(((20, 70), (70, 120))): jobs.append((("ly50", sid, h), ST21, tx, t0 + a, t0 + b, NSH))
    for sid, room in STAND.items():
        t0 = T21[sid][0]
        for tx in (1, 2, 3): jobs.append((("st100", sid), ST21, tx, t0 + 20, t0 + 120, 0))
    for st, sid in N1:
        t0, t1 = seg_times(st)[sid]; assert t1 - t0 >= 299, (st, sid, t1 - t0)
        for tx in (1, 2, 3):
            for k, a in enumerate((60, 160)): jobs.append((("n100", st, sid, k), st, tx, t0 + a, t0 + a + 100, NSH))
            jobs.append((("n240", st, sid), st, tx, t0 + 60, t0 + 300, NSH))
            for k, a in enumerate((60, 110, 160, 210)): jobs.append((("n50", st, sid, k), st, tx, t0 + a, t0 + a + 50, NSH))
    t0b = T21[1][0]
    for k, a in enumerate(np.arange(60, 250 + 1e-6, 5)):
        for tx in (1, 2, 3): jobs.append((("v1", k), ST21, tx, t0b + a, t0b + a + 50, 0))
    with get_context("fork").Pool(8) as pool: res = pool.map(work, jobs, chunksize=4)
    V, SH = {}, {}
    for key, tx, v, sh in res:
        if v is None: print(f"note: {key} {NAME[tx]} has too few blocks; left out"); continue
        V.setdefault(key, {})[tx] = v
        if sh is not None: SH.setdefault(key, {})[tx] = sh
    keys = lambda kind: sorted(k for k in V if k[0] == kind)

    def vals(kind, link, stat, only=None):
        out = []
        for k in keys(kind):
            if only is not None and not only(k): continue
            d = V[k]
            if link == "best":
                x = [d[t][stat] for t in d if np.isfinite(d[t][stat])]; out.append(max(x) if len(x) == 3 else np.nan)
            else: out.append(d.get(link, {}).get(stat, np.nan))
        return np.array(out, float)

    def jcut(kind, link, stat, only=None):
        c = [SH[k][link][stat][0] + Z * SH[k][link][stat][1] for k in keys(kind) if (only is None or only(k)) and link in SH.get(k, {})]
        return float(np.mean(c)) if c else np.nan

    def jfa(kind, link, stat):
        z = [(V[k][link][stat] - SH[k][link][stat][0]) / max(SH[k][link][stat][1], 1e-12) for k in keys(kind) if link in SH.get(k, {})]
        return int(np.sum(np.array(z) > Z)), len(z)

    print("=" * 118); print("S32: is lying within reach? (exploratory; plan 478766a). Per-field scaling. m = r / (1 - r), additive over sources."); print("=" * 118)
    print(f"windows: lying 6 steps x 100 s (20-120 s) and x 2 halves of 50 s; N1 {len(keys('n100'))} x 100 s, {len(keys('n240'))} x 240 s, {len(keys('n50'))} x 50 s "
          f"(six 5-minute nobody-home recordings, from 60 s); V1's baseline windows {len(keys('v1'))} (2026-12-21 #1, 50 s every 5 s from 60 s); shuffles {NSH} per window")

    # ---------------------------------------------------------------- (0) the nulls' spread against window length
    print("\n(0) THE NULL'S SPREAD AGAINST THE WATCH TIME (N1, robust spread across windows; exponent alpha of spread ~ T^-alpha over 50/100/240 s)")
    ALPHA = {}
    for link in (1, 2, 3, "best"):
        for stat in STATS:
            sp = [rob(vals(k, link, stat))[1] for k in ("n50", "n100", "n240")]; med = [rob(vals(k, link, stat))[0] for k in ("n50", "n100", "n240")]
            ok = [i for i in range(3) if np.isfinite(sp[i]) and sp[i] > 0]
            a = -np.polyfit(np.log(np.array([50, 100, 240])[ok]), np.log(np.array(sp)[ok]), 1)[0] if len(ok) >= 2 else np.nan; ALPHA[(link, stat)] = a
            ln = NAME.get(link, "best of 3")
            print(f"  {ln:9s} {stat:10s}: median 50/100/240 s {med[0]:+.4f} / {med[1]:+.4f} / {med[2]:+.4f}; spread {sp[0]:.4f} / {sp[1]:.4f} / {sp[2]:.4f}; alpha {a:+.2f}")
    al = np.array([ALPHA[(l, s)] for l in (1, 2, 3) for s in LAG1 if np.isfinite(ALPHA[(l, s)])])
    A_MED, A_LO, A_HI = float(np.median(al)), float(np.min(al)), float(np.max(al))
    print(f"  lag-1 statistics, per link: alpha median {A_MED:.2f}, range {A_LO:.2f}-{A_HI:.2f} (white noise: 0.50); used to carry V1-style cuts to 10, 20, 30 minutes")
    print("  J1b-z false alarms on N1 windows (any z > 5), per link: " + "; ".join(f"{NAME[l]} " + ", ".join(f"{s} " + "/".join("{}/{}".format(*jfa(k, l, s)) for k in ("n50", "n100", "n240")) for s in STATS) for l in (1, 2, 3)) + "  (50 / 100 / 240 s)")

    # ---------------------------------------------------------------- (1) the signal and its upper bound
    print("\n(1) A LYING PERSON'S SIGNAL: excess over the null (mean of the room's lying windows minus the null median), one-sided 95 % upper bound;")
    print("    in dB of m for the lag-1 statistics (the person's part of r / (1 - r)), in dB of the excess over the floor for beta. 2-minute watch (100 s windows)")
    SIG = {}
    for room in ("Room A", "Room B", "Room C", "pooled"):
        for link in ((OWN[room], *[t for t in (1, 2, 3) if t != OWN[room]], "best") if room != "pooled" else ("own",)):
            for stat in STATS:
                for null in ("N1", "N2"):
                    if null == "N2" and room != "pooled" and link != OWN[room]: continue     # N2 is clean only for the room's own board
                    if room == "pooled":
                        dd, s0s, sgs, n0s = [], [], [], []
                        for r2 in ("Room A", "Room B", "Room C"):
                            tx = OWN[r2]; ly = vals("ly100", tx, stat, lambda k, r2=r2: LYING[k[1]] == r2)
                            nv = vals("n100", tx, stat) if null == "N1" else vals("ly100", tx, stat, lambda k, r2=r2: LYING[k[1]] != r2)
                            s0, sg = rob(nv); dd += list(ly - s0); s0s.append(s0); sgs.append(sg); n0s.append(np.isfinite(nv).sum())
                        s0, sg, n0, d = float(np.mean(s0s)), float(np.sqrt(np.mean(np.square(sgs)))), int(np.mean(n0s)), np.array(dd)
                    else:
                        d0 = vals("ly100", link, stat, lambda k: LYING[k[1]] == room)
                        nv = vals("n100", link, stat) if null == "N1" else vals("ly100", link, stat, lambda k: LYING[k[1]] != ROOM_OF[link])
                        s0, sg = rob(nv); n0 = int(np.isfinite(nv).sum()); d = d0 - s0
                    nl = int(np.isfinite(d).sum()); D = float(np.nanmean(d)); h = 1.645 * sg * np.sqrt(1 / nl + 1 / n0)
                    SIG[(room, link, stat, null)] = dict(s0=s0, sg=sg, D=D, up=D + h, lo=D - h, m=mp(stat, s0, D), mup=mp(stat, s0, D + h), mlo=mp(stat, s0, D - h), nl=nl, n0=n0)
            ln = lambda l: NAME.get(l, "best of 3" if l == "best" else "own boards")
        print(f"  {room}:")
        for link in ((OWN[room], *[t for t in (1, 2, 3) if t != OWN[room]], "best") if room != "pooled" else ("own",)):
            parts = []
            for stat in STATS:
                for null in ("N1", "N2"):
                    if (room, link, stat, null) not in SIG: continue
                    s = SIG[(room, link, stat, null)]
                    parts.append(f"{stat} {null}: excess {s['D']:+.3f} (null {s['s0']:+.3f}, spread {s['sg']:.3f}; n {s['nl']}/{s['n0']}) -> m_p {fmt(db(s['m']))} dB, bound {fmt(db(s['mup']))} dB" + (" [excess > 0 at 95 %]" if s["lo"] > 0 else ""))
            print(f"    {('own board ' if link == OWN.get(room) else '') + ln(link):22s}\n      " + "\n      ".join(parts))

    print("\n  per lying window, own board (2 minutes, 20-120 s): " + "; ".join(f"#{k[1]} {LYING[k[1]]} {NAME[OWN[LYING[k[1]]]]} slow {V[k][OWN[LYING[k[1]]]]['slow']:+.3f} proj {V[k][OWN[LYING[k[1]]]]['proj']:+.3f} beta_proj {V[k][OWN[LYING[k[1]]]]['beta_proj']:.2f}" for k in keys("ly100")))

    # ---------------------------------------------------------------- (2) the cuts and the gaps
    print("\n(2) THE dB MISSING: gap = 10 log10(m needed / m_p bound) for a probability of one half (the cut itself) and of 80 % (the cut + 0.84 x the null's spread).")
    print("    A lower bound: m_p's bound is an upper bound. 'n/a' = no positive bound or the cut lies at or under the null median. FA = the cut's false alarms on N1 windows.")
    GAP = {}; FA = {}

    def spread_at(link, stat, null, T):
        base = SIG_ROOMLESS[(link, stat, null)]
        if T <= 100: return base[1]
        s240 = rob(vals("n240", link, stat))[1] if null == "N1" else base[1] * (100 / 240) ** A_MED
        return s240 * (240 / T) ** A_MED if T > 240 else s240

    SIG_ROOMLESS = {}
    for link in (1, 2, 3, "best"):
        for stat in STATS:
            SIG_ROOMLESS[(link, stat, "N1")] = rob(vals("n100", link, stat))
            if link != "best": SIG_ROOMLESS[(link, stat, "N2")] = rob(vals("ly100", link, stat, lambda k: LYING[k[1]] != ROOM_OF[link]))

    def cut_j(room, link, stat, T):
        if T == 100: return jcut("ly100", link, stat, lambda k: LYING[k[1]] == room)
        c240 = np.mean([SH[k][link][stat][0] + Z * SH[k][link][stat][1] for k in keys("n240")])
        if T == 240: return float(c240)
        m240 = np.mean([SH[k][link][stat][0] for k in keys("n240")]); s240 = np.mean([SH[k][link][stat][1] for k in keys("n240")])
        if stat in LAG1: return float(m240 * 240 / T + Z * s240 * np.sqrt(240 / T))
        return float(m240 + Z * s240)                    # beta's shuffle null barely moves with T; the 240 s cut is kept

    def cut_v(link, stat, T):
        s0 = rob(vals("n100", link, stat))[0] if T <= 100 else rob(vals("n240", link, stat))[0]
        return s0 + 5 * spread_at(link, stat, "N1", T)

    def gap(room, link, stat, null, cut, T):
        S = SIG[(room, link, stat, null)]; s0 = S["s0"]
        sT = spread_at(link, stat, null, T); s0T = s0 if T <= 100 or null == "N2" else rob(vals("n240", link, stat))[0]
        up = S["mup"] if stat in LAG1 else S["up"]
        if stat not in LAG1 and T > 100: up = (S["up"] * (T / 100) ** 0.5, S["up"] * (T / 100) ** 1.0)
        out = []
        for extra in (0.0, 0.84 * sT):
            if not np.isfinite(cut) or cut <= s0T: out.append(np.nan); continue
            need = mp(stat, s0T, cut + extra - s0T)
            if isinstance(up, tuple): out.append(tuple(db(need / u) if u > 0 else np.nan for u in up))
            else: out.append(db(need / up) if up > 0 else np.nan)
        return out

    def g2s(g):
        if isinstance(g, tuple): return f"{fmt(g[1], 5)}..{fmt(g[0], 5)}"
        return fmt(g, 5)

    for room in ("Room A", "Room B", "Room C"):
        own = OWN[room]; print(f"  {room} (own board {NAME[own]}):")
        for stat in STATS:
            for null in ("N1", "N2"):
                line = []
                for T in (100, 240, 600):
                    gj = gap(room, own, stat, null, cut_j(room, own, stat, T), T); gv = gap(room, own, stat, null, cut_v(own, stat, T), T)
                    GAP[(room, "own", stat, null, "J", T)] = gj; GAP[(room, "own", stat, null, "V", T)] = gv
                    sT = spread_at(own, stat, null, T); s0T = SIG[(room, own, stat, null)]["s0"] if T <= 100 or null == "N2" else rob(vals("n240", own, stat))[0]
                    FA[(room, stat, null, "J", T)] = fa_rate(cut_j(room, own, stat, T), s0T, sT); FA[(room, stat, null, "V", T)] = fa_rate(cut_v(own, stat, T), s0T, sT)
                    line.append(f"{LABEL[T]}: J1b-z {g2s(gj[0])}/{g2s(gj[1])} (FA {FA[(room, stat, null, 'J', T)]:.2f}), V1-style {g2s(gv[0])}/{g2s(gv[1])}")
                print(f"    own, {stat:10s} vs {null}: " + " | ".join(line))
            best_j = []
            for T in (100, 240, 600):
                g = [gap(room, l, stat, "N1", cut_j(room, l, stat, T), T) for l in (1, 2, 3)]
                pick = lambda i: smallest([x[i] for x in g])
                GAP[(room, "best", stat, "N1", "J", T)] = (pick(0), pick(1)); best_j.append(f"{LABEL[T]} {g2s(pick(0))}/{g2s(pick(1))}")
            print(f"    best link (the smallest J1b-z gap of the three), {stat:10s} vs N1: " + " | ".join(best_j))
    print("  POINT ESTIMATES (lag-1 statistics, own board, 2 minutes): the gap at the excess itself where it is positive (one half / 80 %), next to the bound's gap")
    for room in ("Room A", "Room B", "Room C"):
        own = OWN[room]; parts = []
        for stat in LAG1:
            for null in ("N1", "N2"):
                S = SIG[(room, own, stat, null)]
                for cut, cv in (("J1b-z", cut_j(room, own, stat, 100)), ("V1-style", cut_v(own, stat, 100))):
                    sT = spread_at(own, stat, null, 100); need = [mp(stat, S["s0"], cv + e - S["s0"]) for e in (0.0, 0.84 * sT)]
                    pe = [db(n_ / S["m"]) if S["m"] > 0 and n_ > 0 else np.nan for n_ in need]
                    parts.append(f"{stat} {null} {cut} {fmt(pe[0], 5)}/{fmt(pe[1], 5)}")
        print(f"    {room}: " + "; ".join(parts) + "  ('n/a' = the excess is not above zero: no signal to scale)")
    print("  (beta at 5 and 10 minutes: 'coherent..incoherent' breathing, the person's excess growing as T^1 or T^0.5 from 100 s; FA = the empty house's estimated chance to cross the J1b-z cut, normal approximation)")

    # registered V1: best of three, plain slow statistic, 50 s windows, 2026-12-21's baseline
    print("\n  REGISTERED V1 (plain slow statistic, best of three, 50 s windows; thresholds from 2026-12-21's baseline #1, 50 s every 5 s from 60 s):")
    v1b = vals("v1", "best", "slow"); m0, s0p = rob(v1b); thr = m0 + 5 * s0p
    for room in ("Room A", "Room B", "Room C"):
        ly = vals("ly50", "best", "slow", lambda k: LYING[k[1]] == room); n50 = vals("n50", "best", "slow"); sN, gN = rob(n50)
        D = float(np.nanmean(ly)) - sN; h = 1.645 * gN * np.sqrt(1 / np.isfinite(ly).sum() + 1 / np.isfinite(n50).sum()); mu = mp("slow", sN, D + h)
        g50 = db(mp("slow", sN, thr - sN) / mu) if mu > 0 and thr > sN else np.nan; g80 = db(mp("slow", sN, thr + 0.84 * gN - sN) / mu) if mu > 0 and thr > sN else np.nan
        GAP[(room, "V1reg")] = (g50, g80)
        print(f"    {room}: threshold {thr:+.4f} (baseline median {m0:+.4f}, spread {s0p:.4f}); lying 50 s windows above it {int(np.sum(ly > thr))} of {np.isfinite(ly).sum()}; "
              f"excess over N1's 50 s windows {D:+.4f}, bound m_p {fmt(db(mu))} dB; gap {fmt(g50, 5)} / {fmt(g80, 5)} dB (one half / 80 %); N1 50 s windows above it {int(np.sum(n50 > thr))} of {np.isfinite(n50).sum()}")

    # ---------------------------------------------------------------- (3) the levers
    print("\n(3) THE LEVERS, one by one (dB on the person's signal or the cut), with their trust ranges")
    print(f"  antenna height (S30's model, lying on the 0.7 m bed): 1.5 m {LEVER['height']['1.5 m'][0]:+.1f} dB, 2.0 m {LEVER['height']['2.0 m'][0]:+.1f} dB (each +-3 dB at best)")
    ref = None
    for hp_ in (0.75, 2.0):
        for ha in (1.0, 2.0):
            v = []
            for d in (2.5, 3.0, 4.0):
                e_t = np.arctan2(abs(ha - 0.9), d); e_r = np.arctan2(abs(hp_ - 0.9), 5.0); v.append(20 * np.log10(np.sin(e_t) + np.sin(e_r)) - 20 * np.log10(np.hypot(d, ha - 0.9)))
            g = float(np.mean(v)); ref = g if ref is None else ref
            print(f"    extra (not asked; S30's formula): board {ha:.1f} m, pink {hp_:.2f} m -> {g - ref:+.1f} dB against board 1.0 m, pink 0.75 m")
    print("  pink about 3 m straight back (S30, own board, room average, walking geometry): " + ", ".join(f"{r} {v[0]:+.1f}" for r, v in LEVER["back"].items()) + " dB (each +-3 dB)")
    print(f"  125 packets a second on all boards (S20's slopes 0.64-0.93 of 10 log10 1.25): +{LEVER['rate'][0]:.1f} to +{LEVER['rate'][1]:.1f} dB")
    print("  longer watch, lag-1 statistics, own board, against N1 (gain = the 2-minute gap minus the gap at T):")
    WATCH = {}
    for room in ("Room A", "Room B", "Room C"):
        own = OWN[room]; parts = []
        for stat in LAG1:
            for T in (600, 1200, 1800):
                gj0 = gap(room, own, stat, "N1", cut_j(room, own, stat, 100), 100)[0]; gjT = gap(room, own, stat, "N1", cut_j(room, own, stat, T), T)[0]
                gv0 = gap(room, own, stat, "N1", cut_v(own, stat, 100), 100)[0]; gvT = gap(room, own, stat, "N1", cut_v(own, stat, T), T)[0]
                WATCH[(room, stat, T)] = (gj0 - gjT, gv0 - gvT); parts.append(f"{stat} {T // 60} min: J1b-z {fmt(gj0 - gjT, 4)}, V1-style {fmt(gv0 - gvT, 4)}")
        print(f"    {room}: " + "; ".join(parts))
    print(f"    (the V1-style cut uses the measured alpha {A_MED:.2f}; at alpha {A_LO:.2f} or {A_HI:.2f} the 10-minute gain would be "
          f"{2 * 5 * np.log10(6) * A_LO:+.1f} or {2 * 5 * np.log10(6) * A_HI:+.1f} dB for a small signal, against +{5 * np.log10(6):.1f} dB at 0.5... from 100 s)")
    print("  the three boards combined (z summed / sqrt 3), from 2026-12-21's standing steps (same person and places, another motion): 10 log10((m_own + m_o1 + m_o2) / (sqrt 3 m_own))")
    COMB = {}
    for room in ("Room A", "Room B", "Room C"):
        own = OWN[room]; out = []
        for stat in LAG1:
            gs = []
            for k in keys("st100"):
                if STAND[k[1]] != room: continue
                m = {}
                for tx in (1, 2, 3):
                    s0 = rob(vals("n100", tx, stat))[0]; m[tx] = max(mp(stat, s0, V[k][tx][stat] - s0), 0.0)
                if m[own] > 0: gs.append(db(sum(m.values()) / (np.sqrt(3) * m[own])))
            COMB[(room, stat)] = float(np.median(gs)) if gs else np.nan; out.append(f"{stat} {', '.join(fmt(x, 4) for x in gs)} (median {fmt(COMB[(room, stat)], 4)})")
        print(f"    {room}: " + "; ".join(out) + " dB; range -2.4 (own board alone) to +2.4 (all equal), wider where another board sees the room better than its own")

    # combined, against the gaps
    print("\n  COMBINED (height 2.0 m + pink 3 m back + boards combined + 125 a second), central [low, high], against the own board's smallest usable gap (cuts the empty house crosses in more than 1 of 12 windows left out):")
    for room in ("Room A", "Room B", "Room C"):
        for stat in LAG1:
            c = LEVER["height"]["2.0 m"][0] + LEVER["back"][room][0] + COMB[(room, stat)] + np.mean(LEVER["rate"])
            cb = COMB[(room, stat)]; lo = LEVER["height"]["2.0 m"][0] - 3 + LEVER["back"][room][0] - 3 + min(-2.4, cb) + LEVER["rate"][0]; hi = LEVER["height"]["2.0 m"][0] + 3 + LEVER["back"][room][0] + 3 + max(2.4, cb) + LEVER["rate"][1]
            parts = []
            for T in (100, 240, 600, 1200, 1800):
                gs = []
                for null in ("N1", "N2"):
                    for cut in ("J", "V"):
                        if (room, "own", stat, null, cut, T) in GAP: gs.append(GAP[(room, "own", stat, null, cut, T)])
                usable = []
                for null in ("N1", "N2"):
                    for cut in ("J", "V"):
                        if T >= 1200:
                            if null == "N2": continue
                            cv = cut_j(room, OWN[room], stat, T) if cut == "J" else cut_v(OWN[room], stat, T); g = gap(room, OWN[room], stat, null, cv, T)
                            f = fa_rate(cv, rob(vals("n240", OWN[room], stat))[0], spread_at(OWN[room], stat, null, T))
                        else:
                            g = GAP.get((room, "own", stat, null, cut, T)); f = FA.get((room, stat, null, cut, T), np.nan)
                        if g is not None and (not np.isfinite(f) or f <= 1 / 12): usable.append(g)
                g50 = smallest([g[0] for g in usable]); g80 = smallest([g[1] for g in usable])
                verdict = "n/a" if not np.isfinite(g80) else ("possibly within reach (low end above the 80 % gap)" if lo > g80 else ("out of reach (high end below the half gap)" if np.isfinite(g50) and hi < g50 else "not excluded"))
                parts.append(f"{LABEL[T]} gaps {fmt(g50, 5)}/{fmt(g80, 5)} -> {verdict}")
            print(f"    {room} {stat:5s}: levers {c:+.1f} [{lo:+.1f}, {hi:+.1f}] dB; " + "; ".join(parts))

    # ---------------------------------------------------------------- 3DO, descriptive
    print("\n(4) 3DO's lying recordings, descriptive (a person on the floor between two directional antennas, through a wall): beta and its peak frequency")
    data = ROOT / "data/external/3DO/unzipped/3DO"; recs = sorted(data.glob("d*/*/csiposreg.csv")); res = {"lying": {50: [], 120: []}, "nobody": {50: [], 120: []}}; fpk = []
    for p in recs:
        kind = {"b": "nobody", "l": "lying"}.get(p.parent.name[0])
        if kind is None: continue
        d = extdata.cached(p, sys.argv[2]); csi = d["csi"]; ok = (np.abs(csi[:, :52]).mean(1) > 0) & (np.abs(csi[:, 52:]).mean(1) > 0)
        t, amp, cls = d["t"][ok], sns.perfield(csi[ok]), d["cls"][ok]; want = 3 if kind == "lying" else 0; sel = cls == want
        if sel.sum() < 2000: continue
        ts = t[sel]; a0 = ts[0] + (10 if kind == "lying" else 60)
        for T in (50, 120):
            a = a0
            while a + T <= ts[-1]:
                X = sns.blocks(ts, amp[sel], a, a + T)
                if len(X) >= 20:
                    Hp = sns.highpass(X); Hq = sns.highpass(X @ sns.B3); res[kind][T].append((beta(Hp), beta(Hq)))
                    if kind == "lying" and T == 120:
                        n = len(Hq); w = np.hanning(n); P = np.abs(np.fft.rfft(Hq * w[:, None], axis=0)) ** 2; f = np.fft.rfftfreq(n, 0.25)
                        P = (P / P[(f > 0.08) & (f <= 2.0)].mean(0)).mean(1); b = (f >= 0.15) & (f <= 0.40); fpk.append(float(f[b][np.argmax(P[b])]))
                a += T
    for T in (50, 120):
        L = np.array(res["lying"][T]); N = np.array(res["nobody"][T])
        if len(L) and len(N):
            print(f"  {T:3d} s windows: lying {len(L)}, beta plain median {np.median(L[:, 0]):.2f} / projected {np.median(L[:, 1]):.2f}; nobody {len(N)}, {np.median(N[:, 0]):.2f} / {np.median(N[:, 1]):.2f}; "
                  f"excess (projected) {np.median(L[:, 1]) - np.median(N[:, 1]):+.2f}")
    if fpk: print(f"  peak frequency in lying 120 s windows (projected): " + ", ".join(f"{x:.3f}" for x in sorted(fpk)) + " Hz")
    if all(len(res[k][T]) for k in res for T in (50, 120)):
        e50 = np.median(np.array(res["lying"][50])[:, 1]) - np.median(np.array(res["nobody"][50])[:, 1]); e120 = np.median(np.array(res["lying"][120])[:, 1]) - np.median(np.array(res["nobody"][120])[:, 1])
        if e50 > 0 and e120 > 0: print(f"  growth of the projected excess from 50 to 120 s: exponent {np.log(e120 / e50) / np.log(120 / 50):.2f} (1 = coherent, 0.5 = incoherent)")


if __name__ == "__main__":
    main()
