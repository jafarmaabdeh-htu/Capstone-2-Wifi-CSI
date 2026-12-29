"""J2 and J3 (exploratory, core): natural movement of a resting person, and time to detect. Tonight's session. Read-only.

Blips (F0's definition, with the empty house as the reference): per link, the 2 s lag-1 every 1 s (per-packet normalised
amplitude, consecutive packets, mean and trend removed); a blip second is one above the median + 5 robust spreads of that
link's 2 s values with nobody home (tonight's baseline and both Empty tests); blip seconds closer than 3 s form one blip.
J2c: blips per minute and the silent share P0 (seconds with no blip) per group, on the room's own board and on any board;
     exact rate comparison against nobody home (conditional binomial); the observation time that would tell one resting
     person from an empty house at 95 % detection and 5 % false alarm, if the counts are Poisson.
J2b: the in-room seconds outside the recorded part: the first 10 s of each still step (arrived, settling; the 50 s windows
     of the other analyses start after them) and the first 3 s after the stop cue (getting up, before walking to the door).
J3:  detection with t seconds of observation at a fixed false-alarm rate: thresholds per t = 99th percentile (best of 3
     links) of the fast and slow statistics on nobody-home windows of length t; a person is detected if either fires;
     windows start 10, 30 and 50 s after a step's start.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_j2_j3.py TRACE_DIR CACHE_DIR
"""
import importlib.util
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
import ampcache  # noqa: E402
import svgplot  # noqa: E402

spec = importlib.util.spec_from_file_location("nt", ROOT / "phase1/analysis/2026-12-22_night_tracker_rule.py")
nt = importlib.util.module_from_spec(spec); spec.loader.exec_module(nt)
STAMP = "2026-12-21_223210"
OWN = {"Room C": 0, "Room B": 1, "Room A": 2}
OWN_ROOM = {0: "Room C", 1: "Room B", 2: "Room A"}


def lag2s(c, tx, a, b):
    """2 s lag-1 every 1 s over [a, b): (starts, values)."""
    t, seq, _, amp = ampcache.window(c, tx, a - 0.01, b + 0.01)
    st = np.arange(a, b - 2 + 1e-9, 1.0); out = np.full(len(st), np.nan)
    i0 = np.searchsorted(t, st); i1 = np.searchsorted(t, st + 2)
    for k, (i, j) in enumerate(zip(i0, i1)):
        if j - i < 100:
            continue
        x = amp[i:j]; q = seq[i:j]; x = x - x.mean(0); tt = (q - q.mean()).astype(float); x -= np.outer(tt, (tt @ x) / max(tt @ tt, 1e-9))
        var = (x ** 2).mean(0); p = np.where(np.diff(q) == 1)[0]
        if len(p) >= 30:
            out[k] = np.mean((x[p] * x[p + 1]).mean(0) / np.maximum(var, 1e-12))
    return st, out


def episodes(flag_t):
    eps = []
    for x in flag_t:
        if eps and x - eps[-1][-1] <= 3:
            eps[-1].append(x)
        else:
            eps.append([x])
    return eps


def binom_tail(k, n, p):
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))


def pois_cdf(k, mu):
    return sum(math.exp(-mu) * mu ** i / math.factorial(i) for i in range(0, k + 1))


def minutes_needed(l0, l1, alpha=0.05, power=0.95):
    if l1 <= l0:
        return None
    for T in np.arange(0.5, 240.01, 0.5):
        for k in range(0, 400):
            if 1 - pois_cdf(k - 1, l0 * T) <= alpha:           # P(N >= k | empty) <= alpha
                if 1 - pois_cdf(k - 1, l1 * T) >= power:
                    return float(T)
                break
    return None


def main():
    tdir, cache = Path(sys.argv[1]), Path(sys.argv[2])
    d = nt.load(tdir / f"rawtrace_{STAMP}.npz"); c = ampcache.load(cache, STAMP)
    _, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{STAMP}_session.json")
    nob = [g for g in segs if g["kind"] in ("baseline", "test")]
    still = [g for g in segs if g["kind"] == "teach" and g["id"] not in rep and g["act"] in ("standing", "sitting", "lying")]
    repl = [g for g in segs if g["kind"] == "teach" and g["id"] in rep and g["act"] == "standing"]
    # ---- reference: nobody-home 2 s values per link ----
    ref = {k: np.concatenate([lag2s(c, k + 1, g["t_start"], g["t_stop"])[1] for g in nob]) for k in range(3)}
    thr = {}
    for k in range(3):
        v = ref[k][np.isfinite(ref[k])]; m = np.median(v); thr[k] = m + 5 * 1.4826 * np.median(np.abs(v - m))
    print("blip thresholds (nobody-home median + 5 robust spreads, 2 s lag-1): " + ", ".join(f"TX{k + 1} {thr[k]:+.3f}" for k in range(3)))
    # ---- J2c ----
    def blips(g, a, b):
        L = [lag2s(c, k + 1, a, b) for k in range(3)]; st = L[0][0]; V = np.column_stack([x[1] for x in L])
        F = np.column_stack([V[:, k] > thr[k] for k in range(3)]); ok = np.isfinite(V).all(1)
        return st[ok], F[ok]
    groups = {"nobody home": [(g, g["t_start"], g["t_stop"]) for g in nob]}
    for act in ("lying", "sitting", "standing"):
        groups[act] = [(g, g["t_start"] + 10, g["t_stop"]) for g in still if g["act"] == act]
    groups["standing, redone originals (strong movement)"] = [(g, g["t_start"] + 10, g["t_stop"]) for g in repl]
    print("\nJ2c. blips and the silent share P0 (2 s windows every 1 s; first 10 s of each step left out)")
    rates = {}
    for name, items in groups.items():
        n_any = n_own = 0; sec = 0; sil_any = sil_own = 0; per_room = Counter()
        for g, a, b in items:
            st, F = blips(g, a, b); sec += len(st)
            anyf = F.any(1); n_any += len(episodes(st[anyf])); sil_any += int((~anyf).sum())
            if g.get("place") in OWN:
                o = F[:, OWN[g["place"]]]; n_own += len(episodes(st[o])); sil_own += int((~o).sum()); per_room[g["place"]] += len(episodes(st[anyf]))
        mins = sec / 60; rates[name] = (n_any, mins)
        own_txt = f"; own board: {n_own} blips ({n_own / mins:.2f}/min), P0 {sil_own / max(sec, 1):.3f}" if name != "nobody home" else ""
        print(f"  {name:44s} {len(items):2d} recordings, {mins:5.1f} min: any board {n_any} blips ({n_any / mins:.2f}/min), P0 {sil_any / max(sec, 1):.3f}{own_txt}")
    n0, m0 = rates["nobody home"]
    for name, (n1, m1) in rates.items():
        if name == "nobody home":
            continue
        p = binom_tail(n1, n1 + n0, m1 / (m1 + m0)) if n1 + n0 else 1.0
        T = minutes_needed(n0 / m0, n1 / m1)
        print(f"    {name}: rate ratio {(n1 / m1) / max(n0 / m0, 1e-9):.1f}, exact one-sided p {p:.2g}; observation needed for 95 % detection at 5 % false alarm: "
              + (f"{T:.1f} min" if T else "not reachable (rate not above the empty house)"))
    # ---- J2b ----
    print("\nJ2b. in-room movement outside the recorded part (still steps): first 10 s of the step, first 3 s after the stop cue")
    for part, (o0, o1, ref_t) in {"first 10 s of the step": (0, 10, "t_start"), "first 3 s after the stop": (0, 3, "t_stop")}.items():
        res = Counter()
        for g in still:
            a = g[ref_t] + o0; b = g[ref_t] + o1 + 2 if ref_t == "t_stop" else g[ref_t] + o1
            L = [lag2s(c, k + 1, a, b)[1] for k in range(3)]; mx = np.array([np.nanmax(x) if np.isfinite(x).any() else np.nan for x in L])
            det = bool(np.nanmax(mx - np.array([thr[k] for k in range(3)])) > 0)
            room_ok = OWN_ROOM[int(np.nanargmax(mx))] == g["place"] if g["place"] in OWN else None
            res[(g["act"], "detected")] += det; res[(g["act"], "n")] += 1
            if room_ok is not None:
                res[(g["act"], "room n")] += 1; res[(g["act"], "room ok")] += room_ok
                res[(g["act"], "room ok | detected")] += room_ok and det; res[(g["act"], "detected in room")] += det
        print(f"  {part}: " + "; ".join(f"{act}: movement seen {res[(act, 'detected')]}/{res[(act, 'n')]}, strongest board = the room {res[(act, 'room ok')]}/{res[(act, 'room n')]} "
                                         f"(when seen {res[(act, 'room ok | detected')]}/{res[(act, 'detected in room')]})" for act in ("lying", "sitting", "standing")))
    # ---- J3 ----
    print("\nJ3. detection with t seconds of observation (per-decision false alarm about 1 %: 99th percentile per t on nobody-home windows)")
    Ts = (2, 4, 6, 10, 15, 20, 30, 40, 60)
    th = {}
    for T in Ts:
        ws = [(x, x + T) for g in nob for x in np.arange(g["t_start"], g["t_stop"] - T + 1e-9, 2.0)]
        F = np.array([np.nanmax(nt.fast_med(d, a, b)) for a, b in ws]); S = np.array([np.nanmax(nt.slow_lag1(d, a, b)) for a, b in ws])
        th[T] = (np.nanpercentile(F, 99), np.nanpercentile(S, 99), np.mean((F > np.nanpercentile(F, 99)) | (S > np.nanpercentile(S, 99))))
    cats = {"walking": [g for g in segs if g["kind"] == "teach" and g["id"] not in rep and g["act"] == "walking"],
            "standing": [g for g in still if g["act"] == "standing"], "standing, redone originals": repl,
            "sitting (frozen)": [g for g in still if g["act"] == "sitting"], "lying (frozen)": [g for g in still if g["act"] == "lying"]}
    curves = {}
    for name, gs in cats.items():
        row = []
        for T in Ts:
            hit = n = 0
            for g in gs:
                for off in (10, 30, 50):
                    a = g["t_start"] + off
                    if a + T > g["t_stop"]:
                        continue
                    f, s = np.nanmax(nt.fast_med(d, a, a + T)), np.nanmax(nt.slow_lag1(d, a, a + T)); n += 1; hit += (f > th[T][0]) or (s > th[T][1])
            row.append(hit / max(n, 1))
        curves[name] = row
        print(f"  {name:38s} " + " ".join(f"{T}s:{100 * r:3.0f}%" for T, r in zip(Ts, row)) + f"  ({len(gs)} steps x 3 starts)")
    print("  nobody home (in-sample false alarm, either statistic)  " + " ".join(f"{T}s:{100 * th[T][2]:3.1f}%" for T in Ts))
    fig = svgplot.Fig(w=760, h=430, title="J3. Detection with t seconds of observation (false alarm about 1-2 % per decision)",
                      xlabel="seconds of observation", ylabel="share of windows detected", xlim=(0, 62), ylim=(0, 1.02))
    cols = {"walking": svgplot.PALETTE["walking"], "standing": svgplot.PALETTE["still"], "standing, redone originals": "#CC79A7",
            "sitting (frozen)": "#56B4E9", "lying (frozen)": "#0072B2"}
    for name, row in curves.items():
        fig.line(list(Ts), row, color=cols[name], width=2, label=name); fig.points(list(Ts), row, color=cols[name], r=3)
    fig.line(list(Ts), [th[T][2] for T in Ts], color="#999999", width=1.5, dash="4,3", label="nobody home (false alarm)")
    import os
    p = ROOT / f"docs/results/img/2026-12-21_J3_time_to_detect{'_perfield' if os.environ.get('CSI_PERFIELD') == '1' else ''}.svg"; fig.save(p); print(svgplot.to_png(p))


if __name__ == "__main__":
    main()
