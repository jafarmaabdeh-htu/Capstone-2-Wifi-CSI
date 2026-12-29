"""S20 summary: the table and the scaling fit from 2026-12-22_s20_packet_rate.py's results (exploratory).

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_s20_summary.py S20_RESULTS.json
"""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
R = json.loads(Path(sys.argv[1]).read_text()); NS = sorted({r["n"] for r in R}); RATE0 = 98.0


def auc(pos, neg):
    pos, neg = [x for x in pos if x is not None and np.isfinite(x)], [x for x in neg if x is not None and np.isfinite(x)]
    return float(np.mean([(p > q) + 0.5 * (p == q) for p in pos for q in neg])) if pos and neg else np.nan


def f(x): return np.nan if x is None else float(x)


def per_copy(r, way):
    W = r["w"]; step = [w for w in W if w["kind"] == "step50"]; sit = [w for w in W if w["kind"] == "sit70"]
    get = lambda ws, lab, key: [f(w[key][way]) if isinstance(w[key], dict) else f(w[key]) for w in ws if w["lab"] == lab]
    wk, sd, nb = get(step, "walking", "fast"), get(step, "standing", "fast"), get(step, "nobody", "fast")
    out = {"fast nobody": np.nanmedian(nb), "fast standing": np.nanmedian(sd), "fast walking": np.nanmedian(wk),
           "walking called walking at 0.05": sum(x > 0.05 for x in wk if np.isfinite(x)), "standing called still at 0.05": sum(x <= 0.05 for x in sd if np.isfinite(x)),
           "walking vs standing AUC": auc(wk, sd)}
    cuts = sorted(set(x for x in wk + sd if np.isfinite(x))); best = max(((np.mean([x >= c for x in wk]) + np.mean([x < c for x in sd])) / 2 for c in cuts), default=np.nan)
    out["best cut, balanced accuracy"] = best
    for key, nm in (("slow", "plain"), ("proj", "projection")):
        s_, n_ = get(sit, "sitting", key), get(sit, "nobody", key); out[f"sitting {nm} AUC"] = auc(s_, n_)
        r_ = np.nanmedian(s_); out[f"sitting {nm} m (dB)"] = 10 * np.log10(r_ / (1 - r_)) if 0 < r_ < 1 else np.nan
        s2, n2 = get(step, "standing", key), get(step, "nobody", key); out[f"standing {nm} AUC"] = auc(s2, n2)
        r2 = np.nanmedian(s2); out[f"standing {nm} m (dB)"] = 10 * np.log10(r2 / (1 - r2)) if 0 < r2 < 1 else np.nan
    pres = lambda w: (f(w["zf"].get(way)) or -np.inf) > 5 or (f(w["zs"]) or -np.inf) > 5
    out["J1b-z walking called walking"] = sum(pres(w) and (f(w["fast"][way]) or -np.inf) > 0.05 for w in step if w["lab"] == "walking")
    out["J1b-z standing present"] = sum(pres(w) for w in step if w["lab"] == "standing")
    out["J1b-z false alarms (nobody, 50 s)"] = sum(pres(w) for w in step if w["lab"] == "nobody")
    out["n nobody 50 s"] = sum(1 for w in step if w["lab"] == "nobody")
    out["room of a walker (strongest board)"] = sum(w["room"][way] == w["place"] for w in step if w["lab"] == "walking")
    for T, d in r["ttd"].items():
        out[f"noticed within {T} s: walking"] = d[way]["walking"][0]; out[f"noticed within {T} s: standing"] = d[way]["standing"][0]; out[f"false alarm within {T} s"] = d[way]["fa"]
    return out


def main():
    rows = {}
    for way in ("A", "B"):
        for n in NS:
            cp = [per_copy(r, way) for r in R if r["n"] == n]
            rows[(way, n)] = {k: [c[k] for c in cp] for k in cp[0]}
    keys = list(rows[("A", 1)].keys())
    print("S20: the 2026-12-21 recording thinned (median over the phases [lowest, highest]); 6 room walks, 6 standing and 6 sitting steps; nobody home 15 windows of 50 s and 12 of 70 s\n")
    hdr = "| Measure | way | " + " | ".join(f"{RATE0 / n:.0f}/s" for n in NS) + " |"
    print(hdr); print("|---|---|" + "---|" * len(NS))
    shared = [k for k in keys if any(s in k for s in ("plain", "projection"))]
    for k in keys:
        if k == "n nobody 50 s": continue
        for way in (("A",) if k in shared else ("A", "B")):
            cells = []
            for n in NS:
                v = np.array(rows[(way, n)][k], float); med = np.nanmedian(v) if np.isfinite(v).any() else np.nan
                if "AUC" in k or "accuracy" in k: cells.append(f"{med:.2f}" + (f" [{np.nanmin(v):.2f}, {np.nanmax(v):.2f}]" if n > 1 else ""))
                elif "fast" in k and "called" not in k: cells.append(f"{med:+.3f}")
                elif "m (dB)" in k: cells.append(f"{med:+.1f}" + (f" [{np.nanmin(v):+.1f}, {np.nanmax(v):+.1f}]" if n > 1 else ""))
                elif "false alarm within" in k: cells.append(f"{100 * med:.1f} %")
                else: cells.append(f"{med:g}" + (f" [{np.nanmin(v):g}, {np.nanmax(v):g}]" if n > 1 and np.nanmin(v) != np.nanmax(v) else ""))
            print(f"| {k} | {way if k not in shared else 'both'} | " + " | ".join(cells) + " |")
    print("\nthe scaling of the slow measures' S/N m with the rate (fit of the medians: m in dB against 10 log10 of the rate; slope 1 = in proportion to the rate, as white noise would give)")
    for k in ("sitting projection m (dB)", "sitting plain m (dB)", "standing projection m (dB)", "standing plain m (dB)"):
        x = np.array([10 * np.log10(RATE0 / n) for n in NS]); y = np.array([np.nanmedian(rows[("A", n)][k]) for n in NS]); ok = np.isfinite(y)
        if ok.sum() < 3: print(f"  {k}: too few finite points"); continue
        b, a = np.polyfit(x[ok], y[ok], 1); top = np.polyfit(x[ok][:3], y[ok][:3], 1)[0]
        pred = a + b * 10 * np.log10(250)
        print(f"  {k}: slope {b:.2f} over 10-98/s (between 33 and 98/s: {top:.2f}); at 98/s {y[0]:+.1f} dB; EXTRAPOLATED to 250/s: {pred:+.1f} dB "
              f"({pred - y[0]:+.1f} dB), assuming the noise stays white, loss does not rise, and the link carries the rate")


if __name__ == "__main__":
    main()
