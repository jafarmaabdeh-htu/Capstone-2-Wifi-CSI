"""Figure: the simple rules against the best trained model (six numpy families), balanced accuracy on data never seen
in training, task by task (numbers from 2026-12-22_ml_models.py, _ml_confound.py and _ml_followups.py)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import svgplot
ROOT = Path(__file__).resolve().parents[2]
T = [("presence", 0.88, 0.86, 0.5), ("walker's room", 0.87, 0.86, 1 / 3), ("still person's room", 0.63, 0.64, 1 / 3),
     ("activity, 5 classes, all features (leaky)", 0.77, 0.89, 0.2), ("activity, 4 classes, 20 s", 0.81, 0.82, 0.25),
     ("activity, 4 classes, 50 s", 0.98, 0.88, 0.25), ("Hallway or room", 0.95, 1.00, 0.5), ("distance of the mark", None, 0.37, 1 / 3)]
fig = svgplot.Fig(w=1000, h=470, title="The simple rules against the best trained model, on data the models never saw (balanced accuracy)",
                  xlabel="", ylabel="balanced accuracy", xlim=(0.4, len(T) + 0.6), ylim=(-0.32, 1.1))
fig.xticks = False; fig.m["b"] = 20
for i, (name, rule, model, chance) in enumerate(T, start=1):
    if rule is not None:
        fig.band(i - 0.36, i - 0.02, 0, rule, "#0072B2", label="rule (no training)" if i == 1 else None); fig.text(i - 0.19, rule + 0.02, f"{rule:.2f}", size=10, anchor="middle")
    fig.band(i + 0.02, i + 0.36, 0, model, "#E69F00", label="best of six trained models" if i == 1 else None); fig.text(i + 0.19, model + 0.02, f"{model:.2f}", size=10, anchor="middle")
    fig.line([i - 0.4, i + 0.4], [chance, chance], color="#333333", width=1.5, dash="4,3", label="chance" if i == 1 else None)
    words = name.split(", "); 
    for k, w in enumerate(words): fig.text(i, -0.08 - 0.07 * k, w, size=10, anchor="middle")
fig.text(0.5, -0.30, "presence, rooms, Hallway: one whole session held out; activity 4 classes: trained on round 1, scored on round 2 (lying counted with nobody home); 5 classes and the rooms of still people and marks: whole steps held out", size=9)
p = ROOT / "docs/results/img/2026-12-22_ml_vs_rules.svg"; fig.save(p); print(svgplot.to_png(p))
