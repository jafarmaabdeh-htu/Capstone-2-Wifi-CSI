"""S14 (why the distance measure stops growing near the board) and S15 (the whole chain with two distance classes);
exploratory, POST HOC; plan docs/results/2026-12-25_s14_near_the_board_plan.md (8feaf0c), committed before any of their
numbers.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-25_s14_s15.py 14|15
"""
import importlib.util, json, math, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m); return m
S9 = _load("s9", HERE / "2026-12-25_s9_part1_dig2.py"); S8, ts, sns = S9.S8, S9.ts, S9.sns
import corrections  # noqa: E402
OWN, ROOM_OF, NAME, mdb = S9.OWN, S9.ROOM_OF, S9.NAME, S9.mdb


# ------------------------------------------------------------------ per-packet RSSI and level series
def raw_arrays(raw_path):
    T, X, Q, R = [], [], [], []
    with open(raw_path, "rb") as fh:
        for line in fh:
            sp = line.find(b" ")
            if sp < 0 or line[sp + 1:sp + 3] != b"C,": continue
            try: t = float(line[:sp]); p = line[sp + 1:].split(b",", 6); tx, sq, rv = int(p[1]), int(p[2]), int(p[4])
            except Exception: continue
            T.append(t); X.append(tx); Q.append(sq); R.append(rv)
    return np.array(T), np.array(X), np.array(Q, dtype=np.int64), np.array(R, float)


def rssi_for(arr, tx, seq, a, b):
    T, X, Q, R = arr; m = (X == tx) & (T >= a - 1.0) & (T < b + 1.0); d = {}
    for q, r in zip(Q[m], R[m]):
        if q not in d: d[int(q)] = r
    return np.array([d.get(int(q), np.nan) for q in seq])


def series(d, arr, tx, A, B):
    """per packet inside [A, B): seq, scaled amplitude, RSSI, raw level per field and overall (dB)"""
    t, seq, amp, csi = ts.sel(d, A, B)
    G = np.abs(csi[:, sns.GOOD]).astype(np.float64) ** 2
    raw = 10 * np.log10(np.maximum(G.mean(1), 1e-12)); f0 = 10 * np.log10(np.maximum(G[:, sns.LF == 0].mean(1), 1e-12)); f1 = 10 * np.log10(np.maximum(G[:, sns.LF == 1].mean(1), 1e-12))
    return seq, amp, rssi_for(arr, tx, seq, A, B), raw, f0, f1


def fine_level(rssi, raw):
    """raw level + c(RSSI), c(R) = median of (R - raw) over the packets with that RSSI value (per recording and link)"""
    out = np.full(len(raw), np.nan); ok = np.isfinite(rssi)
    for R in np.unique(rssi[ok]):
        m = rssi == R; out[m] = raw[m] + np.median(R - raw[m])
    return out


def win_stats(x, seq, L=sns.FAST_PKTS, step=sns.FAST_STEP, k=1):
    """per 200-packet window of a 1-D series: SD (mean removed) and the lag-k autocorrelation built like the fast statistic
    (mean and linear trend removed, pairs exactly k sequence numbers apart); medians over the windows"""
    n = len(seq); sds, rs = [], []
    for s0 in range(0, n - L + 1, step):
        xx = x[s0:s0 + L].astype(np.float64); q = seq[s0:s0 + L].astype(np.float64)
        if not np.all(np.isfinite(xx)): xx = np.where(np.isfinite(xx), xx, np.nanmedian(xx))
        sds.append(float(np.std(xx)))
        tt = q - q.mean(); y = xx - xx.mean(); y = y - tt * (np.dot(tt, y) / max(np.dot(tt, tt), 1e-9)); v = np.mean(y ** 2)
        pairs = [(i, j) for i, j in zip(range(L), range(k, L)) if seq[s0 + j] - seq[s0 + i] == k] if k > 1 else [(i, i + 1) for i in range(L - 1) if seq[s0 + i + 1] - seq[s0 + i] == 1]
        if len(pairs) < sns.FAST_MIN_PAIRS or v <= 0: continue
        a = np.array(pairs); rs.append(float(np.mean(y[a[:, 0]] * y[a[:, 1]]) / v))
    return (float(np.median(sds)) if sds else np.nan), (float(np.median(rs)) if rs else np.nan)


def lagk_scaled(amp, seq, k, L=sns.FAST_PKTS, step=sns.FAST_STEP):
    """the scaled series' lag-k autocorrelation, built like the fast statistic (mean over subcarriers, median over windows)"""
    n = len(seq); out = []
    for s0 in range(0, n - L + 1, step):
        X = amp[s0:s0 + L].astype(np.float64); q = seq[s0:s0 + L].astype(np.float64); tt = q - q.mean()
        X = X - X.mean(0); X = X - np.outer(tt, (tt @ X) / max(tt @ tt, 1e-9)); var = (X ** 2).mean(0)
        sq = seq[s0:s0 + L]; idx = np.searchsorted(sq, sq + k); ok = (idx < L)
        ok[ok] = sq[idx[ok]] == sq[ok] + k
        if ok.sum() < sns.FAST_MIN_PAIRS: continue
        i = np.where(ok)[0]; j = idx[ok]; out.append(float(np.mean(np.mean(X[i] * X[j], 0) / np.maximum(var, 1e-12))))
    return float(np.median(out)) if out else np.nan


def two_sep(rows, key, room):
    a = [r[key] for r in rows if r["room"] == room and r["mark"] == "1"]; b = [r[key] for r in rows if r["room"] == room and r["mark"] == "2"]
    sd = math.sqrt((np.var(a, ddof=1) + np.var(b, ddof=1)) / 2) if len(a) > 1 and len(b) > 1 else np.nan
    return (np.mean(a) - np.mean(b)) / sd if sd and np.isfinite(sd) and sd > 0 else np.nan


def combined(Lv, fv, Lcut, fcut): return "1" if Lv > Lcut else ("3" if fv < fcut else "2")


def part_14():
    M, side_p, side = S9.session(); steps = M["steps"]; bid = M["baseline"]
    ids = sorted({i for s, i in steps.items() if s.startswith("DM") and s[2].isdigit()} | {steps[s] for s in ("DM_E1", "DM_E2", "PM_E")} | {bid})
    segs, data, _ = ts.load(side_p, ids); rows = S8.dm_rows(segs, data, steps); arr = raw_arrays(side_p.with_name(side["raw_file"])); Rm = S9.step_rssi(side, side_p)
    print("S14. NEAR THE BOARD (exploratory, POST HOC; plan 8feaf0c). Own board, DM's moving 10-55 s; 200-packet windows, step 50, medians")
    for r in rows:
        g = segs[r["seg"]]; tx = OWN[r["room"]]; d = data[r["seg"]][tx]; A, B = g["t_start"] + 10.0, g["t_start"] + 55.0
        seq, amp, rssi, raw, f0, f1 = series(d, arr, tx, A, B); fine = fine_level(rssi, raw)
        r["rho"] = [lagk_scaled(amp, seq, k) for k in (1, 2, 3)]
        r["sd_rssi"], r["L1"] = win_stats(rssi, seq); r["sd_raw"], r["Lraw"] = win_stats(raw, seq); r["sd_fine"], r["L2"] = win_stats(fine, seq)
        r["P"] = Rm.get(r["seg"], {}).get(tx, np.nan)
        r["other_L1"] = {}
        for o in (1, 2, 3):
            if o == tx or o not in data[r["seg"]]: continue
            seq_o = ts.sel(data[r["seg"]][o], A, B)[1]; r["other_L1"][o] = win_stats(rssi_for(arr, o, seq_o, A, B), seq_o)[1]
        f = fine[np.isfinite(fine)] - np.nanmean(fine)
        if len(f) > 100:
            spec = np.abs(np.fft.rfft(f - np.polyval(np.polyfit(np.arange(len(f)), f, 1), np.arange(len(f))))) ** 2; fr = np.fft.rfftfreq(len(f), 1 / 100.0); m = (fr > 0.2) & (fr < 10)
            r["peak_hz"] = float(fr[m][np.argmax(spec[m])])
        else: r["peak_hz"] = np.nan
    print("\n0. THE SHAPE: the scaled series' lag-k autocorrelation (k = 1, 2, 3) and the ratios, mean per room and mark")
    for room in ("Room A", "Room B", "Room C"):
        cells = []
        for m in "123":
            x = [r["rho"] for r in rows if r["room"] == room and r["mark"] == m]; mu = np.mean(x, axis=0)
            cells.append(f"mark {m}: rho {mu[0]:.3f} / {mu[1]:.3f} / {mu[2]:.3f}, rho2/rho1 {mu[1] / mu[0]:.2f}, rho3/rho1 {mu[2] / mu[0]:.2f}")
        print(f"  {room}: " + "; ".join(cells))
    print("\n(a) THE LEVEL SERIES per step: SD in dB and lag-1 (median over 200-packet windows); RSSI, raw level, fine level; the fast level beside")
    for room in ("Room A", "Room B", "Room C"):
        for r in [x for x in rows if x["room"] == room]:
            print(f"  {r['step']:8s} fast {r['level']:.3f} | RSSI SD {r['sd_rssi']:.2f} L1 {r['L1']:+.3f} | raw SD {r['sd_raw']:.2f} lag-1 {r['Lraw']:+.3f} | fine SD {r['sd_fine']:.2f} L2 {r['L2']:+.3f} | "
                  f"other boards' L1 " + ", ".join(f"{NAME[o]} {v:+.3f}" for o, v in r["other_L1"].items()) + f" | fine-level peak {r['peak_hz']:.2f} Hz | RSSI {r['P']:.0f}")
    print("  means per room and mark (fast level | RSSI SD, L1 | fine SD, L2):")
    for room in ("Room A", "Room B", "Room C"):
        print(f"    {room}: " + "; ".join(f"mark {m}: {np.mean([r['level'] for r in rows if r['room'] == room and r['mark'] == m]):.3f} | {np.mean([r['sd_rssi'] for r in rows if r['room'] == room and r['mark'] == m]):.2f}, "
                                      f"{np.mean([r['L1'] for r in rows if r['room'] == room and r['mark'] == m]):+.3f} | {np.mean([r['sd_fine'] for r in rows if r['room'] == room and r['mark'] == m]):.2f}, "
                                      f"{np.mean([r['L2'] for r in rows if r['room'] == room and r['mark'] == m]):+.3f}" for m in "123"))
    print("  the null (Empty tests from 60 s): own boards' RSSI SD and L1, fine SD and L2")
    for s in ("DM_E1", "DM_E2", "PM_E"):
        i = steps[s]; g = segs[i]; cells = []
        for tx in (1, 2, 3):
            seq, amp, rssi, raw, f0, f1 = series(data[i][tx], arr, tx, g["t_start"] + 60.0, g["t_stop"]); fine = fine_level(rssi, raw)
            a, b = win_stats(rssi, seq); c, e = win_stats(fine, seq); cells.append(f"{NAME[tx]} RSSI SD {a:.2f} L1 {b:+.3f}, fine SD {c:.2f} L2 {e:+.3f}")
        print(f"    {s}: " + "; ".join(cells))
    print("  mean peak frequency of the own board's fine level per mark (walking cadence of side steps about 1-2 Hz): " + "; ".join(
        f"{room[-1]}: " + ", ".join(f"m{m} {np.nanmean([r['peak_hz'] for r in rows if r['room'] == room and r['mark'] == m]):.2f}" for m in "123") for room in ("Room A", "Room B", "Room C")))
    # (b)-(c) the estimators and the fair tests
    print("\n(b)-(c) THE ESTIMATORS AND THE FAIR TESTS (combined rule: very close if L above its cut, else the fast level decides close or far)")
    before = json.loads(ts.BEFORE.read_text())["circles"]
    old = ts.OLD; s21 = json.loads(old.read_text()); rep = corrections.replaced(corrections.load(old))
    cand = [g for g in s21["segments"] if not g.get("deleted") and g.get("mark") and g["id"] not in rep and g.get("place") in OWN]
    sg, dt, _ = ts.load(old, [g["id"] for g in cand]); arr21 = raw_arrays(old.with_name(s21["raw_file"])); c21 = defaultdict(dict)
    for g0 in sorted(cand, key=lambda x: x["t_start"]):
        g = sg[g0["id"]]
        if g.get("activity") != "walking": continue
        tx = OWN[g["place"]]; A, B = g["t_start"] + 10.0, g["t_start"] + 55.0; seq, amp, rssi, raw, _, _ = series(dt[g["id"]][tx], arr21, tx, A, B)
        c21[g["place"]][g["mark"][1]] = dict(level=before[g["place"][-1]][g["mark"][1]]["fast"], L1=win_stats(rssi, seq)[1], L2=win_stats(fine_level(rssi, raw), seq)[1])
    for key in ("L1", "L2"):
        print(f"\n  {key}:")
        kk = nn = 0; per = Counter(); tot = Counter()
        for room in ("Room A", "Room B", "Room C"):
            R = [r for r in rows if r["room"] == room]
            for rd in sorted({r["round"] for r in R}):
                tr = [r for r in R if r["round"] != rd]; mu = lambda k_, m: np.mean([r[k_] for r in tr if r["mark"] == m])
                Lc = (mu(key, "1") + mu(key, "2")) / 2; fc = (mu("level", "2") + mu("level", "3")) / 2
                for r in [x for x in R if x["round"] == rd]: ok = combined(r[key], r["level"], Lc, fc) == r["mark"]; kk += ok; nn += 1; per[room] += ok; tot[room] += 1
        print(f"    three classes, leave one round out: {kk}/{nn} (" + ", ".join(f"{rm[-1]} {per[rm]}/{tot[rm]}" for rm in ("Room A", "Room B", "Room C")) + ")  [to beat: 21/30; A 12/12, C 7/12, B 2/6]")
        print(f"    very close against close, in spreads: " + ", ".join(f"{rm[-1]} {two_sep(rows, key, rm):+.1f}" for rm in ("Room A", "Room B", "Room C")) + "  [the fast level: A 6.4, B 0.5, C 0.5]")
        kx = 0
        for room in ("Room A", "Room B", "Room C"):
            oth = [r for r in rows if r["room"] != room]; mu = lambda k_, m: np.mean([r[k_] for r in oth if r["mark"] == m])
            Lc = (mu(key, "1") + mu(key, "2")) / 2; fc = (mu("level", "2") + mu("level", "3")) / 2; kx += sum(combined(r[key], r["level"], Lc, fc) == r["mark"] for r in rows if r["room"] == room)
        kh = nh = 0
        for rd in sorted({r["round"] for r in rows}):
            oth = [r for r in rows if r["round"] != rd]; mu = lambda k_, m: np.mean([r[k_] for r in oth if r["mark"] == m])
            Lc = (mu(key, "1") + mu(key, "2")) / 2; fc = (mu("level", "2") + mu("level", "3")) / 2
            for r in [x for x in rows if x["round"] == rd]: kh += combined(r[key], r["level"], Lc, fc) == r["mark"]; nh += 1
        k1 = sum(combined(r[key], r["level"], (c21[r["room"]]["1"][key] + c21[r["room"]]["2"][key]) / 2, (c21[r["room"]]["2"]["level"] + c21[r["room"]]["3"]["level"]) / 2) == r["mark"] for r in rows)
        k2 = 0
        for room in ("Room A", "Room B", "Room C"):
            mu = lambda k_, m: np.mean([r[k_] for r in rows if r["room"] == room and r["mark"] == m]); Lc = (mu(key, "1") + mu(key, "2")) / 2; fc = (mu("level", "2") + mu("level", "3")) / 2
            k2 += sum(combined(c21[room][m][key], c21[room][m]["level"], Lc, fc) == m for m in "123")
        print(f"    across rooms {kx}/30 [19/30]; one house-wide cut, leave one round out {kh}/{nh} [21/30]; 21 Dec -> tonight {k1}/30 [14/30]; tonight -> 21 Dec {k2}/9 [6/9]")
        print(f"    21 Dec's circles' {key}: " + "; ".join(f"{rm[-1]} " + " / ".join(f"{c21[rm][m][key]:+.3f}" for m in "123") for rm in ("Room A", "Room B", "Room C")))
        C = [r for r in rows if r["room"] == "Room C"]; mu = {m: np.mean([r[key] for r in C if r["mark"] == m]) for m in "123"}
        print(f"    orange's door: Spearman of Room C's {key} deviation with orange's RSSI {ts.spearman([r[key] - mu[r['mark']] for r in C], [r['P'] for r in C]):+.2f} [the fast level -0.69]")
    print("\n(d) Public data: CSI-Bench's files hold CSI amplitudes only (no RSSI, no gain): no public check is possible")
    print("\n  resolution: the RSSI is logged in whole dB; median within-window SD of the RSSI and of the fine level over all DM steps: "
          f"{np.median([r['sd_rssi'] for r in rows]):.2f} and {np.median([r['sd_fine'] for r in rows]):.2f} dB")


# ------------------------------------------------------------------ S15 the whole chain with two distance classes
def part_15():
    M, side_p, side = S9.session(); steps = M["steps"]; bid = M["baseline"]
    segs, data, _ = ts.load(side_p, sorted(set(steps.values()) | {bid})); rows = S8.dm_rows(segs, data, steps)
    print("S15. THE WHOLE CHAIN WITH TWO DISTANCE CLASSES (exploratory, POST HOC; plan 8feaf0c): S8a's flow; distance near / far (mark 3 far)")
    def cut(room, excl, house):
        R = [r for r in rows if (house or r["room"] == room) and r["round"] != excl]
        m2 = [r["level"] for r in R if r["mark"] == "2"]; m3 = [r["level"] for r in R if r["mark"] == "3"]
        return (np.mean(m2) + np.mean(m3)) / 2 if m2 and m3 else np.nan
    recs = []
    for s in ts.ORDER:
        if s not in steps: continue
        p = ts.PLAN[s]; i = steps[s]
        if s.startswith("DM") and s[2].isdigit():
            nf = "far" if p["mark"][1] == "3" else "near"; rd = p["round"]
            recs.append((s, i, [(0.0, 60.0, "DM r1-3" if rd < 4 else "DM r4 moving", (p["place"], "moving", nf))] + ([(60.0, 120.0, "DM r4 still", (p["place"], "still", nf))] if rd == 4 else []), rd))
        elif s in ("DM_E1", "DM_E2", "PM_E"): g = segs[i]; recs.append((s, i, [(60.0, g["t_stop"] - g["t_start"], "Empty", None)], None))
    for house in (False, True):
        print(f"\n##### {'ONE HOUSE-WIDE CUT' if house else 'PER-ROOM CUT'}, leaving one round out")
        for L in S8.LS:
            (vf, vs), nb = S8.v1_line(segs, data, bid, L, L / 10.0); W = []
            for s, i, spans, rd in recs:
                g = segs[i]; last = (None, None)
                for a0, a1, grp, truth in spans:
                    for A, B in S8.tiles(g, a0, a1, L):
                        v = {tx: S8.link_vals(d, A, B) for tx, d in data[i].items()}; bf, bs = S8.best(v, "fast"), S8.best(v, "slow")
                        pres = (np.isfinite(bf) and bf > vf) or (np.isfinite(bs) and bs > vs); act = ("moving" if bf > 0.05 else "still") if pres else "empty"; room = cls = None
                        if act == "moving":
                            tx_hi = max((tx for tx in v if np.isfinite(v[tx]["fast"])), key=lambda tx: v[tx]["fast"]); room = ROOM_OF[tx_hi]
                            c = cut(room, rd, house); cls = "far" if v[OWN[room]]["fast"] < c else "near"; last = (room, cls)
                        elif act == "still": room, cls = last
                        W.append(dict(step=s, grp=grp, truth=truth, pres=pres, act=act, room=room, cls=cls))
            def right(w):
                if w["grp"] == "Empty": return not w["pres"]
                rm, a, nf = w["truth"]; return w["pres"] and w["act"] == a and w["room"] == rm and w["cls"] == nf
            def stage(w):
                if right(w): return None
                if w["grp"] == "Empty": return "presence (someone called present)"
                if not w["pres"]: return "presence (called empty)"
                rm, a, nf = w["truth"]
                if w["act"] != a: return f"activity (called {w['act']})"
                if w["room"] != rm: return "room"
                return "distance"
            print(f"  L = {L:.0f} s: " + "; ".join(f"{gname} {sum(right(w) for w in W if w['grp'] == gname)}/{sum(w['grp'] == gname for w in W)}" for gname in ("DM r1-3", "DM r4 moving", "DM r4 still", "Empty")))
            fails = defaultdict(Counter)
            for w in W:
                f = stage(w)
                if f: fails[w["grp"]][f] += 1
            print("    first stage failed: " + "; ".join(f"{g}: " + ", ".join(f"{k} {n}" for k, n in c.most_common()) for g, c in fails.items()))
            if L == 60.0:
                wrong = [f"{w['step']}{'/still' if w['grp'] == 'DM r4 still' else ''} ({stage(w)}: {w['room']} · {w['act']} · {w['cls']})" for w in W if not right(w)]
                print("    the wrong one-minute answers: " + ("; ".join(wrong) if wrong else "none"))
    print("\n  beside it: S8a's three-class full answer, 15/24 at 60 s (rounds 1-3), round 4 5/6 moving and 5/6 still")


if __name__ == "__main__":
    {"14": part_14, "15": part_15}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: print(__doc__))()
