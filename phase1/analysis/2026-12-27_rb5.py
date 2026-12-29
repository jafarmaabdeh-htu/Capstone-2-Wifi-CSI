"""RB-5 (plan docs/results/2026-12-27_rb_plan.md, d2db6da; exploratory, after the test): numbers for figures, and the
spectral edge beside the fast level per room on 24 December. Prints, and writes 2026-12-27_rb5_figures.json.

    .venv-ml/bin/python -I phase1/analysis/2026-12-27_rb5.py > phase1/analysis/2026-12-27_rb5_output.txt
"""
import contextlib, importlib.util, io, json, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m
    with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(m)
    return m


rb3b = _load("rb3b", HERE / "2026-12-27_rb3b.py"); rb3 = rb3b.rb3; ra = rb3.ra; ts, bs, sns, rs = ra.ts, ra.bs, ra.sns, ra.rs
lr = _load("lr", HERE / "2026-12-25_l_resting.py")
TODAY = "2026-12-27_084520"; S21 = "2026-12-21_223210"
DIST = {1: 0.5, 2: 1.75, 3: 3.70}
OUT = HERE / "2026-12-27_rb5_figures.json"


def spearman(x, y):
    rx = np.argsort(np.argsort(x)).astype(float); ry = np.argsort(np.argsort(y)).astype(float)
    # average ranks for ties
    def avg(v):
        v = np.asarray(v, float); o = np.argsort(v); r = np.empty(len(v)); i = 0
        while i < len(v):
            j = i
            while j + 1 < len(v) and v[o[j + 1]] == v[o[i]]: j += 1
            r[o[i:j + 1]] = (i + j) / 2.0; i = j + 1
        return r
    rx, ry = avg(x), avg(y); return float(np.corrcoef(rx, ry)[0, 1])


def spectrum(d, g, a=30.0, b=120.0, npts=60):
    X = lr.blocks5(d[0], d[2], g["t_start"] + a, g["t_start"] + b)
    Y = X @ sns.B3; Y = Y - Y.mean(0); n = len(Y); w = np.hanning(n); N = 4 * n; f = np.fft.rfftfreq(N, 1 / 5.0)
    P = (np.abs(np.fft.rfft(Y * w[:, None], n=N, axis=0)) ** 2).sum(1); P = P / np.median(P[(f >= 0.08) & (f <= 1.0)])
    fg = np.linspace(0.05, 1.0, npts); return fg.tolist(), np.interp(fg, f, P).tolist()


def s1_of(d, g):
    X = lr.blocks5(d[0], d[2], g["t_start"] + 30.0, g["t_start"] + 90.0); return lr.periodo(X @ sns.B3, np.ones(len(X), bool))[0]


def main():
    print("RB-5, after the test (plan d2db6da).\n")
    fig = {"frozen_cuts_hz": {"very_close_below": rb3b.C12, "far_above": rb3b.C23}}
    side = json.loads((ROOT / f"phase1/data/{TODAY}_session.json").read_text())
    L = {e["trial"]: e for e in json.loads(ra.LIST.read_text())["trials"]}
    seg = {g["plan_step"]: g for g in side["segments"] if not g.get("deleted")}
    ids = [seg[f"BT_{n:02d}"]["id"] for n in range(1, 29)]
    s27, d27, _ = ts.load(ROOT / f"phase1/data/{TODAY}_session.json", ids)
    # per trial
    per = []
    for n, i in zip(range(1, 29), ids):
        x = ra.feats(d27[i][3], s27[i], 30.0, 100.0)
        per.append(dict(trial=n, truth=ra.KIND[L[n]["kind"]], mark=L[n]["mark"], r=round(x["r"], 4), breath_share=round(x["F3"], 3), move_share=round(x["F4"], 3)))
    fig["trials_27dec"] = per
    print("per trial (r unclamped, breathing share, movement share): " + json.dumps(per, separators=(",", ":")))
    # typical spectra
    spec = {}
    for cl in ("lying", "sitting", "standing", "empty"):
        cand = sorted(((s1_of(d27[i][3], s27[i]), n, i) for n, i in zip(range(1, 29), ids) if ra.KIND[L[n]["kind"]] == cl))
        s1, n, i = cand[1]; fg, P = spectrum(d27[i][3], s27[i])
        spec[cl] = dict(trial=n, S1_30_90=round(s1, 2), freq_hz=[round(v, 4) for v in fg], power_over_median=[round(v, 3) for v in P])
        print(f"typical {cl}: trial {n} (S1 {s1:.2f}); peak {fg[int(np.argmax(P))]:.3f} Hz = {60 * fg[int(np.argmax(P))]:.1f} per minute")
    fig["spectra_27dec"] = spec
    # walks: 24 Dec side steps (A on yellow, B on white, C on orange), today's Room A side steps, 21 Dec small circles
    M = json.loads(bs.T24_MAP.read_text()); steps = M["steps"]; TXR = {"A": 3, "B": 2, "C": 1}; BOARD = {3: "yellow", 2: "white", 1: "orange"}
    dm = [(s, s.split("_")[1][0], int(s.split("_")[1][1]), int(s[2])) for s in steps if s.startswith("DM") and s[2].isdigit()]
    s24, d24, _ = ts.load(ROOT / M["session"], [steps[s] for s, *_ in dm])
    s21, d21, _ = ts.load(bs.side(S21), [46, 47, 48, 49, 50, 51, 52, 53, 54])
    circ = [(47, "A", 1), (50, "A", 2), (53, "A", 3), (51, "B", 1), (54, "B", 2), (48, "B", 3), (49, "C", 1), (46, "C", 2), (52, "C", 3)]
    walks = []
    for s, room, mk, rd in dm:
        g = s24[steps[s]]; d = d24[steps[s]][TXR[room]]; A, B = g["t_start"] + 10, g["t_start"] + 55
        walks.append(dict(night="24 Dec", room=room, mark=mk, board=BOARD[TXR[room]], kind="side steps", round=rd, step=s,
                          edge_hz=round(rb3b.edge(d, A, B), 3), fast=round(ts.fast_level(d, A, B), 4)))
    for n in range(1, 29):
        if L[n]["kind"] != "walk": continue
        i = seg[f"BT_{n:02d}"]["id"]; g = s27[i]; d = d27[i][3]; A, B = g["t_start"] + 30, g["t_start"] + 100
        walks.append(dict(night="27 Dec", room="A", mark=L[n]["mark"], board="yellow", kind="side steps", round=L[n]["round"], step=f"BT_{n:02d}",
                          edge_hz=round(rb3b.edge(d, A, B), 3), fast=round(ts.fast_level(d, A, B), 4)))
    for i, room, mk in circ:
        g = s21[i]; d = d21[i][TXR[room]]; A, B = g["t_start"] + 10, g["t_start"] + 55
        walks.append(dict(night="21 Dec", room=room, mark=mk, board=BOARD[TXR[room]], kind="small circle", round=None, step=f"#{i}",
                          edge_hz=round(rb3b.edge(d, A, B), 3), fast=round(ts.fast_level(d, A, B), 4)))
    fig["walks"] = walks
    print("\nevery walk (night, room, mark, board, kind, spectral edge Hz, fast level):")
    for w in walks: print(f"  {w['night']} {w['room']}{w['mark']} {w['board']:6s} {w['kind']:12s} {w['step']:8s} edge {w['edge_hz']:6.2f} Hz  fast {w['fast']:+.3f}")
    # per room on 24 Dec: rho and leave-one-round-out three classes, the edge beside the fast level
    print("\n=== 24 Dec side steps, each room on its own board: Spearman rho with distance; three classes by leave one round out (nearest training median)")
    rows = []
    for room in ("A", "C", "B"):
        W = [w for w in walks if w["night"] == "24 Dec" and w["room"] == room]
        out = {}
        for key in ("edge_hz", "fast"):
            rho = spearman([DIST[w["mark"]] for w in W], [w[key] for w in W]); k = 0
            for rd in sorted(set(w["round"] for w in W)):
                tr = [w for w in W if w["round"] != rd]; te = [w for w in W if w["round"] == rd]
                med = {m: np.median([w[key] for w in tr if w["mark"] == m]) for m in (1, 2, 3) if any(w["mark"] == m for w in tr)}
                k += sum(min(med, key=lambda m: abs(w[key] - med[m])) == w["mark"] for w in te)
            out[key] = (rho, k, len(W))
        rows.append(dict(room=room, n=len(W), edge_rho=round(out["edge_hz"][0], 3), edge_loro=f"{out['edge_hz'][1]}/{len(W)}", fast_rho=round(out["fast"][0], 3), fast_loro=f"{out['fast'][1]}/{len(W)}"))
        print(f"  Room {room} ({len(W)} walks): spectral edge rho {out['edge_hz'][0]:+.2f}, three classes {out['edge_hz'][1]}/{len(W)} | fast level rho {out['fast'][0]:+.2f}, three classes {out['fast'][1]}/{len(W)}")
    fig["per_room_24dec"] = rows
    OUT.write_text(json.dumps(fig, indent=1) + "\n"); print(f"\nwrote {OUT.name}")


if __name__ == "__main__":
    main()
