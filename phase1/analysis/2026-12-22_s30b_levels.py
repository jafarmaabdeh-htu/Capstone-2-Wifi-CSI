"""S30b (exploratory, POST HOC: added after S30 showed that its best spots put some links behind concrete): each link's
direct-path level at block D's spot and at the model's best spot, from the measured medians of 20-21 December (orange -61,
white -58, yellow -55 dBm) and the model's distances and wall losses; and the best spot for the worst room among those
that keep every link at -69 dBm or stronger (below it the receiver's own noise is no longer a small share, S21).

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-22_s30b_levels.py phase1/analysis
"""
import contextlib, importlib.util, io, sys
from pathlib import Path
import numpy as np
HERE = Path(sys.argv[1])
with contextlib.redirect_stdout(io.StringIO()):
    _l = importlib.util.spec_from_file_location("l2", HERE / "2026-12-22_l_two_leg_model.py"); L = importlib.util.module_from_spec(_l); _l.loader.exec_module(L)
ON_DOOR = {"orange": (0.05, 4.05), "white": (0.05, 0.75), "yellow": (3.75, 0.75)}; MEAS = {"orange": -61, "white": -58, "yellow": -55}
ref = (3.05, -1.0)
for name, pink in (("block D (under Room B's bed)", (-2.2, -0.3)), ("best for the worst room", (-4.0, -0.8))):
    out = []
    for b, pos in ON_DOOR.items():
        d0, d1 = np.hypot(pos[0] - ref[0], pos[1] - ref[1]), np.hypot(pos[0] - pink[0], pos[1] - pink[1])
        dl = -20 * np.log10(d1 / d0) - (L.loss(pos, pink) - L.loss(pos, ref)); lvl = MEAS[b] + dl
        out.append(f"{b} {dl:+.0f} dB -> about {lvl:.0f} dBm{' (below -69)' if lvl < -69 else ''}")
    print(f"{name}: direct-path level change against 20-21 December (free-space distance and walls, model's losses): " + "; ".join(out))

_s = importlib.util.spec_from_file_location("s30", HERE / "2026-12-22_s30_placement.py")
with contextlib.redirect_stdout(io.StringIO()):
    S30 = importlib.util.module_from_spec(_s); _s.loader.exec_module(S30)
reft, refw, _ = S30.spot_table(ref); best = None; ok = 0
for x in np.arange(-4.5, 3.51, 0.5):
    for y in np.arange(-0.3, -3.31, -0.5):
        pink = (x, y); lv = {}
        for b, pos in ON_DOOR.items():
            d0, d1 = np.hypot(pos[0] - ref[0], pos[1] - ref[1]), np.hypot(pos[0] - pink[0], pos[1] - pink[1]); lv[b] = MEAS[b] - 20 * np.log10(d1 / d0) - (L.loss(pos, pink) - L.loss(pos, ref))
        if min(lv.values()) < -69: continue
        ok += 1; t, worst, dist = S30.spot_table(pink)
        if best is None or worst > best[1]: best = (pink, worst, t, lv, dist)
pink, worst, t, lv, dist = best
print(f"with every link's predicted level at -69 dBm or stronger ({ok} of 119 spots qualify): best for the worst room at ({pink[0]:+.1f}, {pink[1]:+.1f}): worst room {worst - refw:+.1f} dB against 20-21 December; "
      + "; ".join(f"{r[-1]} own {t[r][2] - reft[r][2]:+.1f} best {t[r][3] - reft[r][3]:+.1f}" for r in t) + "; levels " + ", ".join(f"{b} {v:.0f} dBm" for b, v in lv.items())
      + "; direct paths " + ", ".join(f"{b} {d:.1f} m" for b, d in dist.items()))
