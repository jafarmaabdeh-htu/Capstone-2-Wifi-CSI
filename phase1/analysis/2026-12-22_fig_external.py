"""Figures for S2-S4, S23 and ML-6 (plan 71bfa18), matplotlib and umap-learn from .venv-ml:
 1. S23's time scales: power per Hz of the 4 Hz block series in three bands, empty rooms and resting people;
 2. the fast statistic in the three buildings, every window, with the walking cut 0.05;
 3. every window of the three buildings in feature space (UMAP), by building and by activity, raw and per building.
Static images: legends and axis labels carry identity; the first three categorical slots of the dataviz reference
palette (validated all-pairs; orange and aqua below 3:1, so every colour also has its own marker shape).

    .venv-ml/bin/python -I phase1/analysis/2026-12-22_fig_external.py S23_WINDOWS.json ML6_BEST.json
"""
import importlib.util, json, sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; OUT = ROOT / "docs/results/img"
_b = importlib.util.spec_from_file_location("mlb", HERE / "2026-12-22_ml6_across_buildings.py"); mlb = importlib.util.module_from_spec(_b); _b.loader.exec_module(mlb)
C = ["#257de0", "#f47230", "#00b894"]; MK = ["o", "s", "^"]; TXT, TXT2, GRID = "#191919", "#666666", "#e3e3e3"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": TXT, "axes.labelcolor": TXT, "xtick.color": TXT2, "ytick.color": TXT2,
                     "axes.edgecolor": GRID, "axes.linewidth": 1.0, "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white"})


def style(ax, grid_axis="x"):
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    ax.grid(axis=grid_axis, color=GRID, linewidth=1.0, linestyle="-"); ax.set_axisbelow(True); ax.tick_params(length=0)


def title(fig, t, sub):
    fig.text(0.01, 0.985, t, ha="left", va="top", fontsize=12.5, fontweight="bold", color=TXT)
    fig.text(0.01, 0.94, sub, ha="left", va="top", fontsize=9.5, color=TXT2, linespacing=1.5)


def save(fig, name):
    for ext in ("png", "svg"): fig.savefig(OUT / f"{name}.{ext}", dpi=200)
    print(OUT / f"{name}.png")


def windows(path):
    R = [r for r in json.loads(Path(path).read_text()) if r["links"]]; out = []
    for r in R:
        w = r["w"]; l = max(r["links"].values(), key=lambda l: l["plain"]["reg"][0])
        out.append(dict(ds=w["ds"], lab=w["lab"], link=l, best_fast=max(x["fast"] for x in r["links"].values()), x=mlb.features(l)))
    return out


def fig_timescales(W):
    rows = [("ours", "empty", "Ours, empty"), ("3DO", "empty", "3DO, empty"), ("Wallhack", "empty", "Wallhack1.8k, empty"), None,
            ("ours", "standing", "Ours, standing"), ("ours", "sitting", "Ours, natural sitting"), ("ours", "lying", "Ours, lying"),
            ("3DO", "sitting", "3DO, sitting (moves by protocol)"), ("3DO", "lying", "3DO, lying (fall scenario)")]
    bands = (("0-0.05", "below 0.05 Hz"), ("0.05-0.2", "0.05-0.2 Hz"), ("0.2-2", "0.2-2 Hz"))
    fig, ax = plt.subplots(figsize=(10.2, 5.2)); fig.subplots_adjust(left=0.3, right=0.97, top=0.82, bottom=0.12)
    y = 0; ticks, labels = [], []
    for row in rows:
        if row is None: y += 0.6; continue
        ds, lab, name = row; L = [w["link"] for w in W if w["ds"] == ds and w["lab"] == lab]
        vals = [float(np.median([l["shape"]["dens"][b] for l in L])) for b, _ in bands]
        ax.plot([min(vals), max(vals)], [y, y], color=GRID, linewidth=2, solid_capstyle="round", zorder=1)
        for k, v in enumerate(vals): ax.scatter(v, y, s=60, marker=MK[k], color=C[k], edgecolor="white", linewidth=1.5, zorder=3)
        ticks.append(y); labels.append(f"{name}  ({len(L)})"); y += 1
    ax.axvline(1.0, color=TXT2, linewidth=1.5, linestyle=(0, (6, 4)), zorder=2)
    ax.text(1.04, -0.75, "white noise = 1", color=TXT2, fontsize=9, va="center")
    ax.set_xscale("log"); ax.set_xlim(0.7, 80); ax.set_xticks([1, 2, 5, 10, 20, 50]); ax.set_xticklabels(["1", "2", "5", "10", "20", "50"]); ax.minorticks_off(); ax.set_yticks(ticks); ax.set_yticklabels(labels); ax.invert_yaxis(); ax.set_ylim(y - 0.4, -1.2)
    ax.set_xlabel("power per Hz relative to the 1-2 Hz band (log scale; median of windows)"); style(ax, "x")
    ax.legend(handles=[Line2D([], [], marker=MK[k], color="white", markerfacecolor=C[k], markersize=8, label=n) for k, (_, n) in enumerate(bands)],
              loc="upper right", frameon=False, ncol=3, fontsize=9, bbox_to_anchor=(1.0, 1.0))
    title(fig, "Wallhack1.8k's empty rooms wander slowly, like a resting person; ours and 3DO's do not",
          "S23: the 4 Hz block series behind the slow statistic, per window (ours: the board that sees most). Counts of windows in brackets.")
    save(fig, "2026-12-22_ext_timescales")


def fig_fast(W):
    cats = [("ours", "empty"), ("ours", "walking"), ("ours", "standing"), ("ours", "sitting"), ("ours", "lying"),
            ("3DO", "empty"), ("3DO", "walking"), ("3DO", "sitting"), ("3DO", "lying"), ("Wallhack", "empty"), ("Wallhack", "walking")]
    grp = {"empty": 0, "walking": 1, "standing": 2, "sitting": 2, "lying": 2}; xs, rng = [], np.random.default_rng(0)
    fig, ax = plt.subplots(figsize=(10.2, 5.6)); fig.subplots_adjust(left=0.08, right=0.98, top=0.8, bottom=0.2)
    x = 0; pos = []
    for i, (ds, lab) in enumerate(cats):
        if i and cats[i - 1][0] != ds: x += 0.8
        v = np.array([w["best_fast"] for w in W if w["ds"] == ds and w["lab"] == lab]); g = grp[lab]
        ax.scatter(x + rng.uniform(-0.28, 0.28, len(v)), v, s=26, marker=MK[g], color=C[g], edgecolor="white", linewidth=0.8, zorder=3, alpha=0.9)
        pos.append((x, ds, lab, len(v))); x += 1
    ax.axhline(0.05, color=TXT2, linewidth=1.5, linestyle=(0, (6, 4)), zorder=2)
    ax.text(4.9, 0.056, "walking cut 0.05", color=TXT2, fontsize=9, ha="center", va="bottom")
    ax.set_yscale("symlog", linthresh=0.02, linscale=0.6); ax.set_ylim(-0.12, 1.05)
    ax.set_yticks([-0.1, -0.05, 0, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0]); ax.set_yticklabels(["-0.1", "-0.05", "0", "0.02", "0.05", "0.1", "0.2", "0.5", "1"])
    ax.set_xticks([p[0] for p in pos]); ax.set_xticklabels([f"{p[2]}\n({p[3]})" for p in pos], fontsize=9)
    for ds, name in (("ours", "Ours (four sessions)"), ("3DO", "3DO (three days)"), ("Wallhack", "Wallhack1.8k (four links)")):
        xx = [p[0] for p in pos if p[1] == ds]; ax.text(np.mean(xx), -0.17, name, transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=10, color=TXT)
    ax.set_xlim(-0.6, x - 0.4); ax.set_ylabel("fast statistic, best link (symlog scale)"); style(ax, "y")
    ax.yaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    fig.legend(handles=[Line2D([], [], marker=MK[g], color="white", markerfacecolor=C[g], markersize=8, label=n) for g, n in enumerate(("empty", "walking", "resting (standing, sitting, lying)"))],
               loc="upper right", bbox_to_anchor=(0.98, 0.875), frameon=False, fontsize=9, ncol=3)
    title(fig, "The fast cut alone finds walkers in three buildings, with no empty recording",
          "S23: every window's fast statistic (50-70 s). Empty windows above the cut: 0 of 24 at home, 0 of 90 in 3DO, 2 of 40 in Wallhack1.8k.\n"
          "Resting people at home mostly stay below it (3 of 24 standing windows cross it); 3DO's sitting and lying people moved by protocol and cross it.")
    save(fig, "2026-12-22_ext_fast_cut")


def fig_umap(W, best):
    import umap
    from sklearn.neighbors import NearestNeighbors
    rows = [dict(ds=w["ds"], lab=w["lab"], base=False, x=w["x"]) for w in W]
    X0 = np.array([r["x"] for r in rows], float); X0 = (X0 - X0.mean(0)) / np.where(X0.std(0) > 0, X0.std(0), 1)
    X1 = mlb.version(rows, best)
    if best != "per building": X1 = (X1 - X1.mean(0)) / np.where(X1.std(0) > 0, X1.std(0), 1)
    dsi = {"ours": 0, "3DO": 1, "Wallhack": 2}; grp = {"empty": 0, "walking": 1, "standing": 2, "sitting": 2, "lying": 2}
    kb = np.array([dsi[r["ds"]] for r in rows]); ka = np.array([grp[r["lab"]] for r in rows])
    def purity(X, k):                                   # share of each window's 10 nearest neighbours (in the 16 features) with the same label
        idx = NearestNeighbors(n_neighbors=11).fit(X).kneighbors(X, return_distance=False)[:, 1:]; return float(np.mean(k[idx] == k[:, None]))
    pur = [(purity(X, kb), purity(X, ka)) for X in (X0, X1)]
    chance_b = float(np.sum(np.bincount(kb) ** 2) / len(kb) ** 2); chance_a = float(np.sum(np.bincount(ka) ** 2) / len(ka) ** 2)
    E = [umap.UMAP(n_neighbors=15, min_dist=0.1, random_state=0).fit_transform(X) for X in (X0, X1)]
    fig, axs = plt.subplots(2, 2, figsize=(10.4, 9.6)); fig.subplots_adjust(left=0.03, right=0.99, top=0.84, bottom=0.08, hspace=0.3, wspace=0.06)
    names_ds = ("ours", "3DO", "Wallhack1.8k"); names_act = ("empty", "walking", "resting (standing, sitting, lying)")
    rnames = ("Features as they are (standardised over all windows together)", f"Each building standardised with its own windows, no labels used")
    for i, emb in enumerate(E):
        for j, (k, names) in enumerate(((kb, names_ds), (ka, names_act))):
            ax = axs[i, j]
            for g in range(3): ax.scatter(emb[k == g, 0], emb[k == g, 1], s=20, marker=MK[g], color=C[g], edgecolor="white", linewidth=0.6, alpha=0.9)
            ax.set_xticks([]); ax.set_yticks([]); [ax.spines[s_].set_visible(False) for s_ in ax.spines]
            ax.set_title(("coloured by building" if j == 0 else "coloured by activity") + f": {100 * pur[i][j]:.0f} % of nearest neighbours share it", fontsize=9.5, color=TXT2, loc="left")
        axs[i, 0].text(0, 1.13, rnames[i], transform=axs[i, 0].transAxes, fontsize=10.5, color=TXT, ha="left", fontweight="bold")
    for j, names in enumerate((names_ds, names_act)):
        axs[1, j].legend(handles=[Line2D([], [], marker=MK[g], color="white", markerfacecolor=C[g], markersize=8, label=names[g]) for g in range(3)],
                         loc="upper center", bbox_to_anchor=(0.5, -0.02), ncol=3, frameon=False, fontsize=9, handletextpad=0.3, columnspacing=1.2)
    title(fig, "Every window of the three buildings in feature space (UMAP of the 16 window statistics)",
          f"ML-6: {len(rows)} windows; shares of the 10 nearest neighbours measured in the 16 features. Same building: {100 * pur[0][0]:.0f} % as they are, {100 * pur[1][0]:.0f} % per building\n"
          f"(chance {100 * chance_b:.0f} %); same activity: {100 * pur[0][1]:.0f} % and {100 * pur[1][1]:.0f} % (chance {100 * chance_a:.0f} %). Standardising each building sharpens the activities; the buildings stay apart.")
    save(fig, "2026-12-22_ext_umap")
    print(f"neighbour shares: raw building {pur[0][0]:.3f}, activity {pur[0][1]:.3f}; {best}: building {pur[1][0]:.3f}, activity {pur[1][1]:.3f}")


def main():
    W = windows(sys.argv[1]); best = json.loads(Path(sys.argv[2]).read_text())["best"]
    fig_timescales(W); fig_fast(W); fig_umap(W, best)


if __name__ == "__main__":
    main()
