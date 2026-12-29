"""D-x (exploratory; plan docs/results/2026-12-24_dx_crossing_link_plan.md, committed before this file as ed62791): a link
across Room B's bed with both boards outside the room. The two-leg model of 2026-12-22_l_two_leg_model.py unchanged (its
walls and losses, in plan view), with 3D distances; the vertical factor of D2's argument; the first Fresnel zone of
white's line; each link's level at pink as in S30b. No data is read.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-24_dx_crossing_link.py
"""
import contextlib, importlib.util, io, itertools
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
with contextlib.redirect_stdout(io.StringIO()):
    _l = importlib.util.spec_from_file_location("l2", HERE / "2026-12-22_l_two_leg_model.py"); L = importlib.util.module_from_spec(_l); _l.loader.exec_module(L)

LAM = 0.125                                                   # m, channel 6
MEAS = {"orange": -61.0, "white": -58.0, "yellow": -55.0}      # dBm at pink's usual spot, medians of 20-21 December (S30b)
DOOR = {"orange": (0.05, 4.05, 1.0), "white": (0.05, 0.75, 1.0), "yellow": (3.75, 0.75, 1.0)}
PINK0 = (3.05, -1.0, 0.75)
CHEST_LIE, CHEST_SIT, HEAD_TO_CHEST = 0.85, 1.10, 0.55
BEDS = [(g, w) for g in (1.0, 1.4) for w in (1.6, 2.0)]       # (gap to the south wall, width); length 2.0 m, head at x = 0
DRAWING_BED = (1.4, 1.6)
WALKER = {"Room A": (6.3, 2.5, 1.1), "Room C": (-2.35, 6.0, 1.1)}; OWN = {"Room A": "yellow", "Room C": "orange"}
GOAL_DB, LEVEL_MIN = 6.0, -69.0


def d3(a, b): return float(np.sqrt(sum((x - y) ** 2 for x, y in zip(a, b))))
def walls(a, b): return L.loss(a[:2], b[:2])
def v(person, tx, rx):
    return 20 * np.log10(d3(tx, rx) / (d3(tx, person) * d3(person, rx))) - walls(person, tx) - walls(person, rx) + walls(tx, rx)
def vert(person, tx, rx):
    return sum(abs(b[2] - person[2]) / d3(b, person) for b in (tx, rx))
def fresnel(person, tx, rx):
    a, b, p = (np.asarray(x, float) for x in (tx, rx, person))
    n = np.linalg.norm(b - a); u = (b - a) / n; t = float(np.clip(np.dot(p - a, u), 0.0, n)); foot = a + t * u
    r1 = float(np.sqrt(LAM * t * (n - t) / n)) if 0 < t < n else 0.0
    return float(np.linalg.norm(p - foot)), r1, float(foot[2] - p[2])
def level(board, pos, pink):
    p0 = DOOR[board]; d0 = np.hypot(p0[0] - PINK0[0], p0[1] - PINK0[1]); d1 = np.hypot(pos[0] - pink[0], pos[1] - pink[1])
    return MEAS[board] - 20 * np.log10(d1 / d0) - (walls(pos, pink) - walls(p0, PINK0))
def lie_spots(bed):
    g, w = bed; return [(-HEAD_TO_CHEST, y, CHEST_LIE) for y in np.arange(g + 0.3, g + w - 0.3 + 1e-9, 0.1)]
def sit_spots(bed):
    g, w = bed; return [(x, g + 0.25, CHEST_SIT) for x in (-0.4, -0.7, -1.0, -1.3, -1.6)]
def med(xs): return float(np.median(xs))


CASES = {"(a) normal: white on the door 1.0 m, pink at the hallway door": (DOOR["white"], PINK0),
         "(b) block D, pink across from the bed (x = -1.0)": (DOOR["white"], (-1.0, -0.05, 0.75)),
         "(b) block D, pink at S30's D spot (-2.2, -0.3)": (DOOR["white"], (-2.2, -0.3, 0.75)),
         "(c) D2: white at the door's top, 2.0 m": ((0.05, 0.75, 2.0), PINK0)}


def case_row(tx, rx):
    lie = {b: med([v(p, tx, rx) for p in lie_spots(b)]) for b in BEDS}
    sit = {b: med([v(p, tx, rx) for p in sit_spots(b)]) for b in BEDS}
    f = {b: med([vert(p, tx, rx) for p in lie_spots(b)]) for b in BEDS}
    return lie, sit, f


def main():
    print("D-x (exploratory): a link across Room B's bed, both boards outside the room. Model values in dB (white's moving part")
    print(f"against its direct path); the model's error is about 2.6 dB per value (S27). Bed variants (gap to the south wall, width): {BEDS}\n")
    ref = {name: case_row(*c) for name, c in CASES.items()}
    a_lie, a_sit, a_f = ref[list(CASES)[0]]
    print("1. THE COMPARISONS (median over the chest spots; then the median over the four bed variants)")
    for name, (lie, sit, f) in ref.items():
        tx, rx = CASES[name]
        print(f"  {name:62s}: lying {med(list(lie.values())):+6.1f} dB, sitting {med(list(sit.values())):+6.1f} dB; "
              f"vertical factor {20 * np.log10(med(list(f.values())) / med(list(a_f.values()))):+5.1f} dB against (a); white's level {level('white', tx, rx):6.1f} dBm")
    d_lie = {b: max(ref[k][0][b] for k in list(CASES)[1:3]) for b in BEDS}                    # block D at its stronger spot
    d_sit = {b: max(ref[k][1][b] for k in list(CASES)[1:3]) for b in BEDS}

    print("\n2. THE CROSSING LINK: white on the hallway side of Room B's east wall, pink on the Entrance side of its south wall")
    rows = []
    for yw, hw, xp in itertools.product(np.arange(1.3, 3.41, 0.1), (0.5, 0.75, 0.9, 1.0, 1.25, 1.5, 2.0), np.arange(-4.4, -0.29, 0.1)):
        tx, rx = (0.05, round(yw, 2), hw), (round(xp, 2), -0.05, 0.75)
        lv = level("white", tx, rx)
        lie = {b: med([v(p, tx, rx) for p in lie_spots(b)]) for b in BEDS}
        gain = {b: lie[b] - d_lie[b] for b in BEDS}
        rows.append((tx, rx, lv, lie, gain))
    ok = [r for r in rows if r[2] >= LEVEL_MIN]
    print(f"  {len(rows)} placements scanned; {len(ok)} keep white at {LEVEL_MIN:.0f} dBm or stronger")
    best = max(ok, key=lambda r: med(list(r[4].values())))
    tx, rx, lv, lie, gain = best
    sit = {b: med([v(p, tx, rx) for p in sit_spots(b)]) for b in BEDS}
    f = {b: med([vert(p, tx, rx) for p in lie_spots(b)]) for b in BEDS}
    print(f"  best for lying against block D (median over the bed variants): white at y = {tx[1]:.1f} m, {tx[2]:.2f} m up; pink at x = {rx[0]:.1f} m")
    print("    lying, gain over block D per bed variant: " + ", ".join(f"{b}: {gain[b]:+.1f}" for b in BEDS)
          + f"; median {med(list(gain.values())):+.1f} dB, smallest {min(gain.values()):+.1f} dB")
    print(f"    lying against (a) normal: {med([lie[b] - a_lie[b] for b in BEDS]):+.1f} dB; sitting against (a) {med([sit[b] - a_sit[b] for b in BEDS]):+.1f} dB, "
          f"against block D {med([sit[b] - d_sit[b] for b in BEDS]):+.1f} dB")
    print(f"    vertical factor (lying) against (a): {20 * np.log10(med(list(f.values())) / med(list(a_f.values()))):+.1f} dB; white's level {lv:.1f} dBm")
    r1 = gain[DRAWING_BED] >= GOAL_DB; r2 = med(list(gain.values())) >= GOAL_DB; r3 = lv >= LEVEL_MIN
    print(f"    RULE: (1) the drawing's bed {DRAWING_BED} gains {gain[DRAWING_BED]:+.1f} dB over D (needs +{GOAL_DB:.0f}): {'yes' if r1 else 'no'}; "
          f"(2) the median over the variants {med(list(gain.values())):+.1f} dB: {'yes' if r2 else 'no'}; (3) white's level {lv:.1f} dBm: {'yes' if r3 else 'no'}"
          f"  ->  {'CLEARLY BETTER THAN D FOR LYING (by the model)' if r1 and r2 and r3 else 'not clearly better by the model'}")
    for hw in (0.75, 1.0, 1.5, 2.0):
        sub = [r for r in ok if abs(r[0][2] - hw) < 1e-9]
        if sub:
            b2 = max(sub, key=lambda r: med(list(r[4].values())))
            print(f"    white at {hw:.2f} m: best y {b2[0][1]:.1f}, pink x {b2[1][0]:.1f}: median gain over D {med(list(b2[4].values())):+.1f} dB, level {b2[2]:.1f} dBm")

    print("\n3. THE FIRST FRESNEL ZONE (a spot marked on the bed, 0.15 m placement error in x and y; the drawing's bed)")
    def inside_share(tx, rx, spot):
        pts = [(spot[0] + dx, spot[1] + dy, spot[2]) for dx in (-0.15, 0.0, 0.15) for dy in (-0.15, 0.0, 0.15)]
        return np.mean([fresnel(p, tx, rx)[0] < fresnel(p, tx, rx)[1] for p in pts])
    for label, (tx_, rx_) in (("the best two-leg placement above", (tx, rx)),):
        sh = max((inside_share(tx_, rx_, s), s) for s in lie_spots(DRAWING_BED))
        h, r, c = fresnel(sh[1], tx_, rx_)
        print(f"  {label}: best marked spot y = {sh[1][1]:.2f} m: {100 * sh[0]:.0f} % of its placements inside; distance {h:.2f} m, zone radius {r:.2f} m, line {c:+.2f} m above the chest")
    fz = []
    for (tx_, rx_, lv_, lie_, gain_) in ok:
        sh = max((inside_share(tx_, rx_, s), s) for s in lie_spots(DRAWING_BED))
        fz.append((sh[0], gain_[DRAWING_BED], tx_, rx_, lv_, sh[1]))
    fz.sort(key=lambda z: (z[0], z[1]), reverse=True)
    for sh_, g_, tx_, rx_, lv_, spot in fz[:3]:
        h, r, c = fresnel(spot, tx_, rx_)
        print(f"  the best Fresnel placement: white y = {tx_[1]:.1f}, {tx_[2]:.2f} m up; pink x = {rx_[0]:.1f}: marked spot y = {spot[1]:.2f} m, {100 * sh_:.0f} % inside; "
              f"radius {r:.2f} m, line {c:+.2f} m above the chest; two-leg gain over D {g_:+.1f} dB; white {lv_:.1f} dBm")
    print(f"  placements with every placement error inside: {sum(1 for z in fz if z[0] >= 0.999)} of {len(fz)}")

    print("\n4. COSTS AT THE BEST TWO-LEG PLACEMENT (levels at pink; Rooms A and C, a walker in the room's middle, own board)")
    print("  levels: " + ", ".join(f"{b} {level(b, tx if b == 'white' else DOOR[b], rx):.0f} dBm" for b in ("orange", "white", "yellow"))
          + f" (normal: -61, -58, -55); at block D's spot across from the bed: " + ", ".join(f"{b} {level(b, DOOR[b], (-1.0, -0.05, 0.75)):.0f}" for b in ("orange", "white", "yellow")))
    for room, p in WALKER.items():
        b = OWN[room]; now = v(p, DOOR[b], PINK0); new = v(p, DOOR[b], rx)
        print(f"  {room} ({b}): model value {new - now:+.1f} dB against the normal layout, but {b}'s level falls to {level(b, DOOR[b], rx):.0f} dBm")
    print(f"  white's leg into the room: through concrete ({L.LOSS['wall']:.0f} dB) instead of the wooden door ({L.LOSS['door']:.0f} dB); counted in the values above")


if __name__ == "__main__":
    main()
