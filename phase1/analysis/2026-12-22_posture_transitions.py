"""Exploratory: posture from the way in and out. For each Part 1 still step (replaced
steps out): per 1 s, the highest of the three links' lag-1 autocorrelation (consecutive packets, mean and trend
removed) from 25 s before the start to 5 s after it (sitting / lying down, or just stopping), and from 5 s before the
end to 25 s after it (getting up). Features: the last movement burst before the step (seconds above 0.1, peak, mean)
and the first one after it. Sitting vs lying (12 steps) and sitting / lying / standing (18) by leave one step out,
nearest centroid on standardised features.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_posture_transitions.py phase1/data/2026-12-21_223210_session.json
"""
import json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import corrections, rawwin
TH = 0.1


def acf1(t, seq, csi, a, b):
    amp = np.abs(csi[:, rawwin.GOOD]).astype(np.float64); out = []
    for s in np.arange(a, b, 1.0):
        sel = (t >= s) & (t < s + 1); x = amp[sel]; q = seq[sel]
        if len(q) < 40: out.append(np.nan); continue
        x = x - x.mean(0); tt = (q - q.mean()).astype(float); x -= np.outer(tt, (tt @ x) / (tt @ tt))
        i = np.where(np.diff(q) == 1)[0]; var = (x ** 2).mean(0)
        out.append(float(np.mean((x[i] * x[i + 1]).mean(0) / np.maximum(var, 1e-12))))
    return np.array(out)


def burst(v, last):
    on = np.nan_to_num(v, nan=0) > TH
    idx = np.where(on)[0]
    if not len(idx): return [0.0, 0.0, 0.0]
    j = idx[-1] if last else idx[0]; run = [j]
    step = -1 if last else 1
    while 0 <= run[-1] + step < len(on) and on[run[-1] + step]: run.append(run[-1] + step)
    seg = v[sorted(run)]
    return [float(len(run)), float(np.nanmax(seg)), float(np.nanmean(seg))]


def main():
    sp = Path(sys.argv[1]); side = json.loads(sp.read_text())
    corr = corrections.load(sp); rep = corrections.replaced(corr)
    steps = [g for g in side["segments"] if g.get("duration") and not g["deleted"] and g["kind"] == "teach" and not g.get("mark")
             and g.get("activity") in ("sitting", "lying", "standing") and g["id"] not in rep]
    wins = [(("in", g["id"]), g["t_start"] - 25, g["t_start"] + 5) for g in steps] + [(("out", g["id"]), g["t_stop"] - 5, g["t_stop"] + 25) for g in steps]
    data = rawwin.load(sp.parent / side["raw_file"], wins)
    F, y = [], []
    print("step  posture   way in: burst s / peak / mean   way out: burst s / peak / mean")
    for g in steps:
        vin = np.nanmax(np.vstack([acf1(*data[("in", g["id"])][tx], g["t_start"] - 25, g["t_start"] + 5) for tx in (1, 2, 3)]), 0)
        vout = np.nanmax(np.vstack([acf1(*data[("out", g["id"])][tx], g["t_stop"] - 5, g["t_stop"] + 25) for tx in (1, 2, 3)]), 0)
        f = burst(vin, last=True) + burst(vout, last=False); F.append(f); y.append(g["activity"])
        print(f"  #{g['id']:2d} {g['activity']:8s} {f[0]:4.0f} s {f[1]:+.2f} {f[2]:+.2f}          {f[3]:4.0f} s {f[4]:+.2f} {f[5]:+.2f}")
    F = np.array(F); y = np.array(y)
    for labels, name in ((("sitting", "lying"), "sitting vs lying"), (("sitting", "lying", "standing"), "sitting / lying / standing")):
        sel = np.isin(y, labels); Xs, ys = F[sel], y[sel]; ok = 0
        for i in range(len(ys)):
            tr = np.arange(len(ys)) != i; mu, sd = Xs[tr].mean(0), Xs[tr].std(0) + 1e-9
            cents = {c: ((Xs[tr][ys[tr] == c] - mu) / sd).mean(0) for c in labels}
            pred = min(cents, key=lambda c: np.sum(((Xs[i] - mu) / sd - cents[c]) ** 2)); ok += pred == ys[i]
        print(f"{name}: {ok}/{len(ys)} right, leave one step out (chance {max(np.sum(ys == c) for c in labels)}/{len(ys)})")


if __name__ == "__main__":
    main()
