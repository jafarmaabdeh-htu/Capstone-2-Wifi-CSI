"""DM marks forecast (exploratory, written 2026-12-24 before the distance test is recorded): the two-leg model of
2026-12-22_l_two_leg_model.py, unchanged, with 3D distances, for a person side-stepping on each floor mark. The marks
sit where the user's floor plan of 24 December puts them: Room C's and Room B's rows along their south walls going west
from the door, Room A's going north from the door along the west side. Each mark is at its registered distance from
its room's door board (0.5 / 1.75 / 3.70 m). Unknowns are scanned: the rows' distance from their wall, Room A's column
and A1's direction. No data is read here; the 21 December circles are quoted only as already-known numbers.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-24_dm_marks_forecast.py
"""
import contextlib, importlib.util, io, itertools
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
with contextlib.redirect_stdout(io.StringIO()):
    _l = importlib.util.spec_from_file_location("l2", HERE / "2026-12-22_l_two_leg_model.py"); L = importlib.util.module_from_spec(_l); _l.loader.exec_module(L)

BOARD = {"Room A": (3.75, 0.75, 1.0), "Room B": (0.05, 0.75, 1.0), "Room C": (0.05, 4.05, 1.0)}   # yellow, white, orange
PINK = (3.05, -1.0, 0.75); BODY = 1.1; DIST = (0.5, 1.75, 3.70); ERR = 2.6
CIRCLES = {"Room A": (0.578, 0.535, 0.069), "Room B": (0.319, 0.409, 0.205), "Room C": (0.471, 0.238, 0.144)}   # 21 Dec, fast level


def d3(a, b): return float(np.sqrt(sum((x - y) ** 2 for x, y in zip(a, b))))
def v(p, tx, rx):
    return 20 * np.log10(d3(tx, rx) / (d3(tx, p) * d3(p, rx))) - L.loss(p[:2], tx[:2]) - L.loss(p[:2], rx[:2]) + L.loss(tx[:2], rx[:2])


def marks(room, off, col, a1_angle):
    """The three marks for one geometry: rows at `off` m from their wall; Room A's column `col` m east of its west wall."""
    bx, by, _ = BOARD[room]; out = []
    for D in DIST:
        if room in ("Room B", "Room C"):
            yr = (0.0 if room == "Room B" else 3.5) + off; dy = by - yr
            x = bx - np.sqrt(max(D ** 2 - dy ** 2, 0.0)) if D > abs(dy) else bx - 0.05
            out.append((x, yr if D > abs(dy) else by - np.sign(dy) * D, BODY))
        else:
            xc = 3.8 + col; dx = xc - bx
            if D > dx:
                out.append((xc, by + np.sqrt(D ** 2 - dx ** 2), BODY))
            else:                                        # A1 cannot reach the column: between the door and the column
                out.append((bx + D * np.cos(a1_angle), by + D * np.sin(a1_angle), BODY))
    return out


def main():
    print("DM marks forecast (exploratory, before the distance test): two-leg model, own board, person at body height 1.1 m.")
    print(f"Values in dB of the moving part against the direct path; the model's error about {ERR} dB per value, about {ERR * np.sqrt(2):.1f} dB per difference.\n")
    for room in BOARD:
        tx = BOARD[room]; res = []
        for off, col, ang in itertools.product((0.3, 0.45, 0.6), (0.6, 0.9, 1.2), np.radians((30, 45, 60))):
            m = marks(room, off, col, ang)
            vals = [v(p, tx, PINK) for p in m]; walls = [L.loss(p[:2], PINK[:2]) for p in m]
            res.append((vals, walls, m))
        V = np.array([r[0] for r in res]); d12, d23 = V[:, 0] - V[:, 1], V[:, 1] - V[:, 2]
        walls = sorted(set(tuple(int(w) for w in r[1]) for r in res))
        c = np.array(CIRCLES[room]); cm = 10 * np.log10(c / (1 - c))
        print(f"{room}: model value at marks 1/2/3 (median) {np.median(V[:, 0]):+.1f} / {np.median(V[:, 1]):+.1f} / {np.median(V[:, 2]):+.1f} dB")
        print(f"   drop mark 1 -> 2: {np.median(d12):+.1f} dB (geometry range {d12.min():+.1f} to {d12.max():+.1f}); drop 2 -> 3: {np.median(d23):+.1f} dB ({d23.min():+.1f} to {d23.max():+.1f})")
        print(f"   walls on the person-to-pink leg at marks 1/2/3 (dB, over the geometries): {walls}")
        print(f"   for comparison, the 21 December circles in dB of m = rho/(1-rho): {cm[0]:+.1f} / {cm[1]:+.1f} / {cm[2]:+.1f} (drops {cm[0] - cm[1]:+.1f}, {cm[1] - cm[2]:+.1f})")


if __name__ == "__main__":
    main()
