"""Part E (exploratory; plan docs/results/2026-12-23_e_plan.md, committed before running): watch time. V1's slow path on
the median of the slow statistic over N consecutive windows (trailing, within one recording and label), its line rebuilt
on the empty set-up part's N-window medians; the fast path per window as registered. E1: the empty spread against N;
E2: found and false alarms, N chosen leaving one data set out, and the pass rule; E3: our house in detail; E4: the
reaction time. CSI-Bench has no order in time: a random same-class stand-in, labelled optimistic.

    .venv-ml/bin/python -I phase1/analysis/2026-12-23_e_watch_time.py A2_KOFN_WINDOWS_JSON BFEAT2_DIR
"""
import importlib.util, json, sys, zlib
from collections import defaultdict
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("bsc", HERE / "2026-12-23_b_score.py"); bsc = importlib.util.module_from_spec(_s); _s.loader.exec_module(bsc)
GRID = [1, 2, 3, 6, 12]; K = 5.0; MIN_SETUP, MIN_SCORED = 8, 3; DRAWS = 200
OPT = "OPTIMISTIC stand-in: random same-class samples, not consecutive windows"
SETS = {"Our house": ["Our house"], "3DO": ["3DO d1", "3DO d2", "3DO d3"], "Wallhack": ["Wallhack LOS", "Wallhack NLOS"],
        "Brescia": ["Brescia 20 MHz", "Brescia 40 MHz", "Brescia 80 MHz"], "Intel": ["Intel"], "Office": ["Office (S6)"]}


def rob(v):
    v = np.asarray([x for x in v if x is not None and np.isfinite(x)], float)
    if len(v) == 0: return np.nan, np.nan
    m = np.median(v); return float(m), float(1.4826 * np.median(np.abs(v - m)))


def house_windows(path):
    out = []
    for w in json.load(open(path))["10.0"]:
        if not all(w["links"].get(str(t)) for t in (1, 2, 3)): continue
        L = {str(t): w["links"][str(t)] for t in (1, 2, 3)}
        mx = lambda k: max((L[t][k] for t in L if L[t].get(k) is not None), default=None)
        out.append(dict(building="Our house", rec=f"{w['st']}#{w['seg']}", st=w["st"], seg=w["seg"], A=float(w["off"]), L=10.0, label=w["act"], count=0 if w["act"] == "empty" else 1,
                        fast=mx("fast"), slow=mx("slow"), per={t: (L[t].get("fast"), L[t].get("slow")) for t in L}))
    return out


def public_windows(path, keep=None):
    out = []
    for w in bsc.windows_of(json.load(open(path))):
        if w["count"] is None or (keep and w["building"] not in keep): continue
        r0 = w["links"][0]
        out.append(dict(building=w["building"], rec=w["rec"], A=float(w["A"]), L=float(r0.get("B", 0) - r0.get("A", 0)), label=w["label"], count=w["count"], fast=w["fast"], slow=w["slow"],
                        per={r["link"]: (r.get("fast"), r.get("slow")) for r in w["links"]}))
    return out


def runs(ws):
    """runs of consecutive windows: same recording and label, each starting where the last one ended"""
    by = defaultdict(list)
    for w in ws: by[w["rec"]].append(w)
    out = []
    for v in by.values():
        v.sort(key=lambda w: w["A"]); cur = [v[0]]
        for a, b in zip(v, v[1:]):
            if abs(b["A"] - a["A"] - a["L"]) < 1e-6 and a["label"] == b["label"] and a["count"] == b["count"]: cur.append(b)
            else: out.append(cur); cur = [b]
        out.append(cur)
    return out


def trailing(run, N, link=None):
    """(window, median of the slow statistic over the N windows ending at it), where all N are present"""
    val = (lambda w: w["slow"]) if link is None else (lambda w: w["per"].get(link, (None, None))[1])
    out = []
    for i in range(N - 1, len(run)):
        v = [val(w) for w in run[i - N + 1:i + 1]]
        if all(x is not None and np.isfinite(x) for x in v): out.append((run[i], float(np.median(v))))
    return out


def split(ws):
    emp = sorted([w for w in ws if w["count"] == 0], key=lambda w: (w["rec"], w["A"])); k = max(1, int(round(0.4 * len(emp))))
    su = {id(w) for w in emp[:k]}
    return [w for w in ws if id(w) in su], [w for w in ws if id(w) not in su]


def place_eval(ws, N):
    setup, rest = split(ws)
    fl = rob([w["fast"] for w in setup]); has_fast = np.isfinite(fl[0])
    sm = [m for r in runs(setup) for _, m in trailing(r, N)]
    if N > 1 and len(sm) < MIN_SETUP: return None
    sl = rob(sm); dec = []
    for r in runs(rest):
        for w, m in trailing(r, N):
            someone = (has_fast and w["fast"] is not None and w["fast"] > fl[0] + K * fl[1]) or (np.isfinite(sl[0]) and m > sl[0] + K * sl[1])
            dec.append((w["count"] >= 1, bool(someone)))
    y = np.array([d[0] for d in dec], bool); p = np.array([d[1] for d in dec], bool)
    if y.sum() == 0 or (~y).sum() == 0 or (N > 1 and (y.sum() < MIN_SCORED or (~y).sum() < MIN_SCORED)): return None
    found, fa = float(p[y].mean()), float(p[~y].mean())
    return dict(found=found, fa=fa, bal=(found + 1 - fa) / 2, n_setup=len(sm), n_emp=int((~y).sum()), n_pos=int(y.sum()), k_fa=int(p[~y].sum()), k_found=int(p[y].sum()))


def fmt(r): return f"found {r['k_found']}/{r['n_pos']} ({r['found']:.2f}), false alarms {r['k_fa']}/{r['n_emp']} ({r['fa']:.2f}), balanced {r['bal']:.2f}"


def standin(ws, N, seed):
    setup, rest = split(ws); rng = np.random.default_rng(seed)
    sv = np.array([w["slow"] for w in setup if w["slow"] is not None]); ev = np.array([w["slow"] for w in rest if w["count"] == 0 and w["slow"] is not None])
    pv = np.array([w["slow"] for w in rest if w["count"] >= 1 and w["slow"] is not None])
    if min(len(sv), len(ev), len(pv)) < max(N, MIN_SCORED) or (N > 1 and len(sv) < MIN_SETUP): return None
    draw = (lambda v: np.array([np.median(rng.choice(v, N, replace=False)) for _ in range(DRAWS)])) if N > 1 else (lambda v: v)
    m, s = rob(draw(sv)); cut = m + K * s; e, p = draw(ev), draw(pv)
    found, fa = float((p > cut).mean()), float((e > cut).mean())
    return dict(found=found, fa=fa, bal=(found + 1 - fa) / 2)


def main():
    B = Path(sys.argv[2]); hw = house_windows(sys.argv[1])
    W = {"Our house": hw}
    for f in ("3do", "wallhack", "brescia", "intel", "s6"):
        for w in public_windows(B / f"{f}.json"): W.setdefault(w["building"], []).append(w)
    places = [b for bs in SETS.values() for b in bs]
    print("=" * 120); print("PART E: WATCH TIME (V1's slow path on the median of N consecutive windows; fast path per window)"); print("=" * 120)
    # ---------------------------------------------------------------- E1
    print("\nE1. THE EMPTY SPREAD OF THE N-WINDOW MEDIAN OF THE SLOW STATISTIC, AS A SHARE OF ITS N = 1 VALUE (beside 1/sqrt(N); all of the place's empty windows; '-' fewer than 8 medians)")
    for b in places:
        emp = runs([w for w in W[b] if w["count"] == 0]); links = sorted({l for w in W[b] for l in w["per"]})
        for link in [None] + links:
            parts, s1 = [], None
            for N in GRID:
                m = [x for r in emp for _, x in trailing(r, N, link)]
                if len(m) < MIN_SETUP: parts.append(f"N{N} -"); continue
                s = rob(m)[1]; s1 = s if N == 1 else s1
                parts.append(f"N{N} {s / s1:.2f} ({1 / np.sqrt(N):.2f}; {len(m)})" if s1 else f"N{N} ?")
            print(f"  {b:16s} {'best of links' if link is None else 'link ' + link:14s} " + "  ".join(parts))
    # ---------------------------------------------------------------- E2
    print("\nE2. FOUND AND FALSE ALARMS PER PLACE AND N (minimum: 8 set-up medians, 3 empty and 3 with-person decisions; '-' not available)")
    res = {(b, N): place_eval(W[b], N) for b in places for N in GRID}
    for b in places:
        print(f"  {b} (windows of {W[b][0]['L']:.0f} s)")
        for N in GRID:
            r = res[(b, N)]; print(f"     N {N:2d}: " + (fmt(r) + f"  [set-up medians {r['n_setup']}]" if r else "-"))
    def at(b, N):
        for n in sorted([g for g in GRID if g <= N], reverse=True):
            if res.get((b, n)) is not None: return n, res[(b, n)]
        return None
    print("\n  N CHOSEN LEAVING ONE DATA SET OUT (mean balanced accuracy over the other sets' places; each place at the largest available N not above it)")
    chosen = {}
    for held, bs in SETS.items():
        others = [b for d, x in SETS.items() if d != held for b in x]
        score = {N: float(np.mean([at(b, N)[1]["bal"] for b in others if at(b, N)])) for N in GRID}
        Ns = max(GRID, key=lambda N: (round(score[N], 9), -N)); chosen[held] = Ns
        print(f"    held out {held:9s}: N chosen {Ns} (" + ", ".join(f"N{N} {score[N]:.3f}" for N in GRID) + ")")
        for b in bs:
            r1, (n, rN) = at(b, 1)[1], at(b, Ns); print(f"       {b:16s} N 1: {fmt(r1)} | N {n} (as used): {fmt(rN)}")
    # ---------------------------------------------------------------- the pass rule
    rep, newfa, broke = [], [], []
    for held, bs in SETS.items():
        for b in bs:
            r1, (n, rN) = at(b, 1)[1], at(b, chosen[held])
            if r1["bal"] < 0.92 and (rN["bal"] >= r1["bal"] + 0.10 or rN["bal"] >= 0.92): rep.append(f"{b} {r1['bal']:.2f} -> {rN['bal']:.2f} (N {n})")
            if rN["fa"] > r1["fa"] + 1e-12: newfa.append(f"{b} {r1['fa']:.2f} -> {rN['fa']:.2f} (N {n})")
            if r1["bal"] >= 0.92 and rN["bal"] < 0.92: broke.append(f"{b} {r1['bal']:.2f} -> {rN['bal']:.2f} (N {n})")
    print("\n  PASS RULE: repaired: " + ("; ".join(rep) or "none") + " | new false alarms: " + ("; ".join(newfa) or "none") + " | broken: " + ("; ".join(broke) or "none"))
    print("  VERDICT: " + ("PASSES" if rep and not newfa and not broke else "DOES NOT PASS"))
    # ---------------------------------------------------------------- E3
    print("\nE3. OUR HOUSE IN DETAIL (10 s windows; line from 21 December's first empty recording, 24 windows; N up to 11 = one median per two-minute step)")
    d21 = [w for w in hw if w["st"] == "2026-12-21_223210"]; base = [w for w in d21 if w["count"] == 0 and w["seg"] == 1]; fl = rob([w["fast"] for w in base])
    for N in (1, 2, 3, 6, 11):
        sl = rob([m for r in runs(base) for _, m in trailing(r, N)]); cut = sl[0] + K * sl[1]
        def dec(ws):
            return [(w, (w["fast"] is not None and w["fast"] > fl[0] + K * fl[1]) or m > cut, m) for r in runs(ws) for w, m in trailing(r, N)]
        out = []
        for lab in ("sitting", "lying"):
            d = dec([w for w in d21 if w["label"] == lab]); steps = defaultdict(list)
            for w, s, _ in d: steps[w["seg"]].append(s)
            out.append(f"{lab} {sum(s for _, s, _ in d)}/{len(d)} decisions, steps with half or more above {sum(np.mean(v) >= 0.5 for v in steps.values())}/{len(steps)} (median N-median {np.median([m for _, _, m in d]):+.3f})")
        e21 = dec([w for w in d21 if w["count"] == 0 and w["seg"] != 1]); out.append(f"21 Dec other empties: false alarms {sum(s for _, s, _ in e21)}/{len(e21)}")
        for st, nm in (("2026-12-20_013941", "20 Dec 01:39"), ("2026-12-20_020702", "20 Dec 02:07"), ("2026-12-20_222340", "20 Dec 22:23")):
            e = dec([w for w in hw if w["st"] == st and w["count"] == 0]); out.append(f"{nm}: {sum(s for _, s, _ in e)}/{len(e)}")
        print(f"  N {N:2d} ({10 * N:3d} s; slow line {cut:+.3f}): " + "; ".join(out))
    # ---------------------------------------------------------------- E4
    print("\nE4. THE COST: the slow path's reaction time = N x the window (the fast path still reacts within one window)")
    for held, bs in SETS.items():
        for b in bs:
            n = at(b, chosen[held])[0]; L = W[b][0]["L"]
            print(f"  {b:16s} window {L:3.0f} s: N chosen {chosen[held]} (used {n}) -> {n * L:4.0f} s; available N: " + ", ".join(f"{N} ({N * L:.0f} s)" for N in GRID if res[(b, N)] is not None))
    print("  TU Wien (4 s images) and WiMANS (3 s samples) have no slow statistic: watch time changes nothing there.")
    # ---------------------------------------------------------------- CSI-Bench stand-in
    Nall = max(GRID, key=lambda N: (round(float(np.mean([at(b, N)[1]["bal"] for b in places if at(b, N)])), 9), -N))
    print(f"\nCSI-BENCH ({OPT}); N chosen on all six sets with consecutive windows: {Nall}")
    C = {}
    for f in ("csib_rooms_e07", "csib_rooms_e08", "csib_breath_all"):
        for w in public_windows(B / f"{f}.json"): C.setdefault(w["building"], []).append(w)
    for b in sorted(C):
        ws = C[b]
        if not any(w["count"] == 0 for w in ws) or not any(w["count"] >= 1 for w in ws): continue
        parts = []
        for N in GRID:
            r = standin(ws, N, zlib.crc32(f"{b}{N}".encode())); parts.append(f"N{N} " + (f"{r['found']:.2f}/{r['fa']:.2f}/{r['bal']:.2f}" if r else "-"))
        print(f"  {b:52s} found/false alarms/balanced: " + "  ".join(parts))


if __name__ == "__main__":
    main()
