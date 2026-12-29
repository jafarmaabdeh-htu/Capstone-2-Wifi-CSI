"""S16, the body is not a point near a board (a model only; exploratory, POST HOC; plan
docs/results/2026-12-25_s16_body_not_a_point_plan.md, a789be2, committed before any of its numbers). No data is read.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-25_s16_pole.py
"""
import contextlib, importlib.util, io, itertools, math, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m
    with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(m)
    return m
F = _load("dmf", HERE / "2026-12-24_dm_marks_forecast.py"); DX = _load("dxm2", HERE / "2026-12-24_dx_crossing_link.py"); L = F.L
LAM = 0.125; DATA = {"Room A": (2.1, 7.6), "Room B": (0.6, 2.9), "Room C": (1.0, 7.0)}; OLD = {"Room A": (14.6, 10.2), "Room B": (10.2, 9.3), "Room C": (11.8, 8.1)}


def h(a, b): return float(np.hypot(a[0] - b[0], a[1] - b[1]))


def law(kind, p, tx, rx):
    """echo against the direct path, dB; walls as the two-leg model"""
    w = - L.loss(p[:2], tx[:2]) - L.loss(p[:2], rx[:2]) + L.loss(tx[:2], rx[:2]); d0 = F.d3(tx, rx)
    if kind == "point": return 20 * np.log10(d0 / (F.d3(tx, p) * F.d3(p, rx))) + w
    d1, d2 = h(tx, p), h(p, rx)
    if kind == "pole": return 10 * np.log10(d0 ** 2 / (d1 * d2 * (d1 + d2))) + w
    return 20 * np.log10(d0 / (d1 + d2)) + w                                       # plate (mirror)


def main():
    print("S16. THE BODY IS NOT A POINT (a model only; exploratory, POST HOC; plan a789be2). Point 1/(d1^2 d2^2), pole 1/(d1 d2 (d1+d2)), plate 1/(d1+d2)^2; walls as the two-leg model")
    print("\n(a) THE PER-MARK FORECAST: steps mark 1 -> 2 / 2 -> 3 (dB), median over the forecast's geometries; the model's error about 3.7 dB per difference")
    for room in F.BOARD:
        tx = F.BOARD[room]; res = {k: [] for k in ("point", "pole", "plate")}; fres = []
        for off, col, ang in itertools.product((0.3, 0.45, 0.6), (0.6, 0.9, 1.2), np.radians((30, 45, 60))):
            m = F.marks(room, off, col, ang)
            for k in res: V = [law(k, p, tx, F.PINK) for p in m]; res[k].append((V[0] - V[1], V[1] - V[2]))
            fres.append([math.sqrt(LAM * h(tx, p) * h(p, F.PINK) / (h(tx, p) + h(p, F.PINK))) for p in m])
        cells = []
        for k in ("point", "pole", "plate"):
            a = np.array(res[k]); cells.append(f"{k} {np.median(a[:, 0]):+.1f} / {np.median(a[:, 1]):+.1f}")
        a = np.array(res["pole"]); d = DATA[room]
        fz = np.median(np.array(fres), axis=0)
        print(f"  {room}: " + "; ".join(cells) + f" | data {d[0]:+.1f} / {d[1]:+.1f}; pole minus data {np.median(a[:, 0]) - d[0]:+.1f} / {np.median(a[:, 1]) - d[1]:+.1f}"
              f" | old forecast {OLD[room][0]:+.1f} / {OLD[room][1]:+.1f} | first Fresnel radius at marks 1/2/3: {fz[0]:.2f} / {fz[1]:.2f} / {fz[2]:.2f} m")
    print("\n(b) BLOCK D AND D-X with the pole law (median over spots and the four beds; a vertical pole is a crude stand-in for a lying body)")
    W = DX.DOOR["white"]
    cases = {"normal (white on its door, pink at the hallway door)": (W, DX.PINK0), "block D, pink across from the bed": (W, (-1.0, -0.05, 0.75)), "block D, S30's spot": (W, (-2.2, -0.3, 0.75)),
             "D-x (white 0.05, 2.1, 0.9; pink -2.0, -0.05)": ((0.05, 2.1, 0.9), (-2.0, -0.05, 0.75))}
    vals = {}
    for name, (tx, rx) in cases.items():
        for k in ("point", "pole"):
            lie = DX.med([DX.med([law(k, p, tx, rx) for p in DX.lie_spots(b)]) for b in DX.BEDS]); sit = DX.med([DX.med([law(k, p, tx, rx) for p in DX.sit_spots(b)]) for b in DX.BEDS])
            vals[(name, k)] = (lie, sit)
    for k in ("point", "pole"):
        n = vals[(list(cases)[0], k)]; d = max(vals[(list(cases)[1], k)][0], vals[(list(cases)[2], k)][0]), max(vals[(list(cases)[1], k)][1], vals[(list(cases)[2], k)][1]); x = vals[(list(cases)[3], k)]
        print(f"  {k}: block D over normal lying {d[0] - n[0]:+.1f}, sitting {d[1] - n[1]:+.1f}; D-x over block D lying {x[0] - d[0]:+.1f}, sitting {x[1] - d[1]:+.1f}; D-x over normal lying {x[0] - n[0]:+.1f}")
    print("\n(c) ORANGE'S ANTENNA: the frame's head piece (1.9 m) against its side piece on the hallway side at chest height; pink at 0.75 m")
    O = DX.DOOR["orange"]; pink = F.PINK; bodies = {"standing": (0.0, 1.7, "trunk 0.9-1.5"), "sitting": (0.45, 1.3, ""), "lying": (0.5, 0.8, "")}
    m = F.marks("Room C", 0.45, 0.9, np.radians(45)); bed = (-2.35, 5.6)                # Room C's marks (middle geometry) and a spot on its bed (centre of the room)
    for hname, h1 in (("head piece 1.9 m", 1.9), ("side piece 1.0 m", 1.0), ("side piece 1.1 m", 1.1), ("side piece 1.2 m", 1.2), ("side piece 1.3 m", 1.3)):
        tx = (O[0], O[1], h1); hs = []
        for p in m:
            d1, d2 = h(tx, p), h(p, pink); hs.append((h1 * d2 + 0.75 * d1) / (d1 + d2))
        d1, d2 = h(tx, bed), h(bed, pink); hb = (h1 * d2 + 0.75 * d1) / (d1 + d2)
        on = {b: f"{'on' if lo <= hb <= hi else 'off'}" for b, (lo, hi, _) in bodies.items()}
        print(f"  {hname}: mirror height at C1/C2/C3 {hs[0]:.2f} / {hs[1]:.2f} / {hs[2]:.2f} m (standing trunk 0.9-1.5, head to 1.7); on Room C's bed {hb:.2f} m "
              f"(standing {on['standing']}, sitting {on['sitting']}, lying {on['lying']}); direct path to pink {F.d3(tx, pink):.2f} m (plan-view walls the same for both spots)")
    print("  both spots sit on the fixed frame, so neither moves with the door; the model's walls are in plan view, so a wall or lintel above the door is not seen")
    d1, d2 = h(O, m[0]), h(m[0], pink); hmax = (1.6 * (d1 + d2) - 0.75 * d1) / d2
    print(f"  heights compatible with today's curves: for the mirror height at C1 to lie on a standing body (at most about 1.6 m), the antenna must be below about {hmax:.1f} m; "
          "any height from the floor to about head height meets this, so the model cannot pin today's heights")


if __name__ == "__main__" and len(sys.argv) == 1:
    main()


# ------------------------------------------------------------------ addendum (25dfeb3): the body's finite height
def fresnel_A(z_lo, z_hi, hs, F, n=4000):
    u = np.linspace((z_lo - hs) / F, (z_hi - hs) / F, n); y = np.exp(1j * np.pi * u ** 2); return float(abs(np.trapezoid(y, u)))


def finite_pole(p, tx, rx, z_lo=0.0, z_hi=1.7):
    d1, d2 = h(tx, p), h(p, rx); hs = (tx[2] * d2 + rx[2] * d1) / (d1 + d2); F = math.sqrt(LAM * d1 * d2 / (d1 + d2))
    return law("pole", p, tx, rx) + 20 * np.log10(max(fresnel_A(z_lo, z_hi, hs, F), 1e-6)), hs


def addendum():
    print("\nADDENDUM (plan 25dfeb3): THE FINITE POLE (standing body 0-1.7 m): pole law x the Fresnel integral along the body; steps mark 1 -> 2 / 2 -> 3 (dB), median over the forecast's geometries")
    for pink_h in (0.75, 0.3):
        print(f"  pink at {pink_h} m:")
        for room in F.BOARD:
            bx, by, _ = F.BOARD[room]; cells = []
            for ha in (0.8, 1.0, 1.2, 1.5, 1.7, 1.9, 2.05):
                tx = (bx, by, ha); pk = (F.PINK[0], F.PINK[1], pink_h); st = []
                for off, col, ang in itertools.product((0.3, 0.45, 0.6), (0.6, 0.9, 1.2), np.radians((30, 45, 60))):
                    m = F.marks(room, off, col, ang); V = [finite_pole(p, tx, pk)[0] for p in m]; st.append((V[0] - V[1], V[1] - V[2]))
                a = np.array(st); cells.append(f"{ha:.2f} m {np.median(a[:, 0]):+.1f}/{np.median(a[:, 1]):+.1f}")
            print(f"    {room} (data {DATA[room][0]:+.1f}/{DATA[room][1]:+.1f}): " + "; ".join(cells))
    print("\n  THE HIGH BOARD, a prediction written before any recording (not a change to its registered reading): white at the top of Room B's door (2.0 m) against 1.0 m, standing person at Room B's marks")
    bx, by, _ = F.BOARD["Room B"]; m = F.marks("Room B", 0.45, 0.9, np.radians(45))
    lo = [finite_pole(p, (bx, by, 1.0), F.PINK) for p in m]; hi = [finite_pole(p, (bx, by, 2.0), F.PINK) for p in m]
    for k, (a, b) in enumerate(zip(lo, hi)):
        print(f"    B{k + 1}: echo at 2.0 m minus at 1.0 m {b[0] - a[0]:+.1f} dB (mirror height {a[1]:.2f} -> {b[1]:.2f} m)")
    print(f"    steps mark 1 -> 2 / 2 -> 3: at 1.0 m {lo[0][0] - lo[1][0]:+.1f} / {lo[1][0] - lo[2][0]:+.1f}; at 2.0 m {hi[0][0] - hi[1][0]:+.1f} / {hi[1][0] - hi[2][0]:+.1f} dB")


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "addendum":
    addendum()
