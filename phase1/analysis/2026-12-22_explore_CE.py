"""Exploration C (structure maps) and E (generalisation across sessions, data need). Read-only, numpy only.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_explore_CE.py FEATURES.npz

C. PCA of tonight's windows: static features (signal shape and RSSI against the baseline, 30) and door-independent
   features (33), coloured by room, by time of night and by white's state epoch (white jumped at 22:55, 23:53 and
   00:31). Expected (stated before running): static features group by time / door state, motion features by room.
E. Room for a walker across sessions (2026-12-20 02:07 walks, 2026-12-20 22:23 room blind tests, tonight's walks):
   leave one session out with the page's model (shrunk LDA) on the page's baseline-relative slow variation (primary),
   per-session z-scores and per-session ranks (exploratory); learning curve: seconds of teaching per room
   (from the other two sessions) against walks right tonight.
"""
import json
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "phase1" / "session")); sys.path.insert(0, str(Path(__file__).parent))
import session as S  # noqa: E402
import svgplot  # noqa: E402

IMG = ROOT / "docs/results/img"
PER = 21
STATIC = [k * PER + j for k in range(3) for j in range(9, 19)]
DOORFREE = [k * PER + j for k in range(3) for j in list(range(0, 9)) + [19, 20]]
ROOMS4 = ("Room A", "Room B", "Room C", "Hallway")
rng = np.random.default_rng(20261222)


def save(fig, name):
    p = IMG / name; fig.save(p)
    subprocess.run(["qlmanage", "-t", "-s", "1400", "-o", str(IMG), str(p)], capture_output=True, timeout=60)
    if (IMG / (p.name + ".png")).exists():
        (IMG / (p.name + ".png")).rename(p.with_suffix(".png"))


def pca2(X):
    Z = (X - X.mean(0)) / (X.std(0) + 1e-9)
    u, s, vt = np.linalg.svd(Z, full_matrices=False)
    return Z @ vt[:2].T, (s[:2] ** 2) / (s ** 2).sum()


def epoch_of(t):
    h = datetime.fromtimestamp(t).strftime("%H:%M")
    h = h if h >= "12" else str(int(h[:2]) + 24) + h[2:]
    return "before 22:55" if h < "22:55" else "22:55-23:53" if h < "23:53" else "23:53-00:31" if h < "24:31" else "after 00:31"


def main():
    z = np.load(sys.argv[1]); X, P, T = z["X"], z["P"], z["t"]; meta = json.loads(str(z["meta"]))
    sess = np.array([m["session"] for m in meta]); rep = np.array([m["replaced"] for m in meta])
    place = np.array([m["place"] or "" for m in meta], dtype=object); act = np.array([m["activity"] or "" for m in meta], dtype=object)
    kind = np.array([m["kind"] for m in meta]); truth = np.array([m["truth"] or "" for m in meta], dtype=object)
    sid = np.array([f"{m['session']}#{m['id']}" for m in meta])
    tonight = (sess == "2026-12-21_223210") & ~rep & (kind == "teach") & (np.array([m["mark"] is None for m in meta]))
    sub = np.where(tonight)[0][::4]
    print(f"C. {len(sub)} windows of tonight's unmarked teach steps (every 4th)")
    eps = np.array([epoch_of(T[i]) for i in sub]); hrs = np.array([(T[i] - T[sub[0]]) / 3600 for i in sub])
    for name, cols in (("static (30)", STATIC), ("door-independent (33)", DOORFREE)):
        Y, ev = pca2(X[sub][:, cols])
        # how much of the 2-D map is explained by room vs by epoch: share of variance between group means
        def between(lab):
            tot = ((Y - Y.mean(0)) ** 2).sum()
            return sum(((Y[lab == g].mean(0) - Y.mean(0)) ** 2).sum() * (lab == g).sum() for g in set(lab)) / tot
        rooms = place[sub]
        print(f"  {name}: PC1+PC2 explain {100 * ev.sum():.0f} %; share of the map's variance between groups: "
              f"room {100 * between(rooms):.0f} %, white's state epoch {100 * between(eps):.0f} %, activity {100 * between(act[sub]):.0f} %")
        for colour_by, labels in (("room", rooms), ("epoch", eps)):
            fig = svgplot.Fig(w=760, h=520, title=f"PCA of {name} features, coloured by {colour_by}", xlabel="PC1", ylabel="PC2")
            cols_ep = {"before 22:55": "#56B4E9", "22:55-23:53": "#009E73", "23:53-00:31": "#E69F00", "after 00:31": "#CC79A7"}
            for g in sorted(set(labels)):
                sel = labels == g
                fig.points(Y[sel, 0], Y[sel, 1], color=(svgplot.PALETTE.get(g) if colour_by == "room" else cols_ep[g]), r=2.5, label=g)
            save(fig, f"2026-12-21_pca_{'static' if name.startswith('static') else 'doorfree'}_{colour_by}.svg")
    # ---------- E ----------
    print("\nE. Room for a walker across sessions (walks; room blind tests count as walks of their truth)")
    walk = ~rep & (((kind == "teach") & (act == "walking") & np.isin(place, ROOMS4) & np.array([m["mark"] is None for m in meta]))
                   | ((kind == "test") & np.isin(truth, ROOMS4)))
    lab = np.where(kind == "test", truth, place)
    sessions = ["2026-12-20_020702", "2026-12-20_222340", "2026-12-21_223210"]
    def norm(F, how):
        F = F.copy()
        for s in sessions:
            m = sess == s
            if how == "z-score per session":
                F[m] = (F[m] - F[m & walk].mean(0)) / (F[m & walk].std(0) + 1e-9)
            elif how == "rank per session":
                for j in range(F.shape[1]):
                    ref = np.sort(F[m & walk, j]); F[m, j] = np.searchsorted(ref, F[m, j]) / max(len(ref), 1)
        return F
    for how in ("baseline-relative (page, primary)", "z-score per session", "rank per session"):
        F = norm(P, how)
        line = []
        for held in sessions:
            tr = walk & (sess != held); te = walk & (sess == held)
            m = S.LDA().fit(F[tr], list(lab[tr])); pred = np.array(m.classes)[m.proba(F[te])[0].argmax(1)]
            steps = sorted(set(sid[te])); right = sum(Counter(pred[sid[te] == s]).most_common(1)[0][0] == lab[te][sid[te] == s][0] for s in steps)
            line.append(f"{held[:13]}: {100 * np.mean(pred == lab[te]):.0f} % of windows, {right}/{len(steps)} walks")
        print(f"  {how}: " + "; ".join(line))
    print("\n  learning curve: train on the two 2026-12-20 sessions with N seconds of walking per room, test on tonight's walks")
    te = walk & (sess == "2026-12-21_223210"); steps = sorted(set(sid[te]))
    pts = []
    for sec in (10, 20, 40, 80, 160, 1e9):
        accs = []
        for rep_ in range(20):
            tr_idx = []
            for r in ROOMS4:
                idx = np.where(walk & (sess != "2026-12-21_223210") & (lab == r))[0]
                k = min(len(idx), int(sec * 2))             # 2 windows per second
                if k:
                    start = rng.integers(0, len(idx) - k + 1); tr_idx += list(idx[start:start + k])
            tr_idx = np.array(tr_idx)
            m = S.LDA().fit(P[tr_idx], list(lab[tr_idx])); pred = np.array(m.classes)[m.proba(P[te])[0].argmax(1)]
            accs.append((np.mean(pred == lab[te]), sum(Counter(pred[sid[te] == s]).most_common(1)[0][0] == lab[te][sid[te] == s][0] for s in steps)))
            if sec >= 1e9:
                break
        a = np.array(accs)
        pts.append((min(sec, 600), a[:, 0].mean(), a[:, 1].mean()))
        print(f"    {('all' if sec >= 1e9 else f'{sec:.0f} s'):>5s} per room: {100 * a[:, 0].mean():.0f} % of windows, {a[:, 1].mean():.1f}/{len(steps)} walks (mean of {len(a)} draws)")
    fig = svgplot.Fig(title="Data need: seconds of walking per room taught (other sessions) vs tonight's walks", xlabel="seconds per room (log)",
                      ylabel="share of tonight's windows right", logx=True, xlim=(7, 900), ylim=(0, 1))
    fig.line([p[0] for p in pts], [p[1] for p in pts], color="#0072B2", width=2); fig.points([p[0] for p in pts], [p[1] for p in pts], color="#0072B2", r=4)
    save(fig, "2026-12-21_learning_curve.svg")


if __name__ == "__main__":
    main()
