"""RB-3b (plan docs/results/2026-12-27_rb_plan.md, 00cca4f; exploratory, after the test): is the spectral-edge
("Doppler") distance measure real, and does it carry? The measure as RB-3; frozen cuts 5.96 / 22.70 Hz. Prints only.

    .venv-ml/bin/python -I phase1/analysis/2026-12-27_rb3b.py > phase1/analysis/2026-12-27_rb3b_output.txt
"""
import contextlib, importlib.util, io, json, sys
from pathlib import Path
import numpy as np
from scipy.signal import welch

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m
    with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(m)
    return m


rb3 = _load("rb3", HERE / "2026-12-27_rb3.py"); ra = rb3.ra; ts, bs, sns = rb3.ts, rb3.bs, rb3.sns
C12, C23 = 5.96, 22.70
TODAY = "2026-12-27_084520"; S24 = "2026-12-24_205425"; S21 = "2026-12-21_223210"


def f_edge(amp, p=0.90):
    """rb3.doppler with the power point p (p = 0.90 is rb3.doppler itself, checked below)"""
    X = amp @ sns.B3; k = np.ones(100) / 100.0
    Xh = X - np.column_stack([np.convolve(X[:, j], k, mode="same") for j in range(X.shape[1])])
    f, P = welch(Xh, fs=100.0, nperseg=256, axis=0); P = P.sum(1); band = (f >= 0.5) & (f <= 50.0)
    c = np.cumsum(P[band]); return float(f[band][np.searchsorted(c, p * c[-1])])


def edge(d, A, B, p=0.90):
    t, seq, amp, _ = ts.sel(d, A, B)
    if len(t) < 300: return np.nan
    return f_edge(amp, p)


def cls3(v):
    return 1 if v < C12 else (3 if v > C23 else 2)


def nm(m): return {1: "very close", 2: "close", 3: "far"}[m]


def main():
    print(f"RB-3b, after the test (plan 00cca4f). Frozen cuts: very close under {C12} Hz, far above {C23} Hz.\n")
    side = json.loads((ROOT / f"phase1/data/{TODAY}_session.json").read_text())
    L = {e["trial"]: e for e in json.loads(ra.LIST.read_text())["trials"]}
    seg = {g["plan_step"]: g for g in side["segments"] if not g.get("deleted")}
    wk27 = [(n, L[n]["mark"]) for n in range(1, 29) if L[n]["kind"] == "walk"]
    still27 = [(n, ra.KIND[L[n]["kind"]]) for n in range(1, 29) if L[n]["kind"] != "walk"]
    ids27 = [seg[f"BT_{n:02d}"]["id"] for n in range(1, 29)] + [seg["SW_A"]["id"]]
    s27, d27, _ = ts.load(ROOT / f"phase1/data/{TODAY}_session.json", ids27)
    M = json.loads(bs.T24_MAP.read_text()); steps = M["steps"]
    dm = {r: [(s, int(s.split("_")[1][1])) for s in steps if s.startswith("DM") and s[2].isdigit() and s.split("_")[1][0] == r] for r in "ABC"}
    s24, d24, _ = ts.load(ROOT / M["session"], [steps[s] for r in "ABC" for s, _ in dm[r]] + [steps["DW_A_long"]])

    def w27(n, a=30.0, b=100.0):
        g = s27[seg[f"BT_{n:02d}"]["id"]]; return d27[seg[f"BT_{n:02d}"]["id"]], g["t_start"] + a, g["t_start"] + b

    def w24(s, a=10.0, b=55.0):
        g = s24[steps[s]]; return d24[steps[s]], g["t_start"] + a, g["t_start"] + b

    # check: p = 0.90 equals RB-3's doppler
    d, A, B = w27(wk27[0][0]); t, seq, amp, _ = ts.sel(d[3], A, B); assert f_edge(amp, 0.90) == rb3.doppler(amp)

    # 1. sensitivity
    print("=== 1. Sensitivity (Room A, yellow): A1 against A2 fitted on one night, tested on the other; three classes by the training night's medians")
    variants = [(f"{int(p * 100)} %", p, None) for p in (0.80, 0.85, 0.90, 0.95)] + [("90 %, first half", 0.90, 0), ("90 %, second half", 0.90, 1)]
    for name, p, half in variants:
        def v27(n):
            d, A, B = w27(n) if half is None else (w27(n, 30.0, 65.0) if half == 0 else w27(n, 65.0, 100.0)); return edge(d[3], A, B, p)
        def v24(s):
            d, A, B = w24(s) if half is None else (w24(s, 10.0, 32.5) if half == 0 else w24(s, 32.5, 55.0)); return edge(d[3], A, B, p)
        V27 = [(m, v27(n)) for n, m in wk27]; V24 = [(m, v24(s)) for s, m in dm["A"]]
        a = [(v, m == 1) for m, v in V24 if m in (1, 2)]; b = [(v, m == 1) for m, v in V27 if m in (1, 2)]
        r1 = rb3.fit_test(a, b); r2 = rb3.fit_test(b, a)
        out = []
        for Va, Vb in ((V24, V27), (V27, V24)):
            med = {k: np.median([v for m, v in Va if m == k]) for k in (1, 2, 3)}
            out.append(sum(min((1, 2, 3), key=lambda k: abs(v - med[k])) == m for m, v in Vb))
        print(f"  {name:18s} A1/A2: 24->27 {r1[1]}/8, 27->24 {r2[1]}/8 | three classes: 24->27 {out[0]}/12, 27->24 {out[1]}/12 | "
              f"A1 {', '.join(f'{v:.1f}' for m, v in V24 + V27 if m == 1)}; A2 {', '.join(f'{v:.1f}' for m, v in V24 + V27 if m == 2)}")

    # 2. luck over the whole list
    print("\n=== 2. Luck over the list: A1/A2 labels shuffled within each night, all nine candidates, 1000 runs")
    w27r = {n: (s27[seg[f'BT_{n:02d}']['id']]['t_start'] + 30, s27[seg[f'BT_{n:02d}']['id']]['t_start'] + 100) for n, m in wk27 if m in (1, 2)}
    s27e, d27e, _ = ts.load(ROOT / f"phase1/data/{TODAY}_session.json", [seg["main 2"]["id"]]); ge = s27e[seg["main 2"]["id"]]
    w27r["empty"] = (ge["t_start"] + 30, ge["t_stop"]); pk27 = rb3.rawpk(TODAY, w27r); e27 = float(np.median(pk27["empty"][:, 2]))
    w24r = {s: (s24[steps[s]]["t_start"] + 10, s24[steps[s]]["t_start"] + 55) for s, m in dm["A"] if m in (1, 2)}
    s24e, d24e, _ = ts.load(ROOT / M["session"], [M["baseline"]]); gb = s24e[M["baseline"]]
    w24r["empty"] = (gb["t_start"] + 30, gb["t_stop"]); pk24 = rb3.rawpk(S24, w24r); e24 = float(np.median(pk24["empty"][:, 2]))
    F24 = [(m == 1, rb3.features(d24[steps[s]][3], *w24r[s], pk24[s], e24)) for s, m in dm["A"] if m in (1, 2)]
    F27 = [(m == 1, rb3.features(d27[seg[f'BT_{n:02d}']['id']][3], *w27r[n], pk27[n], e27)) for n, m in wk27 if m in (1, 2)]
    def best_both(y24, y27):
        hits = []
        for c in rb3.CANDS:
            a = [(f[c], y) for (_, f), y in zip(F24, y24)]; b = [(f[c], y) for (_, f), y in zip(F27, y27)]
            if rb3.fit_test(a, b)[1] == 8 and rb3.fit_test(b, a)[1] == 8: hits.append(c)
        return hits
    real = best_both([y for y, _ in F24], [y for y, _ in F27])
    rng = np.random.default_rng(20261227); runs = 1000; k = 0; who = {}
    for _ in range(runs):
        h = best_both(list(rng.permutation([y for y, _ in F24])), list(rng.permutation([y for y, _ in F27])))
        if h: k += 1
        for c in h: who[c] = who.get(c, 0) + 1
    print(f"  the real labels: candidates at 8/8 both ways: {real}")
    print(f"  shuffled: runs where any candidate reached 8/8 both ways: {k} of {runs} -> p = {(1 + k) / (1 + runs):.4f}; by candidate: {who or 'none'}")

    # 3. out of sample, frozen cuts
    print("\n=== 3. Out of sample, frozen cuts, no refit (three classes; far against near)")
    rows = []
    def test(name, items):
        r3 = sum(cls3(v) == m for m, v in items); rf = sum((cls3(v) == 3) == (m == 3) for m, v in items)
        rows.append((name, len(items), r3, rf))
        print(f"  {name}: three classes {r3}/{len(items)}; far against near {rf}/{len(items)} | " + "; ".join(f"mark {m} {v:.1f} Hz -> {nm(cls3(v))}" for m, v in items))
    test("Room A, 24 Dec + today (the walks the cuts came from; in sample)", [(m, edge(w24(s)[0][3], *w24(s)[1:])) for s, m in dm["A"]] + [(m, edge(w27(n)[0][3], *w27(n)[1:])) for n, m in wk27])
    s21, d21, _ = ts.load(bs.side(S21), [46, 47, 48, 49, 50, 51, 52, 53, 54])
    circ = {"A": [(47, 1), (50, 2), (53, 3)], "B": [(51, 1), (54, 2), (48, 3)], "C": [(49, 1), (46, 2), (52, 3)]}
    TXR = {"A": 3, "B": 2, "C": 1}
    test("a) 21 Dec Room A small circles, yellow", [(m, edge(d21[i][3], s21[i]["t_start"] + 10, s21[i]["t_start"] + 55)) for i, m in circ["A"]])
    test("b) 24 Dec Room C distance steps, orange", [(m, edge(w24(s)[0][1], *w24(s)[1:])) for s, m in dm["C"]])
    test("b) 24 Dec Room B distance steps, white", [(m, edge(w24(s)[0][2], *w24(s)[1:])) for s, m in dm["B"]])
    test("b) 21 Dec Room B small circles, white", [(m, edge(d21[i][2], s21[i]["t_start"] + 10, s21[i]["t_start"] + 55)) for i, m in circ["B"]])
    test("b) 21 Dec Room C small circles, orange", [(m, edge(d21[i][1], s21[i]["t_start"] + 10, s21[i]["t_start"] + 55)) for i, m in circ["C"]])
    print("  marks on 21 Dec: A1-A3, B1-B3, C1-C3 at 0.5 / 1.75 / 3.70 m from each room's door board = very close / close / far (60 s small circles on the mark)")
    # c) free walks
    for name, g, d in (("today SW_A", s27[seg["SW_A"]["id"]], d27[seg["SW_A"]["id"]][3]), ("24 Dec long Room A walk", s24[steps["DW_A_long"]], d24[steps["DW_A_long"]][3])):
        vals = []; a = g["t_start"]
        while a + 10.0 <= g["t_stop"] + 1e-6:
            v = edge(d, a, a + 10.0)
            if np.isfinite(v): vals.append(cls3(v))
            a += 5.0
        c = {k: vals.count(k) for k in (1, 2, 3)}
        print(f"  c) {name}: {len(vals)} windows of 10 s: very close {c[1]}, close {c[2]}, far {c[3]}")
    # 4. still and empty
    print("\n=== 4. A still person and the empty house (today, 30-100 s): the 90 % point")
    for cl in ("standing", "sitting", "lying", "empty"):
        v = [edge(w27(n)[0][3], *w27(n)[1:]) for n, c in still27 if c == cl]
        print(f"  {cl}: {', '.join(f'{x:.1f}' for x in v)} Hz -> " + ", ".join(nm(cls3(x)) for x in v))
    print("\n=== TABLE (frozen cuts)")
    for name, n, r3, rf in rows: print(f"  {name} | n {n} | three classes {r3}/{n} | far against near {rf}/{n}")


if __name__ == "__main__":
    main()
