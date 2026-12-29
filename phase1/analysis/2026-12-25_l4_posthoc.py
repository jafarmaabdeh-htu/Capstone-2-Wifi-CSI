"""L4, POST HOC (written after L4's output, to test one reading of it): is 21 December's lying quieter than its own
'empty' recordings because the user was upstairs during those? Projection, any board, 70 s windows: medians and AUCs of
21 December's lying steps (30-100 s), 21 December's nulls (tiled every 10 s from 30 s) and 24 December's truly empty
recordings (the same tiling).

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-25_l4_posthoc.py
"""
import contextlib, importlib.util, io, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("lres", HERE / "2026-12-25_l_resting.py"); LR = importlib.util.module_from_spec(spec); sys.modules["lres"] = LR
with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(LR)
s24, d24, _ = LR.sess(LR.S24, LR.NULLS[LR.S24]); s21, d21, _ = LR.sess(LR.S21, LR.SIT21 + LR.LIE21 + LR.NULLS[LR.S21])
lines = []
for key, lab in (("raw_proj", "projection"), ("raw_plain", "plain")):
    f = lambda v: LR.any_of(v, key)
    e24 = [f(v) for v in (LR.S6.window_values(d24[i], a, b) for i in LR.NULLS[LR.S24] for a, b in LR.tiled(s24[i], 70.0, 30.0, 10.0)) if v]
    e21 = [f(v) for v in (LR.S6.window_values(d21[i], a, b) for i in LR.NULLS[LR.S21] for a, b in LR.tiled(s21[i], 70.0, 30.0, 10.0)) if v]
    lie = [f(LR.S6.window_values(d21[i], s21[i]["t_start"] + 30.0, s21[i]["t_start"] + 100.0)) for i in LR.LIE21]
    sit = [f(LR.S6.window_values(d21[i], s21[i]["t_start"] + 30.0, s21[i]["t_start"] + 100.0)) for i in LR.SIT21]
    fl = lambda x: np.mean([abs(v - LR.FLOOR) < 1e-9 for v in x])
    lines.append(f"{lab}, any board, 70 s windows (dB of m; 'floor' share = windows with r <= 0 on every board):")
    for nm, x in (("24 Dec truly empty", e24), ("21 Dec 'empty' (user upstairs)", e21), ("21 Dec lying", lie), ("21 Dec sitting", sit)):
        lines.append(f"  {nm:32s} n {len(x):3d}  median {np.median(x):+.1f}  floor share {fl(x):.2f}  90th pct {np.percentile(x, 90):+.1f}")
    lines.append(f"  AUC 21 Dec 'empty' against 24 Dec truly empty {LR.auc(e21, e24):.2f}; 21 Dec lying against 21 Dec 'empty' {LR.auc(lie, e21):.2f}; "
                 f"21 Dec lying against 24 Dec truly empty {LR.auc(lie, e24):.2f}")
out = "L4 POST HOC: is 21 December's lying quieter than its own 'empty' recordings?\n" + "\n".join(lines) + "\n"
print(out); (HERE / "2026-12-25_l4_posthoc_output.txt").write_text(out)
