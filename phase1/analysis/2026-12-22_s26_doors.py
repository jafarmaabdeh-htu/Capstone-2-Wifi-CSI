"""S26 (exploratory; plan docs/results/2026-12-22_s26_plan.md): doors and antennas. (a) each link's resting channel
before and after every visit to a room, the board on that room's door against the two others; (b) settling of the
nobody-home windows, the 2026-12-20 01:39 baseline through its 5 minutes, yellow's trace with the user above Room A;
(c) the cost to a person's signal: the own link's signal against its RSSI, and the standing repeat pairs.

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-22_s26_doors.py AMPCACHE S23_WINDOWS.json
"""
import importlib.util, json, os, sys
from datetime import datetime
from math import comb
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import ampcache, corrections, rawwin  # noqa: E402
_s = importlib.util.spec_from_file_location("sns", HERE / "score_next_session.py"); sns = importlib.util.module_from_spec(_s); sys.modules["sns"] = sns; _s.loader.exec_module(sns)
STAMPS = ["2026-12-20_013941", "2026-12-20_020702", "2026-12-20_222340", "2026-12-21_223210"]
OWN = {"Room A": 3, "Room B": 2, "Room C": 1}; ROOM_OF = {v: k for k, v in OWN.items()}; NAME = {1: "orange", 2: "white", 3: "yellow"}
G = rawwin.GOOD; LF = rawwin.LTF[G]; K = rawwin.K108[G]; R1 = {3, 4, 5, 6, 7, 8, 10, 11, 12, 14, 15, 29, 30}


def segments(st):
    sp = ROOT / f"phase1/data/{st}_session.json"; side = json.loads(sp.read_text()); corr = corrections.load(sp); rep = corrections.replaced(corr); relab = {}
    for r in corr.get("relabel", []): relab.setdefault(r["segment"], {})[r["field"]] = r["corrected"]
    out = []
    for g in side["segments"]:
        if g.get("deleted") or g.get("t_start") is None or g.get("t_stop") is None: continue
        g = dict(g, **relab.get(g["id"], {})); room = g.get("place") if g["kind"] == "teach" else g.get("truth")
        out.append(dict(id=g["id"], kind=g["kind"], act=g.get("activity"), mark=g.get("mark"), t0=g["t_start"], t1=g["t_stop"], room=room if room in OWN else None, replaced=g["id"] in rep))
    return sorted(out, key=lambda g: g["t0"])


def arr(c, tx, a, b):
    t, seq, rssi, amp = ampcache.window(c, tx, a, b); o = np.argsort(np.asarray(seq), kind="stable")
    return np.asarray(t)[o], np.asarray(seq).astype(np.int64)[o], np.asarray(rssi, float)[o], np.asarray(amp, float)[o]


def rest(c, tx, a, b):
    t, seq, rssi, amp = arr(c, tx, a, b)
    if len(t) < 200: return None
    shape = 20 * np.log10(np.maximum(amp, 1e-3)).mean(0); tilt = np.mean([np.polyfit(K[LF == f], shape[LF == f], 1)[0] * (K[LF == f].max() - K[LF == f].min()) for f in (0, 1)])
    return float(np.median(rssi)), shape, float(tilt)


def mdb(r): return 10 * np.log10(max(r / (1 - r), 1e-4)) if np.isfinite(r) and r < 0.999 else np.nan


def stats(c, tx, a, b):
    t, seq, rssi, amp = arr(c, tx, a, b)
    if len(t) < sns.FAST_PKTS: return dict(fast=np.nan, slow=np.nan, proj=np.nan, rssi=np.nan)
    X = sns.blocks(t, amp, a, b)
    return dict(fast=sns.fast_stat(amp, seq), slow=sns.lag1_mean(sns.highpass(X)) if len(X) >= 20 else np.nan,
                proj=sns.lag1_mean(sns.highpass(X @ sns.B3)) if len(X) >= 20 else np.nan, rssi=float(np.median(rssi)))


def ranks(x):
    x = np.asarray(x, float); o = np.argsort(x, kind="mergesort"); r = np.empty(len(x)); r[o] = np.arange(len(x)); return r


def spearman(x, y):
    m = np.isfinite(x) & np.isfinite(y); return (float(np.corrcoef(ranks(np.asarray(x)[m]), ranks(np.asarray(y)[m]))[0, 1]), int(m.sum())) if m.sum() > 2 else (np.nan, int(m.sum()))


def sign_p(k, n): return sum(comb(n, i) for i in range(k, n + 1)) / 2 ** n


def clock(t): return datetime.fromtimestamp(t).strftime("%H:%M")


def part_a(C, SEG):
    rows = []
    for st in STAMPS:
        c, segs = C[st], SEG[st]
        for g in segs:
            if g["room"] is None or g["replaced"]: continue
            a0, a1, b0, b1 = g["t0"] - 40, g["t0"] - 25, g["t1"] + 25, g["t1"] + 40
            if any(h is not g and (h["t0"] < a1 and h["t1"] > a0 or h["t0"] < b1 and h["t1"] > b0) for h in segs): continue
            d = {}
            for tx in (1, 2, 3):
                x, y = rest(c, tx, a0, a1), rest(c, tx, b0, b1)
                if x is None or y is None: break
                d[tx] = (abs(y[0] - x[0]), 1 - float(np.corrcoef(x[1], y[1])[0, 1]), abs(y[2] - x[2]), y[0] - x[0])
            if len(d) == 3: rows.append(dict(st=st, id=g["id"], room=g["room"], own=OWN[g["room"]], t0=g["t0"], t1=g["t1"], d=d))
    print(f"(a) DOOR USES: visits with clean before and after stretches: {len(rows)} (of them " + ", ".join(f"{r} {sum(x['room'] == r for x in rows)}" for r in OWN) + ")")
    for k, name in ((0, "RSSI change, dB"), (1, "shape change, 1 - correlation"), (2, "tilt change, dB across the band")):
        own = np.array([r["d"][r["own"]][k] for r in rows]); ctl = np.array([np.mean([r["d"][tx][k] for tx in (1, 2, 3) if tx != r["own"]]) for r in rows])
        w = int(np.sum(own > ctl)); n = len(rows); p = sign_p(w, n)
        print(f"  {name}: own median {np.median(own):.3g} (largest {own.max():.3g}), controls median {np.median(ctl):.3g}; own larger in {w} of {n} ({100 * w / n:.0f} %), "
              f"sign test p {p:.2g} -> {'CONFIRMED' if w >= 0.7 * n and p < 0.05 else 'not confirmed'}")
        for room, tx in OWN.items():
            rr = [r for r in rows if r["room"] == room]
            if rr: print(f"     {room} (own {NAME[tx]}, {len(rr)}): own {np.median([r['d'][tx][k] for r in rr]):.3g}; " + "; ".join(f"{NAME[o]} {np.median([r['d'][o][k] for r in rr]):.3g}" for o in (1, 2, 3) if o != tx))
    print("  white across Room B visits of 2026-12-21 (clock times of the step; RSSI before -> after):")
    for r in rows:
        if r["st"] == "2026-12-21_223210" and r["room"] == "Room B": print(f"     #{r['id']} {clock(r['t0'])}-{clock(r['t1'])}: white {r['d'][2][3]:+.1f} dB (shape {r['d'][2][1]:.4f}), orange {r['d'][1][3]:+.1f}, yellow {r['d'][3][3]:+.1f}")
    return rows


def part_b(C, SEG, S23):
    print("\n(b) SETTLING")
    emp = [r for r in S23 if r["w"]["ds"] == "ours" and r["w"]["lab"] == "empty" and r["links"]]; xs, ys, zs = [], [], []
    for r in emp:
        st = r["w"]["rec"].split(" #")[0]; segs = SEG[st]; a = r["w"]["a"]
        for tx in (1, 2, 3):
            if str(tx) not in r["links"]: continue
            prev = [g["t1"] for g in segs if g["room"] == ROOM_OF[tx] and g["t1"] <= a]
            since = a - (max(prev) if prev else segs[0]["t0"]); xs.append(since); ys.append(r["links"][str(tx)]["plain"]["reg"][0]); zs.append(r["links"][str(tx)]["proj"]["reg"][0])
    for name, v in (("plain slow", ys), ("projection", zs)):
        rho, n = spearman(np.array(xs), np.array(v)); print(f"  nobody-home windows x links ({n}): Spearman of {name} with the time since the link's own door was last used {rho:+.2f}")
    print(f"     time since the own door's last use: median {np.median(xs) / 60:.0f} min, shortest {min(xs) / 60:.1f} min")
    c = C["2026-12-20_013941"]; g = next(s for s in SEG["2026-12-20_013941"] if s["id"] == 1)
    print(f"  2026-12-20 01:39 baseline (#1, {clock(g['t0'])}-{clock(g['t1'])}), 30 s windows, plain slow / projection per link:")
    for tx in (1, 2, 3):
        vals = [stats(c, tx, g["t0"] + a, g["t0"] + a + 30) for a in range(0, int(g["t1"] - g["t0"]) - 29, 30)]
        print(f"     {NAME[tx]:6s} " + "  ".join(f"{v['slow']:+.2f}/{v['proj']:+.2f}" for v in vals))
    lyi = [r for r in S23 if r["w"]["ds"] == "ours" and r["w"]["lab"] == "lying" and r["links"]]
    def rel(r, key): l = r["links"]; return l["3"][key]["reg"][0] - np.mean([l["1"][key]["reg"][0], l["2"][key]["reg"][0]])
    for key in ("plain", "proj"):
        e = [rel(r, key) for r in emp if all(str(t) in r["links"] for t in (1, 2, 3))]; l = [rel(r, key) for r in lyi if all(str(t) in r["links"] for t in (1, 2, 3))]
        auc = np.mean([(x > y) + 0.5 * (x == y) for x in e for y in l]) if e and l else np.nan
        print(f"  yellow minus the other two ({key}): nobody home (user above Room A) median {np.median(e):+.3f} ({len(e)}), lying (user downstairs) {np.median(l):+.3f} ({len(l)}); AUC {auc:.2f}")


def part_c(C, SEG, visits):
    print("\n(c) COST TO A PERSON'S SIGNAL")
    rows = []
    for st in STAMPS:
        for g in SEG[st]:
            if g["room"] is None or g["replaced"] or g["kind"] != "teach" or g["act"] not in ("standing", "sitting", "walking"): continue
            s = stats(C[st], OWN[g["room"]], g["t0"] + 10, g["t0"] + 60); v = mdb(s["fast"] if g["act"] == "walking" else s["slow"])
            rows.append(dict(st=st, id=g["id"], room=g["room"], act=g["act"], mark=g["mark"], t0=g["t0"], t1=g["t1"], m=v, rssi=s["rssi"]))
    xs, ys, acts = [], [], []
    for key in sorted({(r["room"], r["act"]) for r in rows}):
        rr = [r for r in rows if (r["room"], r["act"]) == key and np.isfinite(r["m"]) and np.isfinite(r["rssi"])]
        if len(rr) < 2: continue
        mm, rs = np.mean([r["m"] for r in rr]), np.mean([r["rssi"] for r in rr])
        for r in rr: xs.append(r["rssi"] - rs); ys.append(r["m"] - mm); acts.append(r["act"])
    xs, ys, acts = np.array(xs), np.array(ys), np.array(acts); rho, n = spearman(xs, ys)
    print(f"  (c1) own link's signal (dB) against its RSSI, room and activity means removed: Spearman {rho:+.2f} over {n} steps")
    for act in ("standing", "sitting", "walking"):
        m = acts == act
        if m.sum() > 2: rh, nn = spearman(xs[m], ys[m]); print(f"       {act}: {rh:+.2f} over {nn}")
    st = "2026-12-21_223210"; segs = SEG[st]; pairs = []
    std = [r for r in rows if r["st"] == st and r["act"] == "standing"]
    for key in sorted({(r["room"], r["mark"] or "bed") for r in std}):
        if key[1] == "bed":                           # next to the bed: round 1 (R1) against round 2, as probe_repeatability
            a = [r for r in std if (r["room"], "bed") == key and not r["mark"] and r["id"] in R1]; b = [r for r in std if (r["room"], "bed") == key and not r["mark"] and r["id"] not in R1]
        else:                                         # a floor mark: its two standing steps in time order, as probe_repeatability
            gs = sorted([r for r in std if r["mark"] == key[1]], key=lambda r: r["t0"]); a, b = (gs[:1], gs[1:2]) if len(gs) == 2 else ([], [])
        if a and b:
            a, b = a[0], b[0]; uses = 2 + 2 * sum(1 for g in segs if g["room"] == key[0] and a["t1"] < g["t0"] and g["t1"] < b["t0"])
            pairs.append(dict(key=key, dm=abs(a["m"] - b["m"]), drssi=abs(a["rssi"] - b["rssi"]), uses=uses))
    print(f"  (c2) standing repeat pairs on 2026-12-21 (round 1 against round 2, same spot, own board): {len(pairs)}; |difference| median {np.median([p['dm'] for p in pairs]):.1f} dB, "
          f"largest {max(p['dm'] for p in pairs):.1f}; uses of the own door between the two: {min(p['uses'] for p in pairs)} to {max(p['uses'] for p in pairs)} (every pair has some)")
    rho, n = spearman(np.array([p["drssi"] for p in pairs]), np.array([p["dm"] for p in pairs]))
    print(f"       |difference| against the own link's RSSI change between the two steps: Spearman {rho:+.2f} over {n} pairs; " + "; ".join(f"{p['key'][0][-1]}{p['key'][1] if p['key'][1] != 'bed' else ' bed'} {p['dm']:.1f} dB (RSSI {p['drssi']:.1f})" for p in pairs))


def main():
    assert os.environ.get("CSI_PERFIELD") == "1"; cache = Path(sys.argv[1])
    C = {st: ampcache.load(cache, st) for st in STAMPS}; SEG = {st: segments(st) for st in STAMPS}
    S23 = [r for r in json.loads(Path(sys.argv[2]).read_text()) if r["links"]]
    print("S26 (exploratory; plan docs/results/2026-12-22_s26_plan.md)\n")
    visits = part_a(C, SEG); part_b(C, SEG, S23); part_c(C, SEG, visits)


if __name__ == "__main__":
    main()
