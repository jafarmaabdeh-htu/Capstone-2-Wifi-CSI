"""Figure: what a door passage looks like. Median over all steps of each room (tonight) of m = lag1 / (1 - lag1) per link,
per second, from 25 s before the step's start (entry) and from its end to 20 s after (exit)."""
import importlib.util, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import svgplot
def mod(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
nt = mod("nt", "phase1/analysis/2026-12-22_night_tracker_rule.py"); de = mod("de", "phase1/analysis/2026-12-22_door_events.py")
d = de.prepare(nt.load(Path(sys.argv[1]) / "rawtrace_2026-12-21_223210.npz"))
segs = [g for g in d["meta"]["segments"] if not g.get("deleted") and g["kind"] == "teach" and g.get("place") in de.ROOMS]
fig = svgplot.Fig(w=1100, h=620, title="A door passage: median m = lag1/(1-lag1) per link around entering (left) and leaving (right) each room",
                  xlabel="seconds before the step's start (entry) | seconds after its end (exit), shifted by 30", ylabel="", xlim=(-26, 51), ylim=(0, 3.3))
names = {0: "TX1 orange (Room C)", 1: "TX2 white (Room B)", 2: "TX3 yellow (Room A)"}
for r_, room in enumerate(("Room A", "Room B", "Room C")):
    y0 = 2.2 - 1.1 * r_
    gs = [g for g in segs if g["place"] == room]
    for k in range(3):
        ent = np.array([[np.nanmedian(d["m"][(d["t"] >= g["t_start"] + s) & (d["t"] < g["t_start"] + s + 1), k]) if ((d["t"] >= g["t_start"] + s) & (d["t"] < g["t_start"] + s + 1)).any() else np.nan for s in range(-25, 0)] for g in gs])
        ext = np.array([[np.nanmedian(d["m"][(d["t"] >= g["t_stop"] + s) & (d["t"] < g["t_stop"] + s + 1), k]) if ((d["t"] >= g["t_stop"] + s) & (d["t"] < g["t_stop"] + s + 1)).any() else np.nan for s in range(0, 20)] for g in gs])
        me, mx = np.nanmedian(ent, 0), np.nanmedian(ext, 0)
        fig.line(np.arange(-25, 0) + 0.5, y0 + np.clip(me, 0, 1.0) * 0.9, color=svgplot.PALETTE[f"TX{k + 1}"], width=2, label=names[k] if r_ == 0 else None)
        fig.line(np.arange(0, 20) + 30.5, y0 + np.clip(mx, 0, 1.0) * 0.9, color=svgplot.PALETTE[f"TX{k + 1}"], width=2)
    fig.text(-25, y0 + 0.95, f"{room} ({len(gs)} steps): entering", size=11); fig.text(30, y0 + 0.95, "leaving", size=11)
    fig.line([0, 0], [y0, y0 + 0.9], color="#999", width=1, dash="3,3"); fig.line([30, 30], [y0, y0 + 0.9], color="#999", width=1, dash="3,3")
p = ROOT / "docs/results/img/2026-12-21_door_passages.svg"; fig.save(p); print(svgplot.to_png(p))
