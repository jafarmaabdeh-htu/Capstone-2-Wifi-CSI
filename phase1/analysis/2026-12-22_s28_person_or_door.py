"""S28 (exploratory; plan docs/results/2026-12-22_s28_plan.md): is a still person's signal the person or the door?
(1) the boards whose antenna is on another room's door; (2) events at the same moment on two links; (3) does the own
board's still-person variation lie along its own door's change directions; (4) a door swaying by itself.

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-22_s28_person_or_door.py AMPCACHE S23_WINDOWS.json
"""
import importlib.util, json, os, sys
from math import comb
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
_d = importlib.util.spec_from_file_location("s26", HERE / "2026-12-22_s26_doors.py"); s26 = importlib.util.module_from_spec(_d); sys.modules["s26"] = s26; _d.loader.exec_module(s26)
sns, ampcache = s26.sns, s26.ampcache
OWN, NAME, LF, K = s26.OWN, s26.NAME, s26.LF, s26.K; Z = sns.J1_Z; LAG = 4; MINSHIFT = 20; NRAND = 200


def others(room): return [tx for tx in (1, 2, 3) if tx != OWN[room]]


def auc(pos, neg):
    pos, neg = np.asarray(pos, float), np.asarray(neg, float); return float(np.mean([(x > y) + 0.5 * (x == y) for x in pos for y in neg])) if len(pos) and len(neg) else np.nan


def fisher_greater(a, b, c, d):
    """one-sided p that the first row's share (a of a+b) exceeds the second's (c of c+d)"""
    n1, n2, k = a + b, c + d, a + c; tot = comb(n1 + n2, k)
    return sum(comb(n1, i) * comb(n2, k - i) for i in range(a, min(n1, k) + 1)) / tot


def blocks_db(c, tx, a, b):
    t, seq, rssi, amp = s26.arr(c, tx, a, b); X = sns.blocks(t, amp, a, b)
    return X, 20 * np.log10(np.maximum(X, 1e-3))


def field_center(M):
    M = M.copy()
    for f in (0, 1): idx = LF == f; M[..., idx] -= M[..., idx].mean(-1, keepdims=True)
    return M


def coincidence(e1, e2):
    a = (e1 - e1.mean()) / max(e1.std(), 1e-12); b = (e2 - e2.mean()) / max(e2.std(), 1e-12); n = len(a)
    r = np.real(np.fft.ifft(np.conj(np.fft.fft(a)) * np.fft.fft(b))) / n          # r[k] = mean a(t) b(t + k), circular
    def best(s): return max(r[(s + l) % n] for l in range(-LAG, LAG + 1))
    obs = best(0); null = np.array([best(s) for s in range(MINSHIFT, n - MINSHIFT + 1)])
    return obs > np.percentile(null, 95)


def energy(X, proj):
    Y = X @ sns.B3 if proj else X; H = sns.highpass(Y); return (H ** 2).sum(1)


def share(H, S): return float(((H @ S) ** 2).sum() / max((H ** 2).sum(), 1e-30))


def main():
    assert os.environ.get("CSI_PERFIELD") == "1"; cache = Path(sys.argv[1]); C = {st: ampcache.load(cache, st) for st in s26.STAMPS}; SEG = {st: s26.segments(st) for st in s26.STAMPS}
    room_of = {(st, g["id"]): g["room"] for st in s26.STAMPS for g in SEG[st]}
    S = [r for r in json.loads(Path(sys.argv[2]).read_text()) if r["links"] and r["w"]["ds"] == "ours" and all(str(t) in r["links"] for t in (1, 2, 3))]
    W = []
    for r in S:
        st, sid = r["w"]["rec"].split(" #"); w = dict(st=st, id=int(sid), lab=r["w"]["lab"], a=r["w"]["a"], b=r["w"]["b"], room=room_of.get((st, int(sid))), L={int(k): v for k, v in r["links"].items()})
        if w["lab"] in ("standing", "sitting", "empty"): W.append(w)
    emp = [w for w in W if w["lab"] == "empty"]
    print(f"S28 (exploratory; plan docs/results/2026-12-22_s28_plan.md): windows standing {sum(w['lab'] == 'standing' for w in W)}, sitting {sum(w['lab'] == 'sitting' for w in W)}, nobody home {len(emp)}\n")

    # ---------------------------------------------------------------------------------------- 1. other-door boards
    base = {}
    for st in s26.STAMPS:
        g = next(x for x in SEG[st] if x["kind"] == "baseline"); vals = {tx: [] for tx in (1, 2, 3)}; a = g["t0"] + sns.DROP_S
        while a + sns.V1_WIN <= g["t1"] + 1e-9:
            for tx in (1, 2, 3): s = s26.stats(C[st], tx, a, a + sns.V1_WIN); vals[tx].append((s["fast"], s["slow"]))
            a += sns.V1_STEP
        base[st] = vals
    def v1_without(w, room):
        o = others(room); F = [max(base[w["st"]][tx][i][0] for tx in o) for i in range(len(base[w["st"]][o[0]]))]; Sl = [max(base[w["st"]][tx][i][1] for tx in o) for i in range(len(base[w["st"]][o[0]]))]
        tf, ts = sns.v1_thresholds(F, Sl); return max(w["L"][tx]["fast"] for tx in o) > tf or max(w["L"][tx]["plain"]["reg"][0] for tx in o) > ts
    verdict = {}
    print("1. OTHER-DOOR BOARDS (the person's room's own board left out)")
    for lab in ("standing", "sitting"):
        P = [w for w in W if w["lab"] == lab]; res = {}
        for key, name in (("plain", "plain slow"), ("proj", "projection")):
            per = []
            for room in OWN:
                for tx in others(room):
                    pr = [w["L"][tx][key]["reg"][0] for w in P if w["room"] == room]
                    if pr: per.append(f"{room[-1]}:{NAME[tx]} {auc(pr, [w['L'][tx][key]['reg'][0] for w in emp]):.2f}")
            pooled = np.mean([np.mean([(max(w["L"][tx][key]["reg"][0] for tx in others(w["room"])) > max(e["L"][tx][key]["reg"][0] for tx in others(w["room"])))
                                       + 0.5 * (max(w["L"][tx][key]["reg"][0] for tx in others(w["room"])) == max(e["L"][tx][key]["reg"][0] for tx in others(w["room"]))) for e in emp]) for w in P])
            res[key] = pooled; print(f"  {lab} ({len(P)}), {name}: AUC per room:board " + ", ".join(per) + f"; pooled (better of the two) {pooled:.2f}")
        j1 = sum(any((w["L"][tx]["zf"] > Z) or (w["L"][tx]["plain"]["reg"][1] > Z) for tx in others(w["room"])) for w in P)
        sz = sum(any(w["L"][tx]["plain"]["reg"][1] > Z for tx in others(w["room"])) for w in P); pz = sum(any(w["L"][tx]["proj"]["reg"][1] > Z for tx in others(w["room"])) for w in P)
        v1 = sum(v1_without(w, w["room"]) for w in P)
        print(f"     counts without the own board: J1b-z {j1} of {len(P)}, plain slow z>5 {sz}, projection z>5 {pz}, V1 {v1}")
        res["found"] = max(j1, v1) / len(P); verdict[lab] = dict(auc=max(res["plain"], res["proj"]), found=res["found"])
    fa = {room: (sum(any((e["L"][tx]["zf"] > Z) or (e["L"][tx]["plain"]["reg"][1] > Z) for tx in others(room)) for e in emp), sum(v1_without(e, room) for e in emp)) for room in OWN}
    print("  nobody-home windows, the same board pairs (J1b-z / V1 firing): " + "; ".join(f"pair for {room}: {a} / {b} of {len(emp)}" for room, (a, b) in fa.items()))

    # ---------------------------------------------------------------------------------------- 2. simultaneous events
    print("\n2. SIMULTANEOUS EVENTS (energy of the high-passed 4 Hz series; best correlation within +-1 s against every circular shift of at least 5 s)")
    cache_X = {}
    def X_of(w, tx):
        k = (w["st"], w["a"], tx)
        if k not in cache_X: cache_X[k] = blocks_db(C[w["st"]], tx, w["a"], w["b"])
        return cache_X[k]
    for proj in (False, True):
        cnt = {}
        for w in W:
            pairs = [(OWN[w["room"]], o) for o in others(w["room"])] if w["lab"] != "empty" else [(own, o) for own in (1, 2, 3) for o in (1, 2, 3) if o != own]
            E = {tx: energy(X_of(w, tx)[0], proj) for tx in (1, 2, 3)}
            hits = [coincidence(E[a], E[b]) for a, b in pairs]; c = cnt.get(w["lab"], [0, 0]); c[0] += sum(hits); c[1] += len(hits); cnt[w["lab"]] = c
        e = cnt["empty"]; line = []
        for lab in ("standing", "sitting"):
            k, n = cnt[lab]; p = fisher_greater(k, n - k, e[0], e[1] - e[0]); line.append(f"{lab} {k} of {n} pairs ({100 * k / n:.0f} %, Fisher p {p:.3f})")
            verdict[lab].setdefault("coinc_p", []).append(p)
        print(f"  {'projection' if proj else 'plain'}: " + "; ".join(line) + f"; nobody home {e[0]} of {e[1]} ({100 * e[0] / e[1]:.0f} %)")

    # ---------------------------------------------------------------------------------------- 3 and 4. signature
    print("\n3. SIGNATURE (share of the high-passed 4 Hz dB series' variance in 6 directions)")
    visits = []
    with open(os.devnull, "w") as dn:
        so = sys.stdout; sys.stdout = dn
        try: visits = s26.part_a(C, SEG)
        finally: sys.stdout = so
    D = {tx: [] for tx in (1, 2, 3)}
    for v in visits:
        st, own = v["st"], v["own"]; x, y = s26.rest(C[st], own, v["t0"] - 40, v["t0"] - 25), s26.rest(C[st], own, v["t1"] + 25, v["t1"] + 40)
        if x is not None and y is not None: D[own].append(field_center(y[1] - x[1]))
    SUB, spans = {}, {}
    for tx in (1, 2, 3):
        M = np.array(D[tx]); _, sv, vt = np.linalg.svd(M, full_matrices=False); SUB[tx] = vt[:6].T; spans[tx] = (len(M), float((sv[:6] ** 2).sum() / (sv ** 2).sum()))   # uncentred: the mean change is a door direction too
    print("  door vectors per board and the share of their own variance their 6 main directions carry: " + "; ".join(f"{NAME[tx]} {n} vectors, {100 * s:.0f} %" for tx, (n, s) in spans.items()))
    allv = np.array([v for tx in (1, 2, 3) for v in D[tx]]); spec = {}
    for f in (0, 1):
        idx = np.where(LF == f)[0]; spec[f] = (np.abs(np.fft.rfft(allv[:, idx], axis=1)) ** 2).mean(0)
    rng = np.random.default_rng(28)
    def rand_sub():
        cols = []
        for _ in range(6):
            v = np.zeros(len(LF))
            for f in (0, 1):
                idx = np.where(LF == f)[0]; ph = np.exp(2j * np.pi * rng.random(len(spec[f]))); v[idx] = np.fft.irfft(np.sqrt(spec[f]) * ph, n=len(idx))
            cols.append(field_center(v))
        Q, _ = np.linalg.qr(np.column_stack(cols)); return Q
    RS = [rand_sub() for _ in range(NRAND)]
    def report(lab, wins):
        out = []
        for w in wins:
            own = OWN[w["room"]] if lab != "empty" else None
            for tx in ([own] if own else (1, 2, 3)):
                Xdb = X_of(w, tx)[1]; H = sns.highpass(field_center(Xdb)); r = [share(H, Q) for Q in RS]
                out.append(dict(door=share(H, SUB[tx]), b3=share(H, sns.B3), r95=float(np.percentile(r, 95)), rmed=float(np.median(r)), other=float(np.mean([share(H, SUB[o]) for o in (1, 2, 3) if o != tx]))))
        k = sum(o["door"] > o["r95"] for o in out)
        print(f"  {lab} ({len(out)} window-boards): own door directions {np.median([o['door'] for o in out]):.3f}, smooth projection {np.median([o['b3'] for o in out]):.3f}, "
              f"random smooth {np.median([o['rmed'] for o in out]):.3f} (95th percentile {np.median([o['r95'] for o in out]):.3f}), other boards' door directions {np.median([o['other'] for o in out]):.3f}; "
              f"own door above the random 95th percentile in {k} of {len(out)}")
        return out
    sig = {lab: report(lab, [w for w in W if w["lab"] == lab]) for lab in ("standing", "sitting")}
    print("\n4. A DOOR SWAYING BY ITSELF (nobody home, each board with its own door directions)"); report("empty", emp)

    print("\nVERDICT (plan): person if the other-door boards see it (pooled AUC >= 0.80, or J1b-z/V1 without the own board find half) or coincidences exceed nobody home (p < 0.05), "
          "and the own board does not lie in its door directions above random; door if none of the first two and it does")
    for lab in ("standing", "sitting"):
        v = verdict[lab]; seen = v["auc"] >= 0.80 or v["found"] >= 0.5; coin = min(v["coinc_p"]) < 0.05
        door_sig = np.median([o["door"] > o["r95"] and o["door"] > o["b3"] for o in sig[lab]]) >= 0.5
        call = "THE PERSON" if (seen or coin) and not door_sig else ("THE DOOR" if (v["auc"] < 0.65 and v["found"] < 0.5 and not coin and door_sig) else "CANNOT TELL")
        print(f"  {lab}: other-door boards AUC {v['auc']:.2f}, found without the own board {100 * v['found']:.0f} %; coincidence p (plain, projection) {', '.join(f'{p:.3f}' for p in v['coinc_p'])}; "
              f"door signature in most windows: {'yes' if door_sig else 'no'} -> {call}")


if __name__ == "__main__":
    main()
