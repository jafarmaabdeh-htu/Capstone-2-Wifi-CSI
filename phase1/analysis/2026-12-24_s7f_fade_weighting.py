"""Study 7 (exploratory; plan docs/results/2026-12-24_s7f_fade_weighting_plan.md, committed before this file as fb83376):
the plain slow statistic with subcarriers weighted by how weak their static level is (p = 1, 2, and the faded quarter),
against equal weights, on study 6's windows (raw lag-1 scale).

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-24_s7f_fade_weighting.py
"""
import importlib.util, json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import corrections  # noqa: E402
_s = importlib.util.spec_from_file_location("s6c", HERE / "2026-12-24_s6c_common_mode.py"); S6 = importlib.util.module_from_spec(_s); sys.modules["s6c"] = S6; _s.loader.exec_module(S6)
ts, sns = S6.ts, S6.sns
OWN = S6.OWN; VARIANTS = ["p0", "p1", "p2", "faded_quarter"]


def weighted_lag1(X, A, v):
    """X: high-passed blocks (blocks x subcarriers); A: each subcarrier's mean level over the window"""
    if len(X) < 20: return np.nan
    r = (X[:-1] * X[1:]).sum(0) / np.maximum((X ** 2).sum(0), 1e-12)
    if v == "p0": w = np.ones(len(r))
    elif v == "faded_quarter": w = (A <= np.quantile(A, 0.25)).astype(float)
    else: w = np.minimum((A / np.median(A)) ** (-int(v[1])), 10.0)
    return float(np.sum(w * r) / np.sum(w))


def values(d, A0, B0):
    t, seq, amp, _ = ts.sel(d, A0, B0); X = sns.blocks(t, amp, A0, B0)
    if len(X) < 40: return None
    H = sns.highpass(X); lev = amp.mean(0)
    return {v: weighted_lag1(H, lev, v) for v in VARIANTS}


def main():
    W = []
    for st in S6.SESS:
        sp = ROOT / f"phase1/data/{st}_session.json"; side = json.loads(sp.read_text()); corr = corrections.load(sp); rep = corrections.replaced(corr)
        rel = {r["segment"]: r["corrected"] for r in corr.get("relabel", []) if r.get("field") == "activity"}; want = []
        for g in side["segments"]:
            if g.get("deleted") or g["id"] in rep or g.get("t_start") is None or g.get("t_stop") is None: continue
            dur = g["t_stop"] - g["t_start"]; act = rel.get(g["id"], g.get("activity"))
            nob = (g["kind"] == "baseline" and act == "empty") or (g["kind"] == "test" and g.get("truth") == "Empty")
            if nob and dur >= S6.NOB_MIN:
                for a in np.arange(S6.NOB_FROM, dur - S6.NOB_LEN + 1e-6, S6.NOB_LEN): want.append((g["id"], "nobody", None, a, a + S6.NOB_LEN))
            elif g["kind"] == "teach" and act in ("sitting", "lying") and g.get("place") in OWN and dur >= 100: want.append((g["id"], act, g["place"], 30.0, 100.0))
        if not want: continue
        segs, data, raw = ts.load(sp, sorted({w[0] for w in want}))
        for sid, kind, room, a, b in want:
            g = segs[sid]; vals = {}
            for tx in (1, 2, 3):
                d = data[sid].get(tx); v = values(d, g["t_start"] + a, g["t_start"] + b) if d is not None else None
                if v is None: break
                vals[tx] = v
            if len(vals) == 3: W.append(dict(session=st, kind=kind, room=room, vals=vals))
        del data
    nob = [w for w in W if w["kind"] == "nobody"]
    print(f"STUDY 7 (exploratory; plan fb83376): fade-weighted slow statistic. Windows: {len(nob)} nobody-home, " + ", ".join(f"{k} {sum(w['kind'] == k for w in W)}" for k in ("sitting", "lying")) + " (raw lag-1 scale)")
    rs = lambda v: 1.4826 * np.median(np.abs(np.asarray(v) - np.median(v)))
    print("\nempty spread (robust spread over the nobody-home windows) per board, orange / white / yellow:")
    for v in VARIANTS: print(f"  {v:14s}: " + " / ".join(f"{rs([w['vals'][tx][v] for w in nob]):.4f}" for tx in (1, 2, 3)))
    print("\nAUC against the nobody-home windows (own board / highest board):")
    for kind in ("sitting", "lying"):
        P = [w for w in W if w["kind"] == kind]
        for v in VARIANTS:
            own = [w["vals"][OWN[w["room"]]][v] for w in P]; top = [max(w["vals"][tx][v] for tx in (1, 2, 3)) for w in P]
            n_own = [w["vals"][tx][v] for w in nob for tx in (1, 2, 3)]; n_top = [max(w["vals"][tx][v] for tx in (1, 2, 3)) for w in nob]
            print(f"  {kind:8s} {v:14s}: {S6.auc(own, n_own):.2f} / {S6.auc(top, n_top):.2f}")


if __name__ == "__main__":
    main()
