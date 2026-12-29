"""S27 (exploratory; plan docs/results/2026-12-22_s27_plan.md): the two-leg sketch with the true positions given by the
user (pink right in front of the hallway door; antennas on the doors; beds 0.7 m, lying on the back). The model's
functions and constants are taken from 2026-12-22_l_two_leg_model.py unchanged (its own printing is suppressed).

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-22_s27_geometry.py
"""
import contextlib, importlib.util, io, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
with contextlib.redirect_stdout(io.StringIO()):
    _l = importlib.util.spec_from_file_location("l2", HERE / "2026-12-22_l_two_leg_model.py"); L = importlib.util.module_from_spec(_l); _l.loader.exec_module(L)
BOARDS0 = dict(L.BOARDS); ON_DOOR = {"orange": (0.05, 4.05), "white": (0.05, 0.75), "yellow": (3.75, 0.75)}


def error(pink, boards):
    L.BOARDS.clear(); L.BOARDS.update(boards); err = 0; lines = []
    for room, person in L.PEOPLE.items():
        pr = L.profile(person, pink); rel = pr - pr.max(); lines.append(f"{room} " + "/".join(f"{v:+.0f}" for v in rel))
        if room in L.MEAS:
            m = 10 * np.log10(np.maximum(L.MEAS[room], 1e-3)); m = m - m.max(); err += np.sum((np.clip(rel, -20, 0) - np.clip(m, -20, 0)) ** 2)
    return err, lines


def main():
    print("S27 (exploratory): the geometry with the true positions\n\n1. The model's error against the measured walking profiles (dB^2; the scan's best was 61 at x = +2.5, y = -1.0)")
    for name, boards in (("boards as in the sketch", BOARDS0), ("antennas on the doors", ON_DOOR)):
        for pink in ((3.05, -0.5), (3.05, -1.0), (2.5, -1.0)):
            e, lines = error(pink, boards); print(f"  {name}, pink at ({pink[0]:+.2f}, {pink[1]:+.1f}): error {e:.0f}; " + "; ".join(lines))
    print("\n2. Block D: a person at Room B's bed, pink moved under it to the Entrance side of Room B's south wall")
    L.BOARDS.clear(); L.BOARDS.update(ON_DOOR); res = []
    for xb in np.arange(-4.2, -0.45, 0.5):
        for yb in np.arange(0.5, 3.01, 0.5):
            person = (xb, yb); new = (xb, -0.3)
            for now in ((3.05, -0.5), (3.05, -1.0)):
                rn, rw = np.hypot(person[0] - now[0], person[1] - now[1]), np.hypot(person[0] - new[0], person[1] - new[1])
                shared = 20 * np.log10(rn / rw) + L.loss(person, now) - L.loss(person, new)
                full = L.profile(person, new) - L.profile(person, now)
                res.append((xb, yb, now[1], shared, full[1], full[0]))
    R = np.array(res); mid = [r for r in res if abs(r[0] + 2.2) < 0.01 and abs(r[1] - 1.5) < 0.01]
    print(f"  the registered formula (shared leg): median {np.median(R[:, 3]):+.1f} dB, range {R[:, 3].min():+.1f} to {R[:, 3].max():+.1f} over {len(R)} bed and pink positions")
    print(f"  the full model, white: median {np.median(R[:, 4]):+.1f} dB ({R[:, 4].min():+.1f} to {R[:, 4].max():+.1f}); orange: median {np.median(R[:, 5]):+.1f} dB ({R[:, 5].min():+.1f} to {R[:, 5].max():+.1f})")
    for r in mid: print(f"  bed near the middle of Room B ({r[0]:+.1f}, {r[1]:+.1f}), pink now {r[2]:+.1f} m into the Entrance: shared leg {r[3]:+.1f} dB; full model white {r[4]:+.1f}, orange {r[5]:+.1f}")
    print("\n3. Lying: cos a1 (vertical chest movement against the direction to the antenna), chest at 0.85-0.95 m")
    for ha in (0.8, 1.0, 1.2, 1.5, 2.0):
        cs = [abs(ha - hc) / np.hypot(d, ha - hc) for hc in (0.85, 0.9, 0.95) for d in (2.5, 3.0, 4.0)]
        print(f"  antenna at {ha:.1f} m: cos a1 {min(cs):.2f}-{max(cs):.2f} (bed 2.5-4 m from the door); against the earlier assumption 0.10-0.15: {20 * np.log10(max(np.median(cs), 1e-3) / 0.125):+.0f} dB on the breath's path change")


if __name__ == "__main__":
    main()
