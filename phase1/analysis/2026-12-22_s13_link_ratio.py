"""S13 (exploratory, per field): distance from the ratio between links. Every link ends at the same receiver and the
person's movement has one size at a time, so in the ratio of what two links see, the person-to-pink leg and the size of
the movement cancel; what is left is how near the person is to each board.

Per link m = rho / (1 - rho) (a power ratio) on the fast statistic (median of the 2 s values, 10-60 s) for the small
circles and room walks, and on the slow statistic (10-60 s) for the standing marks. Where rho is at or below that
link's nobody-home 95 % level (2026-12-21's nobody-home 50 s windows), m is clipped at that level and the step flagged.
Contrast C = 10 log10 m(own board) - mean of 10 log10 m on the other two boards; variant: own minus the larger other.
Tests: circles ordered 0.5 > 1.75 > 3.7 m per room and the slope in dB per tenfold distance; the standing marks in two
rounds: ordered room-rounds, Spearman per room, round-to-round SD of C at the same mark, three classes (near / middle /
far) calibrated on one round and scored on the other; the Entrance marks apart; controls: room walks, nobody home.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_s13_link_ratio.py PF_TRACE_DIR
"""
import importlib.util, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("nt", ROOT / "phase1/analysis/2026-12-22_night_tracker_rule.py"); nt = importlib.util.module_from_spec(spec); spec.loader.exec_module(nt)
STAMP = "2026-12-21_223210"; OWN = {"Room C": 0, "Room B": 1, "Room A": 2}
d = nt.load(Path(sys.argv[1]) / f"rawtrace_{STAMP}.npz"); _, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{STAMP}_session.json")
nob = [g for g in segs if g["kind"] in ("baseline", "test")]
NW = [(g["t_start"] + 50 * i, g["t_start"] + 50 * (i + 1)) for g in nob for i in range(6)]
EF = np.array([nt.fast_med(d, a, b) for a, b in NW]); ES = np.array([nt.slow_lag1(d, a, b) for a, b in NW])
P95 = {"fast": np.nanpercentile(EF, 95, axis=0), "slow": np.nanpercentile(ES, 95, axis=0)}
print("nobody-home 95 % levels (orange / white / yellow): fast " + "/".join(f"{v:+.3f}" for v in P95["fast"]) + ", slow " + "/".join(f"{v:+.3f}" for v in P95["slow"]))


def mdb(rho, kind):
    out, flag = [], []
    for k in range(3):
        r = rho[k]; lo = P95[kind][k]
        if not np.isfinite(r) or r <= lo: r, f = max(lo, 1e-3), True
        else: f = False
        out.append(10 * np.log10(r / (1 - r)) if r > 0 else -30.0); flag.append(f)
    return np.array(out), np.array(flag)


def contrast(rho, kind, own):
    m, fl = mdb(rho, kind); oth = [k for k in range(3) if k != own]
    return m[own] - np.mean(m[oth]), m[own] - np.max(m[oth]), m[own], fl


def rows_for(gs, kind):
    out = []
    for g in gs:
        a, b = g["t_start"] + 10, g["t_start"] + 60
        rho = nt.fast_med(d, a, b) if kind == "fast" else nt.slow_lag1(d, a, b)
        own = OWN.get(g["place"])
        if own is None:     # Entrance / Hallway: no own board; report the three m
            m, fl = mdb(rho, kind); out.append(dict(g=g, m=m, flags=fl)); continue
        c1, c2, mo, fl = contrast(rho, kind, own); out.append(dict(g=g, C=c1, C2=c2, own=mo, flags=fl))
    return out


teach = [g for g in segs if g["kind"] == "teach" and g["id"] not in rep]
circ = [g for g in teach if g["act"] == "walking" and g.get("mark")]
stand = sorted([g for g in teach if g["act"] == "standing" and g.get("mark")], key=lambda g: g["t_start"])
walks = [g for g in teach if g["act"] == "walking" and not g.get("mark") and g["place"] in OWN]
dist = lambda g: list(g["mark_dist"].values())[0] if g.get("mark_dist") else None


def slope(xs, ys): b = np.polyfit(np.log10(xs), ys, 1); return b[0]


print("\n(a) small circles (fast statistic): C = own minus the mean of the others, C2 = own minus the larger other, own = own board alone (dB)")
R = rows_for(circ, "fast")
for room in ("Room A", "Room B", "Room C"):
    rr = sorted([r for r in R if r["g"]["place"] == room], key=lambda r: dist(r["g"]))
    xs = [dist(r["g"]) for r in rr]
    for key in ("C", "C2", "own"):
        ys = [r[key] for r in rr]; ordered = all(ys[i] > ys[i + 1] for i in range(len(ys) - 1))
        print(f"  {room} {key:3s}: " + " / ".join(f"{y:+.1f}" for y in ys) + f" at {'/'.join(str(x) for x in xs)} m; ordered {ordered}; slope {slope(xs, ys):+.1f} dB per tenfold distance"
              + (f"; flagged links {sum(int(r['flags'].sum()) for r in rr)}" if key == "C" else ""))

print("\n(b) standing marks (slow statistic), two rounds")
S = rows_for(stand, "slow")
rounds = {}
for r in S:
    rounds.setdefault(r["g"]["mark"], []).append(r)
flagged = sum(1 for r in S if r.get("flags") is not None and r["flags"].any()); own_flag = sum(1 for r in S if "C" in r and r["flags"][OWN[r["g"]["place"]]])
print(f"  {len(S)} standing mark steps; any link clipped in {flagged}; the own board clipped in {own_flag}; the other two both clipped in "
      f"{sum(1 for r in S if 'C' in r and all(r['flags'][k] for k in range(3) if k != OWN[r['g']['place']]))}")
for key in ("C", "C2", "own"):
    ordered = 0; rhos = []; sds = []
    for room in ("Room A", "Room B", "Room C"):
        for ri in (0, 1):
            rr = [rounds[mk][ri] for mk in sorted(rounds) if mk.startswith(room[-1]) and len(rounds[mk]) > ri]
            rr = sorted(rr, key=lambda r: dist(r["g"])); ys = [r[key] for r in rr]
            if len(ys) == 3: ordered += all(ys[i] > ys[i + 1] for i in range(2))
        rr = [r for r in S if "C" in r and r["g"]["place"] == room]
        x = np.array([dist(r["g"]) for r in rr]); y = np.array([r[key] for r in rr])
        rx = np.argsort(np.argsort(x)); ry = np.argsort(np.argsort(y)); rhos.append(np.corrcoef(rx, ry)[0, 1])
    for mk, rr in rounds.items():
        if len(rr) == 2 and "C" in rr[0]: sds.append(rr[0][key] - rr[1][key])
    print(f"  {key:3s}: ordered in {ordered} of 6 room-rounds; Spearman with distance per room A/B/C {rhos[2]:+.2f}/{rhos[1]:+.2f}/{rhos[0]:+.2f}" if False else
          f"  {key:3s}: ordered in {ordered} of 6 room-rounds; Spearman with distance per room " + ", ".join(f"{room[-1]} {v:+.2f}" for room, v in zip(("Room A", "Room B", "Room C"), rhos))
          + f"; round-to-round SD at the same mark {np.std(sds, ddof=1):.1f} dB (median |difference| {np.median(np.abs(sds)):.1f} dB)")
    # three classes: calibrated on one round (per room: class means), scored on the other
    right = 0; tot = 0
    for cal, tst in ((0, 1), (1, 0)):
        for room in ("Room A", "Room B", "Room C"):
            cal_r = {dist(rounds[mk][cal]["g"]): rounds[mk][cal][key] for mk in rounds if mk.startswith(room[-1]) and len(rounds[mk]) > max(cal, tst)}
            for mk in rounds:
                if not mk.startswith(room[-1]) or len(rounds[mk]) <= max(cal, tst): continue
                v = rounds[mk][tst][key]; guess = min(cal_r, key=lambda dd: abs(cal_r[dd] - v)); right += guess == dist(rounds[mk][tst]["g"]); tot += 1
    print(f"       three classes, calibrated on one round, scored on the other: {right} of {tot} (chance {tot // 3})")
print("  per mark and round (C, own, flags orange/white/yellow): " + "; ".join(f"{mk} " + ", ".join(f"{r['C']:+.1f}/{r['own']:+.1f} [{''.join('x' if f else '.' for f in r['flags'])}]" for r in rr) for mk, rr in sorted(rounds.items()) if "C" in rr[0]))
print("\n(d) Entrance marks (no own board; m per link in dB, orange / white / yellow): " + "; ".join(f"{mk} " + ", ".join("/".join(f"{v:+.1f}" for v in r["m"]) for r in rr) for mk, rr in sorted(rounds.items()) if "C" not in rr[0]))

print("\ncontrols")
Wk = rows_for(walks, "fast")
print("  room walks (fast): C " + ", ".join(f"{r['g']['place'][-1]} {r['C']:+.1f}" for r in Wk) + f"; median {np.median([r['C'] for r in Wk]):+.1f} dB against the circles' near / far medians "
      f"{np.median([r['C'] for r in R if dist(r['g']) == 0.5]):+.1f} / {np.median([r['C'] for r in R if dist(r['g']) == 3.7]):+.1f}")
defined = 0
for a, b in NW:
    rho = nt.slow_lag1(d, a, b)
    defined += sum(1 for k in range(3) if np.isfinite(rho[k]) and rho[k] > P95["slow"][k]) == 3
print(f"  nobody home: the contrast is defined without clipping (all three links above their 95 % level) in {defined} of {len(NW)} windows")
